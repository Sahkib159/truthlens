FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt requirements-c2pa.txt .
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements.txt -r requirements-c2pa.txt \
    && ffprobe -version \
    && groupadd --system app && useradd --system --gid app --home-dir /app app
COPY alembic.ini .
COPY migrations ./migrations
COPY app ./app
RUN python - <<'PY'
import io
import wave

from app.services.media_probe import probe_media_bytes

buffer = io.BytesIO()
with wave.open(buffer, "wb") as audio:
    audio.setnchannels(1)
    audio.setsampwidth(2)
    audio.setframerate(8000)
    audio.writeframes(b"\\x00\\x00" * 800)

result = probe_media_bytes(buffer.getvalue(), "smoke.wav", "audio")
assert result["status"] == "INSPECTED", result
assert result["streams"][0]["codec_type"] == "audio"
PY
RUN chown -R app:app /app
USER app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
