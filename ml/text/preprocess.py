"""Text normalisation shared by training and production.

The IMC'25 smishing corpus was anonymised before release: links, phone numbers,
dates and many names were replaced with tags such as <URL> or <DATE_TIME>. The
legitimate corpora were not. Left alone, a classifier would learn "has a tag"
means scam and "contains a date" means legitimate. Everything here exists to
make both classes look the same with respect to those artefacts.
"""

import html
import re
import unicodedata

URL_RE = re.compile(
    r"(?:https?|hxxps?|ftp)\s?:\s?/\s?/\s?[^\s<>\"']+|\bwww\s?\.\s?[^\s<>\"']+"
    r"|\b(?:[a-z0-9-]+\.)+(?:com|net|org|info|biz|co|in|io|me|ly|gd|xyz|top|site|online|shop|app|"
    r"dev|link|live|club|vip|icu|cc|ws|uk|us|ng|ru|cn|page|website|click|store|tech|gov|edu)"
    r"\b(?:/[^\s<>\"']*)?",
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r"\b[\w.+-]+\s?@\s?[\w-]+(?:\s?\.\s?[\w-]+)+", re.IGNORECASE)
MONEY_RE = re.compile(
    r"(?:rs\.?|inr|usd|us\$|ngn|gbp|eur|aud|\$|£|€|₹)\s?\d[\d,.]*\s?(?:/-)?"
    r"(?:\s?(?:k|lakhs?|lacs?|crores?|cr|million|billion|m)\b)?"
    r"|\b\d[\d,.]*\s?(?:rupees|dollars|pounds|euros|naira|usd|inr|lakhs?|crores?|million|billion)\b",
    re.IGNORECASE,
)
PHONE_RE = re.compile(r"(?<![\w])\+?\d(?:[\s().-]?\d){7,14}(?!\w)")
MASKED_NUMBER_RE = re.compile(r"\b(?:\d*[x*]{2,}\d*)+\b", re.IGNORECASE)
NUMBER_RE = re.compile(r"\b\d[\d,.:/-]*(?:st|nd|rd|th|am|pm|hrs?|mins?)?\b")

# Dates were removed from the scam corpus, so temporal words carry label leakage.
TEMPORAL_RE = re.compile(
    r"\b(?:today|tonight|tomorrow|yesterday|now|currently|(?:mon|tues|wednes|thurs|fri|satur|sun)day"
    r"|mon|tue|wed|thu|fri|sat|sun|january|february|march|april|may|june|july|august|september"
    r"|october|november|december|jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec"
    r"|morning|evening|night|noon|midnight|hours?|hrs?|minutes?|mins?|days?|weeks?|months?|years?"
    r"|daily|weekly|monthly|yearly|annual|am|pm|this|next|last|the past)\b",
    re.IGNORECASE,
)

TAG_REPLACEMENTS = [
    (re.compile(r"<\s*URL\s*>"), " urltoken "),
    (re.compile(r"<\s*PHONE_NUMBER\s*>"), " phonetoken "),
    (re.compile(r"<\s*EMAIL_ADDRESS\s*>"), " emailtoken "),
    (
        re.compile(
            r"<\s*(?:US_DRIVER_LICENSE|US_BANK_NUMBER|UK_NHS|US_PASSPORT|US_SSN|US_ITIN"
            r"|CREDIT_CARD|MEDICAL_LICENSE|IP_ADDRESS|CRYPTO)\s*>"
        ),
        " numtoken ",
    ),
    (re.compile(r"<\s*[A-Z][A-Z_ ]{1,24}\s*>"), " "),
]
ZERO_WIDTH_RE = re.compile("[\u200b-\u200f\u2060\ufeff\u00ad]")

PLACEHOLDER_TOKENS = {"urltoken", "phonetoken", "emailtoken", "moneytoken", "numtoken"}
MAX_CHARS = 1500


def clean_unicode(text: str) -> str:
    text = unicodedata.normalize("NFKC", html.unescape(text))
    return ZERO_WIDTH_RE.sub("", text)


def normalise(text: str) -> str:
    """Return the lowercase, artefact-free form that the vectoriser sees."""
    text = clean_unicode(text)[:MAX_CHARS]
    for pattern, replacement in TAG_REPLACEMENTS:
        text = pattern.sub(replacement, text)
    text = EMAIL_RE.sub(" emailtoken ", text)
    text = URL_RE.sub(" urltoken ", text)
    text = MONEY_RE.sub(" moneytoken ", text)
    text = PHONE_RE.sub(" phonetoken ", text)
    text = MASKED_NUMBER_RE.sub(" numtoken ", text)
    text = NUMBER_RE.sub(" numtoken ", text)
    text = TEMPORAL_RE.sub(" ", text.lower())
    text = re.sub(r"[^\w\s!?']|_", " ", text)
    text = re.sub(r"(\b\w+token\b)(?:\s+\1)+", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()
