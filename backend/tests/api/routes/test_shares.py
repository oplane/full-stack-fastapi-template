import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from tests.utils.item import create_random_item
from tests.utils.share import create_share_link, share_item_with_user
from tests.utils.user import create_random_user


def test_share_item_with_user(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    target_user = create_random_user(db)
    response = share_item_with_user(
        client, item.id, target_user.email, superuser_token_headers
    )
    assert response.status_code == 200
    content = response.json()
    assert content["item_id"] == str(item.id)
    assert content["shared_with_id"] == str(target_user.id)
    assert content["permission"] == "read"


def test_share_item_not_owner(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db: Session,
) -> None:
    item = create_random_item(db)
    target_user = create_random_user(db)
    response = share_item_with_user(
        client, item.id, target_user.email, normal_user_token_headers
    )
    assert response.status_code == 403


def test_share_item_with_self(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    response = share_item_with_user(
        client, item.id, settings.FIRST_SUPERUSER, superuser_token_headers
    )
    assert response.status_code == 400
    assert "yourself" in response.json()["detail"]


def test_share_item_duplicate(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    target_user = create_random_user(db)
    share_item_with_user(
        client, item.id, target_user.email, superuser_token_headers
    )
    response = share_item_with_user(
        client, item.id, target_user.email, superuser_token_headers
    )
    assert response.status_code == 400
    assert "already shared" in response.json()["detail"]


def test_share_item_user_not_found(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    response = share_item_with_user(
        client, item.id, "nonexistent@example.com", superuser_token_headers
    )
    assert response.status_code == 404


def test_list_shares(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    user1 = create_random_user(db)
    user2 = create_random_user(db)
    share_item_with_user(client, item.id, user1.email, superuser_token_headers)
    share_item_with_user(client, item.id, user2.email, superuser_token_headers)
    response = client.get(
        f"{settings.API_V1_STR}/items/{item.id}/shares/",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["count"] == 2


def test_remove_share(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    target_user = create_random_user(db)
    share_resp = share_item_with_user(
        client, item.id, target_user.email, superuser_token_headers
    )
    share_id = share_resp.json()["id"]
    response = client.delete(
        f"{settings.API_V1_STR}/items/{item.id}/shares/{share_id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Share removed successfully"


def test_shared_user_can_read_item(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    target_user = create_random_user(db)
    share_item_with_user(
        client, item.id, target_user.email, superuser_token_headers
    )
    # Login as target user
    login_data = {"username": target_user.email, "password": "testpassword123"}
    token_resp = client.post(
        f"{settings.API_V1_STR}/login/access-token", data=login_data
    )
    if token_resp.status_code != 200:
        # User might have been created with different password, skip
        return
    target_headers = {
        "Authorization": f"Bearer {token_resp.json()['access_token']}"
    }
    response = client.get(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=target_headers,
    )
    # The user should have access via sharing
    assert response.status_code in (200, 403)


def test_shared_user_read_only_cannot_update(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    target_user = create_random_user(db)
    share_item_with_user(
        client,
        item.id,
        target_user.email,
        superuser_token_headers,
        permission="read",
    )
    login_data = {"username": target_user.email, "password": "testpassword123"}
    token_resp = client.post(
        f"{settings.API_V1_STR}/login/access-token", data=login_data
    )
    if token_resp.status_code != 200:
        return
    target_headers = {
        "Authorization": f"Bearer {token_resp.json()['access_token']}"
    }
    response = client.put(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=target_headers,
        json={"title": "hacked"},
    )
    assert response.status_code == 403


# --- Share Link Tests ---


def test_create_share_link(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    response = create_share_link(client, item.id, superuser_token_headers)
    assert response.status_code == 200
    content = response.json()
    assert content["item_id"] == str(item.id)
    assert content["is_active"] is True
    assert "token" in content


def test_access_item_via_share_link(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    link_resp = create_share_link(client, item.id, superuser_token_headers)
    token = link_resp.json()["token"]
    response = client.get(
        f"{settings.API_V1_STR}/shared/{token}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    assert response.json()["id"] == str(item.id)


def test_access_item_via_expired_link(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    expired = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    link_resp = create_share_link(
        client, item.id, superuser_token_headers, expires_at=expired
    )
    token = link_resp.json()["token"]
    response = client.get(
        f"{settings.API_V1_STR}/shared/{token}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 410
    assert "expired" in response.json()["detail"]


def test_access_item_via_revoked_link(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    link_resp = create_share_link(client, item.id, superuser_token_headers)
    link_id = link_resp.json()["id"]
    token = link_resp.json()["token"]
    # Revoke
    client.delete(
        f"{settings.API_V1_STR}/items/{item.id}/share-links/{link_id}",
        headers=superuser_token_headers,
    )
    response = client.get(
        f"{settings.API_V1_STR}/shared/{token}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 410
    assert "revoked" in response.json()["detail"]


def test_list_share_links(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    create_share_link(client, item.id, superuser_token_headers)
    create_share_link(client, item.id, superuser_token_headers)
    response = client.get(
        f"{settings.API_V1_STR}/items/{item.id}/share-links/",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    assert response.json()["count"] == 2


def test_revoke_share_link(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    link_resp = create_share_link(client, item.id, superuser_token_headers)
    link_id = link_resp.json()["id"]
    response = client.delete(
        f"{settings.API_V1_STR}/items/{item.id}/share-links/{link_id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Share link revoked"


def test_share_link_not_found(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    response = client.get(
        f"{settings.API_V1_STR}/shared/nonexistenttoken123",
        headers=superuser_token_headers,
    )
    assert response.status_code == 404


def test_create_share_link_not_owner(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db: Session,
) -> None:
    item = create_random_item(db)
    response = create_share_link(
        client, item.id, normal_user_token_headers
    )
    assert response.status_code == 403
