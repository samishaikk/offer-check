import pytest
from apps.checks.models import Scan

pytestmark = pytest.mark.django_db

def test_home_page_loads_with_form_and_csrf(client):
    response = client.get("/")

    assert response.status_code == 200
    html = response.content.decode()
    assert 'id="scan-form"' in html
    assert 'name="csrf-token"' in html
    assert "checks/app.js" in html

def test_scan_from_web_page_is_marked_web(api_client):
    response = api_client.post(
        "/api/scans/",
        {"input_type": "text", "content": "hello"},
        format="json",
        HTTP_X_CLIENT="web",
    )
    assert Scan.objects.get(id=response.json()["id"]).source == Scan.Source.WEB

def test_scan_without_header_is_marked_api(api_client):
    response = api_client.post("/api/scans/", {"input_type": "text", "content": "hello"}, format="json")
    assert Scan.objects.get(id=response.json()["id"]).source == Scan.Source.API