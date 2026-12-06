import logging
from celery import shared_task
from .services import mark_failed, process_scan

logger = logging.getLogger(__name__)


@shared_task
def process_scan_task(scan_id: str) -> None:
    try:
        process_scan(scan_id)
    except Exception:
        logger.exception("scan %s failed", scan_id)
        mark_failed(scan_id)
        raise