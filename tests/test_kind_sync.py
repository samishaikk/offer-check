from apps.checks.models import Entity
from detection.extractors import Kind
from apps.checks.models import Scan
from detection.scoring import HIGH_RISK, LOW, SUSPICIOUS

def test_detection_kinds_match_entity_kinds():
    assert {k.value for k in Kind} == set(Entity.Kind.values)

def test_detection_verdicts_match_scan_verdicts():
    assert {LOW, SUSPICIOUS, HIGH_RISK} == set(Scan.Verdict.values)
    
