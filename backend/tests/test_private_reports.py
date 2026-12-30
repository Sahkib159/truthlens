from datetime import timedelta
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlmodel import Session, SQLModel, create_engine

from app.api import routes
from app.db import get_session
from app.main import app
from app.models.report import StoredReport
from app.services.private_reports import cleanup_expired_reports, utc_now


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'reports-test.db'}",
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
            "status": "VERIFIER_UNAVAILABLE",
            "credential_present": None,
            "manifest_count": 0,
            "validation_state": None,
            "validation_codes": [],
            "limitations": ["Optional verifier is not installed."],
        },
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def png_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (4, 3), color=(12, 34, 56)).save(buffer, format="PNG")
    return buffer.getvalue()


def create_report(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/analyses/image/report",
        files={"file": ("family.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 201, response.text
    payload = response.json()
    assert payload["status"] == "REPORT_CREATED"
    assert payload["access_token"]
    return payload


def _session_from_override():
    generator = app.dependency_overrides[get_session]()
    return generator, next(generator)


def test_report_creation_returns_one_time_token_and_facts_only(client):
    payload = create_report(client)
    assert payload["image"]["format"] == "PNG"
    assert payload["image"]["width"] == 4
    assert payload["provenance"]["status"] == "VERIFIER_UNAVAILABLE"
    assert "original uploaded media is not stored" in " ".join(payload["limitations"]).lower()
    headers = {"Authorization": f"Bearer {payload['access_token']}"}
    read = client.get(f"/api/v1/analyses/{payload['analysis_id']}", headers=headers)
    assert read.status_code == 200
    assert "access_token" not in read.json()


def test_report_requires_correct_access_token(client):
    payload = create_report(client)
    url = f"/api/v1/analyses/{payload['analysis_id']}"
    assert client.get(url).status_code == 404
    assert client.get(url, headers={"Authorization": "Bearer wrong-token"}).status_code == 404
    assert client.get(url, headers={"Authorization": f"Bearer {payload['access_token']}"}).status_code == 200


def test_report_deletion_requires_token_and_removes_record(client):
    payload = create_report(client)
    url = f"/api/v1/analyses/{payload['analysis_id']}"
    assert client.delete(url).status_code == 404
    headers = {"Authorization": f"Bearer {payload['access_token']}"}
    deleted = client.delete(url, headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "DELETED"
    assert client.get(url, headers=headers).status_code == 404


def test_expired_report_is_not_readable_and_is_deleted(client):
    payload = create_report(client)
    generator, session = _session_from_override()
    report = session.get(StoredReport, payload["analysis_id"])
    assert report is not None
    report.expires_at = utc_now() - timedelta(minutes=1)
    session.add(report)
    session.commit()
    generator.close()
    headers = {"Authorization": f"Bearer {payload['access_token']}"}
    response = client.get(f"/api/v1/analyses/{payload['analysis_id']}", headers=headers)
    assert response.status_code == 404


def test_cleanup_job_removes_expired_rows_and_preserves_active_rows(client):
    expired = create_report(client)
    active = create_report(client)
    generator, session = _session_from_override()
    row = session.get(StoredReport, expired["analysis_id"])
    assert row is not None
    row.expires_at = utc_now() - timedelta(minutes=1)
    session.add(row)
    session.commit()

    deleted = cleanup_expired_reports(session)
    assert deleted == 1
    assert session.get(StoredReport, expired["analysis_id"]) is None
    assert session.get(StoredReport, active["analysis_id"]) is not None
    generator.close()


def test_invalid_retention_is_rejected(client, monkeypatch):
    monkeypatch.setenv("REPORT_RETENTION_HOURS", "0")
    response = client.post(
        "/api/v1/analyses/image/report",
        files={"file": ("family.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 400


def test_database_stores_only_hash_and_bounded_report_facts(client):
    payload = create_report(client)
    generator, session = _session_from_override()
    stored = session.get(StoredReport, payload["analysis_id"])
    assert stored is not None
    assert stored.access_token_hash != payload["access_token"]
    assert len(stored.access_token_hash) == 64
    assert set(stored.image_facts) == {
        "status", "format", "width", "height", "mode",
        "size_bytes", "sha256", "limitations",
    }
    assert "family.png" not in str(stored.image_facts)
    assert png_bytes()[:16].hex() not in str(stored.image_facts)
    generator.close()


def assert_private_api_headers(response):
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["pragma"] == "no-cache"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_api_responses_are_not_cacheable_including_private_report_errors(client):
    created = client.post(
        "/api/v1/analyses/image/report",
        files={"file": ("family.png", png_bytes(), "image/png")},
    )
    assert created.status_code == 201
    assert_private_api_headers(created)

    report_url = f"/api/v1/analyses/{created.json()['analysis_id']}"
    denied = client.get(report_url)
    assert denied.status_code == 404
    assert_private_api_headers(denied)

    authorized = client.get(
        report_url,
        headers={"Authorization": f"Bearer {created.json()['access_token']}"},
    )
    assert authorized.status_code == 200
    assert_private_api_headers(authorized)

    deleted = client.delete(
        report_url,
        headers={"Authorization": f"Bearer {created.json()['access_token']}"},
    )
    assert deleted.status_code == 200
    assert_private_api_headers(deleted)


def test_health_endpoint_does_not_inherit_api_cache_policy(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert "no-store" not in response.headers.get("cache-control", "")


def test_experimental_detector_endpoint_is_disabled_by_default(client, monkeypatch):
    monkeypatch.delenv("TRUTHLENS_ENABLE_EXPERIMENTAL_IMAGE_DETECTOR", raising=False)
    response = client.post(
        "/api/v1/analyses/image/ai-signal",
        files={"file": ("family.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 503
    assert "disabled" in response.json()["detail"].lower()
    assert_private_api_headers(response)


def test_experimental_detector_endpoint_keeps_signal_separate(client, monkeypatch):
    monkeypatch.setattr(routes, "detector_enabled", lambda: True)
    monkeypatch.setattr(
        routes,
        "inspect_ai_image_bytes",
        lambda _data, _suffix: {
            "status": "EXPERIMENTAL_SIGNAL",
            "synthetic_detected": True,
            "synthetic_probability": 0.91,
            "provider_estimate": "unknown",
            "reason": "abstained",
            "model_id": "wiltodelta/raiw-source-classify",
            "model_revision": "2816077edfdd26f201e3d9c41b349c7e1da85f67",
            "model_package_version": "0.13.0",
            "weights_sha256": "ea7cae972b4bd300653692a9a2ace5a88e6bd896a473c2424bf70cfdf2d53a77",
            "limitations": ["Experimental signal only."],
        },
    )
    response = client.post(
        "/api/v1/analyses/image/ai-signal",
        files={"file": ("family.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["status"] == "EXPERIMENTAL_SIGNAL"
    assert payload["synthetic_detected"] is True
    assert payload["provider_estimate"] == "unknown"
    assert payload["model_revision"] == "2816077edfdd26f201e3d9c41b349c7e1da85f67"
    assert_private_api_headers(response)


def test_experimental_detector_endpoint_rejects_non_image(client, monkeypatch):
    monkeypatch.setattr(routes, "detector_enabled", lambda: True)
    response = client.post(
        "/api/v1/analyses/image/ai-signal",
        files={"file": ("clip.mp4", b"not-an-image", "video/mp4")},
    )
    assert response.status_code == 400
