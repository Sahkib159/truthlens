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
