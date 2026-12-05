import json
from pathlib import Path
import pytest
from detection.engine import analyze
from scripts.evaluate_golden import load_companies

GOLDEN = Path(__file__).resolve().parent.parent / "data" / "golden_messages.json"
MESSAGES = json.loads(GOLDEN.read_text(encoding="utf-8"))
COMPANIES = load_companies()
KNOWN_MISSES: dict[str, str] = {}


def _params():
    for msg in MESSAGES:
        marks = []
        if msg["id"] in KNOWN_MISSES:
            marks.append(pytest.mark.xfail(reason=KNOWN_MISSES[msg["id"]], strict=True))
        yield pytest.param(msg, id=msg["id"], marks=marks)


@pytest.mark.parametrize("msg", _params())
def test_golden_message(msg):
    result = analyze(msg["text"], COMPANIES)
    if msg["label"] == "scam":
        assert result.verdict != "low", f"missed scam (score {result.score})"
    else:
        assert result.verdict == "low", f"false alarm (score {result.score}): {[s.code for s in result.signals]}"


def test_golden_set_has_both_labels():
    labels = {m["label"] for m in MESSAGES}
    assert labels == {"scam", "genuine"}


def test_golden_ids_are_unique():
    ids = [m["id"] for m in MESSAGES]
    assert len(ids) == len(set(ids))