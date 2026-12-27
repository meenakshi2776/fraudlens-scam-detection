"""Checks a web address without opening it."""

from app.config import RiskSettings
from app.services.actions import url_actions
from app.services.results import Analysis, Indicator
from app.services.risk import CRITICAL, HIGH, LOW, MEDIUM, categorise, combine_rules, risk_score
from ml.inference import URLModel
from ml.reputation import KNOWN_PHISHING_FILE, POPULAR_FILE, SNAPSHOT_DATE, HostList
from ml.url.brands import SHORTENERS, find_brand, is_official
from ml.url.features import RISKY_SUFFIXES, WORD_RE
from ml.url.parse import ParsedURL, parse_url

LISTED_SCORE = 95
OFFICIAL_MAX_SCORE = 10
POPULAR_FACTOR = 0.5

SUMMARIES = {
    LOW: "The address has no strong signs of phishing.",
    MEDIUM: "Some features of this address are unusual. Confirm it before you use it.",
    HIGH: "This address looks like phishing. Do not open it.",
    CRITICAL: "This address shows strong signs of phishing. Do not open it.",
}


def url_indicators(url: ParsedURL) -> list[Indicator]:
    found = []

    def add(id: str, title: str, explanation: str, weight: float, *fragments: str) -> None:
        found.append(Indicator(id, title, explanation, weight, fragments))

    brand = find_brand(url.display_host, url.registered_domain)
    if brand and brand.kind == "lookalike":
        add(
            "lookalike_domain",
            "Imitates a known brand's spelling",
            f"This closely resembles “{brand.brand}”, whose official site is {brand.official}.",
            0.7,
            brand.fragment,
        )
    elif brand:
        add(
            "brand_not_official",
            "Uses a brand name on another domain",
            f"The address mentions “{brand.brand}” but belongs to {url.registered_domain}. "
            f"The official site is {brand.official}.",
            0.5,
            brand.fragment,
        )
    if url.is_ip:
        add(
            "ip_address",
            "Uses a numeric IP address",
            "Public services use a domain name. A bare number hides who runs the site.",
            0.6,
            url.host,
        )
    if url.has_userinfo:
        add(
            "userinfo",
            "Hides the real address behind an @ sign",
            f"Everything before the @ is ignored by the browser. The real destination is {url.host}.",
            0.7,
            "@",
        )
    if url.host.startswith("xn--") or ".xn--" in url.host:
        add(
            "international_characters",
            "Uses international look-alike characters",
            "Letters from other alphabets can look identical to English ones.",
            0.3,
            url.display_host,
        )
    if url.registered_domain in SHORTENERS:
        add(
            "shortened_link",
            "Shortened link",
            "The real destination is hidden, so the page itself cannot be assessed here.",
            0.35,
            url.host,
        )
    if url.hosted_on and not is_official(url.registered_domain, url.host):
        add(
            "free_hosting",
            "Hosted on a shared platform",
            f"Anyone can publish on {url.hosted_on}. Banks and large companies use their own domain.",
            0.25,
            url.hosted_on,
        )
    ending = url.suffix.rsplit(".", 1)[-1]
    if ending in RISKY_SUFFIXES:
        add(
            "risky_ending",
            f"Domain ending often used for phishing (.{ending})",
            "These endings are cheap to register in bulk. Many honest sites use them too.",
            0.2,
            f".{ending}",
        )
    subdomains = [s for s in url.subdomain.split(".") if s and s != "www"]
    if len(subdomains) >= 3:
        add(
            "many_subdomains",
            "Unusually many subdomains",
            f"Long prefixes can push the real domain, {url.registered_domain}, out of view.",
            0.3,
            url.subdomain,
        )
    words = list(dict.fromkeys(WORD_RE.findall(url.host)))
    if words:
        add(
            "bait_words",
            "Bait words in the domain",
            "Words such as “verify” or “secure” in the domain itself are typical of phishing.",
            0.25,
            *words[:3],
        )
    if url.display_host.count("-") >= 3:
        add("many_hyphens", "Several hyphens in the domain",
            "Phishing domains often chain words together with hyphens.", 0.2, url.host)  # fmt: skip
    if len(url.original) > 120:
        add("long_url", "Very long address",
            f"At {len(url.original)} characters, the important part is easy to miss.", 0.1)  # fmt: skip
    if url.original.count("%") >= 5:
        add("heavy_encoding", "Heavily encoded characters",
            "Percent-encoding can disguise what an address contains.", 0.15)  # fmt: skip
    if url.port not in (None, 80, 443):
        add("unusual_port", "Unusual port number",
            "Public websites rarely use a custom port.", 0.25, f":{url.port}")  # fmt: skip
    return found


class URLAnalyser:
    def __init__(self, model: URLModel, risk: RiskSettings, use_lists: bool = True) -> None:
        self._model = model
        self._risk = risk
        # Validation turns the lists off: the test URLs come from the same sources.
        self._known_phishing = HostList(KNOWN_PHISHING_FILE) if use_lists else ()
        self._popular = HostList(POPULAR_FILE) if use_lists else ()

    def analyse(self, raw: str) -> Analysis:
        url = parse_url(raw)
        official = is_official(url.registered_domain, url.host)
        listed = url.host in self._known_phishing
        indicators = [] if official else url_indicators(url)
        probability = self._model.predict(url)
        rule_score = combine_rules(i.weight for i in indicators)
        score = risk_score(probability, rule_score, self._risk)

        notes = []
        popular = url.host in self._popular
        if official:
            score = min(score, OFFICIAL_MAX_SCORE)
            notes.append(
                f"{url.registered_domain} is on FraudLens's list of official brand domains, so the "
                "score is capped."
            )
        elif popular and not listed and url.registered_domain not in SHORTENERS:
            score = round(score * POPULAR_FACTOR)
            notes.append(
                "This host is among the 100,000 most visited sites (Chrome UX Report, November "
                "2026), so the score is halved. Popular sites can still carry harmful pages."
            )
        if listed:
            score = max(score, LISTED_SCORE)
            indicators.insert(
                0,
                Indicator(
                    "known_phishing",
                    "On a public phishing list",
                    f"This host was listed as active phishing by Phishing.Database on {SNAPSHOT_DATE}.",
                    0.95,
                    (url.host,),
                ),
            )
        notes.append(self._https_note(url))

        category = categorise(score, self._risk)
        reasons = self._uncertainty(url, probability, rule_score, official, listed)
        brand = find_brand(url.display_host, url.registered_domain)
        return Analysis(
            kind="url",
            category=category,
            score=score,
            summary=SUMMARIES[category],
            model_probability=probability,
            rule_score=rule_score,
            indicators=indicators,
            notes=notes,
            actions=url_actions(category, brand.official if brand else None),
            uncertain=bool(reasons),
            uncertainty_reasons=reasons,
            details={
                "domain": url.registered_domain,
                "host": url.display_host,
                "https": url.scheme == "https" if url.scheme_given else None,
                "official_domain": official,
            },
        )

    @staticmethod
    def _https_note(url: ParsedURL) -> str:
        if not url.scheme_given:
            return "No http:// or https:// was given, so encryption could not be checked."
        if url.scheme == "https":
            return (
                "It uses HTTPS. That encrypts the connection but does not make a site trustworthy."
            )
        return "It uses plain HTTP, so anything typed there can be read in transit."

    @staticmethod
    def _uncertainty(url, probability, rule_score, official, listed) -> list[str]:
        if official or listed:
            return []
        reasons = []
        if url.registered_domain in SHORTENERS:
            reasons.append("A shortened link hides its real destination.")
        elif 0.35 <= probability <= 0.65:
            reasons.append("The model is close to evenly split on this address.")
        elif probability >= 0.8 and rule_score < 0.1:
            reasons.append(
                "The model finds the address unusual, but no specific warning sign explains why."
            )
        return reasons
