import pytest

from detection.context import DomainInfo
from detection.engine import analyze, registrable_domain
from .companies import KNOWN


def fake_lookup(table):
    asked = []

    def lookup(domain):
        asked.append(domain)
        age, mx = table.get(domain, (None, None))
        return DomainInfo(domain, age, mx)

    lookup.asked = asked
    return lookup


def codes(text, lookup):
    return {s.code for s in analyze(text, KNOWN, domain_lookup=lookup).signals}


def test_new_domain_fires_for_young_domain():
    assert "NEW_DOMAIN" in codes("Apply at hr-jobs-portal.in", fake_lookup({"hr-jobs-portal.in": (12, True)}))


def test_old_domain_is_fine():
    assert "NEW_DOMAIN" not in codes("Apply at oldcompany.com", fake_lookup({"oldcompany.com": (4000, True)}))


def test_no_mx_fires_when_domain_cannot_receive_mail():
    assert "NO_MX_RECORD" in codes("Mail hr@quickhire-jobs.in", fake_lookup({"quickhire-jobs.in": (400, False)}))


def test_unknown_results_are_ignored():
    
    # lookup failed or timed out: no signal either way
    
    assert codes("Apply at somesite.in", fake_lookup({})) == set()


def test_free_email_and_official_domains_are_not_looked_up():
    lookup = fake_lookup({})
    analyze("From: a@gmail.com, careers at https://www.tcs.com/careers", KNOWN, domain_lookup=lookup)
    assert lookup.asked == []


def test_at_most_three_domains_are_looked_up():
    lookup = fake_lookup({})
    analyze("a1.in b2.in c3.in d4.in e5.in", KNOWN, domain_lookup=lookup)
    assert len(lookup.asked) == 3


def test_no_lookup_function_means_no_network_signals():
    result = analyze("Apply at hr-jobs-portal.in", KNOWN)
    assert {s.code for s in result.signals} == set()


@pytest.mark.parametrize(
    "domain, expected",
    [
        ("careers.tcs-jobs.in", "tcs-jobs.in"),
        ("mail.infosys-jobs.co.in", "infosys-jobs.co.in"),
        ("example.com", "example.com"),
    ],
)
def test_registrable_domain(domain, expected):
    assert registrable_domain(domain) == expected