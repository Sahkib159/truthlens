# Architecture

## Current implemented flow
1. A Bengali-first React client selects an image.
2. FastAPI validates extension, declared MIME, file signature, byte size and image decoding limits.
3. Pillow extracts format, dimensions, mode, size and SHA-256 only.
4. The optional CAI C2PA SDK reads Content Credentials with remote manifest fetching disabled.
5. On explicit user request, the API stores a private report containing only bounded inspection facts and a provenance summary. The original image bytes are not stored.
6. The API returns a one-time random bearer token. The token hash is stored; the token is required for report reads and deletion.
7. Reports expire after 24 hours by default. The Docker Compose cleanup service deletes expired rows every 15 minutes; other deployments must schedule and monitor the same cleanup command.

## Current components
- React + TypeScript + Vite mobile-friendly web UI
- FastAPI API
- SQLModel database layer
- SQLite local default; PostgreSQL URL supported with psycopg
- Alembic migration for the private report table
- Docker Compose, non-root API image, static Nginx frontend and same-origin API proxy
- Pillow image inspection
- Optional CAI C2PA Python SDK

## Planned before public production
- Alembic migrations and schema review
- Full user accounts and session management (or another reviewed auth provider)
- Scheduled expiry cleanup and backup retention policy
- Rate limiting, quotas, abuse monitoring and security review
- Isolated async workers for audio/video parsing
- Evaluated AI detector adapters and source/context matching
- Private object storage only if a future feature genuinely needs original files

## Evidence policy
Provenance, model inference and source/context evidence must remain separate. Do not combine uncalibrated model scores into a universal authenticity percentage. Missing Content Credentials do not mean an asset is fake; valid credentials do not prove the truth of depicted claims.
