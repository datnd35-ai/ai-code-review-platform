import logging
import time

from app.core.config import settings
from app.core.logging import configure_logging
from app.database.session import SessionLocal
from app.services.review_runner import process_pending_reviews

configure_logging(settings.log_level)
logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 5


def run_once() -> int:
    with SessionLocal() as db:
        return process_pending_reviews(db)


if __name__ == "__main__":
    logger.info("worker_started", extra={"service": "worker"})
    try:
        while True:
            try:
                processed = run_once()
                if processed:
                    logger.info("worker_processed_reviews", extra={"count": processed})
            except Exception:  # noqa: BLE001
                logger.exception("worker_iteration_failed")
            time.sleep(POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        logger.info("worker_stopped", extra={"service": "worker"})
