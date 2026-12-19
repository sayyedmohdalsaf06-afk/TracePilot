"""Bounded read-only HTTP probes for the local single-user workspace."""
from time import monotonic
from urllib.parse import urlsplit, urlunsplit

import httpx


def local_endpoint(value: str) -> str:
    """Accept loopback IPs only; do not resolve hostnames or follow redirects."""
    try:
        parsed = urlsplit(value.strip())
        port = parsed.port
    except ValueError:
        raise ValueError("Enter a valid local HTTP URL") from None
    if (parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
            or parsed.username or parsed.password or parsed.fragment or parsed.query
            or (port is not None and not 1 <= port <= 65535)):
        raise ValueError("Use a local HTTP URL without credentials, query or fragment")
    host = "[::1]" if parsed.hostname == "::1" else "127.0.0.1"
    authority = host + (f":{port}" if port else "")
    return urlunsplit(("http", authority, parsed.path or "/", "", ""))


def probe(url: str) -> dict:
    endpoint = local_endpoint(url)
    start = monotonic()
    result = {"endpoint": endpoint, "status": "unreachable", "http_status": None, "duration_ms": None}
    try:
        # Stream headers only: endpoint bodies may contain private application data.
        with httpx.Client(timeout=3, follow_redirects=False, trust_env=False) as client:
            with client.stream("GET", endpoint) as response:
                result["http_status"] = response.status_code
                result["status"] = "responding" if 200 <= response.status_code < 300 else "http_error"
    except httpx.TimeoutException:
        result["status"] = "timeout"
    except httpx.RequestError:
        pass
    result["duration_ms"] = round((monotonic() - start) * 1000)
    return result
