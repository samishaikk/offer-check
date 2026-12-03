from apps.checks.models import Entity
from detection.extractors import Kind

def test_detection_kinds_match_entity_kinds():
    assert {k.value for k in Kind} == set(Entity.Kind.values)