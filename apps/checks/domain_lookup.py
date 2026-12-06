import logging
from datetime import datetime, timezone
import dns.exception
import dns.resolver
import requests
from django.core.cache import cache

from detection.context import DomainInfo

logger = logging.getLogger(__name__)

RDAP_URL = "https://rdap.org/domain/{}"
TIMEOUT_SECONDS = 3
CACHE_SECONDS_OK = 60 * 60 * 24 * 7  
CACHE_SECONDS_FAILED = 60 * 10  


def lookup_domain(domain: str) -> DomainInfo:
    
    '''Domain age (RDAP) and MX record (DNS), cached in Redis. Never raises.'''
    
    key = f"domain-info:{domain}"
    cached = cache.get(key)
    if cached is not None:
        age_days, has_mx = cached
        return DomainInfo(domain, age_days, has_mx)

    age_days = _domain_age_days(domain)
    has_mx = _has_mx_record(domain)

    complete = age_days is not None and has_mx is not None
    cache.set(key, (age_days, has_mx), CACHE_SECONDS_OK if complete else CACHE_SECONDS_FAILED)
    return DomainInfo(domain, age_days, has_mx)


def _domain_age_days(domain: str) -> int | None:
    try:
        response = requests.get(
            RDAP_URL.format(domain),
            timeout=TIMEOUT_SECONDS,
            headers={"Accept": "application/rdap+json"},
        )
        if response.status_code != 200:
            return None
        for event in response.json().get("events", []):
            if event.get("eventAction") == "registration":
                registered = datetime.fromisoformat(event["eventDate"].replace("Z", "+00:00"))
                return (datetime.now(timezone.utc) - registered).days
    except (requests.RequestException, ValueError, KeyError):
        logger.warning("rdap lookup failed for %s", domain)
    return None


def _has_mx_record(domain: str) -> bool | None:
    try:
        dns.resolver.resolve(domain, "MX", lifetime=TIMEOUT_SECONDS)
        return True
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
        return False
    except dns.exception.DNSException:
        logger.warning("mx lookup failed for %s", domain)
        return None