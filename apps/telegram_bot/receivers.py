from django.dispatch import receiver
from apps.checks.models import Scan
from apps.checks.signals import scan_finished

from .tasks import send_telegram_result

@receiver(scan_finished)
def reply_on_telegram(sender, scan_id, **kwargs):
    if Scan.objects.filter(id=scan_id).exclude(telegram_chat_id=None).exists():
        send_telegram_result.delay(str(scan_id))