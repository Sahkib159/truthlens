# TruthLens Web

Bengali-first, responsive React interface for the current image file-inspection API.

## Requirements
- Node.js 20+
- TruthLens FastAPI backend running locally

## Run locally
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:5173.

The default API base is `http://localhost:8000/api/v1`. Set `VITE_API_BASE_URL` to override it.

## Current capability
The interface uploads JPG, PNG or WebP images to `POST /analyses/image/inspect` and displays deterministic file properties. It can also call `POST /analyses/image/provenance` to show a bounded C2PA Content Credentials summary when the optional verifier is installed. It does **not** detect AI-generated images, deepfakes, or prove authenticity. No account, persistent storage, or deployment is included yet.
