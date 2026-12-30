from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_upload_accepts_valid_png_signature_without_persisting() -> None:
    png_header = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    response = client.post(
        "/api/v1/analyses/upload",
        files={"file": ("family.png", png_header, "image/png")},
    )
    assert response.status_code == 202
    assert response.json()["status"] == "RECEIVED_NOT_ANALYZED"
    assert "not persisted" in response.json()["message"]


def test_upload_rejects_extension_signature_mismatch() -> None:
    response = client.post(
        "/api/v1/analyses/upload",
        files={"file": ("fake.png", b"not a png", "image/png")},
    )
    assert response.status_code == 400


def test_upload_rejects_unsupported_extension() -> None:
    response = client.post(
        "/api/v1/analyses/upload",
        files={"file": ("payload.exe", b"MZ", "application/octet-stream")},
    )
    assert response.status_code == 400


def test_upload_rejects_declared_mime_mismatch() -> None:
    response = client.post(
        "/api/v1/analyses/upload",
        files={"file": ("photo.png", b"\x89PNG\r\n\x1a\n" + b"0" * 20, "text/plain")},
    )
    assert response.status_code == 400
