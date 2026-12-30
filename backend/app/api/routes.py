from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.analysis import AnalysisAccepted, AnalysisStatus
from app.services.media_validation import validate_media

router = APIRouter(tags=["analyses"])


@router.post("/analyses", response_model=AnalysisAccepted, status_code=202)
def create_analysis() -> AnalysisAccepted:
    """Placeholder only: persistent analysis creation is not implemented."""
    return AnalysisAccepted(
        status="NOT_IMPLEMENTED",
        message="Use POST /analyses/upload for bounded intake validation; no analysis is run.",
    )


@router.post("/analyses/upload", response_model=AnalysisAccepted, status_code=202)
async def validate_upload(file: UploadFile = File(...)) -> AnalysisAccepted:
    """Validate a media upload in memory. This endpoint does not save or analyze it."""
    try:
        result = await validate_media(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()

    return AnalysisAccepted(
        status="RECEIVED_NOT_ANALYZED",
        message=(
            f"Upload passed basic intake checks ({result['media_type']}, "
            f"{result['size_bytes']} bytes). No authenticity analysis was performed "
            "and the file was not persisted."
        ),
    )


@router.get("/analyses/{analysis_id}", response_model=AnalysisStatus)
def get_analysis(analysis_id: str) -> AnalysisStatus:
    """Placeholder only; no analysis records are persisted."""
    return AnalysisStatus(
        analysis_id=analysis_id,
        status="NOT_IMPLEMENTED",
        message="Analysis lookup is not implemented yet.",
    )
