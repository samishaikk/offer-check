from datetime import timedelta

import pytest
from django.utils import timezone

from apps.checks.models import Scan
from apps.checks.tasks import purge_old_messages

pytestmark = pytest.mark.django_db


def make_scan(days_old, **fields):
    scan = Scan.objects.create(source="api", input_type="text", raw_input="secret message", **fields)
    Scan.objects.filter(id=scan.id).update(created_at=timezone.now() - timedelta(days=days_old))
    return scan


def test_old_messages_are_wiped_but_results_kept():
    old = make_scan(31, score=85, verdict="high_risk", status="done")
    old.signals.create(code="FEE_REQUEST", points=35, evidence="fee")

    wiped = purge_old_messages()

    old.refresh_from_db()
    assert wiped == 1
    assert old.raw_input == ""
    assert old.score == 85
    assert old.signals.count() == 1


def test_recent_messages_are_kept():
    recent = make_scan(5)

    purge_old_messages()

    recent.refresh_from_db()
    assert recent.raw_input == "secret message"


def test_stale_telegram_chat_ids_are_cleared():
    stale = make_scan(2, telegram_chat_id=555)

    purge_old_messages()

    stale.refresh_from_db()
    assert stale.telegram_chat_id is None