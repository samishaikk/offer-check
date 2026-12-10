from rest_framework.test import APIRequestFactory

from apps.checks.utils import client_ip

def make_request():
    return APIRequestFactory().post(
        "/api/scans/",
        HTTP_X_FORWARDED_FOR="6.6.6.6, 203.0.113.9",  
        REMOTE_ADDR="172.18.0.5",                      
    )

def test_behind_one_proxy_uses_the_hop_the_proxy_added(settings):
    settings.REST_FRAMEWORK = {**settings.REST_FRAMEWORK, "NUM_PROXIES": 1}

    assert client_ip(make_request()) == "203.0.113.9"

def test_without_proxy_forwarded_for_is_ignored(settings):
    settings.REST_FRAMEWORK = {**settings.REST_FRAMEWORK, "NUM_PROXIES": 0}

    assert client_ip(make_request()) == "172.18.0.5"