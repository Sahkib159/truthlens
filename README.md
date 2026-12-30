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

## Current status
TruthLens is an early MVP, not a production authenticity detector.
- **Web UI:** Bengali-first responsive React interface for selecting an image and viewing inspection results.
- **Image inspection:** returns file format, dimensions, color mode, size and SHA-256 fingerprint.\n- **C2PA provenance:** optional read-only Content Credentials summary; install `backend/requirements-c2pa.txt` to enable it.
- **Upload intake:** validates supported media type and bounded file size in memory.
- **Not implemented:** AI-image/deepfake detection, audio/video analysis, accounts, persistent analysis history, production storage, automated deletion, deployment and production security review.

The current image inspection reports deterministic file properties only. It cannot determine whether an image is AI-generated, manipulated, or truthful.

## Stack
- Frontend: React, TypeScript, Vite
- API: Python, FastAPI, Pydantic
- Image properties: Pillow
- Planned: PostgreSQL, SQLModel, Alembic, isolated media workers and provenance/detection adapters after evaluation.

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

### Frontend
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:5173. The frontend defaults to `http://localhost:8000/api/v1`; set `VITE_API_BASE_URL` to override it.

## Documentation
- [Product requirements](docs/PRD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Security and privacy](docs/SECURITY.md)
- [Validation plan](docs/VALIDATION.md)
- [Frontend setup and limitations](frontend/README.md)\n- [C2PA setup and interpretation](docs/C2PA.md)

## Development workflow
Issue → branch → implementation and tests → pull request → review → merge.
