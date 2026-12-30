import json
import subprocess

import pytest

from app.services import media_probe


def completed(payload, returncode=0):
    return subprocess.CompletedProcess(
        args=["ffprobe"],
        returncode=returncode,
        stdout=json.dumps(payload).encode("utf-8"),
        stderr=b"/private/path/should-not-be-returned",
    )


def test_audio_probe_uses_pipe_only_and_returns_bounded_fields(monkeypatch):
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return completed({
            "format": {
                "format_name": "wav",
                "duration": "2.5",
                "tags": {"artist": "Private Person", "title": "Private title"},
            },
            "streams": [{
                "codec_type": "audio",
                "codec_name": "pcm_s16le",
                "sample_rate": "44100",
                "channels": 2,
                "tags": {"comment": "secret"},
            }],
        })

    monkeypatch.setattr(media_probe.subprocess, "run", fake_run)
    payload = b"RIFF0000WAVEexample"
    result = media_probe.probe_media_bytes(payload, "sample.wav", "audio")

    assert result["status"] == "INSPECTED"
    assert result["format_name"] == "wav"
    assert result["duration_seconds"] == 2.5
    assert result["streams"][0]["sample_rate"] == 44100
    assert result["streams"][0]["channels"] == 2
    assert "Private Person" not in str(result)
    assert "Private title" not in str(result)
    assert "secret" not in str(result)
    assert "tags" not in result["streams"][0]
    command = captured["command"]
    assert command[command.index("-protocol_whitelist") + 1] == "pipe"
    assert command[-1] == "pipe:0"
    assert captured["kwargs"]["input"] == payload
    assert captured["kwargs"]["timeout"] == 12
    assert "shell" not in captured["kwargs"]


def test_video_probe_returns_only_video_and_audio_stream_facts(monkeypatch):
    monkeypatch.setattr(
        media_probe.subprocess,
        "run",
        lambda *_args, **_kwargs: completed({
            "format": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2", "duration": "9.25"},
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 1280, "height": 720},
                {"codec_type": "audio", "codec_name": "aac", "sample_rate": 48000, "channels": 2},
                {"codec_type": "data", "codec_name": "bin_data", "tags": {"secret": "no"}},
            ],
        }),
    )
    result = media_probe.probe_media_bytes(b"video-bytes", "clip.mp4", "video")
    assert result["status"] == "INSPECTED"
    assert len(result["streams"]) == 2
    assert result["streams"][0]["width"] == 1280
    assert result["streams"][1]["codec_type"] == "audio"


def test_probe_timeout_is_a_distinct_safe_state(monkeypatch):
    def timeout(*_args, **_kwargs):
        raise subprocess.TimeoutExpired("ffprobe", 12)

    monkeypatch.setattr(media_probe.subprocess, "run", timeout)
    result = media_probe.probe_media_bytes(b"audio", "voice.mp3", "audio")
    assert result["status"] == "PROBE_TIMEOUT"
    assert result["streams"] == []


def test_probe_unavailable_is_a_distinct_safe_state(monkeypatch):
    def missing(*_args, **_kwargs):
        raise FileNotFoundError("ffprobe missing")

    monkeypatch.setattr(media_probe.subprocess, "run", missing)
    result = media_probe.probe_media_bytes(b"audio", "voice.mp3", "audio")
    assert result["status"] == "PROBE_UNAVAILABLE"


def test_probe_error_does_not_leak_stderr(monkeypatch):
    monkeypatch.setattr(
        media_probe.subprocess,
        "run",
        lambda *_args, **_kwargs: completed({}, returncode=1),
    )
    result = media_probe.probe_media_bytes(b"audio", "voice.mp3", "audio")
    assert result["status"] == "PROBE_ERROR"
    assert "private/path" not in str(result)


def test_probe_rejects_extension_media_type_mismatch():
    with pytest.raises(ValueError, match="Unsupported audio/video format"):
        media_probe.probe_media_bytes(b"audio", "clip.mp4", "audio")


def test_probe_rejects_malformed_probe_json(monkeypatch):
    monkeypatch.setattr(
        media_probe.subprocess,
        "run",
        lambda *_args, **_kwargs: subprocess.CompletedProcess(
            args=["ffprobe"], returncode=0, stdout=b"not-json", stderr=b"",
        ),
    )
    result = media_probe.probe_media_bytes(b"audio", "voice.mp3", "audio")
    assert result["status"] == "PROBE_ERROR"
