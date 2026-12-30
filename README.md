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
TruthLens is an early MVP, not a production authenticity detector. The Bengali-first web app is installable as a privacy-preserving PWA; only static app assets are cached.
- **Web UI:** Bengali-first responsive React interface for selecting an image, audio file or video and viewing technical inspection results.
- **Image inspection:** returns file format, dimensions, color mode, size and SHA-256 fingerprint.
- **C2PA provenance:** optional read-only Content Credentials summary for images and supported audio/video formats; WebM is explicitly unsupported by the current SDK integration.
- **Private media reports:** on explicit request, saves only image facts/C2PA summary or bounded audio/video technical facts; original media bytes are never stored. Reports require a one-time bearer token and expire after 24 hours by default.
- **Container stack:** Dockerfiles, Nginx same-origin API proxy, PostgreSQL Compose setup, Alembic migration and a 15-minute report-expiry cleanup service are included for local/private staging; no public deployment is configured.
- **API abuse control:** Nginx first-layer per-IP limit (30 requests/minute, burst 15).
- **Experimental AI-image signal:** an opt-in API adapter for a pinned CPU model is available behind a server-side feature flag. It requires a locally provisioned SHA-256-verified weights file, is disabled by default, and is not yet approved for family-facing/public use pending independent TruthLens evaluation.
- **Audio/video inspection:** restricted FFprobe endpoint returns technical stream facts only; private reports can save those facts without retaining media. No audio/video deepfake inference is enabled.
- **Not implemented:** production-approved AI-image detection, audio/video deepfake inference, full user accounts, public TLS/hosting, and production security review.

The current image inspection reports deterministic file properties and optional provenance evidence; audio/video inspection reports technical stream properties only. None of these checks determines whether media is AI-generated, manipulated, or truthful.

## Stack
- Frontend: React, TypeScript, Vite
- API: Python, FastAPI, Pydantic, SQLModel
- Image properties: Pillow
- Database: SQLite by default; PostgreSQL via DATABASE_URL; Alembic migrations

## Docker Compose (local/private staging)

Copy .env.example to .env, replace POSTGRES_PASSWORD with a strong local password, then run:

~~~bash
docker compose up --build -d
~~~

Open http://localhost:8080. See docs/DEPLOYMENT.md. This is not a public deployment.

## Local development

### Backend
~~~bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Install FFmpeg/FFprobe and ensure ffprobe is on PATH for audio/video checks.
alembic upgrade head
uvicorn app.main:app --reload
~~~

### Frontend
~~~bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
~~~

Open http://localhost:5173. The frontend defaults to http://localhost:8000/api/v1; set VITE_API_BASE_URL to override it.

## Documentation
- Product requirements: docs/PRD.md
- Architecture: docs/ARCHITECTURE.md
- Security and privacy: docs/SECURITY.md
- Validation plan: docs/VALIDATION.md
- Frontend setup and limitations: frontend/README.md
- C2PA setup and interpretation: docs/C2PA.md
- Docker Compose deployment guide: docs/DEPLOYMENT.md
- AI detector evaluation workflow: benchmark/README.md
- Experimental detector integration and activation gate: docs/EXPERIMENTAL_AI_IMAGE_DETECTOR.md
- AI-image model candidate review and release gate: docs/AI_IMAGE_DETECTOR_EVALUATION.md

## Development workflow
Issue → branch → implementation and tests → pull request → review → merge.
