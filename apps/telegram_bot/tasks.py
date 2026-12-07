from celery import shared_task
from apps.checks.models import Scan

from .messages import format_result
from .telegram_api import TelegramError, send_message


@shared_task(bind=True, max_retries=3, default_retry_delay=5)
def send_telegram_result(self, scan_id: str) -> None:
    scan = Scan.objects.filter(id=scan_id).exclude(telegram_chat_id=None).first()
    if scan is None or scan.status not in (Scan.Status.DONE, Scan.Status.FAILED):
        return

    try:
        send_message(scan.telegram_chat_id, format_result(scan))
    except TelegramError as exc:
        raise self.retry(exc=exc)

    Scan.objects.filter(id=scan_id).update(telegram_chat_id=None)