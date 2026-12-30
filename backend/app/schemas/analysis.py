from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AnalysisAccepted(BaseModel):
    status: str
    message: str


class AnalysisStatus(BaseModel):
    analysis_id: str
    status: str
    message: str


class ImageInspection(BaseModel):
    status: Literal["INSPECTED"]
    format: Literal["JPEG", "PNG", "WEBP"]
    width: int
    height: int
    mode: str
    size_bytes: int
    sha256: str
    limitations: list[str]


class C2PAInspection(BaseModel):
    status: Literal[
        "CREDENTIALS_FOUND",
        "NO_CREDENTIALS_FOUND",
        "VERIFIER_UNAVAILABLE",
        "VERIFICATION_ERROR",
    ]
    credential_present: bool | None
    manifest_count: int
    validation_state: str | None
    validation_codes: list[str]
    limitations: list[str]


class ReportCreated(BaseModel):
    analysis_id: str
    access_token: str
    status: Literal["REPORT_CREATED"]
    created_at: datetime
    expires_at: datetime
    image: ImageInspection
    provenance: C2PAInspection
    limitations: list[str]


class PrivateReport(BaseModel):
    analysis_id: str
    status: Literal["REPORT_AVAILABLE"]
    created_at: datetime
    expires_at: datetime
    image: ImageInspection
    provenance: C2PAInspection
    limitations: list[str]


class ReportDeleted(BaseModel):
    analysis_id: str
    status: Literal["DELETED"]
