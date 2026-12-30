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


class ExperimentalAIImageSignal(BaseModel):
    status: Literal["EXPERIMENTAL_SIGNAL"]
    synthetic_detected: bool | None
    synthetic_probability: float | None
    provider_estimate: str
    reason: str
    model_id: str
    model_revision: str
    model_package_version: str
    weights_sha256: str
    limitations: list[str]


class C2PAInspection(BaseModel):
    status: Literal[
        "CREDENTIALS_FOUND",
        "NO_CREDENTIALS_FOUND",
        "VERIFIER_UNAVAILABLE",
        "VERIFICATION_ERROR",
        "UNSUPPORTED_FORMAT",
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

class MediaStream(BaseModel):
    codec_type: Literal["audio", "video"]
    codec_name: str | None
    width: int | None
    height: int | None
    sample_rate: int | None
    channels: int | None


class MediaInspection(BaseModel):
    status: Literal["INSPECTED", "PROBE_UNAVAILABLE", "PROBE_TIMEOUT", "PROBE_ERROR"]
    media_type: Literal["audio", "video"]
    format_name: str | None
    duration_seconds: float | None
    size_bytes: int
    sha256: str
    streams: list[MediaStream]
    limitations: list[str]

class MediaReportCreated(BaseModel):
    analysis_id: str
    access_token: str
    status: Literal["REPORT_CREATED"]
    created_at: datetime
    expires_at: datetime
    media_type: Literal["audio", "video"]
    media: MediaInspection
    provenance: C2PAInspection
    limitations: list[str]


class PrivateMediaReport(BaseModel):
    analysis_id: str
    status: Literal["REPORT_AVAILABLE"]
    created_at: datetime
    expires_at: datetime
    media_type: Literal["audio", "video"]
    media: MediaInspection
    provenance: C2PAInspection | None
    limitations: list[str]


class MediaReportDeleted(BaseModel):
    analysis_id: str
    status: Literal["DELETED"]
