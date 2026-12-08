import pytest

from detection.engine import analyze
from detection.extractors import normalize_entity
from .companies import KNOWN

def codes(text, blocklist):
    return {s.code for s in analyze(text, KNOWN, blocklist_lookup=lambda pairs: blocklist & set(pairs)).signals}

def test_blocklisted_upi_fires():
    assert "BLOCKLISTED_ENTITY" in codes("Pay to hrdesk@ybl", {("upi", "hrdesk@ybl")})

def test_blocklisted_phone_matches_any_format():
    assert "BLOCKLISTED_ENTITY" in codes("Call 98765 43210", {("phone", "+919876543210")})

def test_unlisted_entity_is_fine():
    assert "BLOCKLISTED_ENTITY" not in codes("Pay to someone@ybl", {("upi", "hrdesk@ybl")})

def test_lookup_is_skipped_when_no_entities():
    called = []
    analyze("hello there", KNOWN, blocklist_lookup=lambda pairs: called.append(pairs) or set())
    assert called == []

@pytest.mark.parametrize(
    "kind, raw, expected",
    [
        ("upi", "HRdesk@YBL", "hrdesk@ybl"),
        ("phone", "+91 98765 43210", "+919876543210"),
        ("domain", "https://tcs-careers.in/apply", "tcs-careers.in"),
        ("email", "HR.Team@Gmail.com", "hr.team@gmail.com"),
        ("upi", "hello there", None),
        ("phone", "12345", None),
    ],
)
def test_normalize_entity(kind, raw, expected):
    assert normalize_entity(kind, raw) == expected