# Vercel deployment notes

TruthLens can serve its Vite frontend and FastAPI API from separate Vercel projects.

## Frontend project

Set the following non-secret environment variable for Production (and Preview if used):

- `VITE_API_BASE_URL=https://<your-backend-domain>/api/v1`

Redeploy the frontend after changing build-time Vite variables.

## Backend project

Set this environment variable to the exact frontend origin(s), comma-separated, with no path or trailing slash:

- `TRUTHLENS_CORS_ORIGINS=https://<your-frontend-domain>`

For example, a custom domain and a Vercel preview origin can be listed as separate comma-separated values. Add only origins you control. Do not use `*`.

The backend defaults to the two local Vite development origins only when this variable is absent. Setting it to an empty value disables cross-origin browser access. Browser credentials are disabled; the current frontend uses ordinary requests and does not rely on cookie authentication.

After setting the backend variable, redeploy the backend. Verify `/health`, then test a supported small image from the deployed frontend.

## Important deployment limits

A successful health check confirms the FastAPI function is responding; it does not confirm database persistence, durable media storage, or AI detector availability. The frontend's upload sizes may also exceed serverless request-body limits. Treat this deployment as an integration test until those deployment constraints are addressed.
