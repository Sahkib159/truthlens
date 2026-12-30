import importlib
import json
from io import BytesIO
from typing import Any


LIMITATIONS = [
    "Content Credentials provide provenance and integrity evidence, not proof that depicted events or claims are true.",
    "Missing credentials do not mean media is fake; many genuine assets have no Content Credentials.",
    "Trust depends on the verifier's configured trust policy and available trust data.",
]


def _validation_codes(value: Any, *, depth: int = 0) -> list[str]:
    if depth > 8:
        return []
    found: list[str] = []
    if isinstance(value, dict):
        code = value.get("code")
        if isinstance(code, str):
            found.append(code[:160])
        for child in value.values():
            found.extend(_validation_codes(child, depth=depth + 1))
    elif isinstance(value, list):
        for child in value[:100]:
            found.extend(_validation_codes(child, depth=depth + 1))
    # Preserve order while avoiding repeated status codes.
    return list(dict.fromkeys(found))[:25]


SUPPORTED_MIME_TYPES = {
    "image/jpeg", "image/png", "image/webp",
    "audio/wav", "audio/mpeg", "audio/mp4",
    "video/mp4", "video/quicktime",
}


def inspect_c2pa_bytes(data: bytes, mime_type: str) -> dict[str, Any]:
    """Read supported C2PA credentials without signing or remote manifest fetching."""
    if not data:
        raise ValueError("The uploaded media is empty.")
    if mime_type not in SUPPORTED_MIME_TYPES:
        return {
            "status": "UNSUPPORTED_FORMAT",
            "credential_present": None,
            "manifest_count": 0,
            "validation_state": None,
            "validation_codes": [],
            "limitations": LIMITATIONS,
        }

    try:
        c2pa = importlib.import_module("c2pa")
    except Exception:
        return {
            "status": "VERIFIER_UNAVAILABLE",
            "credential_present": None,
            "manifest_count": 0,
            "validation_state": None,
            "validation_codes": [],
            "limitations": LIMITATIONS,
        }

    try:
        context = c2pa.Context.from_dict(
            {"verify": {"remote_manifest_fetch": False}}
        )
        with context:
            with BytesIO(data) as stream:
                with c2pa.Reader(mime_type, stream, context=context) as reader:
                    manifest_store = json.loads(reader.json())

        if not isinstance(manifest_store, dict):
            raise ValueError("Unexpected C2PA manifest-store structure.")

        manifests = manifest_store.get("manifests", {})
        if not isinstance(manifests, dict):
            manifests = {}
        validation_state = manifest_store.get("validation_state")
        if not isinstance(validation_state, str):
            validation_state = None

        return {
            "status": "CREDENTIALS_FOUND" if manifests else "NO_CREDENTIALS_FOUND",
            "credential_present": bool(manifests),
            "manifest_count": len(manifests),
            "validation_state": validation_state,
            "validation_codes": _validation_codes(
                manifest_store.get("validation_results", {})
            ),
            "limitations": LIMITATIONS,
        }
    except Exception:
        # Do not expose native SDK errors, local paths, or file-derived strings.
        return {
            "status": "VERIFICATION_ERROR",
            "credential_present": None,
            "manifest_count": 0,
            "validation_state": None,
            "validation_codes": [],
            "limitations": LIMITATIONS,
        }
