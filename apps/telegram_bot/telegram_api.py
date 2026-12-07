import requests
from django.conf import settings

API_URL = "https://api.telegram.org/bot{token}/{method}"
MAX_MESSAGE_LENGTH = 4000  

class TelegramError(Exception):
    pass

def _call(method: str, http_timeout: float = 10, **params):
    url = API_URL.format(token=settings.TELEGRAM_BOT_TOKEN, method=method)
    
    try:
        response = requests.post(url, json=params, timeout=http_timeout)
        data = response.json()
        
    except (requests.RequestException, ValueError):
        
        # we do not include the exception text: it contains the URL, and the URL contains the bot token
        raise TelegramError(f"{method}: network error") from None
    if not data.get("ok"):
        raise TelegramError(f"{method}: {data.get('description', 'unknown error')}")
    return data["result"]


def get_updates(offset: int | None, wait_seconds: int = 30) -> list[dict]:
    
    """Long polling: Telegram holds the request open until a message arrives or the wait ends."""
    return _call("getUpdates", http_timeout=wait_seconds + 5, offset=offset, timeout=wait_seconds)


def send_message(chat_id: int, text: str) -> None:
    _call("sendMessage", chat_id=chat_id, text=text[:MAX_MESSAGE_LENGTH])