import uuid
from io import BytesIO

from fastapi.testclient import TestClient

from app.core.config import settings


def upload_test_attachment(
    client: TestClient,
    item_id: uuid.UUID,
    headers: dict[str, str],
    filename: str = "test.txt",
    content: bytes = b"test file content",
    content_type: str = "text/plain",
) -> dict:
    """Upload a test attachment and return the response JSON."""
    response = client.post(
        f"{settings.API_V1_STR}/items/{item_id}/attachments/",
        headers=headers,
        files={"file": (filename, BytesIO(content), content_type)},
    )
    return response
