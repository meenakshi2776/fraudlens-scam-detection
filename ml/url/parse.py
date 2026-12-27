"""URL validation and splitting. Nothing in this module touches the network."""

import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit

import tldextract

MAX_URL_LENGTH = 2048
_extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)
_HOST_LABEL = re.compile(r"^(?!-)[a-z0-9_-]{1,63}(?<!-)$")


class InvalidURL(ValueError):
    """The input cannot be read as a web address. The message is safe to show users."""


@dataclass(frozen=True)
class ParsedURL:
    original: str
    scheme: str
    scheme_given: bool
    host: str
    port: int | None
    path: str
    query: str
    has_userinfo: bool
    is_ip: bool
    subdomain: str
    domain: str
    suffix: str
    hosted_on: str

    @property
    def registered_domain(self) -> str:
        """Domain under a public registry suffix, e.g. example.co.in. IPs return the host."""
        return f"{self.domain}.{self.suffix}" if self.suffix and self.domain else self.host

    @property
    def display_host(self) -> str:
        try:
            return self.host.encode("ascii").decode("idna")
        except UnicodeError:
            return self.host


def _as_ip(host: str) -> str | None:
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    if re.fullmatch(r"\d{8,10}|0x[0-9a-f]{8}", host):  # decimal or hex encoded IPv4
        value = int(host, 0)
        if value <= 0xFFFFFFFF:
            return str(ipaddress.ip_address(value))
    return None


def parse_url(raw: str) -> ParsedURL:
    text = raw.strip().strip("<>\"'")
    if not text:
        raise InvalidURL("Enter a website address to check.")
    if len(text) > MAX_URL_LENGTH:
        raise InvalidURL(f"That address is longer than {MAX_URL_LENGTH} characters.")
    if re.search(r"\s", text):
        raise InvalidURL("A website address cannot contain spaces. Enter one address at a time.")

    # Undo the usual "defanging" people apply when sharing dangerous links.
    text = re.sub(r"^hxxp", "http", text, flags=re.IGNORECASE)
    text = text.replace("[.]", ".").replace("(.)", ".")

    scheme_match = re.match(r"^([a-z][a-z0-9+.-]*)://", text, re.IGNORECASE)
    if scheme_match and scheme_match[1].lower() not in ("http", "https"):
        raise InvalidURL("Only http and https website addresses can be checked.")
    if not scheme_match and re.match(r"^(javascript|data|file|mailto|tel|vbscript):", text, re.I):
        raise InvalidURL("Only http and https website addresses can be checked.")

    try:
        parts = urlsplit(text if scheme_match else f"http://{text}")
        host, port = (parts.hostname or "").rstrip("."), parts.port
    except ValueError as error:
        raise InvalidURL("That does not look like a valid website address.") from error

    ip = _as_ip(host)
    if ip:
        host = ip
        subdomain = domain = suffix = hosted_on = ""
    else:
        try:
            host = host.encode("ascii").decode() if host.isascii() else host.encode("idna").decode()
        except UnicodeError as error:
            raise InvalidURL("That does not look like a valid website address.") from error
        if len(host) > 253 or not all(_HOST_LABEL.match(label) for label in host.split(".")):
            raise InvalidURL("That does not look like a valid website address.")
        registry = _extract(host)
        if not registry.suffix or not registry.domain:
            raise InvalidURL("That address has no recognised domain ending such as .com or .in.")
        subdomain, domain, suffix = registry.subdomain, registry.domain, registry.suffix
        private = _extract(host, include_psl_private_domains=True)
        hosted_on = private.suffix if private.suffix != registry.suffix else ""

    return ParsedURL(
        original=raw.strip(),
        scheme=parts.scheme.lower(),
        scheme_given=bool(scheme_match),
        host=host,
        port=port,
        path=unquote(parts.path),
        query=parts.query,
        has_userinfo="@" in parts.netloc,
        is_ip=bool(ip),
        subdomain=subdomain,
        domain=domain,
        suffix=suffix,
        hosted_on=hosted_on,
    )
