import pytest

from detection.extractors import Kind, extract_amounts, extract_entities


def found(text):
    return {(e.kind, e.value) for e in extract_entities(text)}


#  UPI IDs 

@pytest.mark.parametrize(
    "text, upi",
    [
        ("Pay ₹2,500 to hrdesk@ybl.", "hrdesk@ybl"),
        ("UPI: Rahul.HR@OKAXIS, thanks", "rahul.hr@okaxis"),
        ("send to 9876543210@paytm", "9876543210@paytm"),
    ],
)
def test_finds_upi_ids(text, upi):
    assert (Kind.UPI, upi) in found(text)


@pytest.mark.parametrize(
    "text",
    ["mail hr@gmail.com now", "join @hrteam on telegram"],
    ids=["email-is-not-upi", "telegram-handle-is-not-upi"],
)
def test_does_not_mistake_other_things_for_upi(text):
    assert not any(kind == Kind.UPI for kind, _ in found(text))


#  phone numbers 

@pytest.mark.parametrize(
    "text",
    [
        "Call 9876543210",
        "Call +91 98765 43210",
        "Call +919876543210",
        "Call 91 9876543210",
        "Call 098765-43210",
    ],
)
def test_finds_indian_mobiles_in_any_format(text):
    assert found(text) == {(Kind.PHONE, "+919876543210")}


@pytest.mark.parametrize(
    "text",
    ["order id 12345678901234", "ref 5876543210", "pin 500081"],
    ids=["long-digit-run", "starts-with-5", "pincode"],
)
def test_ignores_numbers_that_are_not_mobiles(text):
    assert found(text) == set()


# emails, URLs, domains 

def test_email_also_gives_its_domain():
    assert found("From: TCS HR <tcs.hr.recruit@gmail.com>") == {
        (Kind.EMAIL, "tcs.hr.recruit@gmail.com"),
        (Kind.DOMAIN, "gmail.com"),
    }


def test_url_drops_trailing_punctuation_and_gives_domain():
    assert found("Apply at https://tcs-careers.in/apply?id=5.") == {
        (Kind.URL, "https://tcs-careers.in/apply?id=5"),
        (Kind.DOMAIN, "tcs-careers.in"),
    }


def test_www_link_without_scheme():
    assert (Kind.DOMAIN, "infosys-jobs.co.in") in found("visit www.Infosys-Jobs.co.in today")


def test_bare_domain_without_link():
    assert found("visit tcs-careers.in today") == {(Kind.DOMAIN, "tcs-careers.in")}


def test_ignores_file_names_and_abbreviations():
    assert found("send resume.pdf, e.g. by U.S. post") == set()


def test_same_entity_twice_is_returned_once():
    entities = extract_entities("pay hr@ybl now. again: hr@ybl")
    assert len(entities) == 1
    assert entities[0].raw == "hr@ybl"


# amounts 

@pytest.mark.parametrize(
    "text, amounts",
    [
        ("Pay ₹2,500 registration", [2500]),
        ("Rs. 1500/- only", [1500]),
        ("Rs.2500", [2500]),
        ("INR 999.50", [999]),
        ("rs 3000 and ₹ 500", [3000, 500]),
        ("no money here", []),
    ],
)
def test_extract_amounts(text, amounts):
    assert extract_amounts(text) == amounts