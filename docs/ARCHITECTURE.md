# Architecture (proposed)

## High-level flow
1. Mobile web client requests an analysis.
2. API authenticates and authorizes the user, validates the upload, and stores it in private object storage.
3. API creates an analysis record and queues a job.
4. Isolated worker extracts safe media properties and invokes independent evidence adapters.
5. Aggregator preserves evidence classes and conflicts; it does not invent a single confidence score.
6. API exposes a report only to its owner unless the user explicitly shares it.

## Components
- React + TypeScript PWA
- FastAPI API
- PostgreSQL via SQLModel/Alembic
- Private S3-compatible object storage
- Celery + Redis worker queue
- Sandboxed FFmpeg/OpenCV processing
- Detector adapters: image, audio, video, C2PA/provenance, watermark, source matcher

## Adapter contract (target)
Each adapter declares supported media types, implementation/model version, output schema and known limitations. An adapter returns evidence records; it does not decide the overall truth of a claim.

## Data entities (planned)
`users`, `analyses`, `media_assets`, `analysis_jobs`, `evidence_records`, `reports`, `user_feedback`, `deletion_events`.

## API (planned)
- `POST /api/v1/analyses`
- `GET /api/v1/analyses/{analysis_id}`
- `GET /api/v1/analyses`
- `GET /api/v1/reports/{report_id}`
- `DELETE /api/v1/analyses/{analysis_id}`
- `POST /api/v1/reports/{report_id}/feedback`

These endpoints are design targets, not currently implemented.
