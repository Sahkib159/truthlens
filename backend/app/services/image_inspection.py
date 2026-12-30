import hashlib
import warnings
from io import BytesIO
from typing import Any

from PIL import Image, UnidentifiedImageError

MAX_IMAGE_PIXELS = 40_000_000
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


def inspect_image_bytes(data: bytes) -> dict[str, Any]:
    """Return deterministic image facts only; never infer authenticity."""
    if not data:
        raise ValueError("The uploaded image is empty.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as image:
                image.verify()

            with Image.open(BytesIO(data)) as image:
                if image.format not in {"JPEG", "PNG", "WEBP"}:
                    raise ValueError("Only JPEG, PNG and WEBP images are supported.")
                if getattr(image, "n_frames", 1) > 1:
                    raise ValueError("Animated images are not supported yet.")
                width, height = image.size
                if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                    raise ValueError("Image dimensions exceed the supported limit.")
                image_format = image.format
                mode = image.mode
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ValueError("Image dimensions exceed the safe processing limit.") from None
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValueError("The file is not a valid supported image.") from None

    return {
        "status": "INSPECTED",
        "format": image_format,
        "width": width,
        "height": height,
        "mode": mode,
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "limitations": [
            "This report contains file properties only; it does not detect AI generation or manipulation.",
            "Metadata can be missing or changed and cannot prove when, where or by whom an image was created.",
            "GPS and other EXIF metadata are intentionally not returned.",
        ],
    }
