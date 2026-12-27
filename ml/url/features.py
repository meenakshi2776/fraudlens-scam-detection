"""Lexical URL features. They need only the text of the address, so a link is
never opened.

HTTPS and a leading "www." are deliberately left out of the model. In the public
datasets they mostly record how each list was collected, and most phishing pages
use HTTPS today. The app still reports HTTPS as information.
"""

import math
import re
from collections import Counter

import numpy as np

from ml.url.brands import SHORTENERS, find_brand
from ml.url.parse import ParsedURL

SUSPICIOUS_WORDS = (
    "login", "signin", "logon", "verify", "verif", "secure", "account", "update", "confirm",
    "bank", "wallet", "password", "webscr", "support", "recover", "unlock", "suspend", "billing",
    "invoice", "payment", "refund", "reward", "claim", "gift", "bonus", "prize", "free", "kyc",
    "auth", "validate", "alert", "helpdesk", "airdrop", "connect",
)  # fmt: skip
WORD_RE = re.compile("|".join(sorted(SUSPICIOUS_WORDS, key=len, reverse=True)))
RISKY_SUFFIXES = {
    "xyz", "top", "icu", "tk", "ml", "ga", "cf", "gq", "buzz", "click", "link", "live", "online",
    "site", "shop", "club", "vip", "cc", "ws", "work", "rest", "cyou", "cfd", "sbs", "bond",
    "monster", "quest", "lol", "pw", "su", "win", "loan", "info", "support", "life",
}  # fmt: skip

FEATURE_NAMES = [
    "url_length", "host_length", "domain_length", "path_length", "query_length",
    "subdomain_count", "path_depth", "host_digits", "host_digit_ratio", "path_digit_ratio",
    "host_hyphens", "special_characters", "percent_encodings", "query_parameters",
    "domain_entropy", "longest_consonant_run", "vowel_ratio", "is_ip", "has_userinfo",
    "has_port", "is_punycode", "is_shortener", "free_hosting", "risky_suffix", "suffix_length",
    "host_words", "path_words", "brand_in_host", "path_has_extension", "domain_hyphenated",
]  # fmt: skip


def _entropy(text: str) -> float:
    if not text:
        return 0.0
    counts = Counter(text)
    return -sum(n / len(text) * math.log2(n / len(text)) for n in counts.values())


def _ratio(part: int, whole: int) -> float:
    return part / whole if whole else 0.0


def extract_features(url: ParsedURL) -> np.ndarray:
    host = url.host.removeprefix("www.")
    path = url.path.rstrip("/")
    name = url.domain or host
    host_digits = sum(c.isdigit() for c in host)
    letters = re.sub(r"[^a-z]", "", name)
    subdomains = [s for s in url.subdomain.split(".") if s and s != "www"]
    consonants = max((len(r) for r in re.findall(r"[bcdfghjklmnpqrstvwxyz]+", name)), default=0)
    rest = path + url.query
    values = [
        len(host) + len(path) + len(url.query),
        len(host),
        len(name),
        len(path),
        len(url.query),
        len(subdomains),
        path.count("/"),
        host_digits,
        _ratio(host_digits, len(host)),
        _ratio(sum(c.isdigit() for c in path), len(path)),
        host.count("-"),
        sum(not c.isalnum() and c not in "/.-" for c in rest),
        len(re.findall(r"%[0-9a-fA-F]{2}", url.original)),
        url.query.count("=") if url.query else 0,
        _entropy(name),
        consonants,
        _ratio(sum(c in "aeiou" for c in letters), len(letters)),
        url.is_ip,
        url.has_userinfo,
        url.port not in (None, 80, 443),
        "xn--" in host,
        url.registered_domain in SHORTENERS,
        bool(url.hosted_on),
        url.suffix.rsplit(".", 1)[-1] in RISKY_SUFFIXES,
        len(url.suffix),
        len(WORD_RE.findall(host)),
        len(WORD_RE.findall(rest.lower())),
        find_brand(url.display_host, url.registered_domain) is not None,
        bool(re.search(r"\.(?:php|html?|aspx?|jsp|cgi)$", path.lower())),
        "-" in name,
    ]
    return np.asarray(values, dtype=np.float32)
