from io import BytesIO

import pytest
from PIL import Image

pytest.importorskip("c2pa")

from app.services.c2pa_inspection import inspect_c2pa_bytes


def test_installed_c2pa_sdk_executes_read_path_on_unsigned_png() -> None:
    buffer = BytesIO()
    Image.new("RGB", (3, 3), color=(10, 20, 30)).save(buffer, format="PNG")

    result = inspect_c2pa_bytes(buffer.getvalue(), "image/png")

    # An unsigned image may be reported as an empty store or as a read/validation
    # error by the SDK. It must not be confused with an unavailable installation.
    assert result["status"] in {
        "NO_CREDENTIALS_FOUND",
        "VERIFICATION_ERROR",
    }

def test_installed_c2pa_sdk_executes_read_path_on_unsigned_wav() -> None:
    import wave

    buffer = BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(8000)
        audio.writeframes(b"\\x00\\x00" * 800)

    result = inspect_c2pa_bytes(buffer.getvalue(), "audio/wav")

    assert result["status"] in {
        "NO_CREDENTIALS_FOUND",
        "VERIFICATION_ERROR",
    }
