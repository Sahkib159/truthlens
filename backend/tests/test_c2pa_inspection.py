import json
from types import SimpleNamespace

from app.services import c2pa_inspection


class FakeContext:
    @classmethod
    def from_dict(cls, settings):
        assert settings["verify"]["remote_manifest_fetch"] is False
        return cls()

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class FakeReader:
    manifest_store = {}

    def __init__(self, mime_type, stream, context):
        assert mime_type in {"image/png", "audio/wav", "audio/mpeg", "audio/mp4", "video/mp4", "video/quicktime"}
        assert stream.read(8)
        assert isinstance(context, FakeContext)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def json(self):
        return json.dumps(self.manifest_store)


def fake_sdk(manifest_store):
    FakeReader.manifest_store = manifest_store
    return SimpleNamespace(Context=FakeContext, Reader=FakeReader)


def test_c2pa_reports_credential_and_validation_state(monkeypatch):
    monkeypatch.setattr(
        c2pa_inspection.importlib,
        "import_module",
        lambda _name: fake_sdk(
            {
                "active_manifest": "urn:uuid:example",
                "manifests": {"urn:uuid:example": {}},
                "validation_state": "Valid",
                "validation_results": {
                    "active_manifest": {"success": [{"code": "claim.signature.valid"}]}
                },
            }
        ),
    )
    result = c2pa_inspection.inspect_c2pa_bytes(b"image-bytes", "image/png")
    assert result["status"] == "CREDENTIALS_FOUND"
    assert result["credential_present"] is True
    assert result["manifest_count"] == 1
    assert result["validation_state"] == "Valid"
    assert "claim.signature.valid" in result["validation_codes"]


def test_c2pa_reports_no_credentials_only_when_sdk_returns_empty_store(monkeypatch):
    monkeypatch.setattr(
        c2pa_inspection.importlib,
        "import_module",
        lambda _name: fake_sdk({"manifests": {}, "validation_results": {}}),
    )
    result = c2pa_inspection.inspect_c2pa_bytes(b"image-bytes", "image/png")
    assert result["status"] == "NO_CREDENTIALS_FOUND"
    assert result["credential_present"] is False


def test_c2pa_reports_optional_verifier_unavailable(monkeypatch):
    def missing_sdk(_name):
        raise ModuleNotFoundError("optional package not installed")

    monkeypatch.setattr(c2pa_inspection.importlib, "import_module", missing_sdk)
    result = c2pa_inspection.inspect_c2pa_bytes(b"image-bytes", "image/png")
    assert result["status"] == "VERIFIER_UNAVAILABLE"
    assert result["credential_present"] is None


def test_c2pa_does_not_leak_sdk_errors(monkeypatch):
    class BrokenReader(FakeReader):
        def json(self):
            raise RuntimeError("private path /tmp/user-upload.jpg")

    monkeypatch.setattr(
        c2pa_inspection.importlib,
        "import_module",
        lambda _name: SimpleNamespace(Context=FakeContext, Reader=BrokenReader),
    )
    result = c2pa_inspection.inspect_c2pa_bytes(b"image-bytes", "image/png")
    assert result["status"] == "VERIFICATION_ERROR"
    assert "/tmp/" not in str(result)

def test_provenance_endpoint_returns_structured_result(monkeypatch):
    from io import BytesIO

    from PIL import Image
    from fastapi.testclient import TestClient

    from app.api import routes
    from app.main import app

    monkeypatch.setattr(
        routes,
        "inspect_c2pa_bytes",
        lambda _data, _mime: {
            "status": "NO_CREDENTIALS_FOUND",
            "credential_present": False,
            "manifest_count": 0,
            "validation_state": None,
            "validation_codes": [],
            "limitations": ["Missing credentials do not mean fake."],
        },
    )
    buffer = BytesIO()
    Image.new("RGB", (2, 2)).save(buffer, format="PNG")
    response = TestClient(app).post(
        "/api/v1/analyses/image/provenance",
        files={"file": ("sample.png", buffer.getvalue(), "image/png")},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "NO_CREDENTIALS_FOUND"

def test_c2pa_reads_supported_audio_and_video_mime_types(monkeypatch):
    monkeypatch.setattr(
        c2pa_inspection.importlib,
        "import_module",
        lambda _name: fake_sdk({"manifests": {}, "validation_results": {}}),
    )
    for mime_type in (
        "audio/wav",
        "audio/mpeg",
        "audio/mp4",
        "video/mp4",
        "video/quicktime",
    ):
        result = c2pa_inspection.inspect_c2pa_bytes(b"media-bytes", mime_type)
        assert result["status"] == "NO_CREDENTIALS_FOUND"


def test_c2pa_returns_unsupported_for_webm_without_loading_sdk(monkeypatch):
    def unexpected(_name):
        raise AssertionError("SDK must not be called for unsupported WebM")

    monkeypatch.setattr(c2pa_inspection.importlib, "import_module", unexpected)
    result = c2pa_inspection.inspect_c2pa_bytes(b"video-bytes", "video/webm")
    assert result["status"] == "UNSUPPORTED_FORMAT"
    assert result["credential_present"] is None
