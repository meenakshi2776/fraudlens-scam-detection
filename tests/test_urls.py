import numpy as np
import pytest

from ml.url.brands import find_brand, is_official
from ml.url.features import FEATURE_NAMES, extract_features
from ml.url.parse import InvalidURL, parse_url


@pytest.mark.parametrize(
    "bad",
    [
        "", "   ", "not a url", "http://", "ftp://files.example.com", "javascript:alert(1)",
        "http://localhost/admin", "http://exa mple.com", "http://-bad-.com", "http://a..com",
        "http://example.com:99999", "http://[::1", "x" * 3000, "nodots", "file:///etc/passwd",
    ],
)  # fmt: skip
def test_invalid_addresses_are_rejected(bad):
    with pytest.raises(InvalidURL):
        parse_url(bad)


def test_domain_extraction_understands_public_suffixes():
    url = parse_url("https://login.secure.example.co.in/a?b=1")
    assert (url.subdomain, url.registered_domain) == ("login.secure", "example.co.in")
    assert (url.path, url.query) == ("/a", "b=1")


def test_scheme_is_optional_and_defanged_links_work():
    assert parse_url("example.com/path").scheme_given is False
    assert parse_url("hxxp://example[.]com").host == "example.com"


@pytest.mark.parametrize(
    "raw", ["http://192.168.1.9/x", "http://3232235785/x", "http://0xC0A80109/"]
)
def test_ip_addresses_in_any_notation(raw):
    url = parse_url(raw)
    assert url.is_ip and url.host == "192.168.1.9"


def test_userinfo_does_not_hide_the_real_host():
    url = parse_url("https://www.sbi.co.in@evil.example.com/")
    assert url.has_userinfo and url.registered_domain == "example.com"


def test_features_match_their_names():
    features = extract_features(parse_url("http://10.0.0.1:8080/login.php?a=1&b=2"))
    named = dict(zip(FEATURE_NAMES, features, strict=True))
    assert named["is_ip"] == named["has_port"] == named["path_has_extension"] == 1
    assert named["query_parameters"] == 2
    assert np.isfinite(features).all()


def test_scheme_and_www_do_not_change_features():
    plain = extract_features(parse_url("http://example.com/a"))
    assert np.array_equal(plain, extract_features(parse_url("https://www.example.com/a/")))


@pytest.mark.parametrize(
    ("raw", "brand", "kind"),
    [
        ("https://paypa1.com", "paypal", "lookalike"),
        ("https://arnazon-offers.top", "amazon", "lookalike"),
        ("https://flipkarrt.com", "flipkart", "lookalike"),
        ("https://xn--pple-43d.com", "apple", "lookalike"),
        ("https://sbi-kyc.xyz", "sbi", "name"),
        ("https://secure-hdfc-login.top", "hdfc", "name"),
    ],
)
def test_brand_imitation(raw, brand, kind):
    url = parse_url(raw)
    match = find_brand(url.display_host, url.registered_domain)
    assert match and (match.brand, match.kind) == (brand, kind)


@pytest.mark.parametrize(
    "raw",
    ["https://www.amazon.in", "https://pineapple.com", "https://chaser.com", "https://jiomart.com"],
)
def test_real_and_unrelated_domains_are_not_imitation(raw):
    url = parse_url(raw)
    assert find_brand(url.display_host, url.registered_domain) is None


def test_user_content_on_a_brand_domain_is_not_official():
    assert is_official("google.com", "accounts.google.com")
    assert not is_official("google.com", "sites.google.com")
