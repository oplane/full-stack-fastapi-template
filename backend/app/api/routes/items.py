import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import col, func, select

from app.api.deps import CurrentUser, SessionDep
from app.crud import create_shared_link
from app.models import (
    Item,
    ItemCreate,
    ItemPublic,
    ItemsPublic,
    ItemUpdate,
    Message,
    SharedLink,
    SharedLinkCreate,
    SharedLinkPublic,
    SharedLinksPublic,
)

router = APIRouter(prefix="/items", tags=["items"])


@router.get("/", response_model=ItemsPublic)
def read_items(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve items.
    """

    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(Item)
        count = session.exec(count_statement).one()
        statement = (
            select(Item).order_by(col(Item.created_at).desc()).offset(skip).limit(limit)
        )
        items = session.exec(statement).all()
    else:
        count_statement = (
            select(func.count())
            .select_from(Item)
            .where(Item.owner_id == current_user.id)
        )
        count = session.exec(count_statement).one()
        statement = (
            select(Item)
            .where(Item.owner_id == current_user.id)
            .order_by(col(Item.created_at).desc())
            .offset(skip)
            .limit(limit)
        )
        items = session.exec(statement).all()

    return ItemsPublic(data=items, count=count)


@router.get("/{id}", response_model=ItemPublic)
def read_item(session: SessionDep, current_user: CurrentUser, id: uuid.UUID) -> Any:
    """
    Get item by ID.
    """
    item = session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if not current_user.is_superuser and (item.owner_id != current_user.id):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return item


@router.post("/", response_model=ItemPublic)
def create_item(
    *, session: SessionDep, current_user: CurrentUser, item_in: ItemCreate
) -> Any:
    """
    Create new item.
    """
    item = Item.model_validate(item_in, update={"owner_id": current_user.id})
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.put("/{id}", response_model=ItemPublic)
def update_item(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    item_in: ItemUpdate,
) -> Any:
    """
    Update an item.
    """
    item = session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if not current_user.is_superuser and (item.owner_id != current_user.id):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    update_dict = item_in.model_dump(exclude_unset=True)
    item.sqlmodel_update(update_dict)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.delete("/{id}")
def delete_item(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    """
    Delete an item.
    """
    item = session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if not current_user.is_superuser and (item.owner_id != current_user.id):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    session.delete(item)
    session.commit()
    return Message(message="Item deleted successfully")


@router.post("/{id}/share", response_model=SharedLinkPublic)
def create_item_share_link(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    link_in: SharedLinkCreate,
) -> Any:
    """
    Create a shareable link for an item. Anyone with the link can view the item.
    """
    item = session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    expires_at = None
    if link_in.expires_in_hours:
        expires_at = datetime.now(timezone.utc) + timedelta(hours=link_in.expires_in_hours)

    link = create_shared_link(
        session=session,
        item_id=item.id,
        created_by=current_user.id,
        expires_at=expires_at,
    )
    return link


@router.get("/{id}/shares", response_model=SharedLinksPublic)
def list_item_share_links(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    List all share links for an item.
    """
    item = session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    count_statement = (
        select(func.count()).select_from(SharedLink).where(SharedLink.item_id == id)
    )
    count = session.exec(count_statement).one()
    statement = (
        select(SharedLink)
        .where(SharedLink.item_id == id)
        .order_by(col(SharedLink.created_at).desc())
    )
    links = session.exec(statement).all()
    return SharedLinksPublic(data=links, count=count)


@router.delete("/{id}/shares/{share_id}")
def revoke_item_share_link(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    share_id: uuid.UUID,
) -> Message:
    """
    Revoke (delete) a share link for an item.
    """
    item = session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    link = session.get(SharedLink, share_id)
    if not link or link.item_id != id:
        raise HTTPException(status_code=404, detail="Share link not found")

    session.delete(link)
    session.commit()
    return Message(message="Share link revoked successfully")
