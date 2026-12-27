import pytest

from ml.text.preprocess import normalise


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Visit http://bad.example.com/x now", "visit urltoken"),
        ("Visit <URL> now", "visit urltoken"),
        ("Pay Rs. 1,499/- please", "pay moneytoken please"),
        ("Pay ₹499 please", "pay moneytoken please"),
        ("Call +91 98765 43210", "call phonetoken"),
        ("Call <PHONE_NUMBER>", "call phonetoken"),
        ("Mail hr@corp.example.com", "mail emailtoken"),
        ("A/c XX4321 blocked", "a c numtoken blocked"),
    ],
)
def test_specifics_become_shared_tokens(raw, expected):
    assert normalise(raw) == expected


def test_dates_are_removed_like_the_anonymised_corpus():
    assert normalise("Blocked today at bank") == normalise("Blocked <DATE_TIME> at bank")
    assert normalise("Blocked on Monday") == normalise("Blocked on <DATE_TIME>")


def test_other_anonymisation_tags_leave_no_trace():
    assert normalise("Dear <NAMED_ENTITY> from <LOCATION>") == "dear from"


def test_unicode_tricks_are_undone():
    assert normalise("ac\u200bcount") == "account"
    assert normalise("ＡＣＣＯＵＮＴ") == "account"


def test_empty_and_symbol_only_text():
    assert normalise("") == ""
    assert normalise("*** ---") == ""


def test_long_text_is_truncated():
    assert len(normalise("word " * 5000)) <= 1500
