import pytest

pytestmark = pytest.mark.django_db

def test_health_ok(client):
    response = client.get("/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "cache": "ok"}


def test_health_reports_broken_cache(client, monkeypatch):
    monkeypatch.setattr("apps.checks.views.cache.get", lambda key: None)

    response = client.get("/health/")

    assert response.status_code == 503
    assert response.json()["cache"] == "error"