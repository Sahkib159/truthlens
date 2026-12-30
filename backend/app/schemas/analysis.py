from pydantic import BaseModel


class AnalysisAccepted(BaseModel):
    status: str
    message: str


class AnalysisStatus(BaseModel):
    analysis_id: str
    status: str
    message: str
