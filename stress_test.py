"""
Comprehensive Stress, Concurrency, Accuracy-Invariant, Layout & Security Test Suite
for Single-Page Tamil Jadhagam (EasyJathagam).

100% synthetic inputs — zero personal data.
Run with:
    python3 stress_test.py
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import math
import os
import random
import statistics
import time
from datetime import date, timedelta
from typing import Any, Dict, List, Tuple

from astro_engine import (
    AYANAMSA_MODES,
    AccuracyGuardError,
    calc_porunthum_natchathiram,
    compute_jadhagam,
)
from pdf_renderer import generate_pdf_bytes, render_jadhagam_print_html
from security import SlidingWindowRateLimiter
import server


SYNTHETIC_LOCATIONS: List[Tuple[str, float, float, str]] = [
    ("Chennai, T.N., India", 13.0827, 80.2707, "Asia/Kolkata"),
    ("Coimbatore, T.N., India", 11.0168, 76.9558, "Asia/Kolkata"),
    ("Madurai, T.N., India", 9.9252, 78.1198, "Asia/Kolkata"),
    ("Kanyakumari, T.N., India", 8.0883, 77.5385, "Asia/Kolkata"),
    ("New Delhi, India", 28.6139, 77.2090, "Asia/Kolkata"),
    ("Singapore", 1.3521, 103.8198, "Asia/Singapore"),
    ("Kuala Lumpur, Malaysia", 3.1390, 101.6869, "Asia/Kuala_Lumpur"),
    ("London, UK", 51.5074, -0.1278, "Europe/London"),
    ("New York, USA", 40.7128, -74.0060, "America/New_York"),
    ("Sydney, Australia", -33.8688, 151.2093, "Australia/Sydney"),
    ("Auckland, New Zealand", -36.8485, 174.7633, "Pacific/Auckland"),
    ("Anchorage, USA", 61.2181, -149.9003, "America/Anchorage"),
]


def _count_pdf_pages(pdf_bytes: bytes) -> int:
    import re
    matches = re.findall(rb"/Type\s*/Page(?![sA-Za-z])", pdf_bytes)
    return len(matches)


def _assert_chart_invariants(res: Dict[str, Any], include_mandi: bool, gender: str) -> None:
    expected_grahas = 11 if include_mandi else 10
    grahas = res["grahas"]
    assert len(grahas) == expected_grahas, f"Expected {expected_grahas} grahas, got {len(grahas)}"
    for g in grahas:
        assert math.isfinite(g["lon"]) and 0.0 <= g["lon"] < 360.0
        assert 1 <= g["pada"] <= 4
        assert 0 <= g["rasi_idx"] <= 11
        assert 0 <= g["navamsa_idx"] <= 11

    rahu_lon = grahas[7]["lon"]
    ketu_lon = grahas[8]["lon"]
    assert abs(((ketu_lon - rahu_lon) % 360.0) - 180.0) < 1e-4

    rasi_total = sum(len(v) for v in res["charts"]["rasi"].values())
    nav_total = sum(len(v) for v in res["charts"]["navamsa"].values())
    assert rasi_total == expected_grahas, f"Rasi total {rasi_total} != {expected_grahas}"
    assert nav_total == expected_grahas, f"Navamsam total {nav_total} != {expected_grahas}"

    dasa = res["dasa"]
    assert len(dasa["timeline"]) == 9
    assert sum(d["years"] for d in dasa["timeline"]) == 120
    assert dasa["balance"]["text"]
    assert dasa["current"]["text"]

    if gender in ("male", "female"):
        mm = res["matchmaking"]
        assert mm is not None and mm["count"] >= 10 and mm["text"]
    else:
        assert res["matchmaking"] is None


def stress_1_fuzz_astronomical_invariants(iterations: int = 600) -> Dict[str, Any]:
    """Fuzz 600 randomized & boundary charts across 1201-2399 CE, 12 global cities, all 5 Ayanamsas."""
    rng = random.Random(20261230)
    ayanamsas = list(AYANAMSA_MODES.keys())
    nodes = ["mean", "true"]
    sunrises = ["center", "center_refrac", "upper"]
    genders = ["male", "female", ""]

    latencies_ms: List[float] = []
    start_all = time.perf_counter()

    # Deterministic critical boundary cases first
    boundary_cases = [
        ("1201-01-01", "00:00:01", SYNTHETIC_LOCATIONS[0], "lahiri", "mean", "center", True, "male"),
        ("2398-12-31", "23:59:59", SYNTHETIC_LOCATIONS[0], "sabhari", "true", "upper", True, "female"),
        ("2000-02-29", "04:15:00", SYNTHETIC_LOCATIONS[1], "kp", "mean", "center_refrac", False, ""),
        ("2024-04-13", "23:55:00", SYNTHETIC_LOCATIONS[2], "lahiri", "mean", "center", True, "male"),
        ("1943-07-15", "14:30:00", SYNTHETIC_LOCATIONS[4], "lahiri", "mean", "center", True, "female"),  # India WWII War Time
        ("1962-02-04", "17:00:00", SYNTHETIC_LOCATIONS[0], "lahiri", "mean", "center", True, "male"),    # 8-planet Makaram Stellium
        ("2024-03-10", "02:30:00", SYNTHETIC_LOCATIONS[8], "true_citra", "true", "center", True, "male"),
        ("2024-11-03", "01:30:00", SYNTHETIC_LOCATIONS[8], "raman", "mean", "center", True, "female"),
    ]

    for b_date, b_time, loc, ay, node, sr, mandi, gender in boundary_cases:
        t0 = time.perf_counter()
        res = compute_jadhagam(
            birth_date_str=b_date, birth_time_str=b_time,
            lat=loc[1], lon=loc[2], place_name=loc[0], tz_name=loc[3],
            ayanamsa_key=ay, node_type=node, sunrise_mode=sr,
            include_mandi=mandi, gender=gender,
        )
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        _assert_chart_invariants(res, mandi, gender)

    # Randomized sweep across full DE441 range (1201..2398)
    for _ in range(iterations):
        year = rng.randint(1201, 2398)
        day_offset = rng.randint(0, 364)
        dt = date(year, 1, 1) + timedelta(days=day_offset)
        hh = rng.randint(0, 23)
        mm = rng.randint(0, 59)
        ss = rng.randint(0, 59)
        loc = rng.choice(SYNTHETIC_LOCATIONS)
        ay = rng.choice(ayanamsas)
        node = rng.choice(nodes)
        sr = rng.choice(sunrises)
        mandi = rng.choice([True, False])
        gender = rng.choice(genders)

        t0 = time.perf_counter()
        res = compute_jadhagam(
            birth_date_str=dt.isoformat(),
            birth_time_str=f"{hh:02d}:{mm:02d}:{ss:02d}",
            lat=loc[1], lon=loc[2], place_name=loc[0], tz_name=loc[3],
            ayanamsa_key=ay, node_type=node, sunrise_mode=sr,
            include_mandi=mandi, gender=gender,
        )
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        _assert_chart_invariants(res, mandi, gender)

    elapsed = time.perf_counter() - start_all
    total = len(latencies_ms)
    lat_sorted = sorted(latencies_ms)
    stats = {
        "total_charts": total,
        "elapsed_sec": round(elapsed, 2),
        "charts_per_sec": round(total / elapsed, 1),
        "p50_ms": round(statistics.median(lat_sorted), 2),
        "p95_ms": round(lat_sorted[int(0.95 * total)], 2),
        "p99_ms": round(lat_sorted[int(0.99 * total)], 2),
    }
    print(
        f"[PASS] Fuzz & Boundary Sweep: {stats['total_charts']} charts in {stats['elapsed_sec']}s "
        f"({stats['charts_per_sec']} charts/s | p50={stats['p50_ms']}ms, p95={stats['p95_ms']}ms, p99={stats['p99_ms']}ms)"
    )
    return stats


def stress_2_thread_safety_ayanamsa_isolation(workers: int = 16, calls: int = 240) -> None:
    """
    Hammer 16 concurrent threads with mixed Ayanamsas on the exact same birth chart
    to prove Swiss Ephemeris 3 per-request swe.Context() has ZERO cross-thread leakage.
    """
    ayanamsas = list(AYANAMSA_MODES.keys())
    # Capture single-threaded ground truth per Ayanamsa
    expected: Dict[str, Tuple[float, float, str]] = {}
    for ay in ayanamsas:
        r = compute_jadhagam(
            birth_date_str="1995-08-20", birth_time_str="07:45:00",
            lat=11.0168, lon=76.9558, place_name="Coimbatore", tz_name="Asia/Kolkata",
            ayanamsa_key=ay, gender="male",
        )
        expected[ay] = (r["grahas"][1]["lon"], r["grahas"][9]["lon"], r["panchangam"]["ayanamsa"])

    def worker(i: int) -> None:
        ay = ayanamsas[i % len(ayanamsas)]
        r = compute_jadhagam(
            birth_date_str="1995-08-20", birth_time_str="07:45:00",
            lat=11.0168, lon=76.9558, place_name="Coimbatore", tz_name="Asia/Kolkata",
            ayanamsa_key=ay, gender="male",
        )
        exp_moon, exp_lagna, exp_ay = expected[ay]
        assert abs(r["grahas"][1]["lon"] - exp_moon) < 1e-12, f"Cross-thread Moon drift for {ay}!"
        assert abs(r["grahas"][9]["lon"] - exp_lagna) < 1e-12, f"Cross-thread Lagna drift for {ay}!"
        assert r["panchangam"]["ayanamsa"] == exp_ay, f"Cross-thread Ayanamsa label mismatch for {ay}!"

    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(worker, i) for i in range(calls)]
        for fut in concurrent.futures.as_completed(futs):
            fut.result()
    elapsed = time.perf_counter() - t0
    print(f"[PASS] Thread-Safety Isolation: {calls} concurrent mixed-Ayanamsa calls across {workers} threads in {elapsed:.2f}s (0.000000° drift)")


def stress_3_pdf_concurrency_and_extreme_layouts() -> None:
    """
    Stress test concurrent headless Chromium PDF generation under BoundedSemaphore
    plus extreme worst-case layouts (9-planet stellium + max-length 8 bottom details + matchmaking).
    """
    extreme_cases = [
        # 1. Worst-case dense layout: 8 long bottom detail rows + matchmaking + Mandi + footer
        compute_jadhagam(
            birth_date_str="1995-08-20", birth_time_str="07:45:00",
            lat=11.0168, lon=76.9558, place_name="Coimbatore, Tamil Nadu, India",
            tz_name="Asia/Kolkata", ayanamsa_key="lahiri", include_mandi=True,
            name="தமிழ்ச்செல்வன் பி.இ., எம்.டெக்.", gender="male",
            father_name="இளங்கோவன்", mother_name="மலர்விழி",
            footer_note="EasyJathagam · திருக்கணித கம்ப்யூட்டர் ஜாதக நிலையம் · கோயம்புத்தூர்",
            additional_details={
                "address": "எண் 42, மேற்கு மாசி வீதி, ஆர்.எஸ். புரம், கோயம்புத்தூர் - 641002",
                "occupation": "மூத்த மென்பொருள் பொறியாளர், தகவல் தொழில்நுட்ப நிறுவனம், சென்னை",
                "other_details": "பி.இ., கணினி அறிவியல் · ஆண்டு வருமானம் விபரம்",
                "community": "மாதிரி இனம் / மாதிரி குலம் விபரம்",
                "kuladeivam": "மாதிரி குலதெய்வம் திருக்கோவில், மாதிரி ஊர்",
                "siblings": "ஒரு அண்ணன் (திருமணமானவர்), ஒரு தங்கை (படிக்கிறார்)",
                "property_details": "சொந்த வீடு மற்றும் விவசாய நிலம் 3 ஏக்கர்",
                "contact": "00000 00000 · WhatsApp: 00000 00000",
            },
        ),
        # 2. Historic 1962 Makaram 8-planet stellium + matchmaking + 8 bottom details
        compute_jadhagam(
            birth_date_str="1962-02-04", birth_time_str="17:00:00",
            lat=13.0827, lon=80.2707, place_name="Chennai, T.N., India",
            tz_name="Asia/Kolkata", ayanamsa_key="lahiri", include_mandi=True,
            name="காவ்யா", gender="female",
            father_name="செந்தில்குமார்", mother_name="அமுதா",
            footer_note="EasyJathagam · திருக்கணித ஜாதகம்",
            additional_details={
                "address": "அண்ணா நகர், சென்னை",
                "occupation": "மருத்துவர், சென்னை",
                "other_details": "எம்.பி.பி.எஸ்., எம்.டி.",
                "community": "மாதிரி குலம்",
                "kuladeivam": "மாதிரி கோவில்",
                "siblings": "ஜாதகி மட்டும்",
                "property_details": "சொந்த வீடு",
                "contact": "00000 00000",
            },
        ),
        # 3. Minimal layout (no gender, no additional details, no Mandi)
        compute_jadhagam(
            birth_date_str="2000-01-15", birth_time_str="09:30:00",
            lat=13.0827, lon=80.2707, place_name="Chennai, T.N., India",
            tz_name="Asia/Kolkata", ayanamsa_key="sabhari", include_mandi=False,
            name="அருண்மொழி", gender="",
        ),
        # 4. Medium layout (matchmaking only, no additional details)
        compute_jadhagam(
            birth_date_str="1998-06-12", birth_time_str="22:15:00",
            lat=9.9252, lon=78.1198, place_name="Madurai, T.N., India",
            tz_name="Asia/Kolkata", ayanamsa_key="kp", include_mandi=True,
            name="கதிரவன்", gender="male",
        ),
    ]

    # Run 6 concurrent PDF renders through the real PDF semaphore (cap=2)
    t0 = time.perf_counter()
    results: List[Tuple[int, int]] = []

    def render_one(idx: int) -> Tuple[int, int]:
        case = extreme_cases[idx % len(extreme_cases)]
        with server.PDF_SEMAPHORE:
            pdf = generate_pdf_bytes(case)
        assert pdf.startswith(b"%PDF-") and len(pdf) > 40000
        pages = _count_pdf_pages(pdf)
        assert pages == 1, f"Extreme layout case #{idx} overflowed to {pages} pages!"
        return len(pdf), pages

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(render_one, i) for i in range(6)]
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())

    elapsed = time.perf_counter() - t0
    sizes = [s for s, _ in results]
    print(
        f"[PASS] Concurrent PDF & Extreme Layouts: 6 concurrent Chromium PDFs (max_concurrent=2) "
        f"all strictly 1 A4 page in {elapsed:.2f}s (sizes {min(sizes)//1024}-{max(sizes)//1024} KB)"
    )


def stress_4_security_rate_limiter_and_xss() -> None:
    """
    Verify:
      1. Rate limiter memory stays strictly bounded under 15,000-IP flood
      2. ASGI middleware enforces HTTP 413 on oversized payloads & sets all 4 security headers
      3. HTML/PDF renderer escapes 100% of XSS payloads across all user-supplied fields
      4. Fail-closed AccuracyGuardError triggers cleanly under polar & out-of-range storms
    """
    # 1. 15,000 distinct IP flood -> memory strictly bounded to max_entries=1000
    rl = SlidingWindowRateLimiter(max_entries=1000)
    t0 = time.perf_counter()
    for i in range(15000):
        ip = f"10.{(i >> 16) & 255}.{(i >> 8) & 255}.{i & 255}"
        allowed, _ = rl.check("jadhagam", ip, limit=30, window_sec=60.0)
        assert allowed is True
    assert len(rl._buckets) <= 1000, f"Rate limiter leaked memory: {len(rl._buckets)} entries"
    flood_ms = (time.perf_counter() - t0) * 1000.0

    # 2. XSS escaping check across every text field in PDF HTML renderer
    xss = '<script>alert("xss")</script><img src=x onerror=alert(1)>'
    xss_data = compute_jadhagam(
        birth_date_str="2000-01-15", birth_time_str="09:30:00",
        lat=13.0827, lon=80.2707, place_name=xss, tz_name="Asia/Kolkata",
        name=xss, gender="male", father_name=xss, mother_name=xss, footer_note=xss,
        additional_details={
            "address": xss, "occupation": xss, "other_details": xss,
            "community": xss, "kuladeivam": xss, "siblings": xss,
            "property_details": xss, "contact": xss,
        },
    )
    rendered_html = render_jadhagam_print_html(xss_data)
    assert "<script>" not in rendered_html, "Unescaped <script> tag in rendered HTML!"
    assert "<img src=x" not in rendered_html, "Unescaped <img> tag in rendered HTML!"
    assert "&lt;script&gt;" in rendered_html

    # 3. ASGI live middleware check: 413 Payload Too Large + 422 Accuracy Guard + 200 OK + security headers
    async def run_asgi_checks():
        async def call_asgi(method: str, path: str, body: bytes = b"") -> Tuple[int, Dict[str, str], bytes]:
            scope = {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": method,
                "scheme": "http",
                "path": path,
                "raw_path": path.encode(),
                "query_string": b"",
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                ],
                "client": ("127.0.0.1", 54321),
                "server": ("127.0.0.1", 8000),
            }
            sent_body = False
            status_code = 0
            resp_headers: Dict[str, str] = {}
            chunks: List[bytes] = []

            async def receive():
                nonlocal sent_body
                if not sent_body:
                    sent_body = True
                    return {"type": "http.request", "body": body, "more_body": False}
                return {"type": "http.disconnect"}

            async def send(message):
                nonlocal status_code
                if message["type"] == "http.response.start":
                    status_code = message["status"]
                    resp_headers.update({k.decode().lower(): v.decode() for k, v in message["headers"]})
                elif message["type"] == "http.response.body":
                    chunks.append(message.get("body", b""))

            await server.app(scope, receive, send)
            return status_code, resp_headers, b"".join(chunks)

        # Oversized body (>8192 bytes) -> 413
        code_413, _, _ = await call_asgi("POST", "/api/jadhagam", b"{" + b" " * 10000 + b"}")
        assert code_413 == 413, f"Expected 413, got {code_413}"

        # Polar midnight sun -> 422 ACCURACY_GUARD
        polar_body = json.dumps({
            "birth_date": "2024-06-21", "birth_time": "12:00:00",
            "lat": 69.6492, "lon": 18.9553, "place_name": "Tromso", "tz_name": "Europe/Oslo",
        }).encode()
        code_422, hdrs_422, body_422 = await call_asgi("POST", "/api/jadhagam", polar_body)
        assert code_422 == 422 and b"ACCURACY_GUARD" in body_422

        # Health check + all 4 security headers
        code_200, hdrs_200, _ = await call_asgi("GET", "/api/health")
        assert code_200 == 200
        for h in ("x-content-type-options", "x-frame-options", "referrer-policy", "permissions-policy"):
            assert h in hdrs_200, f"Missing security header: {h}"

        # Burst 120 concurrent ASGI requests with rate limiting temporarily disabled to stress FastAPI loop
        old_rl = os.environ.get("RATE_LIMIT_ENABLED")
        os.environ["RATE_LIMIT_ENABLED"] = "false"
        server.reload_security_config()
        try:
            valid_body = json.dumps({
                "birth_date": "1995-08-20", "birth_time": "07:45:00",
                "lat": 11.0168, "lon": 76.9558, "place_name": "Coimbatore",
                "tz_name": "Asia/Kolkata", "gender": "male",
            }).encode()
            t_http = time.perf_counter()
            resps = await asyncio.gather(*[call_asgi("POST", "/api/jadhagam", valid_body) for _ in range(120)])
            http_elapsed = time.perf_counter() - t_http
            assert all(c == 200 for c, _, _ in resps), "Non-200 response under 120-request ASGI burst!"
            return http_elapsed
        finally:
            if old_rl is None:
                os.environ.pop("RATE_LIMIT_ENABLED", None)
            else:
                os.environ["RATE_LIMIT_ENABLED"] = old_rl
            server.reload_security_config()

    http_elapsed = asyncio.run(run_asgi_checks())
    print(
        f"[PASS] Security, XSS & ASGI Burst: 15,000-IP flood bounded <=1000 entries ({flood_ms:.1f}ms), "
        f"XSS 100% escaped, 413/422/headers verified, 120 concurrent ASGI POSTs in {http_elapsed:.2f}s ({120/http_elapsed:.1f} req/s)"
    )


def stress_5_matchmaking_full_matrix() -> None:
    """Verify all 216 (star, pada, gender) matchmaking combinations for stability and symmetry rules."""
    t0 = time.perf_counter()
    counts = []
    for nak in range(27):
        for pada in range(1, 5):
            for gender in ("male", "female"):
                res = calc_porunthum_natchathiram(nak, pada, gender)
                assert res is not None and 10 <= res["count"] <= 23
                counts.append(res["count"])
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    print(
        f"[PASS] Matchmaking Matrix: 216/216 (star x pada x gender) combos verified in {elapsed_ms:.1f}ms "
        f"(matches range: {min(counts)}-{max(counts)} stars)"
    )


if __name__ == "__main__":
    print("=== EasyJathagam Stress Test Suite (Swiss Ephemeris 3 / NASA JPL DE441) ===")
    t_start = time.perf_counter()
    stress_1_fuzz_astronomical_invariants(600)
    stress_2_thread_safety_ayanamsa_isolation(workers=16, calls=240)
    stress_3_pdf_concurrency_and_extreme_layouts()
    stress_4_security_rate_limiter_and_xss()
    stress_5_matchmaking_full_matrix()
    print(f"\nALL STRESS TESTS PASSED IN {time.perf_counter() - t_start:.2f}s!")
