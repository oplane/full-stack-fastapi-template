import uuid

from fastapi.testclient import TestClient

from app.core.config import settings


def share_item_with_user(
    client: TestClient,
    item_id: uuid.UUID,
    shared_with_email: str,
    headers: dict[str, str],
    permission: str = "read",
) -> dict:
    """Share an item with a user and return the response."""
    return client.post(
        f"{settings.API_V1_STR}/items/{item_id}/shares/",
        headers=headers,
        json={"shared_with_email": shared_with_email, "permission": permission},
    )


def create_share_link(
    client: TestClient,
    item_id: uuid.UUID,
    headers: dict[str, str],
    permission: str = "read",
    expires_at: str | None = None,
) -> dict:
    """Create a share link for an item and return the response."""
    data: dict = {"permission": permission}
    if expires_at:
        data["expires_at"] = expires_at
    return client.post(
        f"{settings.API_V1_STR}/items/{item_id}/share-links/",
        headers=headers,
        json=data,
    )
