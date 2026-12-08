from django.db import transaction
from django.utils import timezone
from django.db.models import Q

from detection.context import CompanyInfo
from detection.engine import analyze
from apps.reports.models import BlocklistEntry

from .models import Entity, KnownCompany, Scan, Signal
from .domain_lookup import lookup_domain    

import logging
import time
logger = logging.getLogger(__name__)

MAX_ENTITY_LENGTH = 255  


def known_companies() -> tuple[CompanyInfo, ...]:
    return tuple(
        CompanyInfo(c.name, tuple(c.aliases), tuple(c.official_domains))
        for c in KnownCompany.objects.all()
    )

def confirmed_blocklist(pairs: list[tuple[str, str]]) -> set[tuple[str, str]]:
    query = Q()
    for kind, value in pairs:
        query |= Q(entity__kind=kind, entity__value=value)
    return set(
        BlocklistEntry.objects.filter(query, status=BlocklistEntry.Status.CONFIRMED).values_list("entity__kind", "entity__value")
    )

def process_scan(scan_id) -> None:
    claimed = Scan.objects.filter(id=scan_id, status=Scan.Status.PENDING).update(
        status=Scan.Status.PROCESSING
    )
    if not claimed:
        return  
    
    started = time.perf_counter()
    scan = Scan.objects.get(id=scan_id)
    result = analyze(
        scan.raw_input,
        known_companies(),
        domain_lookup=lookup_domain,
        blocklist_lookup=confirmed_blocklist,
    )

    with transaction.atomic():
        Signal.objects.bulk_create(
            Signal(scan=scan, code=h.code, points=h.points, evidence=h.evidence)
            for h in result.signals
        )
        entities = [
            Entity.objects.get_or_create(kind=e.kind.value, value=e.value)[0]
            for e in result.entities
            if len(e.value) <= MAX_ENTITY_LENGTH
        ]
        scan.entities.set(entities)
        scan.score = result.score
        scan.verdict = result.verdict
        scan.status = Scan.Status.DONE
        scan.completed_at = timezone.now()
        scan.save(update_fields=["score", "verdict", "status", "completed_at"])
    
    logger.info(
        "scan %s done: score=%s verdict=%s signals=%d in %.0f ms",
        scan.id, result.score, result.verdict, len(result.signals),
        (time.perf_counter() - started) * 1000,
    )

def mark_failed(scan_id, message: str = "processing failed") -> None:
    Scan.objects.filter(id=scan_id).update(
        status=Scan.Status.FAILED,
        error=message,
        completed_at=timezone.now(),
    )