# Containerized local/staging deployment

This repository includes a Docker Compose stack for a reproducible local or private staging environment. It does not create a public deployment or supply TLS, a domain, monitoring, backups, or production credentials.

## Requirements

- Docker Engine with the Compose plugin.
- The backend image installs FFmpeg/FFprobe; local non-container development must install FFmpeg separately.
- A strong local password for PostgreSQL. Use letters and numbers for the local Compose password unless you URL-encode special characters.

## Start

From the repository root:

~~~bash
cp .env.example .env
~~~

Edit .env and replace POSTGRES_PASSWORD with a long random password. Then:

~~~bash
docker compose up --build -d
docker compose ps
~~~

Open http://localhost:8080. Nginx serves the React app and proxies /api to FastAPI on the same origin. The API container waits for PostgreSQL, runs Alembic migrations, then starts FastAPI with a five-request concurrency cap, read-only root filesystem, a bounded upload-spooling tmpfs, dropped capabilities and container resource limits. A separate cleanup service waits for the API to become healthy and removes expired image and audio/video report rows every 15 minutes. The Compose password is passed into the database URL; URL-encode reserved characters if you use them.

## Useful commands

~~~bash
docker compose logs -f api
docker compose logs -f web
docker compose exec api alembic current
docker compose down
~~~

To remove the local database volume as well (this permanently deletes stored private report rows):

~~~bash
docker compose down -v
~~~

## Configuration

- POSTGRES_PASSWORD: required; never commit a real value.
- REPORT_RETENTION_HOURS: 1–168, defaults to 24.
- DATABASE_URL: set by Compose to PostgreSQL; local non-container development defaults to SQLite.
- VITE_API_BASE_URL: set to /api/v1 for the same-origin Nginx proxy.
- Nginx applies a per-IP API limit of 30 requests/minute with a burst of 15; excess requests receive HTTP 429. This is a first-layer limit, not a distributed WAF.

## Production checklist

Before public use, add TLS/domain configuration, managed secret storage, database backups and restore drills, a monitored 15-minute expired-report cleanup service, distributed edge rate limiting, account-based authentication, monitoring/alerts, vulnerability scanning, resource quotas, and a security/privacy review. The current bearer-token report workflow is an MVP access capability, not a complete account system.
