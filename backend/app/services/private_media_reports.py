import hashlib
import hmac
import secrets
from datetime import timedelta
from uuid import uuid4

from sqlmodel import Session

from app.models.media_report import StoredMediaReport
from app.services.private_reports import _aware_utc, hash_access_token, utc_now


def create_private_media_report(
    session: Session,
    media_type: str,
    media_facts: dict,
    provenance: dict | None = None,
    *,
    retention_hours: int = 24,
) -> tuple[StoredMediaReport, str]:
    if media_type not in {"audio", "video"}:
        raise ValueError("Media report type must be audio or video.")
    if not 1 <= retention_hours <= 168:
        raise ValueError("Report retention must be between 1 and 168 hours.")
    now = utc_now()
    token = secrets.token_urlsafe(32)
    report = StoredMediaReport(
        id=str(uuid4()),
        access_token_hash=hash_access_token(token),
        created_at=now,
        expires_at=now + timedelta(hours=retention_hours),
        media_type=media_type,
        media_facts=media_facts,
        provenance=provenance,
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    return report, token


def get_authorized_media_report(
    session: Session,
    report_id: str,
    token: str | None,
) -> StoredMediaReport | None:
    report = session.get(StoredMediaReport, report_id)
    if report is None:
        return None
    if _aware_utc(report.expires_at) <= utc_now():
        session.delete(report)
        session.commit()
        return None
    if not token or not hmac.compare_digest(
        report.access_token_hash, hash_access_token(token)
    ):
        return None
    return report


def delete_authorized_media_report(
    session: Session,
    report: StoredMediaReport,
) -> None:
    session.delete(report)
    session.commit()
