"""Normalize a dependency URL to a literal loopback origin."""

import ipaddress
from urllib.parse import urlsplit


def loopback_origin(value: str, label: str) -> str:
    if not isinstance(value, str) or not value or any(char.isspace() or ord(char) < 32 for char in value):
        raise ValueError(f"{label} must be a loopback URL without whitespace")
    parsed = urlsplit(value)
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None
            or parsed.path not in ("", "/") or "?" in value or "#" in value):
        raise ValueError(f"{label} needs an HTTP(S) origin without credentials, path, query or fragment")
    hostname = "127.0.0.1" if parsed.hostname == "localhost" else parsed.hostname
    try:
        address = ipaddress.ip_address(hostname)
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"{label} needs a loopback address and valid port") from exc
    if not address.is_loopback or port == 0:
        raise ValueError(f"{label} needs a loopback address and positive port")
    host = f"[{address}]" if address.version == 6 else str(address)
    return f"{parsed.scheme}://{host}" + (f":{port}" if port is not None else "")
