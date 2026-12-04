from dataclasses import dataclass
from .context import CompanyInfo, ScanContext
from .extractors import ExtractedEntity
from .rules import SignalHit, run_rules
from .scoring import ADVICE, total_score, verdict_for


@dataclass(frozen=True)
class ScanResult:
    score: int
    verdict: str
    advice: str
    signals: list[SignalHit]
    entities: list[ExtractedEntity]


def analyze(raw: str, known_companies: tuple[CompanyInfo, ...] = ()) -> ScanResult:
    ctx = ScanContext.from_raw(raw, known_companies)
    hits = run_rules(ctx)
    score = total_score(hits)
    verdict = verdict_for(score)
    return ScanResult(
        score=score,
        verdict=verdict,
        advice=ADVICE[verdict],
        signals=hits,
        entities=ctx.entities,
    )