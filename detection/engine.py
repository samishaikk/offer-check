from collections.abc import Callable
from dataclasses import dataclass, replace
from .context import CompanyInfo, DomainInfo, ScanContext
from .extractors import ExtractedEntity, Kind
from .rules import (
    FREE_EMAIL_DOMAINS,
    MULTI_PART_SUFFIXES,
    SignalHit,
    _is_hiring_platform,
    _is_official,
    run_rules,
)
from .scoring import ADVICE, total_score, verdict_for

DomainLookup = Callable[[str], DomainInfo]
BlocklistLookup = Callable[[list[tuple[str, str]]], set[tuple[str, str]]]
MAX_DOMAIN_LOOKUPS = 3


@dataclass(frozen=True)
class ScanResult:
    score: int
    verdict: str
    advice: str
    signals: list[SignalHit]
    entities: list[ExtractedEntity]


def registrable_domain(domain: str) -> str:
    
    labels = domain.split(".")
    keep = 3 if domain.endswith(MULTI_PART_SUFFIXES) else 2
    return ".".join(labels[-keep:])


def domains_to_check(ctx: ScanContext) -> list[str]:
    
    '''Unknown domains worth a network lookup: skip free email, hiring platforms and official domains.'''
    
    found: list[str] = []
    for entity in ctx.entities:
        if entity.kind != Kind.DOMAIN:
            continue
        domain = registrable_domain(entity.value)
        if domain in found or domain in FREE_EMAIL_DOMAINS or _is_hiring_platform(domain):
            continue
        if any(_is_official(domain, c) for c in ctx.known_companies):
            continue
        found.append(domain)
    return found[:MAX_DOMAIN_LOOKUPS]


def analyze(
    raw: str,
    known_companies: tuple[CompanyInfo, ...] = (),
    domain_lookup: DomainLookup | None = None,
    blocklist_lookup: BlocklistLookup | None = None,
) -> ScanResult:
    
    ctx = ScanContext.from_raw(raw, known_companies)
    if domain_lookup is not None:
        ctx = replace(ctx, domain_info=tuple(domain_lookup(d) for d in domains_to_check(ctx)))
        
    if blocklist_lookup is not None and ctx.entities:
        pairs = [(e.kind.value, e.value) for e in ctx.entities]
        ctx = replace(ctx, blocklisted=frozenset(blocklist_lookup(pairs)))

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