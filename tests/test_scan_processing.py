import pytest
from apps.checks.models import Entity, KnownCompany, Scan
from apps.checks.services import process_scan
from apps.checks.tasks import process_scan_task
from detection.context import DomainInfo

pytestmark = pytest.mark.django_db

SCAM = "From: TCS Interview <noreply@connect.in> Pay Rs 2500 registration fee to hrdesk@ybl within 24 hours"


@pytest.fixture
def tcs():
    return KnownCompany.objects.create(name="TCS", aliases=["tcs"], official_domains=["tcs.com"])


def make_scan(text):
    return Scan.objects.create(source="api", input_type="text", raw_input=text)


def test_process_scan_stores_the_result(tcs):
    scan = make_scan(SCAM)

    process_scan(scan.id)

    scan.refresh_from_db()
    assert scan.status == Scan.Status.DONE
    assert scan.score == 85
    assert scan.verdict == Scan.Verdict.HIGH_RISK
    assert scan.completed_at is not None
    assert set(scan.signals.values_list("code", flat=True)) == {
        "FEE_REQUEST", "URGENCY", "UPI_ID_PRESENT", "SENDER_NAME_IMPERSONATION",
    }
    assert scan.entities.filter(kind="upi", value="hrdesk@ybl").exists()


def test_processing_twice_does_not_duplicate_signals(tcs):
    scan = make_scan(SCAM)
    process_scan(scan.id)
    process_scan(scan.id)

    assert scan.signals.count() == 4


def test_same_upi_in_two_scans_is_stored_once():
    first = make_scan("Pay to hrdesk@ybl")
    second = make_scan("Send the fee to hrdesk@ybl")
    process_scan(first.id)
    process_scan(second.id)

    upi = Entity.objects.get(kind="upi", value="hrdesk@ybl")
    assert upi.scans.count() == 2


def test_task_marks_scan_failed_when_engine_crashes(monkeypatch):
    scan = make_scan("anything")

    def boom(*args, **kwargs):
        raise RuntimeError("engine crashed")

    monkeypatch.setattr("apps.checks.services.analyze", boom)

    with pytest.raises(RuntimeError):
        process_scan_task(str(scan.id))

    scan.refresh_from_db()
    assert scan.status == Scan.Status.FAILED


def test_create_endpoint_queues_task_after_commit(api_client, monkeypatch, django_capture_on_commit_callbacks):
    queued = []
    monkeypatch.setattr("apps.checks.views.process_scan_task.delay", lambda scan_id: queued.append(scan_id))

    with django_capture_on_commit_callbacks(execute=True):
        response = api_client.post("/api/scans/", {"input_type": "text", "content": "hello"}, format="json")

    assert queued == [response.json()["id"]]


def test_detail_shows_advice_once_done(api_client, tcs):
    scan = make_scan(SCAM)
    process_scan(scan.id)
    body = api_client.get(f"/api/scans/{scan.id}/").json()

    assert body["status"] == "done"
    assert "1930" in body["advice"]
    
def test_young_domain_adds_signal(monkeypatch):
    monkeypatch.setattr(
        "apps.checks.services.lookup_domain",
        lambda domain: DomainInfo(domain, 5, True),
    )
    scan = make_scan("Apply now at hr-portal-jobs.in")
    process_scan(scan.id)
    assert scan.signals.filter(code="NEW_DOMAIN").exists()