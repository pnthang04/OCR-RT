from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_empty_upload_is_rejected() -> None:
    response = client.post(
        "/api/v1/ocr",
        files={"file": ("empty.png", b"", "image/png")},
        data={"language": "eng"},
    )
    assert response.status_code == 400
