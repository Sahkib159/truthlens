from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app.api import routes
from app.db import get_session
from app.main import app
from app.models.media_report import StoredMediaReport
from app.services.private_reports import cleanup_expired_reports, utc_now


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'media-reports-test.db'}",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)

    def override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    monkeypatch.setattr(
        routes,
        "inspect_c2pa_bytes",
        lambda _data, _mime: {
            "status": "NO_CREDENTIALS_FOUND",
            "credential_present": False,
            "manifest_count": 0,
            "validation_state": None,
            "validation_codes": [],
            "limitations": ["No Content Credentials were found."],
        },
    )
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
                "codec_type": "video" if media_type == "video" else "audio",
                "codec_name": "h264" if media_type == "video" else "aac",
                "width": 1280 if media_type == "video" else None,
                "height": 720 if media_type == "video" else None,
                "sample_rate": None if media_type == "video" else 48000,
                "channels": None if media_type == "video" else 2,
            }],
            "limitations": ["Technical properties only."],
        },
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def video_bytes() -> bytes:
    return b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 16


def create_media_report(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/analyses/media/report",
        files={"file": ("family-video.mp4", video_bytes(), "video/mp4")},
    )
    assert response.status_code == 201, response.text
    payload = response.json()
    assert payload["status"] == "REPORT_CREATED"
    assert payload["media_type"] == "video"
    assert payload["access_token"]
    return payload


def test_media_report_requires_token_and_can_be_reopened(client):
    payload = create_media_report(client)
    url = f"/api/v1/analyses/media/reports/{payload['analysis_id']}"
    assert client.get(url).status_code == 404
    assert client.get(url, headers={"Authorization": "Bearer wrong"}).status_code == 404
    response = client.get(
        url,
        headers={"Authorization": f"Bearer {payload['access_token']}"},
    )
    assert response.status_code == 200
    assert response.json()["media"]["streams"][0]["width"] == 1280
    assert "access_token" not in response.json()


def test_media_report_can_be_deleted_with_token(client):
    payload = create_media_report(client)
    url = f"/api/v1/analyses/media/reports/{payload['analysis_id']}"
    headers = {"Authorization": f"Bearer {payload['access_token']}"}
    assert client.delete(url).status_code == 404
    deleted = client.delete(url, headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "DELETED"
    assert client.get(url, headers=headers).status_code == 404


def test_media_report_persists_only_facts_and_token_hash(client):
    payload = create_media_report(client)
    generator = app.dependency_overrides[get_session]()
    session = next(generator)
    stored = session.get(StoredMediaReport, payload["analysis_id"])
    assert stored is not None
    assert stored.access_token_hash != payload["access_token"]
    assert len(stored.access_token_hash) == 64
    assert stored.media_type == "video"
    assert stored.provenance["status"] == "NO_CREDENTIALS_FOUND"
    assert "family-video.mp4" not in str(stored.media_facts)
    assert video_bytes()[:8].hex() not in str(stored.media_facts)
    assert "tags" not in stored.media_facts
    generator.close()


def test_cleanup_removes_expired_media_report(client):
    payload = create_media_report(client)
    generator = app.dependency_overrides[get_session]()
    session = next(generator)
    stored = session.get(StoredMediaReport, payload["analysis_id"])
    assert stored is not None
    stored.expires_at = utc_now() - timedelta(minutes=1)
    session.add(stored)
    session.commit()

    assert cleanup_expired_reports(session) == 1
    assert session.get(StoredMediaReport, payload["analysis_id"]) is None
    generator.close()


def test_image_upload_cannot_create_media_report(client):
    response = client.post(
        "/api/v1/analyses/media/report",
        files={"file": ("image.png", b"\x89PNG\r\n\x1a\n", "image/png")},
    )
    assert response.status_code == 400
