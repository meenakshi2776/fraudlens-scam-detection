import pytest

from app.services.actions import message_actions, url_actions
from app.services.indicators import (
    RULES,
    contains_one_time_code,
    find_indicators,
    is_routine_notice,
)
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


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Mum I dropped my phone, save this number for now", "new_number"),
        ("Your parcel is on hold", "delivery_problem"),
        ("Please update my direct deposit details", "payroll_change"),
        ("Your refund of Rs 900 is ready, tap here", "money_bait"),
        ("A new reward awaits", "prize"),
        ("कृपया अपना ओटीपी बताएं", "otp_request"),
        ("आपका खाता ब्लॉक कर दिया जाएगा", "threat"),
        ("మీ కేవైసీ అప్‌డేట్ చేయండి", "kyc_update"),
        ("మీరు లాటరీ గెలుచుకున్నారు", "prize"),
        ("உங்கள் கணக்கு முடக்கப்படும்", "threat"),
        ("உடனடியாக பணம் அனுப்புங்கள்", "payment_instruction"),
        ("Apna OTP batao", "otp_request"),
    ],
)
def test_added_and_regional_phrases(text, expected):
    assert expected in ids(text)


@pytest.mark.parametrize(
    "text", ["अपना ओटीपी किसी को न बताएं", "अपना ओटीपी किसी को मत बताओ", "OTP mat batao"]
)
def test_regional_safety_advice_is_not_a_request(text):
    assert "otp_request" not in ids(text)


def test_joiners_in_indian_scripts_are_not_disguise():
    assert "disguised_text" not in ids("దయచేసి అప్‌డేట్ చూడండి 👨‍👩‍👧")
    assert "disguised_text" in ids("your ac\u200dcount")


@pytest.mark.parametrize(
    ("text", "routine"),
    [
        ("Rs 500 debited from A/c XX12 to RAVI. Not you? Call 18001234567", True),
        ("Your order has been shipped", True),
        ("Rs 500 credited. Call 98765 43210 to confirm", False),
        ("Rs 500 credited to your account, click to claim", False),
        ("See you at lunch", False),
    ],
)
def test_routine_notice(text, routine):
    assert is_routine_notice(text) is routine


@pytest.mark.parametrize(
    "text",
    [
        "Urgent, share your OTP",
        "To keep your account, send me the verification code",
        "Aapka khata band ho jayega, turant OTP batao",
    ],
)
def test_words_ending_in_nt_are_not_negations(text):
    assert "otp_request" in ids(text)


@pytest.mark.parametrize(
    "text", ["Don’t share your OTP", "You cannot share your OTP", "dont share otp"]
)
def test_contractions_are_negations(text):
    assert "otp_request" not in ids(text)


def test_instant_loan_offer():
    assert "instant_loan" in ids("Loan approved without documents")
    assert "instant_loan" not in ids("Your loan EMI of Rs 4,500 is due on 5 January.")
