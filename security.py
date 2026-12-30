"""
Configurable Anti-Abuse, Rate-Limiting, Concurrency, and Security Guardrails
for the Single-Page Tamil Jadhagam Server.

All limits are configurable via environment variables (see .env.example) so the
same codebase runs safely on both Google Cloud Run and Raspberry Pi.
"""

from __future__ import annotations

import json
import math
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from collections import OrderedDict, deque
from dataclasses import dataclass
from typing import Deque, Dict, Optional, Tuple


def _env_bool(key: str, default: bool) -> bool:
    raw = os.environ.get(key)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _env_int(key: str, default: int, minimum: int = 1) -> int:
    raw = os.environ.get(key)
    if raw is None or not raw.strip():
        return default
    try:
        return max(minimum, int(raw.strip()))
    except ValueError:
        return default


def _env_float(key: str, default: float, minimum: float = 0.0) -> float:
    raw = os.environ.get(key)
    if raw is None or not raw.strip():
        return default
    try:
        return max(minimum, float(raw.strip()))
    except ValueError:
        return default


def _env_str(key: str, default: str, max_len: int = 200) -> str:
    raw = os.environ.get(key)
    if raw is None:
        return default
    cleaned = raw.strip()
    return cleaned[:max_len] if cleaned else default


def _env_optional_str(key: str, max_len: int = 200) -> str:
    raw = os.environ.get(key, "").strip()
    return raw[:max_len]


def _sanitize_filename_prefix(raw: str, default: str = "jadhagam") -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", (raw or "").strip()).strip("_-").lower()
    return (cleaned[:32] or default)


def _sanitize_http_url(raw: str, default: str = "") -> str:
    cleaned = (raw or "").strip()[:300]
    if not cleaned:
        return default
    lower = cleaned.lower()
    if lower.startswith("https://") or lower.startswith("http://"):
        return cleaned
    return default


@dataclass(frozen=True)
class SecurityConfig:
    rate_limit_enabled: bool
    trust_proxy_headers: bool
    jadhagam_per_min: int
    pdf_per_min: int
    pdf_per_hour: int
    places_per_min: int
    pdf_max_concurrent: int
    pdf_queue_timeout_sec: float
    max_body_bytes: int
    max_tracked_ips: int
    nominatim_enabled: bool
    nominatim_min_interval_sec: float
    turnstile_site_key: str
    turnstile_secret_key: str
    repo_issues_url: str
    source_repo_url: str
    # Configurable branding (allows forks to rebrand via env vars without code changes)
    app_name: str
    app_subtitle: str
    pdf_title: str
    site_domain: str
    pdf_default_footer: str
    pdf_filename_prefix: str

    @classmethod
    def from_env(cls) -> "SecurityConfig":
        return cls(
            rate_limit_enabled=_env_bool("RATE_LIMIT_ENABLED", True),
            trust_proxy_headers=_env_bool("TRUST_PROXY_HEADERS", True),
            jadhagam_per_min=_env_int("RATE_LIMIT_JADHAGAM_PER_MIN", 30),
            pdf_per_min=_env_int("RATE_LIMIT_PDF_PER_MIN", 5),
            pdf_per_hour=_env_int("RATE_LIMIT_PDF_PER_HOUR", 30),
            places_per_min=_env_int("RATE_LIMIT_PLACES_PER_MIN", 40),
            pdf_max_concurrent=_env_int("PDF_MAX_CONCURRENT", 2),
            pdf_queue_timeout_sec=_env_float("PDF_QUEUE_TIMEOUT_SEC", 10.0, minimum=0.1),
            max_body_bytes=_env_int("MAX_BODY_BYTES", 8192, minimum=1024),
            max_tracked_ips=_env_int("RATE_LIMIT_MAX_TRACKED_IPS", 10000, minimum=100),
            nominatim_enabled=_env_bool("NOMINATIM_ENABLED", True),
            nominatim_min_interval_sec=_env_float("NOMINATIM_MIN_INTERVAL_SEC", 1.1, minimum=0.0),
            turnstile_site_key=os.environ.get("TURNSTILE_SITE_KEY", "").strip(),
            turnstile_secret_key=os.environ.get("TURNSTILE_SECRET_KEY", "").strip(),
            repo_issues_url=_sanitize_http_url(
                os.environ.get("REPO_ISSUES_URL", ""),
                default="https://github.com/kavinduraisamy/tamil-jadhagam/issues",
            ),
            source_repo_url=_sanitize_http_url(
                os.environ.get("SOURCE_REPO_URL", ""),
                default="https://github.com/kavinduraisamy/tamil-jadhagam",
            ),
            app_name=_env_str("APP_NAME", "EasyJathagam", max_len=80),
            app_subtitle=_env_str(
                "APP_SUBTITLE",
                "தமிழ் ஒரு பக்க ஜாதகம் · திருக்கணிதம் · Swiss Ephemeris 3 (DE441)",
                max_len=160,
            ),
            pdf_title=_env_str("PDF_TITLE", "திருக்கணித ஜாதகம்", max_len=80),
            site_domain=_env_optional_str("SITE_DOMAIN", max_len=120),
            pdf_default_footer=_env_optional_str("PDF_DEFAULT_FOOTER", max_len=200),
            pdf_filename_prefix=_sanitize_filename_prefix(
                os.environ.get("PDF_FILENAME_PREFIX", ""), default="jadhagam"
            ),
        )

    @property
    def turnstile_enabled(self) -> bool:
        return bool(self.turnstile_site_key and self.turnstile_secret_key)

    @property
    def effective_pdf_footer(self) -> str:
        if self.pdf_default_footer:
            return self.pdf_default_footer
        if self.site_domain:
            return f"{self.site_domain} · திருக்கணித கம்ப்யூட்டர் ஜாதகம்"
        return f"{self.app_name} · திருக்கணித கம்ப்யூட்டர் ஜாதகம்"


class SlidingWindowRateLimiter:
    """
    Thread-safe, O(1) memory-bounded sliding-window rate limiter keyed by (bucket, client_ip).
    Uses OrderedDict LRU eviction so spoofed-IP floods stay strictly O(1) per request.
    """

    def __init__(self, max_entries: int = 10000) -> None:
        self._lock = threading.Lock()
        self._buckets: "OrderedDict[Tuple[str, str], Deque[float]]" = OrderedDict()
        self._max_entries = max_entries

    def check(self, bucket: str, client_ip: str, limit: int, window_sec: float) -> Tuple[bool, int]:
        """
        Check and record a request for (bucket, client_ip).
        Returns (allowed: bool, retry_after_sec: int).
        """
        now = time.monotonic()
        cutoff = now - window_sec
        key = (bucket, client_ip)

        with self._lock:
            dq = self._buckets.get(key)
            if dq is None:
                while len(self._buckets) >= self._max_entries:
                    self._buckets.popitem(last=False)
                dq = deque()
                self._buckets[key] = dq
            else:
                self._buckets.move_to_end(key)

            while dq and dq[0] <= cutoff:
                dq.popleft()

            if len(dq) >= limit:
                retry_after = max(1, int(math.ceil(dq[0] + window_sec - now)))
                return False, retry_after

            dq.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


def extract_client_ip(headers: Dict[str, str], direct_host: Optional[str], trust_proxy: bool) -> str:
    """
    Extract client IP safely.
    When behind Cloudflare / Cloud Run load balancers (TRUST_PROXY_HEADERS=true),
    prefers CF-Connecting-IP, then the first entry of X-Forwarded-For.
    """
    if trust_proxy:
        lower = {k.lower(): v for k, v in headers.items()}
        cf_ip = lower.get("cf-connecting-ip", "").strip()
        if cf_ip:
            return cf_ip[:64]
        xff = lower.get("x-forwarded-for", "").strip()
        if xff:
            first = xff.split(",")[0].strip()
            if first:
                return first[:64]
    return (direct_host or "unknown")[:64]


def verify_turnstile_token(secret_key: str, token: str, client_ip: str = "") -> bool:
    """Verify a Cloudflare Turnstile response token against Cloudflare's siteverify API."""
    if not token or not secret_key:
        return False
    payload = urllib.parse.urlencode({
        "secret": secret_key,
        "response": token,
        "remoteip": client_ip,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://challenges.cloudflare.com/turnstile/v0/siteverify",
        data=payload,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return bool(data.get("success"))
    except Exception:
        return False
