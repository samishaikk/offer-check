import pytest

from detection.engine import analyze

def codes(text):
    return {signal.code for signal in analyze(text, []).signals}


@pytest.mark.parametrize("text, code", [
    ("Minimal mentor charges may apply based on the selected domain.", "FEE_REQUEST"),
    ("Only for training purpose mentorship charges will be applicable.", "FEE_REQUEST"),
    ("Enrollment fee 655 is payable before you start.", "FEE_REQUEST"),
    ("Earn ₹3,000 to ₹8,000 daily from your phone.", "UNREALISTIC_PAY"),
    ("Earn ₹3,000 to ₹8,000 daily from your phone.", "TASK_EARNING"),
    ("Pay is ₹20,000/week for a personal assistant.", "UNREALISTIC_PAY"),
    ("Claim your ₹500 welcome bonus now.", "TASK_EARNING"),
    ("Message us on WhatsApp to continue.", "CHAT_REDIRECT"),
    ("Reply immediately as slots are limited.", "URGENCY"),
    ("Experience Letter Provided for Year Gap", "FAKE_DOCUMENTS"),
    ("We give Background verification Support for life time.", "FAKE_DOCUMENTS"),
    ("You will attend interviews on their behalf.", "PROXY_INTERVIEW"),
    ("Attend interviews using the personal information of our engineers.", "PROXY_INTERVIEW"),
    ("Keep ₹20,000 and transfer the remaining ₹30,000 to our vendor.", "MONEY_MULE"),
    ("You will receive payments into your bank account and forward them.", "MONEY_MULE"),
])
def test_new_patterns_fire(text, code):
    assert code in codes(text)

@pytest.mark.parametrize("text, code", [
    ("There are no charges applicable for this programme.", "FEE_REQUEST"),
    ("Salary: ₹25,000 per month plus incentives.", "UNREALISTIC_PAY"),
    ("Stipend of ₹500 per day for the 2-week workshop.", "UNREALISTIC_PAY"),
    ("Call us at 07948221000. WhatsApp: 9739086029", "CHAT_REDIRECT"),
    ("Please bring your relieving letter on the joining date.", "FAKE_DOCUMENTS"),
    ("Our recruiter will contact you on behalf of the hiring team.", "PROXY_INTERVIEW"),
    ("Your salary will be transferred to your account on the 1st.", "MONEY_MULE"),
    ("Immediate joiners preferred.", "URGENCY"),
])
def test_normal_wording_does_not_fire(text, code):
    assert code not in codes(text)