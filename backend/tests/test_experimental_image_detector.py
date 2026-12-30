import hashlib
from types import SimpleNamespace

import pytest

from app.services import experimental_image_detector as detector


def test_detector_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("TRUTHLENS_ENABLE_EXPERIMENTAL_IMAGE_DETECTOR", raising=False)
    assert detector.detector_enabled() is False
    with pytest.raises(RuntimeError, match="disabled"):
        detector.inspect_ai_image_bytes(b"image", ".png")


def test_detector_requires_configured_local_weights(monkeypatch):
    monkeypatch.setenv("TRUTHLENS_ENABLE_EXPERIMENTAL_IMAGE_DETECTOR", "true")
    monkeypatch.delenv("RAIW_SOURCE_CLASSIFY_WEIGHTS", raising=False)
    with pytest.raises(RuntimeError, match="not been configured"):
        detector._verified_weights_path()


def test_detector_verifies_weights_digest(tmp_path, monkeypatch):
    weights = tmp_path / detector.WEIGHTS_FILENAME
    weights.write_bytes(b"not-real-model-weights")
    monkeypatch.setenv("RAIW_SOURCE_CLASSIFY_WEIGHTS", str(weights))
    with pytest.raises(RuntimeError, match="SHA-256 verification"):
        detector._verified_weights_path()


def test_detector_maps_model_signal_and_removes_temporary_file(tmp_path, monkeypatch):
    monkeypatch.setenv("TRUTHLENS_ENABLE_EXPERIMENTAL_IMAGE_DETECTOR", "true")
    seen = {}

    class FakeClassifier:
        def classify(self, path):
            from pathlib import Path
            seen["path"] = path
            seen["exists_during_inference"] = Path(path).is_file()
            return SimpleNamespace(
                synthetic_detected=True,
                synthetic_probability=0.91,
                label="unknown",
                reason="abstained",
            )

    monkeypatch.setattr(detector, "_load_classifier", lambda: FakeClassifier())
    monkeypatch.setattr(detector.tempfile, "tempdir", str(tmp_path))
    payload = detector.inspect_ai_image_bytes(b"fake image bytes", ".png")
    from pathlib import Path

    assert seen["exists_during_inference"] is True
    assert not Path(seen["path"]).exists()
    assert payload["status"] == "EXPERIMENTAL_SIGNAL"
    assert payload["synthetic_detected"] is True
    assert payload["synthetic_probability"] == pytest.approx(0.91)
    assert payload["provider_estimate"] == "unknown"
    assert payload["weights_sha256"] == detector.EXPECTED_WEIGHTS_SHA256


def test_detector_rejects_invalid_scores_and_extensions(monkeypatch):
    monkeypatch.setenv("TRUTHLENS_ENABLE_EXPERIMENTAL_IMAGE_DETECTOR", "true")

    class FakeClassifier:
        def classify(self, _path):
            return SimpleNamespace(synthetic_detected=True, synthetic_probability=2.0, label="x")

    monkeypatch.setattr(detector, "_load_classifier", lambda: FakeClassifier())
    with pytest.raises(RuntimeError, match="invalid score"):
        detector.inspect_ai_image_bytes(b"x", ".jpg")
    with pytest.raises(ValueError, match="Unsupported image extension"):
        detector.inspect_ai_image_bytes(b"x", ".gif")
