import re
from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import urlsplit
from .normalize import normalize_text


class Kind(StrEnum):
    UPI = "upi"
    PHONE = "phone"
    EMAIL = "email"
    DOMAIN = "domain"
    URL = "url"


@dataclass(frozen=True)
class ExtractedEntity:
    kind: Kind
    value: str  
    raw: str 


EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
UPI_RE = re.compile(r"(?<![\w.\-])[A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,63}(?!\.?[A-Za-z0-9])")
PHONE_RE = re.compile(r"(?<![\d+])(?:\+?91[\s-]?|0)?([6-9]\d{4})[\s-]?(\d{5})(?!\d)")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
BARE_DOMAIN_RE = re.compile(
    r"(?<![\w@.-])((?:[a-z0-9-]+\.)+(?:com|in|org|net|info|xyz|online|site|top|live|biz|io|co|app|work|jobs))(?![\w-])",
    re.IGNORECASE,
)
AMOUNT_RE = re.compile(r"(?:₹|\brs\.?|\binr)\s*(\d[\d,]*(?:\.\d{1,2})?)", re.IGNORECASE)

TRAILING_PUNCT = ".,;:!?)]}'\""


def _clean_domain(host: str) -> str:
    host = host.lower().strip(".")
    return host[4:] if host.startswith("www.") else host


def extract_entities(text: str) -> list[ExtractedEntity]:
    found: dict[tuple[Kind, str], ExtractedEntity] = {}

    def add(kind: Kind, value: str, raw: str) -> None:
        found.setdefault((kind, value), ExtractedEntity(kind, value, raw))

    for m in URL_RE.finditer(text):
        raw = m.group().rstrip(TRAILING_PUNCT)
        full = raw if raw.lower().startswith("http") else f"http://{raw}"
        host = urlsplit(full).hostname
        add(Kind.URL, full.lower(), raw)
        if host:
            add(Kind.DOMAIN, _clean_domain(host), raw)
            
    for m in EMAIL_RE.finditer(text):
        raw = m.group()
        add(Kind.EMAIL, raw.lower(), raw)
        add(Kind.DOMAIN, _clean_domain(raw.split("@", 1)[1]), raw)
        
    for m in UPI_RE.finditer(text):
        add(Kind.UPI, m.group().lower(), m.group())

    for m in PHONE_RE.finditer(text):
        add(Kind.PHONE, f"+91{m.group(1)}{m.group(2)}", m.group())

    for m in BARE_DOMAIN_RE.finditer(text):
        add(Kind.DOMAIN, _clean_domain(m.group(1)), m.group(1))

    return list(found.values())

def extract_amounts(text: str) -> list[int]:
    return [int(float(m.group(1).replace(",", ""))) for m in AMOUNT_RE.finditer(text)]

def normalize_entity(kind: str, raw: str) -> str | None:
    for entity in extract_entities(normalize_text(raw)):
        if entity.kind == kind:
            return entity.value
    return None