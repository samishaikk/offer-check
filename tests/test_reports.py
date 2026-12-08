import pytest
from rest_framework.throttling import ScopedRateThrottle
from apps.checks.models import Entity, Scan
from apps.checks.services import process_scan
from apps.reports.models import BlocklistEntry, Report

pytestmark = pytest.mark.django_db

REPORTS_URL = "/api/reports/"


def report(api_client, value="hrdesk@ybl", kind="upi", ip="10.0.0.1"):
    return api_client.post(
        REPORTS_URL,
        {"kind": kind, "value": value, "reason": "asked for a fee"},
        format="json",
        REMOTE_ADDR=ip,
    )

#  reporting 

def test_first_report_is_created_and_pending(api_client):
    response = report(api_client)

    assert response.status_code == 201
    entry = BlocklistEntry.objects.get(entity__value="hrdesk@ybl")
    assert entry.report_count == 1
    assert entry.status == BlocklistEntry.Status.PENDING


def test_same_person_reporting_twice_counts_once(api_client):
    report(api_client)
    response = report(api_client)

    assert response.status_code == 200
    assert response.json()["already_reported"] is True
    assert BlocklistEntry.objects.get().report_count == 1


def test_three_different_people_confirm_the_entry(api_client):
    for ip in ("10.0.0.1", "10.0.0.2", "10.0.0.3"):
        report(api_client, ip=ip)

    assert BlocklistEntry.objects.get().status == BlocklistEntry.Status.CONFIRMED


def test_rejected_entry_stays_rejected(api_client):
    report(api_client, ip="10.0.0.1")
    BlocklistEntry.objects.update(status=BlocklistEntry.Status.REJECTED)

    for ip in ("10.0.0.2", "10.0.0.3", "10.0.0.4"):
        report(api_client, ip=ip)

    assert BlocklistEntry.objects.get().status == BlocklistEntry.Status.REJECTED


def test_value_is_normalised(api_client):
    report(api_client, kind="phone", value="+91 98765 43210")
    assert Entity.objects.filter(kind="phone", value="+919876543210").exists()


def test_invalid_value_is_rejected(api_client):
    response = report(api_client, kind="upi", value="hello there")

    assert response.status_code == 400
    assert "value" in response.json()
    assert Report.objects.count() == 0


def test_urls_are_not_reportable(api_client):
    assert report(api_client, kind="url", value="https://tcs-careers.in/apply").status_code == 400


def test_reporter_ip_is_stored_hashed(api_client):
    report(api_client, ip="10.0.0.9")
    stored = Report.objects.get().reporter_hash
    assert stored != "10.0.0.9"
    assert len(stored) == 64


#  blocklist in scans 

def test_confirmed_entry_adds_signal_to_new_scans(api_client):
    for ip in ("10.0.0.1", "10.0.0.2", "10.0.0.3"):
        report(api_client, ip=ip)
    scan = Scan.objects.create(source="api", input_type="text", raw_input="Pay the fee to hrdesk@ybl")

    process_scan(scan.id)

    assert scan.signals.filter(code="BLOCKLISTED_ENTITY").exists()


def test_pending_entry_does_not_affect_scans(api_client):
    report(api_client)
    scan = Scan.objects.create(source="api", input_type="text", raw_input="Pay the fee to hrdesk@ybl")

    process_scan(scan.id)

    assert not scan.signals.filter(code="BLOCKLISTED_ENTITY").exists()


# rate limiting 

def test_reports_are_rate_limited(api_client, monkeypatch):
    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "reports", "2/hour")

    codes = [report(api_client, value=f"user{i}@ybl").status_code for i in range(3)]

    assert codes == [201, 201, 429]


def test_scans_are_rate_limited(api_client, monkeypatch):
    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "scans", "2/hour")

    codes = [
        api_client.post("/api/scans/", {"input_type": "text", "content": "hi"}, format="json").status_code
        for _ in range(3)
    ]

    assert codes == [202, 202, 429]