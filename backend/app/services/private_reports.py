import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlmodel import Session, delete, select

from app.models.report import StoredReport
from app.models.media_report import StoredMediaReport

RETENTION_HOURS = 24


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _aware_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def hash_access_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_private_report(
    session: Session,
    image_facts: dict,
    provenance: dict,
    *,
    retention_hours: int = RETENTION_HOURS,
) -> tuple[StoredReport, str]:
    if not 1 <= retention_hours <= 168:
        raise ValueError("Report retention must be between 1 and 168 hours.")
    now = utc_now()
    token = secrets.token_urlsafe(32)
    report = StoredReport(
        id=str(uuid4()),
        access_token_hash=hash_access_token(token),
        created_at=now,
        expires_at=now + timedelta(hours=retention_hours),
        image_facts=image_facts,
        provenance=provenance,
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    return report, token


def get_authorized_report(
    session: Session,
    report_id: str,
    token: str | None,
) -> StoredReport | None:
    report = session.get(StoredReport, report_id)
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


def delete_authorized_report(
    session: Session,
    report: StoredReport,
) -> None:
    session.delete(report)
    session.commit()


def cleanup_expired_reports(session: Session) -> int:
    now = utc_now()
    expired_images = session.exec(
        select(StoredReport).where(StoredReport.expires_at <= now)
    ).all()
    expired_media = session.exec(
        select(StoredMediaReport).where(StoredMediaReport.expires_at <= now)
    ).all()
    count = len(expired_images) + len(expired_media)
    for report in [*expired_images, *expired_media]:
        session.delete(report)
    session.commit()
    return count
