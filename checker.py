from __future__ import annotations

import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlparse


@dataclass
class CheckResult:
    url: str
    status: str
    status_code: str
    response_ms: float | None
    checked_at: str
    details: str


def normalize_url(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Enter a website address.")
    if "://" not in value:
        value = "https://" + value
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Enter a valid HTTP or HTTPS website address.")
    return value


def check_website(url: str, timeout: float = 8.0) -> CheckResult:
    checked_at = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "WesleyWebsiteUptimeMonitor/2.0"},
        method="GET",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read(1)
            elapsed = (time.perf_counter() - started) * 1000
            code = response.status
            return CheckResult(
                url, "UP" if 200 <= code < 400 else "DOWN",
                str(code), round(elapsed, 2), checked_at,
                response.reason or "Response received",
            )
    except urllib.error.HTTPError as error:
        elapsed = (time.perf_counter() - started) * 1000
        code = error.code
        # A 4xx response still confirms the server is reachable.
        return CheckResult(
            url, "UP" if code < 500 else "DOWN", str(code),
            round(elapsed, 2), checked_at, f"HTTP {code}: {error.reason}",
        )
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        elapsed = (time.perf_counter() - started) * 1000
        reason = getattr(error, "reason", error)
        return CheckResult(
            url, "DOWN", "—", round(elapsed, 2), checked_at, str(reason),
        )
