"""Read-only checks for the locally running SlotSync workshop endpoint."""
import os
import re
import shutil
import subprocess
import time
from collections import deque
from datetime import datetime, timezone
from threading import Lock
from urllib.parse import urlsplit

import httpx

_events = deque(maxlen=100)
_lock = Lock()
_PATH = "/api/v1/workshops"


def configured_endpoint():
    origin = os.environ.get("SLOTSYNC_ORIGIN", "http://127.0.0.1:3000")
    parsed = urlsplit(origin)
    if (parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
            or parsed.username or parsed.password or parsed.path not in {"", "/"}
            or parsed.query or parsed.fragment):
        raise ValueError("SLOTSYNC_ORIGIN must be a local HTTP origin")
    try:
        port = parsed.port
    except ValueError:
        raise ValueError("SLOTSYNC_ORIGIN has an invalid port") from None
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("SLOTSYNC_ORIGIN has an invalid port")
    # Connect to loopback directly even if localhost resolves unexpectedly.
    host = "[::1]" if parsed.hostname == "::1" else "127.0.0.1"
    return f"http://{host}" + (f":{port}" if port else "") + _PATH


def check():
    endpoint = configured_endpoint()
    start = time.monotonic()
    result = {"source": "slotsync", "check": "workshop_catalog",
              "endpoint": _PATH, "status": "unavailable", "http_status": None}
    try:
        with httpx.Client(timeout=5.0, follow_redirects=False, trust_env=False) as client:
            with client.stream("GET", endpoint, headers={"Accept": "application/json"}) as response:
                result["http_status"] = response.status_code
                content_type = response.headers.get("content-type", "").lower()
                if response.status_code == 200 and re.match(r"^application/json(?:\s*;|$)", content_type):
                    result["status"] = "responding"
                elif response.status_code == 200:
                    result["status"] = "unexpected_response"
                else:
                    result["status"] = "http_error"
    except httpx.TimeoutException:
        result["status"] = "timeout"
    except httpx.RequestError:
        result["status"] = "unreachable"
    result["duration_ms"] = round((time.monotonic() - start) * 1000)
    event = {"timestamp": datetime.now(timezone.utc).isoformat(), "check": result["check"],
             "status": result["status"], "http_status": result["http_status"],
             "duration_ms": result["duration_ms"]}
    with _lock:
        _events.append(event)
    return result


def recent_probe_events(limit=20):
    with _lock:
        events = list(_events)[-limit:]
    return {"source": "tracepilot_probe", "entries": events,
            "note": "Probe events recorded by TracePilot, not SlotSync application logs."}


# Only retain status codes for the fixed catalog route. Client addresses, query
# strings, arbitrary messages and other routes never enter investigation records.
_ACCESS = re.compile(
    r'^([0-9TZ:.-]+)\s+INFO:\s+[^\s]+ - "GET /api/v1/workshops HTTP/[0-9.]+" ([1-5][0-9]{2})(?:\s|$)'
)


def application_events():
    result = {"source": "slotsync_application", "status": "unavailable", "entries": [],
              "note": "Catalog access entries from the local SlotSync Docker container. Other log lines are excluded."}
    docker = shutil.which("docker")
    if not docker:
        result["reason"] = "docker_not_found"
        return result
    try:
        command = subprocess.run(
            [docker, "logs", "--tail", "100", "--timestamps", "slotsync-app-1"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=5, check=False,
        )
    except subprocess.TimeoutExpired:
        result["reason"] = "docker_timeout"
        return result
    except OSError:
        result["reason"] = "docker_unavailable"
        return result
    if command.returncode != 0:
        result["reason"] = "logs_unavailable"
        return result
    # Limit parsing of unexpectedly large log lines and do not store raw output.
    text = command.stdout[-262144:].decode("utf-8", errors="replace")
    for line in text.splitlines():
        match = _ACCESS.match(line)
        if match:
            result["entries"].append({"timestamp": match.group(1),
                                      "message": f"Workshop catalog HTTP {match.group(2)}",
                                      "http_status": int(match.group(2))})
    result["entries"] = result["entries"][-20:]
    result["status"] = "collected"
    return result
