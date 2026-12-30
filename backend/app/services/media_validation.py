from pathlib import PurePath

from fastapi import UploadFile

# Deliberately conservative first-pass limits. These are configurable in a later stage.
LIMITS = {
    "image": 10 * 1024 * 1024,
    "audio": 20 * 1024 * 1024,
    "video": 50 * 1024 * 1024,
}

SIGNATURES = {
    ".jpg": ("image", lambda b: b.startswith(b"\xff\xd8\xff")),
    ".jpeg": ("image", lambda b: b.startswith(b"\xff\xd8\xff")),
    ".png": ("image", lambda b: b.startswith(b"\x89PNG\r\n\x1a\n")),
    ".webp": ("image", lambda b: len(b) >= 12 and b[:4] == b"RIFF" and b[8:12] == b"WEBP"),
    ".wav": ("audio", lambda b: len(b) >= 12 and b[:4] == b"RIFF" and b[8:12] == b"WAVE"),
    ".mp3": ("audio", lambda b: b.startswith(b"ID3") or (len(b) >= 2 and b[0] == 0xFF and (b[1] & 0xE0) == 0xE0)),
    ".m4a": ("audio", lambda b: len(b) >= 12 and b[4:8] == b"ftyp"),
    ".mp4": ("video", lambda b: len(b) >= 12 and b[4:8] == b"ftyp"),
    ".mov": ("video", lambda b: len(b) >= 12 and b[4:8] == b"ftyp"),
    ".webm": ("video", lambda b: b.startswith(b"\x1a\x45\xdf\xa3")),
}


async def validate_media(upload: UploadFile) -> dict[str, str | int]:
    filename = upload.filename or ""
    extension = PurePath(filename).suffix.lower()
    if extension not in SIGNATURES:
        raise ValueError("Unsupported file extension.")

    media_type, signature_check = SIGNATURES[extension]
    declared = (upload.content_type or "").lower()
    allowed_declared = {
        "image": {"image/jpeg", "image/png", "image/webp", "application/octet-stream"},
        "audio": {"audio/mpeg", "audio/wav", "audio/x-wav", "audio/mp4", "audio/x-m4a", "application/octet-stream"},
        "video": {"video/mp4", "video/quicktime", "video/webm", "application/octet-stream"},
    }
    if declared not in allowed_declared[media_type]:
        raise ValueError("Declared content type does not match a supported media type.")

    limit = LIMITS[media_type]
    data = await upload.read(limit + 1)
    if not data:
        raise ValueError("The uploaded file is empty.")
    if len(data) > limit:
        raise ValueError(f"File exceeds the {limit // (1024 * 1024)} MB limit for {media_type}.")
    if not signature_check(data[:32]):
        raise ValueError("File signature does not match its extension.")

    return {"media_type": media_type, "size_bytes": len(data)}
