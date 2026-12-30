from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(
    title="TruthLens API",
    description=(
        "Evidence-oriented media inspection API. "
        "It does not provide a universal real/fake verdict."
    ),
    version="0.1.0",
)

app.include_router(router, prefix="/api/v1")


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": "TruthLens", "version": app.version}
