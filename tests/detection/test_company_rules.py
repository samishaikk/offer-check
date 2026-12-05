import pytest

from detection.context import ScanContext
from detection.rules import _edit_distance, _main_label, run_rules
from .companies import KNOWN

def codes(raw):
    return {hit.code for hit in run_rules(ScanContext.from_raw(raw, KNOWN))}



#  LOOKALIKE_DOMAIN 

@pytest.mark.parametrize(
    "text",
    [
        "Apply at https://tcs-careers.in/apply",
        "Visit www.infosys-jobs.co.in",
        "Mail hr@tcs-recruitment.com",
        "Check infosis.com for details",
        "Portal: careers.cognizant-hiring.in",
    ],
    ids=["tcs-token", "infosys-substring", "email-domain", "typo", "subdomain-of-fake"],
)
def test_lookalike_domain_fires(text):
    assert "LOOKALIKE_DOMAIN" in codes(text)


@pytest.mark.parametrize(
    "text",
    [
        "Apply at https://www.tcs.com/careers",
        "Visit careers.infosys.com",
        "Our partner products-sale.com",
        "Mail hr@gmail.com",
    ],
    ids=["official", "official-subdomain", "cts-inside-a-word", "free-email"],
)
def test_lookalike_domain_stays_quiet(text):
    assert "LOOKALIKE_DOMAIN" not in codes(text)


def test_fake_domain_ending_in_official_name_is_not_official():
    
    # the classic endswith() bug: "faketcs.com".endswith("tcs.com") is True
    
    assert "OFFICIAL_DOMAIN_MATCH" not in codes("From: hr@faketcs.com, TCS hiring")


# free-email-claim-companies

def test_gmail_sender_claiming_tcs():
    assert "FREE_EMAIL_CLAIMS_COMPANY" in codes("From: tcs.hr.recruit@gmail.com - TCS hiring team")


def test_gmail_without_company_mention_is_fine():
    assert "FREE_EMAIL_CLAIMS_COMPANY" not in codes("From: ravi.kumar@gmail.com - hello")


def test_official_sender_gets_negative_points():
    hits = run_rules(ScanContext.from_raw("From: talent@tcs.com - TCS offer", KNOWN))
    official = next(h for h in hits if h.code == "OFFICIAL_DOMAIN_MATCH")
    assert official.points < 0


# helpers 

@pytest.mark.parametrize(
    "domain, label",
    [("tcs-careers.in", "tcs-careers"), ("careers.infosys-jobs.co.in", "infosys-jobs"), ("tcs.com", "tcs")],
)
def test_main_label(domain, label):
    assert _main_label(domain) == label


@pytest.mark.parametrize("a, b, d", [("infosys", "infosis", 1), ("wipro", "wipr0", 1), ("tcs", "tcs", 0), ("", "abc", 3)])
def test_edit_distance(a, b, d):
    assert _edit_distance(a, b) == d
    
    
# SENDER_NAME_IMPERSONATION 

@pytest.mark.parametrize(
    "text",
    [
        "From: TCS Interview <noreply@connect.in> Subject: Register your TCS application",
        "From: Infosys Jobs <support@jobv.in> Subject: shortlisted",
        'From: "Cognizant hiring" <support@jobv.in>',
    ],
)
def test_sender_name_impersonation_fires(text):
    assert "SENDER_NAME_IMPERSONATION" in codes(text)


@pytest.mark.parametrize(
    "text",
    [
        "From: Infosys Freshers Recruitment <Talent.Acquisition@infosys.com>",
        "From: TCS Careers <careers@tcs.com>",
        "From: Accenture Careers <accenture@myworkday.com>",
        "From: Today Jobs <support@jobv.in>",
        "From: TCS Careers <tcscareerjob1@gmail.com>",
    ],
    ids=["official", "official-tcs", "hiring-platform", "no-company-in-name", "free-email-has-own-rule"],
)
def test_sender_name_impersonation_stays_quiet(text):
    assert "SENDER_NAME_IMPERSONATION" not in codes(text)