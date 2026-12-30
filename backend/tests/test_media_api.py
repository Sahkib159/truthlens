from fastapi.testclient import TestClient

from app.api import routes
from app.main import app


def test_video_inspection_endpoint_returns_technical_facts_only(monkeypatch):
    monkeypatch.setattr(
        routes,
        "probe_media_bytes",
        lambda data, filename, media_type: {
            "status": "INSPECTED",
            "media_type": media_type,
            "format_name": "mov,mp4,m4a",
            "duration_seconds": 4.2,
            "size_bytes": len(data),
            "sha256": "a" * 64,
            "streams": [{
                "codec_type": "video",
                "codec_name": "h264",
                "width": 1920,
                "height": 1080,
                "sample_rate": None,
                "channels": None,
            }],
            "limitations": ["Technical properties only."],
        },
    )
    video = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 16
    response = TestClient(app).post(
        "/api/v1/analyses/media/inspect",
        files={"file": ("clip.mp4", video, "video/mp4")},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["status"] == "INSPECTED"
    assert payload["media_type"] == "video"
    assert payload["streams"][0]["width"] == 1920
    assert "tags" not in payload


def test_media_inspection_endpoint_rejects_images():
    png_header = b"\x89PNG\r\n\x1a\n"
    response = TestClient(app).post(
        "/api/v1/analyses/media/inspect",
        files={"file": ("image.png", png_header, "image/png")},
    )
    assert response.status_code == 400
