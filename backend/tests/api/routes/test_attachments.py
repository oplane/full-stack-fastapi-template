import uuid

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from tests.utils.attachment import upload_test_attachment
from tests.utils.item import create_random_item


def test_upload_attachment(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    response = upload_test_attachment(
        client, item.id, superuser_token_headers
    )
    assert response.status_code == 200
    content = response.json()
    assert content["filename"] == "test.txt"
    assert content["content_type"] == "text/plain"
    assert content["size"] == len(b"test file content")
    assert content["item_id"] == str(item.id)
    assert "id" in content


def test_upload_attachment_not_owner(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    db: Session,
) -> None:
    item = create_random_item(db)
    response = upload_test_attachment(
        client, item.id, normal_user_token_headers
    )
    assert response.status_code == 403


def test_upload_attachment_invalid_type(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    response = upload_test_attachment(
        client,
        item.id,
        superuser_token_headers,
        filename="test.exe",
        content=b"binary content",
        content_type="application/x-executable",
    )
    assert response.status_code == 400
    assert "not allowed" in response.json()["detail"]


def test_upload_attachment_too_large(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    large_content = b"x" * (settings.MAX_UPLOAD_SIZE + 1)
    response = upload_test_attachment(
        client,
        item.id,
        superuser_token_headers,
        content=large_content,
    )
    assert response.status_code == 400
    assert "exceeds maximum" in response.json()["detail"]


def test_upload_attachment_item_not_found(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    response = upload_test_attachment(
        client, uuid.uuid4(), superuser_token_headers
    )
    assert response.status_code == 404


def test_list_attachments(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    upload_test_attachment(client, item.id, superuser_token_headers)
    upload_test_attachment(
        client,
        item.id,
        superuser_token_headers,
        filename="test2.txt",
        content=b"second file",
    )
    response = client.get(
        f"{settings.API_V1_STR}/items/{item.id}/attachments/",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["count"] == 2
    assert len(content["data"]) == 2


def test_download_attachment(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    upload_resp = upload_test_attachment(
        client, item.id, superuser_token_headers
    )
    attachment_id = upload_resp.json()["id"]
    response = client.get(
        f"{settings.API_V1_STR}/items/{item.id}/attachments/{attachment_id}/download",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    assert response.content == b"test file content"


def test_download_attachment_not_found(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    response = client.get(
        f"{settings.API_V1_STR}/items/{item.id}/attachments/{uuid.uuid4()}/download",
        headers=superuser_token_headers,
    )
    assert response.status_code == 404


def test_delete_attachment(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    item = create_random_item(db)
    upload_resp = upload_test_attachment(
        client, item.id, superuser_token_headers
    )
    attachment_id = upload_resp.json()["id"]
    response = client.delete(
        f"{settings.API_V1_STR}/items/{item.id}/attachments/{attachment_id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Attachment deleted successfully"

    # Verify it's gone
    response = client.get(
        f"{settings.API_V1_STR}/items/{item.id}/attachments/{attachment_id}/download",
        headers=superuser_token_headers,
    )
    assert response.status_code == 404


def test_delete_attachment_not_owner(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
    db: Session,
) -> None:
    item = create_random_item(db)
    upload_resp = upload_test_attachment(
        client, item.id, superuser_token_headers
    )
    attachment_id = upload_resp.json()["id"]
    response = client.delete(
        f"{settings.API_V1_STR}/items/{item.id}/attachments/{attachment_id}",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 403
