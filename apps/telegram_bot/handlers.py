from django.db import transaction
from apps.checks.models import Scan
from apps.checks.serializers import MAX_CONTENT_LENGTH
from apps.checks.tasks import process_scan_task
from apps.checks.utils import hash_identifier

from .messages import CHECKING, NOT_TEXT, WELCOME

TOO_LONG = f"That's too long. Please send at most {MAX_CONTENT_LENGTH} characters."


def handle_update(update: dict) -> tuple[int, str] | None:
    message = update.get("message")
    if not message:
        return None 

    chat_id = message["chat"]["id"]
    text = (message.get("text") or message.get("caption") or "").strip()

    if not text:
        return chat_id, NOT_TEXT
    if text.startswith(("/start", "/help")):
        return chat_id, WELCOME
    if len(text) > MAX_CONTENT_LENGTH:
        return chat_id, TOO_LONG

    is_link = text.startswith(("http://", "https://")) and " " not in text
    scan = Scan.objects.create(
        source=Scan.Source.TELEGRAM,
        input_type=Scan.InputType.URL if is_link else Scan.InputType.TEXT,
        raw_input=text,
        client_hash=hash_identifier(f"telegram:{chat_id}"),
        telegram_chat_id=chat_id,
    )
    transaction.on_commit(lambda: process_scan_task.delay(str(scan.id)))
    return chat_id, CHECKING