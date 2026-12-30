"""
FastAPI Web Application Server for Single-Page Tamil Jadhagam (Thirukanitha).
Includes configurable per-IP rate limiting, PDF concurrency semaphore, payload
size caps, security headers, and optional Cloudflare Turnstile verification.
"""

from __future__ import annotations

import html
import os
import re
import threading
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from astro_engine import AccuracyGuardError, compute_jadhagam
from cities import resolve_timezone, search_places
from pdf_renderer import generate_pdf_bytes
from security import (
    SecurityConfig,
    SlidingWindowRateLimiter,
    extract_client_ip,
    verify_turnstile_token,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

CONFIG = SecurityConfig.from_env()
RATE_LIMITER = SlidingWindowRateLimiter(max_entries=CONFIG.max_tracked_ips)
PDF_SEMAPHORE = threading.BoundedSemaphore(CONFIG.pdf_max_concurrent)


def reload_security_config() -> SecurityConfig:
    """Reload SecurityConfig from environment variables (useful for runtime/test reconfiguration)."""
    global CONFIG, RATE_LIMITER, PDF_SEMAPHORE
    CONFIG = SecurityConfig.from_env()
    RATE_LIMITER = SlidingWindowRateLimiter(max_entries=CONFIG.max_tracked_ips)
    PDF_SEMAPHORE = threading.BoundedSemaphore(CONFIG.pdf_max_concurrent)
    app.title = f"{CONFIG.app_name} — Thirukanitha Tamil Jadhagam"
    return CONFIG


app = FastAPI(title=f"{CONFIG.app_name} — Thirukanitha Tamil Jadhagam")


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    # 1. Enforce strict body size limit on POST/PUT/PATCH to prevent memory-exhaustion payloads
    if request.method in ("POST", "PUT", "PATCH"):
        cl_header = request.headers.get("content-length")
        if cl_header:
            try:
                if int(cl_header) > CONFIG.max_body_bytes:
                    return JSONResponse(
                        status_code=413,
                        content={"error_type": "PAYLOAD_TOO_LARGE", "detail": "Request body exceeds maximum allowed size."},
                    )
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
        body = await request.body()
        if len(body) > CONFIG.max_body_bytes:
            return JSONResponse(
                status_code=413,
                content={"error_type": "PAYLOAD_TOO_LARGE", "detail": "Request body exceeds maximum allowed size."},
            )

    response = await call_next(request)

    # 2. Standard hardening security headers
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    return response


class JadhagamRequest(BaseModel):
    birth_date: str = Field(..., max_length=16, description="YYYY-MM-DD")
    birth_time: str = Field(..., max_length=16, description="HH:MM:SS or HH:MM (24h)")
    lat: float = Field(..., ge=-89.9, le=89.9)
    lon: float = Field(..., ge=-180.0, le=180.0)
    place_name: str = Field(default="", max_length=160)
    tz_name: Optional[str] = Field(default=None, max_length=80)
    tz_offset_hours: Optional[float] = Field(default=None, ge=-12.0, le=14.0)
    ayanamsa: str = Field(default="lahiri", max_length=32)
    node_type: str = Field(default="mean", max_length=16)
    sunrise_mode: str = Field(default="center", max_length=32)
    include_mandi: bool = Field(default=True)
    ref_date: Optional[str] = Field(default=None, max_length=16, description="YYYY-MM-DD for current Dasa Bukthi")
    name: str = Field(default="", max_length=120)
    gender: str = Field(default="", max_length=16)
    father_name: str = Field(default="", max_length=120)
    mother_name: str = Field(default="", max_length=120)
    address: str = Field(default="", max_length=200)
    occupation: str = Field(default="", max_length=200)
    other_details: str = Field(default="", max_length=200)
    community: str = Field(default="", max_length=200)
    kuladeivam: str = Field(default="", max_length=200)
    siblings: str = Field(default="", max_length=200)
    property_details: str = Field(default="", max_length=200)
    contact: str = Field(default="", max_length=200)
    sub_header: str = Field(default="", max_length=200)
    family_note: str = Field(default="", max_length=500)
    footer_note: str = Field(default="", max_length=250)
    turnstile_token: Optional[str] = Field(default=None, max_length=2048)


def _client_ip(request: Optional[Request]) -> str:
    if request is None:
        return "local-test"
    direct_host = request.client.host if request.client else None
    return extract_client_ip(dict(request.headers), direct_host, CONFIG.trust_proxy_headers)


def _rate_limit_response(retry_after: int, endpoint_label: str) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        headers={"Retry-After": str(retry_after)},
        content={
            "error_type": "RATE_LIMITED",
            "retry_after": retry_after,
            "detail": f"Too many {endpoint_label} requests. Please wait {retry_after} seconds and try again.",
            "detail_ta": f"அதிகப்படியான கோரிக்கைகள் அனுப்பப்பட்டுள்ளன. தயவுசெய்து {retry_after} வினாடிகள் காத்திருந்து மீண்டும் முயற்சிக்கவும்.",
        },
    )


def _check_rate_limit(request: Optional[Request], bucket: str, limit: int, window_sec: float, label: str) -> Optional[JSONResponse]:
    if not CONFIG.rate_limit_enabled:
        return None
    ip = _client_ip(request)
    allowed, retry_after = RATE_LIMITER.check(bucket, ip, limit, window_sec)
    if not allowed:
        return _rate_limit_response(retry_after, label)
    return None


def _accuracy_error_response(exc: AccuracyGuardError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error_type": "ACCURACY_GUARD",
            "reason": exc.reason,
            "detail": exc.message_en,
            "detail_ta": exc.message_ta,
            "bug_report_url": CONFIG.repo_issues_url,
        },
    )


def _run_calc(req: JadhagamRequest):
    tz_name = req.tz_name
    if not tz_name and req.tz_offset_hours is None:
        tz_name = resolve_timezone(req.lat, req.lon)
        if not tz_name:
            raise AccuracyGuardError(
                f"Could not automatically determine an exact timezone for coordinates ({req.lat:.4f}, {req.lon:.4f})"
            )
    return compute_jadhagam(
        birth_date_str=req.birth_date,
        birth_time_str=req.birth_time,
        lat=req.lat,
        lon=req.lon,
        place_name=req.place_name or f"{req.lat:.4f}, {req.lon:.4f}",
        tz_name=tz_name,
        tz_offset_hours=req.tz_offset_hours,
        ayanamsa_key=req.ayanamsa,
        node_type=req.node_type,
        sunrise_mode=req.sunrise_mode,
        include_mandi=req.include_mandi,
        ref_date_str=req.ref_date,
        name=req.name,
        gender=req.gender,
        father_name=req.father_name,
        mother_name=req.mother_name,
        sub_header=req.sub_header,
        family_note=req.family_note,
        footer_note=req.footer_note,
        additional_details={
            "address": req.address,
            "occupation": req.occupation,
            "other_details": req.other_details,
            "community": req.community,
            "kuladeivam": req.kuladeivam,
            "siblings": req.siblings,
            "property_details": req.property_details,
            "contact": req.contact,
        },
    )


@app.post("/api/jadhagam")
def api_jadhagam(req: JadhagamRequest, request: Request = None):
    limited = _check_rate_limit(request, "jadhagam_min", CONFIG.jadhagam_per_min, 60.0, "calculation")
    if limited is not None:
        return limited
    try:
        return _run_calc(req)
    except AccuracyGuardError as exc:
        return _accuracy_error_response(exc)
    except Exception as exc:
        return _accuracy_error_response(AccuracyGuardError(f"Unexpected calculation error: {exc}"))


@app.post("/api/pdf")
def api_pdf(req: JadhagamRequest, request: Request = None):
    # 1. Per-IP minute & hourly rate limits on expensive Chromium PDF endpoint
    limited_min = _check_rate_limit(request, "pdf_min", CONFIG.pdf_per_min, 60.0, "PDF")
    if limited_min is not None:
        return limited_min
    limited_hr = _check_rate_limit(request, "pdf_hr", CONFIG.pdf_per_hour, 3600.0, "PDF")
    if limited_hr is not None:
        return limited_hr

    # 2. Optional Cloudflare Turnstile human verification (active when both env keys are set)
    if CONFIG.turnstile_enabled:
        ip = _client_ip(request)
        if not verify_turnstile_token(CONFIG.turnstile_secret_key, req.turnstile_token or "", ip):
            return JSONResponse(
                status_code=403,
                content={
                    "error_type": "BOT_CHECK_FAILED",
                    "detail": "Human verification failed. Please refresh and try again.",
                },
            )

    # 3. Validate astrology calculation before claiming a Chromium PDF slot
    try:
        data = _run_calc(req)
    except AccuracyGuardError as exc:
        return _accuracy_error_response(exc)
    except Exception as exc:
        return _accuracy_error_response(AccuracyGuardError(f"Unexpected calculation error: {exc}"))

    # 4. Bounded PDF concurrency semaphore (protects Cloud Run & Raspberry Pi RAM)
    acquired = PDF_SEMAPHORE.acquire(timeout=CONFIG.pdf_queue_timeout_sec)
    if not acquired:
        return _rate_limit_response(5, "concurrent PDF")
    try:
        pdf_bytes = generate_pdf_bytes(
            data,
            pdf_title=CONFIG.pdf_title,
            default_footer=CONFIG.effective_pdf_footer,
            app_name=CONFIG.app_name,
        )
    except Exception as exc:
        return _accuracy_error_response(AccuracyGuardError(f"PDF rendering error: {exc}"))
    finally:
        PDF_SEMAPHORE.release()

    prefix = CONFIG.pdf_filename_prefix
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", req.name or "").strip("_")
    safe_date = re.sub(r"[^0-9-]+", "", req.birth_date or "") or "chart"
    filename = f"{prefix}_{safe_name}_{safe_date}.pdf" if safe_name else f"{prefix}_{safe_date}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/places")
def api_places(q: str = Query(default="", max_length=120), request: Request = None):
    limited = _check_rate_limit(request, "places_min", CONFIG.places_per_min, 60.0, "place search")
    if limited is not None:
        return limited
    return {
        "places": search_places(
            q,
            limit=10,
            allow_online=CONFIG.nominatim_enabled,
            nominatim_min_interval=CONFIG.nominatim_min_interval_sec,
        )
    }


@app.get("/api/timezone")
def api_timezone(lat: float = Query(..., ge=-89.9, le=89.9), lon: float = Query(..., ge=-180.0, le=180.0), request: Request = None):
    limited = _check_rate_limit(request, "places_min", CONFIG.places_per_min, 60.0, "timezone lookup")
    if limited is not None:
        return limited
    tz = resolve_timezone(lat, lon)
    if not tz:
        raise HTTPException(
            status_code=422,
            detail="Could not determine timezone for these coordinates. Please specify an IANA timezone or contact an admin.",
        )
    return {"tz": tz}


@app.get("/api/config")
def api_config():
    """Safe public configuration for the frontend."""
    return {
        "app_name": CONFIG.app_name,
        "app_subtitle": CONFIG.app_subtitle,
        "pdf_title": CONFIG.pdf_title,
        "site_domain": CONFIG.site_domain,
        "pdf_default_footer": CONFIG.effective_pdf_footer,
        "pdf_filename_prefix": CONFIG.pdf_filename_prefix,
        "repo_issues_url": CONFIG.repo_issues_url,
        "source_repo_url": CONFIG.source_repo_url,
        "turnstile_enabled": CONFIG.turnstile_enabled,
        "turnstile_site_key": CONFIG.turnstile_site_key if CONFIG.turnstile_enabled else "",
    }


@app.get("/api/health")
def api_health():
    return {
        "status": "ok",
        "ephemeris": "Swiss Ephemeris 3 (DE441)",
        "rate_limit_enabled": CONFIG.rate_limit_enabled,
        "pdf_max_concurrent": CONFIG.pdf_max_concurrent,
    }


@app.get("/license")
def get_license():
    license_path = os.path.join(BASE_DIR, "LICENSE")
    if os.path.isfile(license_path):
        return FileResponse(license_path, media_type="text/plain; charset=utf-8")
    raise HTTPException(status_code=404, detail="LICENSE not found")


if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _render_index_html() -> str:
    index_path = os.path.join(STATIC_DIR, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        tpl = f.read()
    source_repo_link = (
        f' · <a href="{html.escape(CONFIG.source_repo_url, quote=True)}" target="_blank" rel="noopener">Source Code</a>'
        if CONFIG.source_repo_url
        else ""
    )
    replacements = {
        "{{APP_NAME}}": html.escape(CONFIG.app_name, quote=True),
        "{{APP_SUBTITLE}}": html.escape(CONFIG.app_subtitle, quote=True),
        "{{PDF_TITLE}}": html.escape(CONFIG.pdf_title, quote=True),
        "{{SITE_DOMAIN}}": html.escape(CONFIG.site_domain, quote=True),
        "{{PDF_DEFAULT_FOOTER}}": html.escape(CONFIG.effective_pdf_footer, quote=True),
        "{{PDF_FILENAME_PREFIX}}": html.escape(CONFIG.pdf_filename_prefix, quote=True),
        "{{SOURCE_REPO_LINK}}": source_repo_link,
    }
    for token, value in replacements.items():
        tpl = tpl.replace(token, value)
    return tpl


@app.get("/")
def index():
    return HTMLResponse(content=_render_index_html(), headers={"Cache-Control": "no-cache"})
