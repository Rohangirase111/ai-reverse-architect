"""Safety rules for reading websites and GitHub repositories.

Every network read passes through these checks first:
- only http and https addresses,
- no addresses that point to this computer, a private network, or cloud metadata,
- secret-looking text is hidden before it is stored or sent to the AI.

Limit: the address is checked before connecting. A host name could later resolve
to a different address (DNS rebinding). This is a student-level check, and the
README says so.
"""
import ipaddress
import re
import socket
from urllib.parse import urlsplit

ALLOWED_SCHEMES = {"http", "https"}
MAX_URL_LENGTH = 2000
BLOCKED_HOST_SUFFIXES = (".localhost", ".local", ".internal")

SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),  # Google API keys
    re.compile(r"ghp_[0-9A-Za-z]{30,}"),  # GitHub personal tokens
    re.compile(r"sk-[0-9A-Za-z]{20,}"),  # common AI provider keys
    # keyword and value pairs such as password=... or api_key: ...
    re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|token)\b(\s*[:=]\s*)\S+"),
]


class UnsafeAddressError(ValueError):
    """Raised when an address must not be read. The message is safe to show the user."""


def _is_public_ip(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%", 1)[0])  # drop IPv6 zone id such as %eth0
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


def validate_public_url(url: str) -> str:
    """Return the cleaned URL if it is a public http/https address, otherwise raise UnsafeAddressError."""
    cleaned = url.strip()
    if not cleaned or len(cleaned) > MAX_URL_LENGTH:
        raise UnsafeAddressError("The address is empty or too long.")
    parts = urlsplit(cleaned)
    scheme = parts.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise UnsafeAddressError("Only http and https addresses are allowed.")
    host = (parts.hostname or "").lower()
    if not host:
        raise UnsafeAddressError("The address has no host name.")
    if host == "localhost" or host.endswith(BLOCKED_HOST_SUFFIXES):
        raise UnsafeAddressError("Local and internal host names are not allowed.")
    port = parts.port or (443 if scheme == "https" else 80)
    try:
        results = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise UnsafeAddressError("The host name could not be resolved.") from exc
    for result in results:
        if not _is_public_ip(result[4][0]):
            raise UnsafeAddressError("The address points to a private, local, or internal network.")
    return cleaned


def redact_secrets(text: str) -> str:
    """Replace secret-looking text with [REDACTED]. Apply before storing or sending any read text."""
    redacted = text
    for pattern in SECRET_PATTERNS:
        if pattern.groups == 2:
            # keyword pattern: keep the keyword and the separator, hide only the value
            redacted = pattern.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED]", redacted)
        else:
            redacted = pattern.sub("[REDACTED]", redacted)
    return redacted