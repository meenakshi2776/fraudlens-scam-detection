"""Production wrappers around the trained models."""

from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np

from ml.text.preprocess import PLACEHOLDER_TOKENS, TEMPORAL_RE, normalise
from ml.url.features import extract_features
from ml.url.parse import ParsedURL

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
READABLE_TOKENS = {
    "urltoken": "[link]",
    "phonetoken": "[phone number]",
    "emailtoken": "[email address]",
    "moneytoken": "[amount]",
    "numtoken": "[number]",
}


@dataclass(frozen=True)
class TermWeight:
    term: str
    weight: float  # positive pushes towards scam, negative towards legitimate


@dataclass(frozen=True)
class TextPrediction:
    probability: float
    terms: list[TermWeight]
    known_word_share: float
    word_count: int


class TextModel:
    def __init__(self, path: Path = MODELS_DIR / "text_model.joblib") -> None:
        pipeline = joblib.load(path)
        self._vectoriser, self._classifier = pipeline[0], pipeline[-1]
        self._names = self._vectoriser.get_feature_names_out()
        self._vocabulary = self._vectoriser.vocabulary_
        self._analyse = self._vectoriser.build_analyzer()

    def predict(self, text: str, top: int = 6) -> TextPrediction:
        clean = normalise(text)
        vector = self._vectoriser.transform([clean])
        probability = float(self._classifier.predict_proba(vector)[0, 1])

        # Counted on the original text: scripts such as Tamil or Devanagari lose their
        # vowel signs during normalisation and would otherwise look like very short text.
        written = [w for w in TEMPORAL_RE.sub(" ", text).split() if w[0].isalpha() and "@" not in w]
        words = [w for w in self._analyse(clean) if " " not in w and w not in "!?"]
        known = sum(w in self._vocabulary for w in words if w not in PLACEHOLDER_TOKENS)

        contributions = vector.data * self._classifier.coef_[0][vector.indices]
        order = np.argsort(-np.abs(contributions))
        terms = [
            TermWeight(self._readable(self._names[vector.indices[i]]), float(contributions[i]))
            for i in order[:top]
            if abs(contributions[i]) >= 0.05
        ]
        return TextPrediction(
            probability=probability,
            terms=terms,
            known_word_share=min(1.0, known / len(written)) if written else 0.0,
            word_count=len(written),
        )

    @staticmethod
    def _readable(term: str) -> str:
        return " ".join(READABLE_TOKENS.get(word, word) for word in term.split())


class URLModel:
    def __init__(self, path: Path = MODELS_DIR / "url_model.joblib") -> None:
        self._classifier = joblib.load(path)

    def predict(self, url: ParsedURL) -> float:
        return float(self._classifier.predict_proba(extract_features(url).reshape(1, -1))[0, 1])
