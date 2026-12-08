import logging

from datetime import timedelta
from django.utils import timezone

from celery import shared_task
from .services import mark_failed, process_scan
from .signals import scan_finished
from .models import Scan

logger = logging.getLogger(__name__)


@shared_task
def process_scan_task(scan_id: str) -> None:
    try:
        process_scan(scan_id)
    except Exception:
        logger.exception("scan %s failed", scan_id)
        mark_failed(scan_id)
        raise
    finally:
        scan_finished.send(sender=None, scan_id=scan_id)
        
RAW_INPUT_RETENTION_DAYS = 30

@shared_task
def purge_old_messages() -> int:
    
    """Privacy: wipe pasted messages older than 30 days. Scores and signals are kept."""
    
    now = timezone.now()
    wiped = (
        Scan.objects.filter(created_at__lt=now - timedelta(days=RAW_INPUT_RETENTION_DAYS))
        .exclude(raw_input="")
        .update(raw_input="")
    )
    
    Scan.objects.filter(created_at__lt=now - timedelta(days=1)).exclude(telegram_chat_id=None).update(
        telegram_chat_id=None
    )
    logger.info("privacy cleanup: wiped %d old messages", wiped)
    return wiped