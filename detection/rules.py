import re
from collections.abc import Callable
from dataclasses import dataclass

from .context import CompanyInfo, ScanContext
from .extractors import Kind

POINTS = {
    "FEE_REQUEST": 35,
    "TASK_EARNING": 30,
    "NO_INTERVIEW": 15,
    "UNREALISTIC_PAY": 15,
    "PERSONAL_DOCS_EARLY": 15,
    "URGENCY": 10,
    "UPI_ID_PRESENT": 10,
    "CHAT_REDIRECT": 10,
    "LOOKALIKE_DOMAIN": 30,
    "FREE_EMAIL_CLAIMS_COMPANY": 20,
    "OFFICIAL_DOMAIN_MATCH": -20,
    "SENDER_NAME_IMPERSONATION": 30,
    "NEW_DOMAIN": 15,
    "NO_MX_RECORD": 10,
    "BLOCKLISTED_ENTITY": 40,
    "FAKE_DOCUMENTS": 40,
    "PROXY_INTERVIEW": 40,
    "MONEY_MULE": 40,
}


@dataclass(frozen=True)
class SignalHit:
    code: str
    points: int
    evidence: str


def _hit(code: str, evidence: str) -> SignalHit:
    return SignalHit(code=code, points=POINTS[code], evidence=evidence[:300])


def _around(text: str, start: int, end: int, pad: int = 30) -> str:
    left = text.rfind(" ", 0, max(0, start - pad)) + 1
    right = text.find(" ", min(len(text), end + pad))
    right = len(text) if right == -1 else right
    return text[left:right].strip()


NEGATION_BEFORE = re.compile(
    r"\b(no|not|never|don'?t|doesn'?t|without|free of)\b[^.!?]{0,30}$", re.IGNORECASE
)


def _is_negated(text: str, start: int) -> bool:
    return bool(NEGATION_BEFORE.search(text[max(0, start - 50):start]))


def _first_unnegated(pattern: re.Pattern, text: str) -> re.Match | None:
    for m in pattern.finditer(text):
        if not _is_negated(text, m.start()):
            return m
    return None


# text rules

FEE_RE = re.compile(
    r"\b(registration|training|joining|security|processing|verification|documentation|"
    r"onboarding|refundable|application|kit|id card|laptop|"
    r"enrol(?:l)?ment|mentor(?:ship)?|course|certificate|certification|internship|admission)\s+"
    r"(fee|fees|charge|charges|deposit|amount)\b"
    r"|\brefundable\s+deposit\b"
    r"|\bpay\b[^.!?]{0,40}\bto\s+(confirm|secure|book|reserve)\b"
    r"|\brequired\s+to\s+pay\b"
    r"|\b(charge|charges|fee|fees)\s+(?:\w+\s+){0,2}appl(?:y|ies|icable)\b",
    re.IGNORECASE,
)

TASK_RE = re.compile(
    r"\blik(e|ing)\s+(youtube\s+)?videos\b|\brat(e|ing)\s+(hotels|restaurants|products|movies)\b"
    r"|\b(prepaid|simple|online)\s+tasks?\b|\btask[- ]based\b"
    r"|\bsubscribe\s+(to\s+)?(youtube\s+)?channels?\b|\bgoogle\s+(maps?\s+)?reviews?\b"
    r"|\b(daily|per\s+day)\s+(earning|income|payout)s?\b"
    r"|\bearn\b[^.!?\n]{0,40}\b(daily|per\s+day|every\s+day)\b"
    r"|\bwelcome\s+bonus\b",
    re.IGNORECASE,
)

NO_INTERVIEW_RE = re.compile(
    r"\bno\s+interview\b|\bwithout\s+(any\s+)?interview\b"
    r"|\bdirect\s+(selection|joining|offer)\b|\bselected\s+without\b"
    r"|\byour\s+selection\s+is\s+confirmed\b",
    re.IGNORECASE,
)

# "₹2,500 per day", "Rs 500/hour", "₹3,000 to ₹8,000 daily", "₹20,000/week"
PAY_RATE_RE = re.compile(
    r"(?:₹|\brs\.?|\binr)\s*(\d[\d,]*)"
    r"(?:\s*(?:-|–|to)\s*(?:₹|rs\.?|inr)?\s*\d[\d,]*)?"
    r"\s*(?:/-)?\s*"
    r"(?:(?:per|/|a|every)\s*(day|hour|hr|task|week)\b|(daily|weekly)\b)",
    re.IGNORECASE,
)
PAY_LIMITS = {"day": 2000, "hour": 500, "hr": 500, "task": 100, "week": 10000}
UNIT_WORDS = {"daily": "day", "weekly": "week"}

DOCS_RE = re.compile(
    r"\b(send|share|submit|upload|provide|whatsapp)\b[^.!?]{0,40}"
    r"\b(aadhaa?r|pan\s*card|bank\s+(account\s+)?details|passbook|otp|atm\s+pin|cvv)\b",
    re.IGNORECASE,
)

URGENCY_RE = re.compile(
    r"\bwithin\s+\d+\s*(hours|hrs|minutes|mins)\b|\btoday\s+itself\b"
    r"|\blimited\s+(seats|slots|vacancies|offer)\b|\blast\s+date\s+(is\s+)?today\b"
    r"|\boffer\s+expires\b|\bhurry\b|\bact\s+fast\b"
    r"|\btoday\s+at\s+\d|\bfinal\s+batch\b|\blast\s+opportunity\b"
    r"|\b(slots|seats|vacancies)\s+(are\s+)?(limited|filling\s+fast)\b"
    r"|\b(reply|respond|confirm|pay|join)\s+(immediately|asap|urgently)\b",
    re.IGNORECASE,
)

CHAT_RE = re.compile(
    r"\bjoin\s+(our\s+)?(telegram|whatsapp)\b|\bt\.me/|\bchat\.whatsapp\.com\b|\bwa\.me/"
    r"|\b(telegram|whatsapp)\s+(group|channel)\b|\bcontact\s+(us\s+)?(on|via)\s+telegram\b"
    r"|\b(message|text|ping|contact|reach|connect\s+with)\s+(us|me)\s+(on|via|at)\s+(whatsapp|telegram)\b"
    r"|\bwhatsapp\s+(us|me)\b",
    re.IGNORECASE,
)

# selling fake work documents: "Experience letter provided for year gap"
FAKE_DOCS_RE = re.compile(
    r"\b(experience|relieving)\s+letters?\b[^.]{0,80}\b(year|career)\s+gap\b"
    r"|\b(year|career)\s+gap\b[^.]{0,80}\b(experience|relieving)\s+letters?\b"
    r"|\b(bgv|background\s+verification)\s+support\b",
    re.IGNORECASE,
)

# interviewing as someone else: "attend interviews on their behalf"
PROXY_RE = re.compile(
    r"\binterviews?\b[^.]{0,40}\bon\s+(their|his|her|someone'?s)\s+behalf\b"
    r"|\b(using|use)\s+(the\s+)?(personal\s+(information|details)|identit(y|ies)|profiles?)\s+of\b",
    re.IGNORECASE,
)

# moving money for someone: "keep ₹20,000 and transfer the remaining"
MULE_RE = re.compile(
    r"\b(transfer|send|forward)\s+the\s+(rest|remaining|balance)\b"
    r"|\b(receive|accept)\s+(payments?|money|funds)\s+(in|into|on)\s+your\s+(bank\s+)?account\b",
    re.IGNORECASE,
)


def fee_request(ctx: ScanContext) -> SignalHit | None:
    m = _first_unnegated(FEE_RE, ctx.text)
    return _hit("FEE_REQUEST", _around(ctx.text, m.start(), m.end())) if m else None


def task_earning(ctx: ScanContext) -> SignalHit | None:
    m = TASK_RE.search(ctx.text)
    return _hit("TASK_EARNING", _around(ctx.text, m.start(), m.end())) if m else None


def no_interview(ctx: ScanContext) -> SignalHit | None:
    m = NO_INTERVIEW_RE.search(ctx.text)
    return _hit("NO_INTERVIEW", _around(ctx.text, m.start(), m.end())) if m else None


def unrealistic_pay(ctx: ScanContext) -> SignalHit | None:
    for m in PAY_RATE_RE.finditer(ctx.text):
        amount = int(m.group(1).replace(",", ""))
        unit = m.group(2) or UNIT_WORDS[m.group(3).lower()]
        if amount >= PAY_LIMITS[unit.lower()]:
            return _hit("UNREALISTIC_PAY", m.group())
    return None


def personal_docs_early(ctx: ScanContext) -> SignalHit | None:
    m = DOCS_RE.search(ctx.text)
    return _hit("PERSONAL_DOCS_EARLY", m.group()) if m else None


def urgency(ctx: ScanContext) -> SignalHit | None:
    m = URGENCY_RE.search(ctx.text)
    return _hit("URGENCY", m.group()) if m else None


def upi_id_present(ctx: ScanContext) -> SignalHit | None:
    upis = [e.raw for e in ctx.entities if e.kind == Kind.UPI]
    return _hit("UPI_ID_PRESENT", ", ".join(upis)) if upis else None


def chat_redirect(ctx: ScanContext) -> SignalHit | None:
    m = CHAT_RE.search(ctx.text)
    return _hit("CHAT_REDIRECT", _around(ctx.text, m.start(), m.end())) if m else None


def fake_documents(ctx: ScanContext) -> SignalHit | None:
    m = FAKE_DOCS_RE.search(ctx.text)
    return _hit("FAKE_DOCUMENTS", _around(ctx.text, m.start(), m.end())) if m else None


def proxy_interview(ctx: ScanContext) -> SignalHit | None:
    m = PROXY_RE.search(ctx.text)
    return _hit("PROXY_INTERVIEW", _around(ctx.text, m.start(), m.end())) if m else None


def money_mule(ctx: ScanContext) -> SignalHit | None:
    m = MULE_RE.search(ctx.text)
    return _hit("MONEY_MULE", _around(ctx.text, m.start(), m.end())) if m else None


#  company and domain rules

FREE_EMAIL_DOMAINS = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.in", "ymail.com", "outlook.com",
    "hotmail.com", "live.com", "rediffmail.com", "icloud.com", "proton.me", "protonmail.com",
}
MULTI_PART_SUFFIXES = (".co.in", ".org.in", ".net.in", ".firm.in", ".gen.in", ".ind.in")


def _is_official(domain: str, company: CompanyInfo) -> bool:
    # endswith("." + d), not endswith(d): "faketcs.com" must NOT count as tcs.com
    return any(domain == d or domain.endswith("." + d) for d in company.domains)


def _main_label(domain: str) -> str:
    for suffix in MULTI_PART_SUFFIXES:
        if domain.endswith(suffix):
            domain = domain[: -len(suffix)]
            break
    else:
        domain = domain.rsplit(".", 1)[0]
    return domain.rsplit(".", 1)[-1]


def _edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


def _imitates(domain: str, company: CompanyInfo) -> bool:
    if _is_official(domain, company) or domain in FREE_EMAIL_DOMAINS:
        return False
    label = _main_label(domain)
    tokens = set(re.split(r"[-\d]+", label))
    for alias in company.aliases:
        compact = alias.replace(" ", "")
        if len(compact) >= 5 and compact in label:
            return True
        if len(compact) < 5 and compact in tokens:
            return True
    for official in company.domains:
        official_label = _main_label(official)
        if len(official_label) >= 5 and 1 <= _edit_distance(label, official_label) <= 2:
            return True
    return False


def _mentioned_company(ctx: ScanContext) -> CompanyInfo | None:
    lower = ctx.text.lower()
    for company in ctx.known_companies:
        for alias in company.aliases:
            if re.search(rf"\b{re.escape(alias)}\b", lower):
                return company
    return None


def lookalike_domain(ctx: ScanContext) -> SignalHit | None:
    for entity in ctx.entities:
        if entity.kind != Kind.DOMAIN:
            continue
        for company in ctx.known_companies:
            if _imitates(entity.value, company):
                official = company.domains[0] if company.domains else company.name
                return _hit("LOOKALIKE_DOMAIN", f"{entity.value} imitates {company.name} ({official})")
    return None


def free_email_claims_company(ctx: ScanContext) -> SignalHit | None:
    company = _mentioned_company(ctx)
    if company is None:
        return None
    for entity in ctx.entities:
        if entity.kind == Kind.EMAIL and entity.value.split("@", 1)[1] in FREE_EMAIL_DOMAINS:
            return _hit("FREE_EMAIL_CLAIMS_COMPANY", f"{entity.raw} claims to be {company.name}")
    return None


def official_domain_match(ctx: ScanContext) -> SignalHit | None:
    for entity in ctx.entities:
        if entity.kind != Kind.EMAIL:
            continue
        domain = entity.value.split("@", 1)[1]
        for company in ctx.known_companies:
            if _is_official(domain, company):
                return _hit("OFFICIAL_DOMAIN_MATCH", f"{entity.raw} is an official {company.name} address")
    return None


# Hiring platforms that big companies really send from (e.g. "Accenture Careers" <accenture@myworkday.com>)

HIRING_PLATFORMS = {
    "myworkday.com", "greenhouse.io", "lever.co", "smartrecruiters.com", "icims.com",
    "taleo.net", "successfactors.com", "avature.net", "tcsion.com", "digialm.com",
}
FROM_HEADER_RE = re.compile(r"\bfrom:\s*\"?([^<\"]{1,60}?)\"?\s*<([^<>\s]+@([^<>\s]+))>", re.IGNORECASE)


def _is_hiring_platform(domain: str) -> bool:
    return any(domain == d or domain.endswith("." + d) for d in HIRING_PLATFORMS)


def sender_name_impersonation(ctx: ScanContext) -> SignalHit | None:
    for m in FROM_HEADER_RE.finditer(ctx.text):
        display, address, domain = m.group(1).strip(), m.group(2), m.group(3).lower()
        if domain in FREE_EMAIL_DOMAINS or _is_hiring_platform(domain):
            continue  
        for company in ctx.known_companies:
            named = any(re.search(rf"\b{re.escape(a)}\b", display.lower()) for a in company.aliases)
            if named and not _is_official(domain, company):
                return _hit(
                    "SENDER_NAME_IMPERSONATION",
                    f'"{display}" <{address}> uses {company.name}\'s name but is not from {company.domains[0]}',
                )
    return None


NEW_DOMAIN_DAYS = 90


def new_domain(ctx: ScanContext) -> SignalHit | None:
    for info in ctx.domain_info:
        if info.age_days is not None and info.age_days < NEW_DOMAIN_DAYS:
            return _hit("NEW_DOMAIN", f"{info.domain} was registered {info.age_days} days ago")
    return None


def no_mx_record(ctx: ScanContext) -> SignalHit | None:
    for info in ctx.domain_info:
        if info.has_mx is False:
            return _hit("NO_MX_RECORD", f"{info.domain} has no mail server (no MX record)")
    return None


def blocklisted_entity(ctx: ScanContext) -> SignalHit | None:
    for entity in ctx.entities:
        if (entity.kind.value, entity.value) in ctx.blocklisted:
            return _hit("BLOCKLISTED_ENTITY", f"{entity.raw} was reported as a scam by other users")
    return None


Rule = Callable[[ScanContext], SignalHit | None]

RULES: list[Rule] = [
    fee_request,
    task_earning,
    no_interview,
    unrealistic_pay,
    personal_docs_early,
    urgency,
    upi_id_present,
    chat_redirect,
    fake_documents,
    proxy_interview,
    money_mule,
    lookalike_domain,
    free_email_claims_company,
    official_domain_match,
    sender_name_impersonation,
    new_domain,
    no_mx_record,
    blocklisted_entity,
]


def run_rules(ctx: ScanContext) -> list[SignalHit]:
    return [hit for rule in RULES if (hit := rule(ctx)) is not None]