from datetime import datetime, timedelta, timezone
import dns.exception
import dns.resolver
import pytest
import requests

from apps.checks import domain_lookup

class FakeResponse:
    def __init__(self, status_code, data=None):
        self.status_code = status_code
        self._data = data or {}

    def json(self):
        return self._data

def registered_days_ago(days):
    when = datetime.now(timezone.utc) - timedelta(days=days)
    return {"events": [{"eventAction": "registration", "eventDate": when.isoformat().replace("+00:00", "Z")}]}


@pytest.fixture
def network(monkeypatch):
    
    """Fake RDAP and DNS. Tests change `state` to simulate answers and failures."""
    
    calls = {"rdap": 0, "mx": 0}
    state = {"rdap": FakeResponse(200, registered_days_ago(10)), "mx": "found"}

    def fake_get(url, **kwargs):
        calls["rdap"] += 1
        if isinstance(state["rdap"], Exception):
            raise state["rdap"]
        return state["rdap"]

    def fake_resolve(domain, record_type, lifetime):
        calls["mx"] += 1
        if state["mx"] == "found":
            return ["mx.example.com"]
        raise state["mx"]

    monkeypatch.setattr(domain_lookup.requests, "get", fake_get)
    monkeypatch.setattr(domain_lookup.dns.resolver, "resolve", fake_resolve)
    return calls, state


def test_reads_domain_age_and_mx(network):
    info = domain_lookup.lookup_domain("new-jobs.in")
    assert info.age_days == 10
    assert info.has_mx is True


def test_second_lookup_comes_from_cache(network):
    calls, _ = network
    domain_lookup.lookup_domain("new-jobs.in")
    domain_lookup.lookup_domain("new-jobs.in")
    assert calls == {"rdap": 1, "mx": 1}


def test_missing_mx_record_is_false(network):
    _, state = network
    state["mx"] = dns.resolver.NoAnswer()
    assert domain_lookup.lookup_domain("no-mail.in").has_mx is False


def test_timeouts_mean_unknown_not_crash(network):
    _, state = network
    state["rdap"] = requests.Timeout()
    state["mx"] = dns.exception.Timeout()

    info = domain_lookup.lookup_domain("slow.in")
    assert info.age_days is None
    assert info.has_mx is None