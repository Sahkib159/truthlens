# TruthLens Web

Bengali-first, responsive React interface for image properties, C2PA provenance and technical audio/video inspection.

## Requirements
- Node.js 20+
- FFmpeg/FFprobe available on the backend PATH for audio/video technical inspection (the Docker image includes it)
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
The interface uploads JPG, PNG or WebP images to `POST /analyses/image/inspect` and displays deterministic file properties. Audio/video uploads are sent to `POST /analyses/media/inspect` for bounded FFprobe technical stream facts only; this is not deepfake detection. It can also call `POST /analyses/image/provenance` to show a bounded C2PA Content Credentials summary when the optional verifier is installed. It does **not** detect AI-generated images, deepfakes, or prove authenticity. The optional private report workflow stores bounded report facts (not original image bytes), uses a one-time bearer token and expires reports after 24 hours by default. Full user accounts and production deployment are not included yet.


## Private media reports

Choose **Create private report** to save bounded image facts and C2PA status, or audio/video technical stream facts; the original upload is not stored. The API returns a random access token once. Keep the report ID and token private: anyone with both can read or delete the report. The token is held only in page memory and is lost on refresh, so copy/save it securely. Choose the report type, then reopen a report by entering its ID and token. Reports expire after 24 hours by default. This token flow is not a full user account system.


## Install as a phone app

TruthLens can be installed from Chrome's **Install app** / **Add to Home screen** menu when served over HTTPS. The PWA caches only static frontend assets. API calls, report access, bearer tokens and uploaded media are never cached. Offline mode opens the app shell only; analysis still requires a network connection.
