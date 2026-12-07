import logging
import time

from django.core.management.base import BaseCommand
from apps.telegram_bot.handlers import handle_update
from apps.telegram_bot.telegram_api import TelegramError, get_updates, send_message

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Run the Telegram bot using long polling."

    def handle(self, *args, **options):
        self.stdout.write("Bot is running. Press Ctrl+C to stop.")
        offset = None
        while True:
            try:
                updates = get_updates(offset)
            except TelegramError as exc:
                logger.warning("%s, retrying in 5 s", exc)
                time.sleep(5)
                continue

            for update in updates:
                offset = update["update_id"] + 1  
                try:
                    reply = handle_update(update)
                    if reply:
                        send_message(*reply)
                except Exception:
                    logger.exception("failed to handle update %s", update.get("update_id"))