from fastapi import APIRouter

from app.schemas.analysis import AnalysisAccepted, AnalysisStatus

router = APIRouter(tags=["analyses"])


@router.post("/analyses", response_model=AnalysisAccepted, status_code=202)
def create_analysis() -> AnalysisAccepted:
    """Placeholder only: upload handling and analysis are not implemented."""
    return AnalysisAccepted(
        status="NOT_IMPLEMENTED",
        message="Media analysis is not available in this scaffold yet.",
    )


@router.get("/analyses/{analysis_id}", response_model=AnalysisStatus)
def get_analysis(analysis_id: str) -> AnalysisStatus:
    """Placeholder only; no analysis records are persisted."""
    return AnalysisStatus(
        analysis_id=analysis_id,
        status="NOT_IMPLEMENTED",
        message="Analysis lookup is not implemented yet.",
    )
