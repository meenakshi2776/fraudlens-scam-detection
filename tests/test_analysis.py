import pytest

from app.examples import EXAMPLES
from app.services.message_analysis import InvalidMessage, extract_links
from app.services.risk import CRITICAL, HIGH, LOW, MEDIUM
from ml.url.parse import InvalidURL


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["id"])
def test_examples_land_where_expected(engine, example):
    analyser = engine.messages if example["kind"] == "message" else engine.urls
    result = analyser.analyse(example["text"])
    allowed = {HIGH, CRITICAL} if example["expected"] == "suspicious" else {LOW}
    assert result.category in allowed
    assert result.actions


@pytest.mark.parametrize("text", ["", "   \n ", "hi", "!!!!!!!!!!!", "x" * 5001])
def test_invalid_messages(engine, text):
    with pytest.raises(InvalidMessage):
        engine.messages.analyse(text)


def test_longest_allowed_message(engine):
    assert engine.messages.analyse("hello there " * 416).category in {LOW, MEDIUM}


def test_uncertainty_for_unfamiliar_language(engine):
    result = engine.messages.analyse("நாளை மாலை வீட்டிற்கு வருகிறேன் அம்மா, சாப்பாடு வேண்டாம்")
    assert result.uncertain
    assert any("English" in reason for reason in result.uncertainty_reasons)
    assert "Do not treat it as safe" in result.summary


def test_links_are_extracted_without_emails_or_punctuation():
    text = "See http://a.example.com/x, or write to me@mail.example.org. Also bit.ly/abc."
    assert extract_links(text) == ["http://a.example.com/x", "bit.ly/abc"]


def test_link_risk_reaches_the_message(engine):
    result = engine.messages.analyse("Your parcel details: http://sbi-kyc-update.xyz/login")
    assert result.links[0]["category"] in {HIGH, CRITICAL}
    assert "suspicious_link" in {i.id for i in result.indicators}


def test_official_domain_is_low_but_never_called_safe(engine):
    result = engine.urls.analyse("https://www.irctc.co.in/nget/train-search")
    assert result.category == LOW
    assert "does not prove" in result.actions[0]


def test_https_is_not_reassurance(engine):
    secure = engine.urls.analyse("https://sbi-kyc-update.xyz/login")
    plain = engine.urls.analyse("http://sbi-kyc-update.xyz/login")
    assert secure.score == plain.score
    assert any("does not make a site trustworthy" in note for note in secure.notes)


def test_shortened_link_is_uncertain(engine):
    result = engine.urls.analyse("https://bit.ly/3abcXYZ")
    assert result.uncertain and result.category != LOW


def test_listed_phishing_host_is_critical(engine):
    result = engine.urls.analyse("http://amazon.co.uk.tyq3.ru")
    assert result.category == CRITICAL
    assert result.indicators[0].id == "known_phishing"


def test_invalid_url(engine):
    with pytest.raises(InvalidURL):
        engine.urls.analyse("not a url")


def test_nothing_is_fetched(engine, monkeypatch):
    import socket

    def refuse(*args, **kwargs):
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    engine.urls.analyse("http://example.com/some/page")
    engine.messages.analyse("Please look at http://example.com/some/page today")


def test_routine_alert_is_low_with_a_caution(engine):
    result = engine.messages.analyse("Rs.1,250.00 debited from A/c XX4321 to VPA swiggy@icici")
    assert result.category == LOW
    assert any("Scammers can copy" in note for note in result.notes)


def test_other_scripts_use_rules_only(engine):
    result = engine.messages.analyse("आपका खाता आज ब्लॉक हो जाएगा, तुरंत KYC अपडेट करें और ओटीपी बताएं")
    assert result.category in {HIGH, CRITICAL}
    assert result.uncertain
    assert result.score == round(100 * result.rule_score)
