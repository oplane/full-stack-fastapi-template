from typing import Any

from fastapi import APIRouter, HTTPException

from app.api.deps import SessionDep
from app.crud import get_shared_link_by_token
from app.models import SharedItemPublic

router = APIRouter(prefix="/shared", tags=["shared"])


@router.get("/{token}", response_model=SharedItemPublic)
def view_shared_item(session: SessionDep, token: str) -> Any:
    """
    View an item via its share link. No authentication required.
    """
    link = get_shared_link_by_token(session=session, token=token)
    if not link:
        raise HTTPException(status_code=404, detail="Shared link not found or expired")

    item = link.item
    if not item:
        raise HTTPException(status_code=404, detail="Item no longer exists")

    # Return limited item info — no owner email or internal IDs
    return SharedItemPublic(
        title=item.title,
        description=item.description,
        owner_name=item.owner.full_name if item.owner else None,
        shared_at=link.created_at,
    )
