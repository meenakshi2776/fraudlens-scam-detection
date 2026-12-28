"""Checks the text of a message."""

import re

from app.config import MAX_MESSAGE_CHARS, MIN_MESSAGE_CHARS, RiskSettings
from app.services.actions import message_actions
from app.services.indicators import contains_one_time_code, find_indicators, is_routine_notice
from app.services.results import Analysis, Indicator
from app.services.risk import CRITICAL, HIGH, LOW, MEDIUM, categorise, combine_rules, risk_score
from app.services.url_analysis import URLAnalyser
from ml.inference import TextModel, TextPrediction
from ml.text.preprocess import EMAIL_RE, URL_RE
from ml.url.parse import InvalidURL

MAX_LINKS = 5
MIN_KNOWN_WORDS = 0.5
ROUTINE_FACTOR = 0.7
UNREADABLE_SUMMARY = (
    "Too little of this message could be understood to rate it. Do not treat it as safe."
)
SUMMARIES = {
    LOW: "No strong signs of a scam were found.",
    MEDIUM: "Some parts of this message deserve caution. Confirm it before you act.",
    HIGH: "This message has several features of a scam. Do not act on it.",
    CRITICAL: "This message closely matches known scam patterns. Do not act on it.",
}


class InvalidMessage(ValueError):
    """The text cannot be analysed. The message is safe to show users."""


def validate_message(text: str) -> str:
    text = text.replace("\x00", "").strip()
    if not text:
        raise InvalidMessage("Paste a message to check.")
    if len(text) > MAX_MESSAGE_CHARS:
        raise InvalidMessage(
            f"That message is {len(text):,} characters long. The limit is {MAX_MESSAGE_CHARS:,}."
        )
    if len(text) < MIN_MESSAGE_CHARS or not re.search(r"\w", text):
        raise InvalidMessage("That is too short to assess. Paste the full message.")
    return text


def extract_links(text: str) -> list[str]:
    without_emails = EMAIL_RE.sub(" ", text)
    links = [m[0].rstrip(".,;:!?)]}'\"") for m in URL_RE.finditer(without_emails)]
    return list(dict.fromkeys(link for link in links if " " not in link))[:MAX_LINKS]


def uses_other_script(text: str) -> bool:
    """True when most letters are outside the Latin alphabet."""
    letters = [c for c in text if c.isalpha()]
    return sum(c > "\u024f" for c in letters) > len(letters) / 2


class MessageAnalyser:
    def __init__(self, model: TextModel, urls: URLAnalyser, risk: RiskSettings) -> None:
        self._model = model
        self._urls = urls
        self._risk = risk

    def analyse(self, raw: str) -> Analysis:
        text = validate_message(raw)
        prediction = self._model.predict(text)
        indicators = find_indicators(text)
        links = self._check_links(text)
        indicators += self._link_indicators(links, bool(indicators))

        rule_score = combine_rules(i.weight for i in indicators)
        score = risk_score(prediction.probability, rule_score, self._risk)
        notes = []
        unread_script = uses_other_script(text)
        if unread_script:
            # The model was trained on English, so its output means nothing here.
            score = round(100 * rule_score)
            notes.append(
                "The model does not read this script, so only the written rules were used."
            )
        elif not indicators and is_routine_notice(text) and all(k["official"] for k in links):
            score = round(score * ROUTINE_FACTOR)
            notes.append(
                "This reads like a routine notice that asks for nothing, so the score is lowered. "
                "Scammers can copy such notices. Check your balance or order in the official app, "
                "and never return money because of a message."
            )
        category = categorise(score, self._risk)

        if contains_one_time_code(text):
            notes.append(
                "This looks like it contains a one-time code. If you did not request it, someone may "
                "be trying to use your account. Never pass the code on."
            )
        reasons = self._uncertainty(text, prediction, rule_score)
        summary = SUMMARIES[category]
        if category == LOW and (unread_script or prediction.known_word_share < MIN_KNOWN_WORDS):
            summary = UNREADABLE_SUMMARY
        return Analysis(
            kind="message",
            category=category,
            score=score,
            summary=summary,
            model_probability=prediction.probability,
            rule_score=rule_score,
            indicators=indicators,
            notes=notes,
            actions=message_actions(category, indicators),
            uncertain=bool(reasons),
            uncertainty_reasons=reasons,
            model_terms=[
                {"term": t.term, "direction": "scam" if t.weight > 0 else "legitimate"}
                for t in prediction.terms
            ],
            links=links,
        )

    def _check_links(self, text: str) -> list[dict]:
        checked = []
        for link in extract_links(text):
            try:
                result = self._urls.analyse(link)
            except InvalidURL:
                continue
            checked.append(
                {
                    "url": link,
                    "domain": result.details["domain"],
                    "category": result.category,
                    "score": result.score,
                    "reasons": [i.title for i in result.indicators],
                    "official": result.details["official_domain"],
                }
            )
        return checked

    @staticmethod
    def _link_indicators(links: list[dict], other_signs: bool) -> list[Indicator]:
        risky = [link for link in links if link["category"] in (HIGH, CRITICAL)]
        unverified = [link for link in links if link["category"] == MEDIUM]
        if risky:
            return [
                Indicator(
                    "suspicious_link",
                    "Contains a suspicious link",
                    "The URL checker rated a link in this message High or Critical Risk.",
                    0.6,
                    tuple(link["url"] for link in risky),
                )
            ]
        if unverified or (other_signs and any(not link["official"] for link in links)):
            shown = unverified or [link for link in links if not link["official"]]
            return [
                Indicator(
                    "link_present",
                    "Contains a link that could not be verified",
                    "The address is not clearly malicious, but it is not a recognised official site.",
                    0.2,
                    tuple(link["url"] for link in shown),
                )
            ]
        return []

    @staticmethod
    def _uncertainty(text: str, prediction: TextPrediction, rule_score: float) -> list[str]:
        reasons = []
        if uses_other_script(text):
            return [
                "This language is only partly supported. Common Hindi, Telugu and Tamil scam phrases "
                "are recognised, but many are not. FraudLens works best in English."
            ]
        if prediction.word_count < 4:
            reasons.append("The message is very short, so there is little to go on.")
        elif prediction.known_word_share < MIN_KNOWN_WORDS:
            reasons.append(
                "Much of this text is outside what the model has learned. It works best in English."
            )
        if 0.4 <= prediction.probability <= 0.6:
            reasons.append("The model is close to evenly split on this message.")
        elif prediction.probability >= 0.7 and rule_score == 0:
            reasons.append(
                "The model finds the wording similar to scams, but no specific warning sign was "
                "found. Genuine service messages can look like this."
            )
        elif prediction.probability < 0.4 and rule_score >= 0.5:
            reasons.append("The model and the rule-based checks disagree.")
        return reasons
