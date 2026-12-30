# Architecture

## Current implemented flow
1. A Bengali-first React client selects an image, audio file or video file.
2. FastAPI validates extension, declared MIME, file signature and media-specific byte limits. Image decoders apply image-specific pixel/decompression limits.
3. Pillow extracts format, dimensions, mode, size and SHA-256 only.
4. The optional CAI C2PA SDK reads Content Credentials with remote manifest fetching disabled.
5. On explicit user request, the API stores a private image report (image facts and provenance summary) or audio/video report (technical stream facts). Original media bytes are never stored.
6. The API returns a one-time random bearer token. The token hash is stored; the token is required for report reads and deletion.
7. Reports expire after 24 hours by default. The Docker Compose cleanup service deletes expired rows every 15 minutes; other deployments must schedule and monitor the same cleanup command.
8. Nginx applies a first-layer per-IP API request limit before proxying to FastAPI.

## Current components
- React + TypeScript + Vite mobile-friendly web UI
- FastAPI API
- SQLModel database layer, Alembic migrations for image and audio/video reports, SQLite local default and PostgreSQL via psycopg
- Docker Compose PostgreSQL, non-root API container, Nginx static frontend and cleanup service
- Pillow image inspection
- FFprobe audio/video technical inspection over stdin with the pipe protocol only
- Optional CAI C2PA Python SDK
- Offline AI-image detector evaluation CLI and dataset governance checks; no AI detector model is enabled
- Candidate review and release gate: docs/AI_IMAGE_DETECTOR_EVALUATION.md

## Planned before public production
- Full user accounts and session management (or another reviewed auth provider)
- Distributed edge rate limiting and trusted client-IP configuration
- TLS/domain, managed secrets, backups/restore drills, monitoring and security review
- Evaluation and independent approval of a specific AI-image detector before enabling it
- Isolated async workers for audio/video parsing and evaluated adapters
- Source/context matching with clear citation and provenance semantics

## Evidence policy
Provenance, model inference and source/context evidence must remain separate. Do not combine uncalibrated model scores into a universal authenticity percentage. Missing Content Credentials do not mean an asset is fake; valid credentials do not prove the truth of depicted claims.
