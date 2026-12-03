import uuid
import pytest
from apps.checks.models import Scan

pytestmark = pytest.mark.django_db
SCANS_URL = "/api/scans/"
VALID_TEXT = "Congratulations! You are selected. Pay Rs 2500 registration fee to hrdesk@ybl"


# POST /api/scans/ 

def test_create_scan_returns_202_with_status_url(api_client):
    response = api_client.post(SCANS_URL, {"input_type": "text", "content": VALID_TEXT}, format="json")

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "pending"
    assert body["status_url"].endswith(f"/api/scans/{body['id']}/")


def test_create_scan_saves_row_with_hashed_client(api_client):
    response = api_client.post(SCANS_URL, {"input_type": "text", "content": VALID_TEXT}, format="json")

    scan = Scan.objects.get(id=response.json()["id"])
    assert scan.source == Scan.Source.API
    assert scan.raw_input == VALID_TEXT
    assert len(scan.client_hash) == 64
    assert scan.client_hash != "127.0.0.1"


@pytest.mark.parametrize(
    "payload, bad_field",
    [
        ({"input_type": "text", "content": ""}, "content"),
        ({"input_type": "text", "content": "   "}, "content"),
        ({"input_type": "pdf", "content": "hello"}, "input_type"),
        ({"input_type": "url", "content": "not a link"}, "content"),
        ({"input_type": "email", "content": "no sender here"}, "content"),
        ({"content": "hello"}, "input_type"),
        ({"input_type": "text", "content": "a" * 5001}, "content"),
    ],
    ids=["empty", "only-spaces", "unknown-type", "bad-url", "email-no-sender", "missing-type", "too-long"],
)
def test_create_scan_rejects_bad_input(api_client, payload, bad_field):
    response = api_client.post(SCANS_URL, payload, format="json")

    assert response.status_code == 400
    assert bad_field in response.json()
    assert Scan.objects.count() == 0


# GET /api/scans/{id}/ 

def test_get_scan_never_returns_message_text(api_client):
    scan = Scan.objects.create(source="api", input_type="text", raw_input="secret message")

    response = api_client.get(f"{SCANS_URL}{scan.id}/")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "pending"
    assert body["signals"] == []
    assert "raw_input" not in body
    assert "secret message" not in response.content.decode()


def test_get_scan_includes_signals(api_client):
    scan = Scan.objects.create(source="api", input_type="text", raw_input="x")
    scan.signals.create(code="FEE_REQUEST", points=35, evidence="Rs 2500 fee")

    body = api_client.get(f"{SCANS_URL}{scan.id}/").json()

    assert body["signals"] == [{"code": "FEE_REQUEST", "points": 35, "evidence": "Rs 2500 fee"}]


def test_get_unknown_scan_returns_404(api_client):
    response = api_client.get(f"{SCANS_URL}{uuid.uuid4()}/")
    assert response.status_code == 404


def test_get_non_uuid_returns_404(api_client):
    response = api_client.get(f"{SCANS_URL}abc/")
    assert response.status_code == 404


def test_signals_load_in_fixed_number_of_queries(api_client, django_assert_num_queries):
    scan = Scan.objects.create(source="api", input_type="text", raw_input="x")
    for i in range(5):
        scan.signals.create(code=f"RULE_{i}", points=10, evidence="e")

    with django_assert_num_queries(2):
        api_client.get(f"{SCANS_URL}{scan.id}/")