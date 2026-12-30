import os
from pathlib import PurePath
from datetime import timezone
from typing import Annotated

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from sqlmodel import Session

from app.db import get_session
from app.models.report import StoredReport
from app.models.media_report import StoredMediaReport
from app.schemas.analysis import (
    ExperimentalAIImageSignal,
    AnalysisAccepted,
    AnalysisStatus,
    C2PAInspection,
    ImageInspection,
    MediaInspection,
    MediaReportCreated,
    PrivateMediaReport,
    MediaReportDeleted,
    PrivateReport,
    ReportCreated,
    ReportDeleted,
)
from app.services.media_validation import LIMITS, validate_media
from app.services.image_inspection import inspect_image_bytes
from app.services.experimental_image_detector import detector_enabled, inspect_ai_image_bytes
from app.services.media_probe import probe_media_bytes
from app.services.c2pa_inspection import inspect_c2pa_bytes
from app.services.private_media_reports import (
    create_private_media_report,
    delete_authorized_media_report,
    get_authorized_media_report,
)
from app.services.private_reports import (
    cleanup_expired_reports,
    create_private_report,
    delete_authorized_report,
    get_authorized_report,
    utc_now,
)

router = APIRouter(tags=["analyses"])
SessionDep = Annotated[Session, Depends(get_session)]


@router.post("/analyses", response_model=AnalysisAccepted, status_code=202)
def create_analysis() -> AnalysisAccepted:
    """Placeholder for non-image analysis; no audio/video model runs yet."""
    return AnalysisAccepted(
        status="NOT_IMPLEMENTED",
        message="Use POST /analyses/image/report or /analyses/media/report for a private metadata-only report.",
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


async def _read_validated_image(file: UploadFile) -> tuple[bytes, str, int]:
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
    return data, mime_type, int(intake["size_bytes"])




@router.post("/analyses/media/inspect", response_model=MediaInspection)
async def inspect_uploaded_media(file: UploadFile = File(...)) -> MediaInspection:
    """Inspect technical audio/video stream properties without storing media."""
    try:
        data, media_type, _ = await _read_validated_media(file)
        return MediaInspection(**probe_media_bytes(data, file.filename or "", media_type))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()



def _media_mime_type(filename: str, media_type: str) -> str:
    extension = PurePath(filename or "").suffix.lower()
    return {
        ".wav": "audio/wav",
        ".mp3": "audio/mpeg",
        ".m4a": "audio/mp4",
        ".mp4": "video/mp4",
        ".mov": "video/quicktime",
        ".webm": "video/webm",
    }.get(extension, "application/octet-stream")


async def _read_validated_media(file: UploadFile) -> tuple[bytes, str, int]:
    intake = await validate_media(file)
    media_type = str(intake["media_type"])
    if media_type not in {"audio", "video"}:
        raise HTTPException(status_code=400, detail="This endpoint accepts audio and video only.")
    await file.seek(0)
    data = await file.read(LIMITS[media_type] + 1)
    if len(data) != int(intake["size_bytes"]):
        raise HTTPException(status_code=400, detail="Upload size changed during inspection.")
    return data, media_type, int(intake["size_bytes"])


@router.post("/analyses/image/inspect", response_model=ImageInspection)
async def inspect_uploaded_image(file: UploadFile = File(...)) -> ImageInspection:
    """Return basic image properties only; no AI/deepfake decision is made."""
    try:
        data, _, size_bytes = await _read_validated_image(file)
        result = inspect_image_bytes(data)
        result["size_bytes"] = size_bytes
        return ImageInspection(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()


@router.post("/analyses/image/ai-signal", response_model=ExperimentalAIImageSignal)
async def inspect_experimental_ai_image(file: UploadFile = File(...)) -> ExperimentalAIImageSignal:
    """Return an opt-in experimental model signal; never a real/fake verdict."""
    if not detector_enabled():
        await file.close()
        raise HTTPException(
            status_code=503,
            detail="Experimental AI-image detection is disabled on this server.",
        )
    try:
        data, _, _ = await _read_validated_image(file)
        suffix = PurePath(file.filename or "").suffix.lower()
        result = await run_in_threadpool(inspect_ai_image_bytes, data, suffix)
        return ExperimentalAIImageSignal(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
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


@router.post("/analyses/image/report", response_model=ReportCreated, status_code=201)
async def create_image_report(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> ReportCreated:
    """Create a private metadata-only report; original media is never persisted."""
    try:
        data, mime_type, size_bytes = await _read_validated_image(file)
        image_result = inspect_image_bytes(data)
        image_result["size_bytes"] = size_bytes
        provenance_result = inspect_c2pa_bytes(data, mime_type)
        retention_hours = int(os.getenv("REPORT_RETENTION_HOURS", "24"))
        cleanup_expired_reports(session)
        report, token = create_private_report(
            session,
            image_result,
            provenance_result,
            retention_hours=retention_hours,
        )
        limitations = [
            "This report contains file properties and optional provenance evidence only; it does not detect AI generation or manipulation.",
            "The original uploaded media is not stored. Only bounded report facts are retained.",
            "The access token is shown once. Save it privately to reopen or delete this report.",
            "The Docker Compose cleanup service removes expired rows every 15 minutes; other deployments must schedule the cleanup command.",
            "This token-based access is not a full user account or production authentication system.",
        ]
        return ReportCreated(
            analysis_id=report.id,
            access_token=token,
            status="REPORT_CREATED",
            created_at=report.created_at.replace(tzinfo=report.created_at.tzinfo or timezone.utc),
            expires_at=report.expires_at.replace(tzinfo=report.expires_at.tzinfo or timezone.utc),
            image=ImageInspection(**image_result),
            provenance=C2PAInspection(**provenance_result),
            limitations=limitations,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()


def _report_response(report: StoredReport) -> PrivateReport:
    return PrivateReport(
        analysis_id=report.id,
        status="REPORT_AVAILABLE",
        created_at=report.created_at.replace(tzinfo=report.created_at.tzinfo or timezone.utc),
        expires_at=report.expires_at.replace(tzinfo=report.expires_at.tzinfo or timezone.utc),
        image=ImageInspection(**report.image_facts),
        provenance=C2PAInspection(**report.provenance),
        limitations=[
            "This report contains file properties and optional provenance evidence only; it does not detect AI generation or manipulation.",
            "The original uploaded media is not stored.",
            "A missing Content Credential is not evidence that an image is fake.",
        ],
    )



@router.post("/analyses/media/provenance", response_model=C2PAInspection)
async def inspect_media_provenance(file: UploadFile = File(...)) -> C2PAInspection:
    """Read Content Credentials from supported audio/video formats only."""
    try:
        data, media_type, _ = await _read_validated_media(file)
        result = inspect_c2pa_bytes(
            data, _media_mime_type(file.filename or "", media_type)
        )
        return C2PAInspection(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()


@router.post("/analyses/media/report", response_model=MediaReportCreated, status_code=201)
async def create_media_report(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> MediaReportCreated:
    """Create a token-protected report with technical media facts only."""
    try:
        data, media_type, _ = await _read_validated_media(file)
        media_facts = probe_media_bytes(data, file.filename or "", media_type)
        provenance_facts = inspect_c2pa_bytes(
            data, _media_mime_type(file.filename or "", media_type)
        )
        retention_hours = int(os.getenv("REPORT_RETENTION_HOURS", "24"))
        cleanup_expired_reports(session)
        report, token = create_private_media_report(
            session,
            media_type,
            media_facts,
            provenance_facts,
            retention_hours=retention_hours,
        )
        return MediaReportCreated(
            analysis_id=report.id,
            access_token=token,
            status="REPORT_CREATED",
            created_at=report.created_at.replace(tzinfo=report.created_at.tzinfo or timezone.utc),
            expires_at=report.expires_at.replace(tzinfo=report.expires_at.tzinfo or timezone.utc),
            media_type=media_type,
            media=MediaInspection(**media_facts),
            provenance=C2PAInspection(**provenance_facts),
            limitations=[
                "This report contains technical audio/video properties only; it does not detect AI generation or manipulation.",
                "The original uploaded media is not stored. Only bounded technical facts are retained.",
                "The access token is shown once. Save it privately to reopen or delete this report.",
                "The Docker Compose cleanup service removes expired image and media reports every 15 minutes.",
                "This token-based access is not a full user account or production authentication system.",
            ],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()


def _media_report_response(report: StoredMediaReport) -> PrivateMediaReport:
    return PrivateMediaReport(
        analysis_id=report.id,
        status="REPORT_AVAILABLE",
        created_at=report.created_at.replace(tzinfo=report.created_at.tzinfo or timezone.utc),
        expires_at=report.expires_at.replace(tzinfo=report.expires_at.tzinfo or timezone.utc),
        media_type=report.media_type,
        media=MediaInspection(**report.media_facts),
        provenance=C2PAInspection(**report.provenance) if report.provenance else None,
        limitations=[
            "This report contains technical audio/video properties only; it does not detect AI generation or manipulation.",
            "The original uploaded media is not stored.",
        ],
    )


@router.get("/analyses/media/reports/{report_id}", response_model=PrivateMediaReport)
def get_media_report(
    report_id: str,
    authorization: Annotated[str | None, Header()] = None,
    session: Session = Depends(get_session),
) -> PrivateMediaReport:
    token = authorization[7:].strip() if authorization and authorization.lower().startswith("bearer ") else None
    report = get_authorized_media_report(session, report_id, token)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found or access denied.")
    return _media_report_response(report)


@router.delete("/analyses/media/reports/{report_id}", response_model=MediaReportDeleted)
def delete_media_report(
    report_id: str,
    authorization: Annotated[str | None, Header()] = None,
    session: Session = Depends(get_session),
) -> MediaReportDeleted:
    token = authorization[7:].strip() if authorization and authorization.lower().startswith("bearer ") else None
    report = get_authorized_media_report(session, report_id, token)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found or access denied.")
    delete_authorized_media_report(session, report)
    return MediaReportDeleted(analysis_id=report_id, status="DELETED")


@router.get("/analyses/{analysis_id}", response_model=PrivateReport)
def get_analysis(
    analysis_id: str,
    authorization: Annotated[str | None, Header()] = None,
    session: Session = Depends(get_session),
) -> PrivateReport:
    token = authorization[7:].strip() if authorization and authorization.lower().startswith("bearer ") else None
    report = get_authorized_report(session, analysis_id, token)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found or access denied.")
    return _report_response(report)


@router.delete("/analyses/{analysis_id}", response_model=ReportDeleted)
def delete_analysis(
    analysis_id: str,
    authorization: Annotated[str | None, Header()] = None,
    session: Session = Depends(get_session),
) -> ReportDeleted:
    token = authorization[7:].strip() if authorization and authorization.lower().startswith("bearer ") else None
    report = get_authorized_report(session, analysis_id, token)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found or access denied.")
    delete_authorized_report(session, report)
    return ReportDeleted(analysis_id=analysis_id, status="DELETED")
