from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.analysis import AnalysisAccepted, AnalysisStatus, ImageInspection
from app.services.media_validation import LIMITS, validate_media
from app.services.image_inspection import inspect_image_bytes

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


@router.post("/analyses/image/inspect", response_model=ImageInspection)
async def inspect_uploaded_image(file: UploadFile = File(...)) -> ImageInspection:
    """Return basic image properties only; no AI/deepfake decision is made."""
    try:
        intake = await validate_media(file)
        if intake["media_type"] != "image":
            raise HTTPException(status_code=400, detail="This endpoint accepts images only.")
        await file.seek(0)
        data = await file.read(LIMITS["image"] + 1)
        result = inspect_image_bytes(data)
        result["size_bytes"] = intake["size_bytes"]
        return ImageInspection(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()


@router.get("/analyses/{analysis_id}", response_model=AnalysisStatus)
def get_analysis(analysis_id: str) -> AnalysisStatus:
    """Placeholder only; no analysis records are persisted."""
    return AnalysisStatus(
        analysis_id=analysis_id,
        status="NOT_IMPLEMENTED",
        message="Analysis lookup is not implemented yet.",
    )
