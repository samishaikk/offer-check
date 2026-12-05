import json
from pathlib import Path
import pytest
from detection.engine import analyze
from scripts.evaluate_golden import load_companies

GOLDEN = Path(__file__).resolve().parent.parent / "data" / "golden_messages.json"
MESSAGES = json.loads(GOLDEN.read_text(encoding="utf-8"))
COMPANIES = load_companies()
KNOWN_MISSES: dict[str, str] = {
    "scam-01": "pasted without a sender line; only 'opening at HCL' + resume link, nothing structural",
    "scam-02": "assessment invite from a third-party platform; no fee or company claim",
    "scam-03": "internship selection email; the fee is only in the attached letter (scam-04)",
    "scam-05": "selection + WhatsApp group = 25, just under 30; date-style 'Today 23-11-2026' not matched",
    "scam-07": "webinar + WhatsApp community only (20); no selection claim or fee",
    "scam-08": "walk-in invite looks normal in text; no structural signals",
    "scam-09": "pasted without a sender line; impersonation only visible in the From header",
    "scam-10": "pasted without a sender line; impersonation only visible in the From header",
    "scam-13": "only a Gmail sender claiming TCS (+20); kept below threshold on purpose",
    "scam-17": "sender name 'JObs' doesn't name the company; company only in the subject",
    "scam-19": "sender name 'Connect'; company only in the subject",
}


def _params():
    for msg in MESSAGES:
        marks = []
        if msg["id"] in KNOWN_MISSES:
            marks.append(pytest.mark.xfail(reason=KNOWN_MISSES[msg["id"]], strict=True))
        yield pytest.param(msg, id=msg["id"], marks=marks)


@pytest.mark.parametrize("msg", list(_params()))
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