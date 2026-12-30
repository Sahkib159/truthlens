# Install TruthLens on a phone

TruthLens is an installable Progressive Web App (PWA).

## Android / Chrome
1. Open the deployed TruthLens HTTPS address in Chrome.
2. Open the browser menu.
3. Choose **Install app** or **Add to Home screen** (the label varies by browser).
4. Open TruthLens from the new home-screen icon.

## Offline behavior and privacy
- The service worker caches only the static app shell, local icon, manifest and versioned frontend assets.
- Requests under /api/ are never cached. This includes image/media inspection, C2PA provenance, private reports and report tokens.
- Non-GET requests are never cached.
- Original media files and bearer tokens are not written to Cache Storage or localStorage.
- Offline mode can open the app shell, but live inspection, provenance checks and report access require an internet connection and a running API.
- When frontend caching behavior changes, increment CACHE_NAME in public/sw.js so old shell caches are removed.

The PWA does not make TruthLens an offline detector and does not keep user uploads for offline access.
