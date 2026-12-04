from collections.abc import Iterable
from .rules import SignalHit

LOW = "low"
SUSPICIOUS = "suspicious"
HIGH_RISK = "high_risk"
SUSPICIOUS_FROM = 30
HIGH_RISK_FROM = 60

ADVICE = {
    LOW: (
        "No common scam signs found. Still check the job on the company's official "
        "careers page before sharing any documents."
    ),
    SUSPICIOUS: (
        "Some warning signs found. Do not pay anything or share documents until you "
        "verify the offer through the company's official website."
    ),
    HIGH_RISK: (
        "Strong scam signs found. Do not pay or share Aadhaar, PAN, bank details or OTPs. "
        "Report it at cybercrime.gov.in or call 1930."
    ),
}


def total_score(hits: Iterable[SignalHit]) -> int:
    return max(0, min(100, sum(h.points for h in hits)))


def verdict_for(score: int) -> str:
    if score >= HIGH_RISK_FROM:
        return HIGH_RISK
    if score >= SUSPICIOUS_FROM:
        return SUSPICIOUS
    return LOW