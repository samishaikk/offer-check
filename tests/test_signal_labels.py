from pathlib import Path

from apps.telegram_bot.messages import SIGNAL_LABELS
from detection.rules import POINTS

APP_JS = Path(__file__).resolve().parent.parent / "apps" / "checks" / "static" / "checks" / "app.js"

def test_every_rule_code_has_a_telegram_label():
    assert set(POINTS) == set(SIGNAL_LABELS)

def test_every_rule_code_has_a_web_label():
    js = APP_JS.read_text(encoding="utf-8")
    missing = [code for code in POINTS if f"{code}:" not in js]
    assert missing == []