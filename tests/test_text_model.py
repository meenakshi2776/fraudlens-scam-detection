import pytest

from ml.inference import TextModel


@pytest.fixture(scope="module")
def model() -> TextModel:
    return TextModel()


def test_scam_scores_above_ordinary_chat(model):
    scam = model.predict("Dear customer your SBI account is blocked, update PAN at <URL>")
    chat = model.predict("The meeting moved to 3, the slides are in the shared folder")
    assert scam.probability > 0.9
    assert chat.probability < 0.2


def test_terms_explain_the_direction(model):
    prediction = model.predict("Claim your prize money, contact the bank urgently")
    assert prediction.terms
    assert any(t.weight > 0 for t in prediction.terms)
    assert all("token" not in t.term for t in prediction.terms)


def test_unknown_language_has_low_vocabulary_share(model):
    assert model.predict("நாளை மாலை வீட்டிற்கு வருகிறேன் அம்மா").known_word_share < 0.5


def test_text_without_words_is_handled(model):
    prediction = model.predict("12345678 !!!")
    assert 0 <= prediction.probability <= 1
    assert prediction.word_count == 0
