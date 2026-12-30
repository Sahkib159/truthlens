from pathlib import PurePath

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.analysis import (
    AnalysisAccepted,
    AnalysisStatus,
    C2PAInspection,
    ImageInspection,
)
from app.services.media_validation import LIMITS, validate_media
from app.services.image_inspection import inspect_image_bytes
from app.services.c2pa_inspection import inspect_c2pa_bytes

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


async def _read_validated_image(file: UploadFile) -> tuple[bytes, str, str]:
    intake = await validate_media(file)
    if intake["media_type"] != "image":
        raise HTTPException(status_code=400, detail="This endpoint accepts images only.")
    await file.seek(0)
    data = await file.read(LIMITS["image"] + 1)
    extension = PurePath(file.filename or "").suffix.lower()
    mime_type = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(extension)
    if mime_type is None:
        raise HTTPException(status_code=400, detail="Unsupported image format.")
    return data, mime_type, str(intake["size_bytes"])


@router.post("/analyses/image/inspect", response_model=ImageInspection)
async def inspect_uploaded_image(file: UploadFile = File(...)) -> ImageInspection:
    """Return basic image properties only; no AI/deepfake decision is made."""
    try:
        data, _, size_bytes = await _read_validated_image(file)
        result = inspect_image_bytes(data)
        result["size_bytes"] = int(size_bytes)
        return ImageInspection(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()


@router.post("/analyses/image/provenance", response_model=C2PAInspection)
async def inspect_image_provenance(file: UploadFile = File(...)) -> C2PAInspection:
    """Read Content Credentials when the optional C2PA verifier is installed."""
    try:
        data, mime_type, _ = await _read_validated_image(file)
        result = inspect_c2pa_bytes(data, mime_type)
        return C2PAInspection(**result)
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
