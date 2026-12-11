import logging
import time

from app.core.config import settings
from app.core.logging import configure_logging

configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


if __name__ == "__main__":
    logger.info("worker_started", extra={"service": "worker"})
    try:
        while True:
            time.sleep(5)
            logger.info("worker_heartbeat", extra={"service": "worker"})
    except KeyboardInterrupt:
        logger.info("worker_stopped", extra={"service": "worker"})
