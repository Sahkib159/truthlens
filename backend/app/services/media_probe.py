import hashlib
import json
import math
import os
import subprocess
from pathlib import PurePath
from typing import Any


SUPPORTED_EXTENSIONS = {
    "audio": {".wav", ".mp3", ".m4a"},
    "video": {".mp4", ".mov", ".webm"},
}
FORMAT_WHITELIST = "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,mp3,wav"
LIMITATIONS = [
    "This is technical file inspection only; it does not detect AI-generated or manipulated audio/video.",
    "Codec and container information do not establish who created the media or whether its claims are true.",
    "The original upload is processed in memory and is not persisted by this endpoint.",
    "Container tags and personal metadata are intentionally not returned.",
]


def _safe_int(value: Any, *, maximum: int) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return parsed if 0 < parsed <= maximum else None


def probe_media_bytes(data: bytes, filename: str, media_type: str) -> dict[str, Any]:
    if not data:
        raise ValueError("The uploaded media is empty.")
    extension = PurePath(filename or "").suffix.lower()
    if media_type not in SUPPORTED_EXTENSIONS or extension not in SUPPORTED_EXTENSIONS[media_type]:
        raise ValueError("Unsupported audio/video format.")

    base = {
        "media_type": media_type,
        "format_name": None,
        "duration_seconds": None,
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "streams": [],
        "limitations": LIMITATIONS,
    }
    command = [
        os.getenv("FFPROBE_BINARY", "ffprobe"),
        "-v", "error",
        "-nostdin",
        "-protocol_whitelist", "pipe",
        "-format_whitelist", FORMAT_WHITELIST,
        "-probesize", "5000000",
        "-analyzeduration", "5000000",
        "-max_alloc", "50000000",
        "-show_entries",
        "format=format_name,duration:stream=codec_type,codec_name,width,height,sample_rate,channels",
        "-of", "json",
        "pipe:0",
    ]
    try:
        completed = subprocess.run(
            command,
            input=data,
            capture_output=True,
            timeout=12,
            check=False,
            env={
                "PATH": os.getenv("PATH", "/usr/bin:/bin"),
                "LANG": "C",
                "LC_ALL": "C",
            },
        )
    except FileNotFoundError:
        return {"status": "PROBE_UNAVAILABLE", **base}
    except subprocess.TimeoutExpired:
        return {"status": "PROBE_TIMEOUT", **base}
    except OSError:
        return {"status": "PROBE_ERROR", **base}

    if completed.returncode != 0 or len(completed.stdout) > 64 * 1024:
        return {"status": "PROBE_ERROR", **base}

    try:
        payload = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "PROBE_ERROR", **base}
    if not isinstance(payload, dict):
        return {"status": "PROBE_ERROR", **base}

    format_info = payload.get("format")
    if isinstance(format_info, dict):
        format_name = format_info.get("format_name")
        if isinstance(format_name, str):
            base["format_name"] = format_name[:64]
        try:
            duration = float(format_info.get("duration"))
            if math.isfinite(duration) and duration >= 0:
                base["duration_seconds"] = round(duration, 3)
        except (TypeError, ValueError, OverflowError):
            pass

    streams = payload.get("streams")
    if not isinstance(streams, list):
        return {"status": "PROBE_ERROR", **base}

    safe_streams = []
    for stream in streams[:16]:
        if not isinstance(stream, dict):
            continue
        codec_type = stream.get("codec_type")
        if codec_type not in ({"audio"} if media_type == "audio" else {"audio", "video"}):
            continue
        codec_name = stream.get("codec_name")
        safe_streams.append({
            "codec_type": codec_type,
            "codec_name": codec_name[:64] if isinstance(codec_name, str) else None,
            "width": _safe_int(stream.get("width"), maximum=100000),
            "height": _safe_int(stream.get("height"), maximum=100000),
            "sample_rate": _safe_int(stream.get("sample_rate"), maximum=768000),
            "channels": _safe_int(stream.get("channels"), maximum=64),
        })

    expected_stream = "audio" if media_type == "audio" else "video"
    if not any(stream["codec_type"] == expected_stream for stream in safe_streams):
        return {"status": "PROBE_ERROR", **base}
    base["streams"] = safe_streams
    return {"status": "INSPECTED", **base}
