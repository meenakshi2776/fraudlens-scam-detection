"""Brands that are commonly impersonated, with the domains they really use."""

import re
from dataclasses import dataclass

# Only list domains the brand controls outright. User-generated hosts such as
# sites.google.com are handled separately in SHARED_HOSTS.
OFFICIAL_DOMAINS: dict[str, tuple[str, ...]] = {
    "sbi": ("sbi.co.in", "onlinesbi.sbi", "onlinesbi.com", "sbicard.com", "bank.sbi"),
    "hdfc": ("hdfcbank.com", "hdfc.com", "hdfcbank.bank.in", "hdfclife.com"),
    "icici": ("icicibank.com", "icicidirect.com", "icici.bank.in", "iciciprulife.com"),
    "axisbank": ("axisbank.com", "axis.bank.in"),
    "kotak": ("kotak.com", "kotak.bank.in"),
    "pnb": ("pnbindia.in", "pnb.bank.in"),
    "paytm": ("paytm.com", "paytm.in", "paytmbank.com"),
    "phonepe": ("phonepe.com",),
    "npci": ("npci.org.in", "bhimupi.org.in"),
    "uidai": ("uidai.gov.in",),
    "aadhaar": ("uidai.gov.in",),
    "irctc": ("irctc.co.in", "irctc.com"),
    "indiapost": ("indiapost.gov.in",),
    "incometax": ("incometax.gov.in", "incometaxindia.gov.in"),
    "flipkart": ("flipkart.com",),
    "myntra": ("myntra.com",),
    "airtel": ("airtel.in", "airtel.com"),
    "jio": ("jio.com",),
    "naukri": ("naukri.com",),
    "bluedart": ("bluedart.com",),
    "delhivery": ("delhivery.com",),
    "amazon": (
        "amazon.com", "amazon.in", "amazon.co.uk", "amazon.de", "amazon.fr", "amazon.ca",
        "amazon.es", "amazon.it", "amazon.co.jp", "amazon.com.au", "amazonaws.com",
        "amazon.jobs", "amazonpay.in", "media-amazon.com",
    ),
    "google": ("google.com", "google.co.in", "google.co.uk", "googleapis.com", "withgoogle.com"),
    "gmail": ("gmail.com",),
    "youtube": ("youtube.com",),
    "microsoft": ("microsoft.com", "microsoftonline.com"),
    "outlook": ("outlook.com",),
    "office365": ("office.com", "office365.com"),
    "apple": ("apple.com",),
    "icloud": ("icloud.com",),
    "paypal": ("paypal.com", "paypal.me", "paypalobjects.com"),
    "netflix": ("netflix.com",),
    "facebook": ("facebook.com", "facebook.net"),
    "instagram": ("instagram.com",),
    "whatsapp": ("whatsapp.com", "whatsapp.net"),
    "telegram": ("telegram.org",),
    "linkedin": ("linkedin.com",),
    "metamask": ("metamask.io",),
    "coinbase": ("coinbase.com",),
    "binance": ("binance.com",),
    "wellsfargo": ("wellsfargo.com",),
    "chase": ("chase.com",),
    "hsbc": ("hsbc.com", "hsbc.co.uk", "hsbc.co.in", "hsbc.bank.in"),
    "dhl": ("dhl.com", "dhl.de"),
    "fedex": ("fedex.com",),
    "usps": ("usps.com",),
}  # fmt: skip

# Anyone can publish under these, so an official domain says nothing about the page.
SHARED_HOSTS = {
    "sites.google.com", "docs.google.com", "drive.google.com", "forms.google.com",
    "storage.googleapis.com", "firebasestorage.googleapis.com", "script.google.com",
    "s3.amazonaws.com", "amazonaws.com", "forms.office.com", "translate.google.com",
}  # fmt: skip

SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "t.ly", "ow.ly",
    "bit.do", "shorturl.at", "rebrand.ly", "buff.ly", "s.id", "v.gd", "tiny.cc", "bitly.ws",
    "shrtco.de", "n9.cl", "soo.gd", "clck.ru", "qr.ae", "lnkd.in", "adf.ly", "linktr.ee",
}  # fmt: skip

_SHORT_TOKENS = {b for b in OFFICIAL_DOMAINS if len(b) <= 5}
_LOOKALIKE_DIGITS = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t"})
_CONFUSABLES = str.maketrans(
    {"а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "і": "i", "ӏ": "l",
     "ѕ": "s", "ԁ": "d", "ո": "n", "ɑ": "a", "ı": "i", "ł": "l", "ö": "o", "ó": "o", "á": "a",
     "à": "a", "é": "e", "è": "e", "í": "i", "ü": "u", "ú": "u", "ñ": "n", "ç": "c"}
)  # fmt: skip


@dataclass(frozen=True)
class BrandMatch:
    brand: str
    fragment: str
    kind: str  # "name" when the brand is spelled correctly, "lookalike" when it is imitated

    @property
    def official(self) -> str:
        return OFFICIAL_DOMAINS[self.brand][0]


def is_official(registered_domain: str, host: str) -> bool:
    if host in SHARED_HOSTS or any(host.endswith("." + shared) for shared in SHARED_HOSTS):
        return False
    return any(registered_domain in domains for domains in OFFICIAL_DOMAINS.values())


def _one_edit_apart(a: str, b: str) -> bool:
    """True for a single substitution, insertion, deletion or adjacent swap."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        differing = [i for i in range(len(a)) if a[i] != b[i]]
        if len(differing) == 1:
            return True
        return (
            len(differing) == 2
            and differing[1] == differing[0] + 1
            and a[differing[0]] == b[differing[1]]
            and a[differing[1]] == b[differing[0]]
        )
    longer, shorter = (a, b) if len(a) > len(b) else (b, a)
    return any(longer[:i] + longer[i + 1 :] == shorter for i in range(len(longer)))


def find_brand(display_host: str, registered_domain: str) -> BrandMatch | None:
    """Find a brand used, or imitated, in a host that the brand does not own."""
    if any(registered_domain in domains for domains in OFFICIAL_DOMAINS.values()):
        return None
    labels = display_host.lower().split(".")
    tokens = [t for label in labels[:-1] or labels for t in re.split(r"[-_]", label) if t]
    for token in tokens:
        plain = token.translate(_CONFUSABLES)
        skeleton = plain.translate(_LOOKALIKE_DIGITS).replace("rn", "m").replace("vv", "w")
        for brand in OFFICIAL_DOMAINS:
            exact = token == brand or (brand not in _SHORT_TOKENS and brand in token)
            if exact:
                return BrandMatch(brand, token, "name")
            if skeleton == brand or (len(brand) >= 6 and brand in skeleton and brand not in token):
                return BrandMatch(brand, token, "lookalike")
            if len(brand) >= 6 and _one_edit_apart(skeleton, brand):
                return BrandMatch(brand, token, "lookalike")
    return None
