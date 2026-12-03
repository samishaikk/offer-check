import pytest
from django.db import IntegrityError
from django.utils import timezone

from apps.checks.models import Entity, ModelVersion, Scan, Signal
from apps.reports.models import Report

pytestmark = pytest.mark.django_db

@pytest.fixture
def scan():
    return Scan.objects.create(source="web", input_type="text", raw_input="test")

def test_same_signal_code_twice_on_one_scan_is_rejected(scan):
    Signal.objects.create(scan=scan, code="FEE_REQUEST", points=35, evidence="a")
    with pytest.raises(IntegrityError):
        Signal.objects.create(scan=scan, code="FEE_REQUEST", points=35, evidence="b")

def test_score_above_100_is_rejected(scan):
    scan.score = 150
    with pytest.raises(IntegrityError):
        scan.save()

def test_only_one_model_version_can_be_active():
    ModelVersion.objects.create(version="v1", file_path="a", is_active=True, trained_at=timezone.now())
    with pytest.raises(IntegrityError):
        ModelVersion.objects.create(version="v2", file_path="b", is_active=True, trained_at=timezone.now())

def test_same_reporter_cannot_report_entity_twice():
    entity = Entity.objects.create(kind="upi", value="scamhr@ybl")
    Report.objects.create(entity=entity, reporter_hash="abc")
    with pytest.raises(IntegrityError):
        Report.objects.create(entity=entity, reporter_hash="abc")