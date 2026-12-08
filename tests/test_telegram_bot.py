import pytest
import requests

from apps.checks.models import Scan
from apps.checks.tasks import process_scan_task
from apps.telegram_bot import telegram_api
from apps.telegram_bot.handlers import TOO_LONG, TOO_MANY, handle_update
from apps.telegram_bot.messages import CHECKING, NOT_TEXT, WELCOME, format_result
from apps.telegram_bot.tasks import send_telegram_result

pytestmark = pytest.mark.django_db

CHAT_ID = 555000111


def update_with(text=None, caption=None):
    message = {"chat": {"id": CHAT_ID}}
    if text is not None:
        message["text"] = text
    if caption is not None:
        message["caption"] = caption
    return {"update_id": 1, "message": message}


@pytest.fixture
def queued(monkeypatch):
    """Record scans sent to Celery instead of using Redis."""
    calls = []
    monkeypatch.setattr("apps.telegram_bot.handlers.process_scan_task.delay", lambda scan_id: calls.append(scan_id))
    return calls


#  handle_update 

def test_start_command_gets_welcome():
    assert handle_update(update_with("/start")) == (CHAT_ID, WELCOME)
    assert Scan.objects.count() == 0

def test_photo_without_caption_gets_hint():
    assert handle_update(update_with()) == (CHAT_ID, NOT_TEXT)

def test_non_message_updates_are_ignored():
    assert handle_update({"update_id": 2, "edited_message": {}}) is None

def test_too_long_message_is_rejected():
    assert handle_update(update_with("a" * 5001)) == (CHAT_ID, TOO_LONG)
    assert Scan.objects.count() == 0


def test_message_creates_telegram_scan_and_queues_it(queued, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        chat_id, reply = handle_update(update_with("Pay Rs 2500 registration fee"))

    scan = Scan.objects.get()
    assert reply == CHECKING
    assert scan.source == Scan.Source.TELEGRAM
    assert scan.telegram_chat_id == CHAT_ID
    assert str(CHAT_ID) not in scan.client_hash
    assert queued == [str(scan.id)]


def test_link_is_stored_as_url(queued):
    handle_update(update_with("https://tcs-careers.in/apply"))
    assert Scan.objects.get().input_type == Scan.InputType.URL


def test_caption_is_checked(queued):
    handle_update(update_with(caption="Pay registration fee now"))
    assert Scan.objects.get().raw_input == "Pay registration fee now"


# replies 

def test_format_result_lists_signals():
    scan = Scan.objects.create(
        source="telegram", input_type="text", raw_input="x",
        status=Scan.Status.DONE, score=45, verdict=Scan.Verdict.SUSPICIOUS,
    )
    scan.signals.create(code="FEE_REQUEST", points=35, evidence="registration fee")
    text = format_result(scan)
    assert "🟠 Suspicious (45/100)" in text
    assert "Asks you to pay (+35): registration fee" in text


def test_send_result_sends_then_forgets_chat_id(monkeypatch):
    scan = Scan.objects.create(
        source="telegram", input_type="text", raw_input="x", telegram_chat_id=CHAT_ID,
        status=Scan.Status.DONE, score=0, verdict=Scan.Verdict.LOW,
    )
    sent = []
    monkeypatch.setattr("apps.telegram_bot.tasks.send_message", lambda chat_id, text: sent.append(chat_id))

    send_telegram_result(str(scan.id))
    scan.refresh_from_db()
    assert sent == [CHAT_ID]
    assert scan.telegram_chat_id is None


def test_send_result_waits_for_unfinished_scan(monkeypatch):
    scan = Scan.objects.create(source="telegram", input_type="text", raw_input="x", telegram_chat_id=CHAT_ID)
    sent = []
    monkeypatch.setattr("apps.telegram_bot.tasks.send_message", lambda chat_id, text: sent.append(chat_id))

    send_telegram_result(str(scan.id))

    assert sent == []

def test_finished_telegram_scan_triggers_reply(monkeypatch):
    scan = Scan.objects.create(
        source="telegram", input_type="text", raw_input="Pay registration fee", telegram_chat_id=CHAT_ID
    )
    replies = []
    monkeypatch.setattr("apps.telegram_bot.receivers.send_telegram_result.delay", lambda scan_id: replies.append(scan_id))

    process_scan_task(str(scan.id))

    assert replies == [str(scan.id)]


def test_web_scan_does_not_trigger_reply(monkeypatch):
    scan = Scan.objects.create(source="web", input_type="text", raw_input="hello")
    replies = []
    monkeypatch.setattr("apps.telegram_bot.receivers.send_telegram_result.delay", lambda scan_id: replies.append(scan_id))

    process_scan_task(str(scan.id))

    assert replies == []


# API client 

def test_network_error_never_leaks_token(settings, monkeypatch):
    settings.TELEGRAM_BOT_TOKEN = "123:SECRET"

    def fail(url, **kwargs):
        raise requests.ConnectionError(f"could not reach {url}")

    monkeypatch.setattr(telegram_api.requests, "post", fail)

    with pytest.raises(telegram_api.TelegramError) as error:
        telegram_api.send_message(1, "hi")

    assert "SECRET" not in str(error.value)
    
def test_telegram_flood_is_limited(queued, monkeypatch):
    monkeypatch.setattr("apps.telegram_bot.handlers.TELEGRAM_SCANS_PER_HOUR", 2)

    replies = [handle_update(update_with(f"message {i}"))[1] for i in range(3)]

    assert replies[-1] == TOO_MANY
    assert Scan.objects.count() == 2