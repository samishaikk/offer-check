import pytest
from rest_framework.test import APIClient
from django.core.cache import cache
from detection.context import DomainInfo

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture(autouse=True)
def local_cache(settings):
    
    '''Tests use an in-memory cache, never Redis.'''
    
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    cache.clear()


@pytest.fixture(autouse=True)
def no_real_domain_lookups(monkeypatch):
    monkeypatch.setattr("apps.checks.services.lookup_domain", lambda domain: DomainInfo(domain, None, None))