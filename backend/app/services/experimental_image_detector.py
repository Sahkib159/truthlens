"""Opt-in adapter for the RAIW CPU image classifier.

The model is intentionally not loaded or downloaded unless an operator enables it
and provisions the exact, checksum-verified v12 weights locally.
"""
from __future__ import annotations

import hashlib
import math
import os
import tempfile
from pathlib import Path
from typing import Any

MODEL_ID = "wiltodelta/raiw-source-classify"
MODEL_REVISION = "2816077edfdd26f201e3d9c41b349c7e1da85f67"
MODEL_PACKAGE_VERSION = "0.13.0"
WEIGHTS_FILENAME = "multi-provider-source-v12.npz"
EXPECTED_WEIGHTS_SHA256 = "ea7cae972b4bd300653692a9a2ace5a88e6bd896a473c2424bf70cfdf2d53a77"

_classifier: Any | None = None


def detector_enabled() -> bool:
    return os.getenv("TRUTHLENS_ENABLE_EXPERIMENTAL_IMAGE_DETECTOR", "").strip().lower() in {"1", "true", "yes"}


def _verified_weights_path() -> Path:
    configured = os.getenv("RAIW_SOURCE_CLASSIFY_WEIGHTS", "").strip()
    if not configured:
        raise RuntimeError("Experimental detector weights have not been configured.")
    path = Path(configured).expanduser()
    if path.is_dir():
        path = path / WEIGHTS_FILENAME
    if not path.is_file():
        raise RuntimeError("Experimental detector weights are not present on local storage.")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != EXPECTED_WEIGHTS_SHA256:
        raise RuntimeError("Experimental detector weights failed SHA-256 verification.")
    return path


def _load_classifier() -> Any:
    global _classifier
    if _classifier is None:
        weights_path = _verified_weights_path()
        os.environ["RAIW_SOURCE_CLASSIFY_WEIGHTS"] = str(weights_path)
        try:
            from raiw_source_classify import SourceClassifier
        except ImportError as exc:
            raise RuntimeError("Optional detector dependency is not installed.") from exc
        _classifier = SourceClassifier.from_pretrained(MODEL_ID)
    return _classifier


def inspect_ai_image_bytes(data: bytes, suffix: str) -> dict[str, Any]:
    """Run experimental inference on a temporary file and always remove it."""
    if not detector_enabled():
        raise RuntimeError("Experimental AI-image detection is disabled.")
    if not data:
        raise ValueError("Image data is empty.")
    safe_suffix = suffix.lower()
    if safe_suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise ValueError("Unsupported image extension for experimental detection.")

    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix="truthlens-", suffix=safe_suffix, delete=False) as handle:
            temporary_path = handle.name
            handle.write(data)
            handle.flush()

        result = _load_classifier().classify(temporary_path)
        detected = getattr(result, "synthetic_detected", None)
        probability = getattr(result, "synthetic_probability", None)
        if detected is not None and not isinstance(detected, bool):
            raise RuntimeError("Detector returned an invalid classification flag.")
        if probability is not None:
            probability = float(probability)
            if not math.isfinite(probability) or not 0.0 <= probability <= 1.0:
                raise RuntimeError("Detector returned an invalid score.")
        return {
            "status": "EXPERIMENTAL_SIGNAL",
            "synthetic_detected": detected,
            "synthetic_probability": probability,
            "provider_estimate": str(getattr(result, "label", "unknown") or "unknown"),
            "reason": str(getattr(result, "reason", "model_output") or "model_output"),
            "model_id": MODEL_ID,
            "model_revision": MODEL_REVISION,
            "model_package_version": MODEL_PACKAGE_VERSION,
            "weights_sha256": EXPECTED_WEIGHTS_SHA256,
            "limitations": [
                "This is an experimental pixel-based model signal, not proof of authenticity, authorship or manipulation.",
                "Third-party benchmark results are self-reported and have not yet been independently reproduced by TruthLens.",
                "The model can miss generated images and can produce false alarms on genuine images, especially outside its evaluated data distribution.",
                "Provider estimates are uncertain and must not be treated as verified attribution.",
                "Content Credentials and source/context evidence must be reviewed separately.",
            ],
        }
    finally:
        if temporary_path:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
