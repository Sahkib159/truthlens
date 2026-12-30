# TruthLens

**TruthLens** helps families in Bangladesh examine suspicious images, videos and audio before believing or sharing them.

> TruthLens provides evidence and context, not a universal real/fake verdict. Automated detectors can be wrong.

## Product principles
- Bengali-first, accessible explanations for families.
- Separate provenance, model-inference and source/context evidence.
- No universal authenticity percentage unless a detector is independently calibrated.
- Missing provenance is not proof of fakery; valid provenance does not prove every claim.
- Never identify a person from their face or voice.
- Private-by-default media handling and user-controlled deletion.

## Status
Early scaffold. Upload processing, detectors, authentication and production storage are **not implemented yet**. The current API is a health-check and contract foundation only.

## Planned stack
- Frontend: React, TypeScript, Vite, PWA
- API: Python, FastAPI, Pydantic
- Data: PostgreSQL, SQLModel, Alembic
- Media processing: FFmpeg, OpenCV, isolated workers
- Jobs: Celery and Redis (when asynchronous processing is introduced)
- Tests: Pytest and Vitest

## Local development
### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/health and http://127.0.0.1:8000/docs.

## Documentation
- [Product requirements](docs/PRD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Security and privacy](docs/SECURITY.md)
- [Validation plan](docs/VALIDATION.md)

## Development workflow
Issue → branch → implementation and tests → pull request → review → merge.
