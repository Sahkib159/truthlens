from fastapi import FastAPI, Request

from app.api.routes import router

app = FastAPI(
    title="TruthLens API",
    description=(
        "Evidence-oriented media inspection API. "
        "It does not provide a universal real/fake verdict."
    ),
    version="0.1.0",
)

@app.middleware("http")
async def protect_api_responses(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
    return response


app.include_router(router, prefix="/api/v1")


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": "TruthLens", "version": app.version}
