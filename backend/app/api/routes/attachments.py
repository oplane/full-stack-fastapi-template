import os
import re
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlmodel import col, func, select

from app.api.deps import CurrentUser, SessionDep
from app.core.config import settings
from app.models import (
    Attachment,
    AttachmentPublic,
    AttachmentsPublic,
    Item,
    Message,
)

router = APIRouter(prefix="/items/{item_id}/attachments", tags=["attachments"])


def _sanitize_filename(filename: str) -> str:
    """Remove directory separators and other unsafe characters from filename."""
    filename = os.path.basename(filename)
    filename = re.sub(r"[^\w\s\-.]", "_", filename)
    filename = filename.strip(". ")
    if not filename:
        filename = "unnamed"
    return filename


def _get_item_or_404(session: SessionDep, item_id: uuid.UUID) -> Item:
    item = session.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


def _check_item_access(item: Item, current_user: CurrentUser) -> None:
    if not current_user.is_superuser and item.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")


@router.post("/", response_model=AttachmentPublic)
def upload_attachment(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
    file: UploadFile,
) -> Any:
    """Upload a file attachment to an item."""
    item = _get_item_or_404(session, item_id)
    _check_item_access(item, current_user)

    if file.content_type not in settings.ALLOWED_UPLOAD_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{file.content_type}' is not allowed. "
            f"Allowed types: {', '.join(settings.ALLOWED_UPLOAD_TYPES)}",
        )

    content = file.file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds maximum of {settings.MAX_UPLOAD_SIZE} bytes",
        )

    safe_filename = _sanitize_filename(file.filename or "unnamed")
    file_id = uuid.uuid4()
    storage_filename = f"{file_id}_{safe_filename}"
    upload_dir = Path(settings.UPLOAD_DIR) / str(item_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    storage_path = upload_dir / storage_filename

    storage_path.write_bytes(content)

    attachment = Attachment(
        filename=safe_filename,
        content_type=file.content_type or "application/octet-stream",
        size=len(content),
        storage_path=str(storage_path),
        item_id=item_id,
        uploaded_by=current_user.id,
    )
    session.add(attachment)
    session.commit()
    session.refresh(attachment)
    return attachment


@router.get("/", response_model=AttachmentsPublic)
def list_attachments(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
) -> Any:
    """List all attachments for an item."""
    item = _get_item_or_404(session, item_id)
    _check_item_access(item, current_user)

    count_statement = (
        select(func.count())
        .select_from(Attachment)
        .where(Attachment.item_id == item_id)
    )
    count = session.exec(count_statement).one()

    statement = (
        select(Attachment)
        .where(Attachment.item_id == item_id)
        .order_by(col(Attachment.created_at).desc())
    )
    attachments = session.exec(statement).all()

    return AttachmentsPublic(data=attachments, count=count)


@router.get("/{attachment_id}/download")
def download_attachment(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
    attachment_id: uuid.UUID,
) -> Any:
    """Download an attachment file."""
    item = _get_item_or_404(session, item_id)
    _check_item_access(item, current_user)

    attachment = session.get(Attachment, attachment_id)
    if not attachment or attachment.item_id != item_id:
        raise HTTPException(status_code=404, detail="Attachment not found")

    file_path = Path(attachment.storage_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Attachment file not found on disk")

    return FileResponse(
        path=str(file_path),
        filename=attachment.filename,
        media_type=attachment.content_type,
    )


@router.delete("/{attachment_id}")
def delete_attachment(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
    attachment_id: uuid.UUID,
) -> Message:
    """Delete an attachment."""
    item = _get_item_or_404(session, item_id)
    _check_item_access(item, current_user)

    attachment = session.get(Attachment, attachment_id)
    if not attachment or attachment.item_id != item_id:
        raise HTTPException(status_code=404, detail="Attachment not found")

    file_path = Path(attachment.storage_path)
    if file_path.exists():
        file_path.unlink()

    session.delete(attachment)
    session.commit()
    return Message(message="Attachment deleted successfully")
