import pytest

from detection.engine import analyze
from detection.rules import SignalHit
from detection.scoring import ADVICE, HIGH_RISK, LOW, SUSPICIOUS, total_score, verdict_for
from .companies import KNOWN


@pytest.mark.parametrize(
    "score, verdict",
    [(0, LOW), (29, LOW), (30, SUSPICIOUS), (59, SUSPICIOUS), (60, HIGH_RISK), (100, HIGH_RISK)],
)
def test_band_edges(score, verdict):
    assert verdict_for(score) == verdict


def test_score_is_clamped_between_0_and_100():
    assert total_score([SignalHit("A", 80, ""), SignalHit("B", 80, "")]) == 100
    assert total_score([SignalHit("OFFICIAL_DOMAIN_MATCH", -20, "")]) == 0


def test_full_scam_is_high_risk():
    result = analyze(
        "Congratulations! You are selected for TCS, no interview. Pay Rs 2500 registration fee "
        "to hrdesk@ybl within 24 hours. Mail tcs.hr.recruit@gmail.com",
        KNOWN,
    )
    assert result.verdict == HIGH_RISK
    assert result.score == 90  
    assert result.advice == ADVICE[HIGH_RISK]


def test_real_offer_from_official_domain_is_low():
    result = analyze(
        "From: talent.acquisition@tcs.com. Dear Candidate, thank you for attending the interview. "
        "Please find your offer letter attached. TCS does not charge any fee at any stage.",
        KNOWN,
    )
    assert result.verdict == LOW
    assert result.score == 0


def test_result_lists_entities_found():
    result = analyze("Pay to hrdesk@ybl", KNOWN)
    assert [e.value for e in result.entities] == ["hrdesk@ybl"]