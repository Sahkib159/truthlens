from io import BytesIO

from PIL import Image
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def make_png() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (12, 8), color=(20, 40, 60)).save(buffer, format="PNG")
    return buffer.getvalue()


def test_inspection_returns_file_facts_and_privacy_limitations() -> None:
    response = client.post(
        "/api/v1/analyses/image/inspect",
        files={"file": ("sample.png", make_png(), "image/png")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "INSPECTED"
    assert body["format"] == "PNG"
    assert body["width"] == 12
    assert body["height"] == 8
    assert len(body["sha256"]) == 64
    assert "GPS" not in body and "exif" not in body
    assert "does not detect AI generation" in body["limitations"][0]


def test_inspection_rejects_invalid_image_with_valid_png_signature() -> None:
    data = bytes([137, 80, 78, 71, 13, 10, 26, 10]) + b"not-a-real-png"
    response = client.post(
        "/api/v1/analyses/image/inspect",
        files={"file": ("broken.png", data, "image/png")},
    )
    assert response.status_code == 400


def test_image_inspection_endpoint_rejects_audio() -> None:
    wav_header = b"RIFF" + bytes(4) + b"WAVE" + b"0" * 8
    response = client.post(
        "/api/v1/analyses/image/inspect",
        files={"file": ("voice.wav", wav_header, "audio/wav")},
    )
    assert response.status_code == 400
