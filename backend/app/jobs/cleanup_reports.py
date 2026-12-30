import logging

from sqlmodel import Session

from app.db import engine
from app.services.private_reports import cleanup_expired_reports

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("truthlens.report_cleanup")


def run_once() -> int:
    with Session(engine) as session:
        deleted = cleanup_expired_reports(session)
    # Never log report IDs, access tokens, media data or report contents.
    logger.info("Expired private reports removed: %d", deleted)
    return deleted


if __name__ == "__main__":
    run_once()
