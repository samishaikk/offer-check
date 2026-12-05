import pytest

from detection.context import ScanContext
from detection.rules import POINTS, RULES, run_rules


def codes(raw):
    return {hit.code for hit in run_rules(ScanContext.from_raw(raw))}


# each rule fires on what it should 

@pytest.mark.parametrize(
    "code, text",
    [
        ("FEE_REQUEST", "Pay Rs 2500 registration fee to confirm your joining"),
        ("FEE_REQUEST", "A refundable deposit of ₹5000 is required"),
        ("FEE_REQUEST", "Pay ₹1999 to confirm your seat"),
        ("FEE_REQUEST", "Laptop charges of 4000 must be paid"),
        ("TASK_EARNING", "Like YouTube videos and earn money"),
        ("TASK_EARNING", "Rate hotels on Google and get paid"),
        ("TASK_EARNING", "Complete simple tasks from home"),
        ("TASK_EARNING", "Daily earning guaranteed"),
        ("NO_INTERVIEW", "You are selected, no interview required"),
        ("NO_INTERVIEW", "Direct joining in our company"),
        ("UNREALISTIC_PAY", "Earn ₹5,000 per day part time"),
        ("UNREALISTIC_PAY", "Get Rs 150 per task"),
        ("PERSONAL_DOCS_EARLY", "Send your Aadhaar and PAN card to this number"),
        ("PERSONAL_DOCS_EARLY", "Please share the OTP you received"),
        ("URGENCY", "Complete the payment within 24 hours"),
        ("URGENCY", "Limited seats available"),
        ("UPI_ID_PRESENT", "Pay to hrdesk@ybl"),
        ("CHAT_REDIRECT", "Join our Telegram group for tasks"),
        ("CHAT_REDIRECT", "Contact HR at t.me/hr_desk_jobs"),
    ],
)
def test_rule_fires(code, text):
    assert code in codes(text)


@pytest.mark.parametrize(
    "text",
    [
        "TCS does not charge any registration fee at any stage of hiring.",
        "There is no registration fee for this drive.",
        "We never ask for a security deposit.",
    ],
    ids=["does-not-charge", "no-fee", "never-deposit"],
)
def test_fee_request_ignores_negated_fee_warnings(text):
    assert "FEE_REQUEST" not in codes(text)


def test_real_offer_email_triggers_nothing():
    real = (
        "Dear Candidate, thank you for attending the interview on 12 Nov. "
        "We are pleased to offer you the role of Systems Engineer. "
        "Please find the offer letter attached and confirm your acceptance by 20 Dec. "
        "Note: we do not charge any fee at any stage."
    )
    assert codes(real) == set()


def test_normal_salary_is_not_unrealistic():
    assert "UNREALISTIC_PAY" not in codes("CTC of Rs 3,60,000 per annum, Rs 800 per day travel allowance")


def test_immediate_joiner_is_not_urgency():
    assert "URGENCY" not in codes("Looking for immediate joiners")


# engine behaviour 

def test_typical_scam_triggers_several_rules():
    scam = (
        "Congratulations!! You are selected for TCS work from home, no interview needed. "
        "Earn Rs 3000 per day by liking YouTube videos. Pay Rs 2500 registration fee "
        "to hrdesk@ybl within 24 hours. Join our Telegram group: t.me/tcs_jobs_hr"
    )
    assert codes(scam) == {
        "NO_INTERVIEW", "UNREALISTIC_PAY", "TASK_EARNING", "FEE_REQUEST",
        "UPI_ID_PRESENT", "URGENCY", "CHAT_REDIRECT",
    }


def test_each_rule_fires_at_most_once():
    hits = run_rules(ScanContext.from_raw("registration fee. training fee. joining fee."))
    assert [h.code for h in hits].count("FEE_REQUEST") == 1


def test_evidence_shows_the_matching_words():
    hits = run_rules(ScanContext.from_raw("Hello. Pay Rs 2500 registration fee now."))
    fee = next(h for h in hits if h.code == "FEE_REQUEST")
    assert "registration fee" in fee.evidence
    assert fee.points == POINTS["FEE_REQUEST"]

def test_every_rule_has_points():
    for rule in RULES:
        assert rule.__name__.upper() in POINTS
        
def test_no_rule_is_registered_twice():
    names = [rule.__name__ for rule in RULES]
    assert len(names) == len(set(names))

def test_each_signal_code_appears_once_per_scan():
    hits = run_rules(ScanContext.from_raw("Join our WhatsApp group. Also join our Telegram group."))
    codes_list = [h.code for h in hits]
    assert len(codes_list) == len(set(codes_list))
    
    
@pytest.mark.parametrize(
    "code, text",
    [
        ("FEE_REQUEST", "To CONFIRM your enrolment, you are required to pay 1557/- online"),
        ("FEE_REQUEST", "Training & Placement Program. Enrollment Mandatory | Charges Applicable"),
        ("NO_INTERVIEW", "Congratulations! Your Selection is Confirmed"),
        ("URGENCY", "Induction: Today at 05:00 PM"),
        ("URGENCY", "FINAL BATCH - LAST OPPORTUNITY TO JOIN"),
    ],
)
def test_patterns_found_in_golden_set(code, text):
    assert code in codes(text)