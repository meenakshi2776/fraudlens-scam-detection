import pytest

from app.services.actions import message_actions, url_actions
from app.services.indicators import RULES, contains_one_time_code, find_indicators
from app.services.risk import CRITICAL, HIGH, LOW, MEDIUM


def ids(text: str) -> set[str]:
    return {indicator.id for indicator in find_indicators(text)}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Please share the OTP you just received", "otp_request"),
        ("Tell me your CVV to continue", "pin_request"),
        ("Reply with your password", "password_request"),
        ("Send your bank details to proceed", "bank_details_request"),
        ("Your KYC has expired", "kyc_update"),
        ("Your electricity will be disconnected", "threat"),
        ("You are under digital arrest", "threat"),
        ("Respond within 24 hours", "urgency"),
        ("You have won a car", "prize"),
        ("Pay the registration fee", "advance_fee"),
        ("Transfer Rs 5,000 to this account", "payment_instruction"),
        ("Enter your UPI PIN to receive the money", "receive_by_paying"),
        ("Guaranteed returns on your deposit", "investment_promise"),
        ("Earn Rs 3000 daily, no experience needed", "job_offer"),
        ("Please install AnyDesk", "remote_access"),
        ("Message me on Telegram", "move_to_chat"),
        ("Hi mum, this is my new number", "new_number"),
        ("I am the next of kin to a late client", "inheritance"),
        ("Your a.c.c.o.u.n.t is on hold", "disguised_text"),
    ],
)
def test_each_indicator_fires(text, expected):
    assert expected in ids(text)


@pytest.mark.parametrize(
    "text",
    [
        "482913 is your OTP. Do not share it with anyone.",
        "Never share your OTP, PIN or CVV with anyone.",
        "We will never ask you to send your password.",
        "Don't transfer money to strangers.",
        "Apna OTP kisi ko mat share karna",
    ],
)
def test_safety_advice_is_not_a_request(text):
    assert not ids(text) & {"otp_request", "pin_request", "password_request", "payment_instruction"}


@pytest.mark.parametrize(
    "text",
    [
        "The meeting has moved to 3 PM. Slides are in the shared folder.",
        "Your order 40211 has been shipped and will arrive on Tuesday.",
        "Rs.1,250.00 debited from A/c XX4321 to VPA swiggy@icici. Not you? Call 18002586161",
    ],
)
def test_ordinary_messages_have_no_indicators(text):
    assert ids(text) == set()


def test_fragments_are_exact_quotes():
    text = "URGENT: your account Will Be Blocked today"
    for indicator in find_indicators(text):
        assert all(fragment in text for fragment in indicator.fragments)


def test_whole_time_is_quoted():
    (urgency,) = find_indicators("The office opens tonight at 9.30 pm")
    assert urgency.fragments == ("tonight at 9.30 pm",)


def test_organisation_alone_is_not_impersonation():
    assert "impersonation" not in ids("I met the SBI branch manager yesterday")
    assert "impersonation" in ids("SBI: your account will be blocked")


def test_one_time_code_detection():
    assert contains_one_time_code("482913 is your OTP for login")
    assert not contains_one_time_code("Your OTP preferences were saved")


def test_rule_weights_are_valid():
    assert all(0 < rule.weight < 1 for rule in RULES)
    assert len({rule.id for rule in RULES}) == len(RULES)


def test_actions_follow_indicators_and_category():
    fee = find_indicators("Pay the registration fee")
    assert any("Do not pay any fee" in a for a in message_actions(HIGH, fee))
    assert any("cybercrime.gov.in" in a for a in message_actions(CRITICAL, fee))
    assert not any("cybercrime.gov.in" in a for a in message_actions(MEDIUM, []))
    assert len(message_actions(LOW, [])) == 1


def test_url_actions_point_to_the_real_site():
    assert any("sbi.co.in" in a for a in url_actions(HIGH, "sbi.co.in"))
    assert "does not prove" in url_actions(LOW, None)[0]
