from django.db import IntegrityError, transaction
from django.db.models import F
from apps.checks.models import Entity

from .models import BlocklistEntry, Report

REPORTS_TO_CONFIRM = 3


@transaction.atomic
def submit_report(kind: str, value: str, reason: str, reporter_hash: str) -> tuple[bool, BlocklistEntry]:
    entity, _ = Entity.objects.get_or_create(kind=kind, value=value)
    entry, _ = BlocklistEntry.objects.get_or_create(entity=entity)

    try:
        with transaction.atomic():  # a duplicate must not break the outer transaction
            Report.objects.create(entity=entity, reporter_hash=reporter_hash, reason=reason)
    except IntegrityError:
        return False, entry 

    BlocklistEntry.objects.filter(pk=entry.pk).update(report_count=F("report_count") + 1)
    BlocklistEntry.objects.filter(
        pk=entry.pk,
        status=BlocklistEntry.Status.PENDING,
        report_count__gte=REPORTS_TO_CONFIRM,
    ).update(status=BlocklistEntry.Status.CONFIRMED)

    entry.refresh_from_db()
    return True, entry