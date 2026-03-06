import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import col, func, select

from app.api.deps import CurrentUser, SessionDep
from app.models import (
    Item,
    ItemPublic,
    ItemShare,
    ItemShareCreate,
    ItemSharePublic,
    ItemSharesPublic,
    Message,
    ShareLink,
    ShareLinkCreate,
    ShareLinkPublic,
    ShareLinksPublic,
    User,
)

router = APIRouter(tags=["shares"])


def _get_item_or_404(session: SessionDep, item_id: uuid.UUID) -> Item:
    item = session.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


def _check_owner(item: Item, current_user: CurrentUser) -> None:
    """Only the owner or superuser can manage shares."""
    if not current_user.is_superuser and item.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")


# --- Item Shares (share with specific users) ---


@router.post(
    "/items/{item_id}/shares/", response_model=ItemSharePublic
)
def share_item(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
    share_in: ItemShareCreate,
) -> Any:
    """Share an item with another user by email."""
    item = _get_item_or_404(session, item_id)
    _check_owner(item, current_user)

    # Look up target user
    statement = select(User).where(User.email == share_in.shared_with_email)
    target_user = session.exec(statement).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")

    if target_user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot share with yourself")

    # Check for duplicate
    existing = session.exec(
        select(ItemShare).where(
            ItemShare.item_id == item_id,
            ItemShare.shared_with_id == target_user.id,
        )
    ).first()
    if existing:
        raise HTTPException(
            status_code=400, detail="Item already shared with this user"
        )

    share = ItemShare(
        item_id=item_id,
        shared_with_id=target_user.id,
        shared_by_id=current_user.id,
        permission=share_in.permission,
    )
    session.add(share)
    session.commit()
    session.refresh(share)
    return share


@router.get(
    "/items/{item_id}/shares/", response_model=ItemSharesPublic
)
def list_shares(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
) -> Any:
    """List all shares for an item."""
    item = _get_item_or_404(session, item_id)
    _check_owner(item, current_user)

    count_statement = (
        select(func.count())
        .select_from(ItemShare)
        .where(ItemShare.item_id == item_id)
    )
    count = session.exec(count_statement).one()

    statement = (
        select(ItemShare)
        .where(ItemShare.item_id == item_id)
        .order_by(col(ItemShare.created_at).desc())
    )
    shares = session.exec(statement).all()

    return ItemSharesPublic(data=shares, count=count)


@router.delete("/items/{item_id}/shares/{share_id}")
def remove_share(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
    share_id: uuid.UUID,
) -> Message:
    """Remove a share from an item."""
    item = _get_item_or_404(session, item_id)
    _check_owner(item, current_user)

    share = session.get(ItemShare, share_id)
    if not share or share.item_id != item_id:
        raise HTTPException(status_code=404, detail="Share not found")

    session.delete(share)
    session.commit()
    return Message(message="Share removed successfully")


# --- Share Links (public links with tokens) ---


@router.post(
    "/items/{item_id}/share-links/", response_model=ShareLinkPublic
)
def create_share_link(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
    link_in: ShareLinkCreate,
) -> Any:
    """Create a shareable link for an item."""
    item = _get_item_or_404(session, item_id)
    _check_owner(item, current_user)

    share_link = ShareLink(
        item_id=item_id,
        created_by_id=current_user.id,
        permission=link_in.permission,
        expires_at=link_in.expires_at,
    )
    session.add(share_link)
    session.commit()
    session.refresh(share_link)
    return share_link


@router.get(
    "/items/{item_id}/share-links/", response_model=ShareLinksPublic
)
def list_share_links(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
) -> Any:
    """List all share links for an item."""
    item = _get_item_or_404(session, item_id)
    _check_owner(item, current_user)

    count_statement = (
        select(func.count())
        .select_from(ShareLink)
        .where(ShareLink.item_id == item_id)
    )
    count = session.exec(count_statement).one()

    statement = (
        select(ShareLink)
        .where(ShareLink.item_id == item_id)
        .order_by(col(ShareLink.created_at).desc())
    )
    links = session.exec(statement).all()

    return ShareLinksPublic(data=links, count=count)


@router.delete("/items/{item_id}/share-links/{link_id}")
def revoke_share_link(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    item_id: uuid.UUID,
    link_id: uuid.UUID,
) -> Message:
    """Revoke a share link."""
    item = _get_item_or_404(session, item_id)
    _check_owner(item, current_user)

    link = session.get(ShareLink, link_id)
    if not link or link.item_id != item_id:
        raise HTTPException(status_code=404, detail="Share link not found")

    link.is_active = False
    session.add(link)
    session.commit()
    return Message(message="Share link revoked")


# --- Access shared items via token ---


@router.get("/shared/{token}", response_model=ItemPublic)
def access_shared_item(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    token: str,
) -> Any:
    """Access an item via a share link token."""
    statement = select(ShareLink).where(ShareLink.token == token)
    link = session.exec(statement).first()
    if not link:
        raise HTTPException(status_code=404, detail="Share link not found")

    if not link.is_active:
        raise HTTPException(status_code=410, detail="Share link has been revoked")

    if link.expires_at and link.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=410, detail="Share link has expired")

    item = session.get(Item, link.item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    return item
