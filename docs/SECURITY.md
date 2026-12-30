# Security and privacy requirements

- Validate file extension, declared MIME and detected signature; never trust the client filename.
- Enforce byte-size, duration, pixel-count, frame-count and decompression limits.
- Run media parsers and FFmpeg in isolated, resource-limited workers with no unnecessary network access.
- Never persist original uploaded media in the current private-report workflow.
- Persist only bounded image facts/C2PA status summaries or audio/video technical stream facts; do not store EXIF/GPS, raw manifests, access tokens or source media bytes.
- Private reports use random 256-bit bearer tokens. Only a SHA-256 hash is stored; the token is returned once and required for report reads/deletes.
- Report IDs are not authorization. Invalid tokens and missing reports return the same 404 response.
- Reports expire after 24 hours by default (configurable from 1–168 hours). The Docker Compose cleanup service runs every 15 minutes and removes expired rows. Other deployment environments must run the same cleanup command on a monitored schedule.
- Token-based report access is a minimal MVP capability, not full accounts, sessions, user identity or production-grade authentication.
- SQLite is the local default. Configure DATABASE_URL for PostgreSQL and use reviewed Alembic migrations before production.
- Do not log uploaded media, signed URLs, secrets or sensitive report content.
- Encrypt transport; manage secrets outside source control.
- Rate-limit uploads and analysis requests before public deployment.
- Obtain consent before sharing reports or media.
- Do not perform face recognition, voice identification or identity attribution.
- Test malicious files, parser failures, cross-user access, oversized uploads and deletion behavior.

No object storage is configured and no original-media retention/deletion guarantee is claimed.

## Audio/video parser controls

- FFprobe receives the uploaded bytes through stdin only; its protocol whitelist is restricted to pipe and its demuxer whitelist is restricted to supported audio/video containers.
- Probe timeout is 12 seconds; probe/analyze sizes and returned stream summaries are bounded. FFprobe stderr and container tags are not returned or logged.
- The API does not create temporary media files for FFprobe and does not persist original audio/video uploads.
- FFprobe still parses untrusted media inside the API container. Before public production, move parsing to a separately isolated, resource-limited worker with OS/container sandboxing and vulnerability monitoring.

## Container hardening in the Compose stack

- API and cleanup containers run as non-root, drop Linux capabilities, enable no-new-privileges and use read-only root filesystems.
- API uses a bounded 256 MB temporary filesystem for multipart upload spooling, 1 GB memory/1 CPU limits and Uvicorn concurrency capped at five requests.
- The cleanup container has a 256 MB memory/0.25 CPU limit.
- These are baseline Compose limits, not a substitute for a dedicated parser sandbox, seccomp/AppArmor policy, production monitoring or host hardening.

## API response privacy headers

- Every `/api/v1/*` response, including errors and private report responses, carries `Cache-Control: no-store` and `Pragma: no-cache`.
- API responses also set `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`.
- These headers reduce accidental browser/intermediary retention and referrer leakage. They do not replace HTTPS, token secrecy, secure device handling or server-side authorization.
