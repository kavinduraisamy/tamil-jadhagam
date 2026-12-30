"""
Automated accuracy & edge-case test suite for the Tamil Single-Page Jadhagam Engine.
Uses synthetic astronomical test dates/locations only (no personal data).
"""

import re

from astro_engine import compute_jadhagam
from cities import search_places, resolve_timezone
from pdf_renderer import generate_pdf_bytes


def _count_pdf_pages(pdf_bytes: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page\b(?!s)", pdf_bytes))


def test_lahiri_chennai_synthetic():
    """Verify Lahiri Thirukanitha calculation, Bhava shifts, Dasa, Mandi, and 1-page A4 PDF."""
    res = compute_jadhagam(
        birth_date_str="2000-01-15",
        birth_time_str="09:30:00",
        lat=13.0827,
        lon=80.2707,
        place_name="Chennai, T.N., India",
        tz_name="Asia/Kolkata",
        ayanamsa_key="lahiri",
        include_mandi=True,
        ref_date_str="2025-06-01",
        name="Demo Native 1",
        father_name="Demo Father",
        mother_name="Demo Mother",
    )

    p = res["panchangam"]
    assert p["birth_date"] == "15/01/2000 சனி"
    assert p["tamil_date"] == "பிரமாதி தை 1"
    assert p["birth_time"] == "09:30:00 AM (GMT 04:00:00 AM)"
    assert p["nakshatra_horai"] == "16:56:48"
    assert p["ayanamsa"] == "23:51:14 (லகரி)"
    assert p["sunrise"] == "06:38:45 AM (பிம்ப மத்தி)"
    assert p["sunset"] == "05:57:27 PM (பிம்ப மத்தி)"
    assert p["time_correction"] == "Standard Time (No Correction)"
    assert p["udayadhi_nazhigai"] == "7 நாழிகை 8 விநாழிகை 7 தற்பரை 15/01/2000 சனி"
    assert p["latitude"] == "13:05 N"
    assert p["longitude"] == "080:16 E"
    assert p["janma_nakshatra"] == "அசுவனி பாதம் 3"
    assert p["janma_rasi"] == "மேஷம்"
    assert p["janma_lagnam"] == "கும்பம்"
    assert p["tithi"] == "(சுக்கில) நவமி"
    assert p["yogam"] == "சித்தம்"
    assert p["karanam"] == "பாலவம்"
    assert p["ayanam"] == "உத்தராயனம்"
    assert p["timezone"] == "05.30E Indian Standard Time"

    g_map = {g["key"]: g for g in res["grahas"]}
    assert g_map["sun"]["dms"] == "270 26 46" and g_map["sun"]["rasi"] == "மகரம்"
    assert g_map["moon"]["dms"] == "008 05 06" and g_map["moon"]["nakshatra"] == "அசுவனி"
    assert g_map["lagna"]["dms"] == "317 08 10" and g_map["lagna"]["rasi"] == "கும்பம்"
    assert g_map["mandi"]["dms"] == "281 50 28" and g_map["mandi"]["short"] == "மா"
    assert any(x["short"] == "மா" for x in res["charts"]["rasi"][9])
    assert any(x["short"] == "மா" for x in res["charts"]["navamsa"][0])

    assert res["bhava_shift_text"] == "சூரியன்(தனுசு) குரு(மீனம்)"
    assert res["dasa"]["balance"]["text"] == "கேது 2 வருடம் 9 மாதம் 1 நாள்"
    assert res["dasa"]["current"]["text"] == "சூரியன் தசா  குரு புக்தி  22-08-2025"
    assert res["naming_letters"] == "சு - சே - சோ - லா - ( ச - சு - ல )"

    pdf = generate_pdf_bytes(res)
    assert pdf.startswith(b"%PDF-")
    assert _count_pdf_pages(pdf) == 1, "PDF must fit strictly on 1 single A4 page"
    print(f"[PASS] Synthetic Lahiri test + 1-page A4 PDF ({len(pdf)} bytes)")


def test_sabhari_madurai_synthetic():
    """Verify Sabhari (C.G. Rajan) Ayanamsa, retrograde flags, Mandi, and heavy-notes 1-page PDF."""
    res = compute_jadhagam(
        birth_date_str="1985-08-15",
        birth_time_str="14:20:00",
        lat=9.9252,
        lon=78.1198,
        place_name="Madurai, T.N., India",
        tz_name="Asia/Kolkata",
        ayanamsa_key="sabhari",
        include_mandi=True,
        ref_date_str="2025-06-01",
        name="Demo Native 2",
        sub_header="Sample Sub-Header",
        family_note="Sample Note Line 1\nSample Note Line 2",
        footer_note="திருக்கணித கம்ப்யூட்டர் ஜாதகம்",
    )
    p = res["panchangam"]
    assert p["birth_date"] == "15/08/1985 வியாழன்"
    assert p["tamil_date"] == "குரோதன ஆடி 31"
    assert p["ayanamsa"] == "23:30:41 (சபரி)"
    assert p["janma_nakshatra"] == "பூசம் பாதம் 4"
    assert p["janma_rasi"] == "கடகம்"
    assert p["janma_lagnam"] == "விருச்சிகம்"
    assert p["tithi"] == "(கிருஷ்ண) சதுர்த்தசி"
    assert p["yogam"] == "வியதீபாதம்"
    assert p["karanam"] == "சகுனி"
    assert p["ayanam"] == "தட்சிணாயனம்"
    assert res["bhava_shift_text"] == "இல்லை"

    g_map = {g["key"]: g for g in res["grahas"]}
    assert g_map["mercury"]["retro"] is True
    assert g_map["jupiter"]["retro"] is True
    assert g_map["mandi"]["dms"] == "180 26 34"
    assert g_map["mandi"]["rasi"] == "துலாம்" and g_map["mandi"]["navamsa_rasi"] == "துலாம்"
    assert res["dasa"]["balance"]["text"] == "சனி 1 வருடம் 9 மாதம் 0 நாள்"
    assert res["dasa"]["current"]["text"] == "சுக்கிரன் தசா  சனி புக்தி  15-05-2027"

    pdf = generate_pdf_bytes(res)
    assert pdf.startswith(b"%PDF-")
    assert _count_pdf_pages(pdf) == 1, "Heavy-notes PDF must fit strictly on 1 single A4 page"
    print(f"[PASS] Synthetic Sabhari test + heavy-notes 1-page A4 PDF ({len(pdf)} bytes)")


def test_presunrise_vedic_day():
    """Birth at 03:30 AM IST must use previous Vedic day for Tamil date & Udayadhi Nazhigai."""
    res = compute_jadhagam(
        birth_date_str="2000-01-15",
        birth_time_str="03:30:00",
        lat=13.0827,
        lon=80.2707,
        place_name="Chennai, T.N., India",
        tz_name="Asia/Kolkata",
    )
    assert res["panchangam"]["tamil_date"] == "பிரமாதி மார்கழி 30"
    assert "14/01/2000 வெள்ளி" in res["panchangam"]["udayadhi_nazhigai"]
    print("[PASS] Pre-sunrise Vedic day & Udayadhi Nazhigai")


def test_tamil_new_year_and_pongal():
    """Check Tamil Solar Date accuracy on major Sankranti dates."""
    ny2024 = compute_jadhagam("2024-04-14", "09:00:00", 13.0827, 80.2707, "Chennai", "Asia/Kolkata")
    assert ny2024["panchangam"]["tamil_date"] == "குரோதி சித்திரை 1", ny2024["panchangam"]["tamil_date"]

    pongal2025 = compute_jadhagam("2025-01-14", "10:00:00", 13.0827, 80.2707, "Chennai", "Asia/Kolkata")
    assert pongal2025["panchangam"]["tamil_date"] == "குரோதி தை 1", pongal2025["panchangam"]["tamil_date"]
    assert pongal2025["panchangam"]["ayanam"] == "உத்தராயனம்"
    print("[PASS] Tamil New Year 2024 & Pongal 2025 Sankranti dates")


def test_international_dst_and_southern_hemisphere():
    """Check DST auto-detection (New York) and Southern Hemisphere (Sydney)."""
    ny = compute_jadhagam("2000-07-15", "14:30:00", 40.7128, -74.0060, "New York, USA", "America/New_York")
    assert "Daylight Saving" in ny["panchangam"]["time_correction"]
    assert ny["panchangam"]["longitude"].endswith("W")
    assert ny["panchangam"]["timezone"].startswith("04.00W")

    syd = compute_jadhagam("2005-01-20", "08:00:00", -33.8688, 151.2093, "Sydney, Australia", "Australia/Sydney")
    assert syd["panchangam"]["latitude"].endswith("S")
    assert resolve_timezone(-33.8688, 151.2093) == "Australia/Sydney"
    assert len(search_places("Chennai", allow_online=False)) >= 1
    print("[PASS] International DST (New York) & Southern Hemisphere (Sydney)")


def test_corner_cases():
    """Verify astronomical & calendar corner cases + fail-closed AccuracyGuardError behavior."""
    from datetime import date, timedelta
    import swisseph3 as swe
    from astro_engine import (
        AccuracyGuardError, _make_context, calc_tamil_solar_date, calc_vimsottari_dasa,
        fmt_dms_space, TAMIL_MONTHS, TAMIL_YEARS_60,
    )
    from server import api_jadhagam, JadhagamRequest

    # 1. Full 366-day leap year (2024) Tamil Solar Date continuity: zero gaps, zero wrong year jumps
    ctx, _ = _make_context("lahiri")
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    prev = None
    d = date(2024, 1, 1)
    while d <= date(2024, 12, 31):
        ty, tm, td = calc_tamil_solar_date(ctx, d, 13.0827, 80.2707, 5.5, flags, "center")
        if prev is not None:
            py, pm, pday = prev
            if tm == pm:
                assert td == pday + 1 and ty == py, f"Day discontinuity at {d}: {prev} -> {(ty, tm, td)}"
            else:
                assert td == 1
                assert tm == TAMIL_MONTHS[(TAMIL_MONTHS.index(pm) + 1) % 12]
                if tm == "சித்திரை":
                    assert ty == TAMIL_YEARS_60[(TAMIL_YEARS_60.index(py) + 1) % 60]
                else:
                    assert ty == py
        prev = (ty, tm, td)
        d += timedelta(days=1)

    # 2. 60-year Prabhava cycle wrap: Apr 13, 1987 (அக்ஷய) -> Apr 14, 1987 (பிரபவ)
    y86 = compute_jadhagam("1987-04-13", "10:00:00", 13.0827, 80.2707, "Chennai", "Asia/Kolkata")
    y87 = compute_jadhagam("1987-04-14", "10:00:00", 13.0827, 80.2707, "Chennai", "Asia/Kolkata")
    assert y86["panchangam"]["tamil_date"].startswith("அக்ஷய ")
    assert y87["panchangam"]["tamil_date"] == "பிரபவ சித்திரை 1"

    # 3. Zero-balance & full-balance Vimsottari Dasa + Feb 29 leap year birth
    d_zero = calc_vimsottari_dasa(13.33333, date(2000, 1, 15), date(2000, 1, 15))
    assert d_zero["balance"]["years"] == 0 and d_zero["balance"]["months"] == 0
    assert d_zero["current"]["dasa_lord"] == "கேது"

    d_full = calc_vimsottari_dasa(0.00001, date(2000, 2, 29), date(2000, 2, 29))
    assert d_full["balance"]["years"] == 6 and d_full["balance"]["months"] == 11

    # 4. Sub-arcsecond Rasi boundary rounding must never display next sign's degree
    assert fmt_dms_space(29.99999) == "029 59 59"
    assert fmt_dms_space(359.99999) == "359 59 59"

    # 5. 1962-02-05 9-planet Makaram Stellium + Amavasai + Nagavam Karana + 1-page PDF
    st = compute_jadhagam("1962-02-05", "05:30:00", 13.0827, 80.2707, "Chennai", "Asia/Kolkata")
    assert st["panchangam"]["tithi"] == "அமாவாசை"
    assert st["panchangam"]["karanam"] == "நாகவம்"
    assert len(st["charts"]["rasi"][9]) >= 8
    assert _count_pdf_pages(generate_pdf_bytes(st)) == 1

    # 6. High-lat Reykjavik, International Date Line pre-sunrise, 1943 IST War Time
    reyk = compute_jadhagam("2024-06-21", "14:00:00", 64.1466, -21.9426, "Reykjavik", "Atlantic/Reykjavik")
    assert reyk["panchangam"]["janma_lagnam"]

    auck = compute_jadhagam("2020-01-01", "01:15:00", -36.8485, 174.7633, "Auckland", "Pacific/Auckland")
    assert "31/12/2019 செவ்வாய்" in auck["panchangam"]["udayadhi_nazhigai"]

    war = compute_jadhagam("1943-08-15", "10:00:00", 13.0827, 80.2707, "Chennai", "Asia/Kolkata")
    assert "Daylight Saving" in war["panchangam"]["time_correction"]

    # 7. Fail-Closed AccuracyGuardError checks (must STOP immediately, never approximate!)
    # 7a. Polar day (Tromsø Arctic Summer — no sunrise/sunset)
    try:
        compute_jadhagam("2024-06-21", "12:00:00", 69.6492, 18.9553, "Tromso", "Europe/Oslo")
        raise AssertionError("Expected AccuracyGuardError for Polar Day (Tromso)")
    except AccuracyGuardError as exc:
        assert "contact an administrator" in exc.message_en.lower()
        assert "bug report" in exc.message_en.lower()

    # 7b. Out-of-range year outside built-in JPL DE441 coverage
    try:
        compute_jadhagam("1100-01-01", "12:00:00", 13.0827, 80.2707, "Chennai", "Asia/Kolkata")
        raise AssertionError("Expected AccuracyGuardError for year 1100")
    except AccuracyGuardError:
        pass

    # 7c. Invalid timezone
    try:
        compute_jadhagam("2000-01-15", "09:30:00", 13.0827, 80.2707, "Chennai", "Invalid/Timezone")
        raise AssertionError("Expected AccuracyGuardError for invalid timezone")
    except AccuracyGuardError:
        pass

    # 7d. API returns HTTP 422 with structured ACCURACY_GUARD payload
    resp = api_jadhagam(JadhagamRequest(
        birth_date="2024-06-21", birth_time="12:00:00",
        lat=69.6492, lon=18.9553, place_name="Tromso", tz_name="Europe/Oslo"
    ))
    assert resp.status_code == 422
    assert b"ACCURACY_GUARD" in resp.body and b"bug report" in resp.body

    print("[PASS] All corner cases & Fail-Closed AccuracyGuardError checks (SE3 DE441)")


def test_security_and_rate_limits():
    """Verify configurable rate limits, proxy IP extraction, Turnstile toggle, and body limits."""
    import os
    from security import SecurityConfig, SlidingWindowRateLimiter, extract_client_ip
    import server
    from server import JadhagamRequest, api_jadhagam, api_config, reload_security_config

    # 1. Proxy IP extraction (trusted vs untrusted)
    hdrs = {"CF-Connecting-IP": "203.0.113.5", "X-Forwarded-For": "198.51.100.1, 10.0.0.1"}
    assert extract_client_ip(hdrs, "127.0.0.1", trust_proxy=True) == "203.0.113.5"
    assert extract_client_ip({"X-Forwarded-For": "198.51.100.1, 10.0.0.1"}, "127.0.0.1", trust_proxy=True) == "198.51.100.1"
    assert extract_client_ip(hdrs, "127.0.0.1", trust_proxy=False) == "127.0.0.1"

    # 2. Sliding-window rate limiter enforces exact limit and isolates IPs
    rl = SlidingWindowRateLimiter(max_entries=50)
    assert rl.check("pdf", "1.1.1.1", limit=2, window_sec=60.0)[0] is True
    assert rl.check("pdf", "1.1.1.1", limit=2, window_sec=60.0)[0] is True
    allowed, retry = rl.check("pdf", "1.1.1.1", limit=2, window_sec=60.0)
    assert allowed is False and retry >= 1
    assert rl.check("pdf", "2.2.2.2", limit=2, window_sec=60.0)[0] is True

    # 3. Environment-configurable limits via reload_security_config()
    old_env = {k: os.environ.get(k) for k in ("RATE_LIMIT_JADHAGAM_PER_MIN", "RATE_LIMIT_ENABLED", "REPO_ISSUES_URL")}
    try:
        os.environ["RATE_LIMIT_ENABLED"] = "true"
        os.environ["RATE_LIMIT_JADHAGAM_PER_MIN"] = "2"
        os.environ["REPO_ISSUES_URL"] = "https://example.com/issues"
        cfg = reload_security_config()
        assert cfg.jadhagam_per_min == 2
        assert api_config()["repo_issues_url"] == "https://example.com/issues"

        req = JadhagamRequest(
            birth_date="2000-01-15", birth_time="09:30:00",
            lat=13.0827, lon=80.2707, place_name="Chennai", tz_name="Asia/Kolkata"
        )
        assert isinstance(api_jadhagam(req), dict)
        assert isinstance(api_jadhagam(req), dict)
        r3 = api_jadhagam(req)
        assert r3.status_code == 429 and "Retry-After" in r3.headers

        # Disabling rate limit via env lets requests pass
        os.environ["RATE_LIMIT_ENABLED"] = "false"
        reload_security_config()
        assert isinstance(api_jadhagam(req), dict)
    finally:
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        reload_security_config()

    print("[PASS] Configurable rate limits, proxy IP extraction, and security config")


def test_matchmaking_and_bottom_details_pdf():
    """Verify Tamil Thirumana Porutham (பொருந்தும் நட்சத்திரம்) across all 216 combos & full bottom details 1-page PDF."""
    from astro_engine import calc_porunthum_natchathiram

    # 1. Exhaustive sweep of all 27 stars x 4 padas x 2 genders = 216 cases
    for nak in range(27):
        for pada in range(1, 5):
            for gender in ("male", "female"):
                pm = calc_porunthum_natchathiram(nak, pada, gender)
                assert pm is not None and pm["count"] >= 10, f"Too few matches for nak={nak} p={pada} {gender}"
                assert pm["gender"] == gender
                assert pm["gender_ta"] == ("ஆண்" if gender == "male" else "பெண்")
                assert pm["text"]

    # 2. Gender empty hides matchmaking
    assert calc_porunthum_natchathiram(0, 1, "") is None

    # 3. Verify Avittam (22) Pada 2 (Makaram) Male vs Female directional matching
    av_m = calc_porunthum_natchathiram(22, 2, "male")
    assert "புனர்பூசம் பாதம் 4" in av_m["stars"]
    assert "உத்திரம் பாதம் 2 3 4" in av_m["stars"]
    assert "திருவோணம்" in av_m["stars"]
    assert "பரணி" not in av_m["stars"]          # Enemy Yoni (Elephant vs Lion)
    assert "ரேவதி" not in av_m["stars"]         # Enemy Yoni (Elephant vs Lion)
    assert "மிருகசீரிஷம்" not in av_m["stars"]   # Same Siro Rajju
    assert "சித்திரை" not in av_m["stars"]       # Same Siro Rajju
    assert "மகம்" not in av_m["stars"]           # 6-8 Shashtashtaka (Simmam-Makaram)
    assert av_m["count"] == 19

    av_f = calc_porunthum_natchathiram(22, 2, "female")
    # Same-Rasi directional rule: for Female in Makaram Avittam, Groom in earlier Makaram stars is excluded
    assert "திருவோணம்" not in av_f["stars"]
    assert "உத்திராடம் பாதம் 1" in av_f["stars"]

    # 4. Full heavy-bottom-details (all 8 rows) + Matchmaking + Footer MUST fit strictly on 1 A4 page!
    data = compute_jadhagam(
        birth_date_str="1995-08-20",
        birth_time_str="07:45:00",
        lat=11.0168,
        lon=76.9558,
        place_name="Coimbatore, T.N., India",
        tz_name="Asia/Kolkata",
        ayanamsa_key="lahiri",
        include_mandi=True,
        name="தமிழ்ச்செல்வன்",
        gender="male",
        father_name="இளங்கோவன்",
        mother_name="மலர்விழி",
        footer_note="EasyJathagam · திருக்கணித கம்ப்யூட்டர் ஜாதகம்",
        additional_details={
            "address": "ஆர்.எஸ். புரம், கோயம்புத்தூர்",
            "occupation": "பொறியாளர், சென்னை",
            "other_details": "பி.இ., (கணினி அறிவியல்)",
            "community": "மாதிரி இனம் / குலம்",
            "kuladeivam": "மாதிரி குலதெய்வம், ஊர்",
            "siblings": "ஒரு சகோதரி (திருமணமானவர்)",
            "property_details": "சொந்த வீடு",
            "contact": "00000 00000",
        },
    )
    assert data["matchmaking"] is not None
    assert len(data["meta"]["additional_details"]) == 8
    pdf_bytes = generate_pdf_bytes(data)
    assert pdf_bytes.startswith(b"%PDF-") and len(pdf_bytes) > 50000
    assert _count_pdf_pages(pdf_bytes) == 1, "Full matchmaking + 8 bottom detail rows overflowed to >1 A4 page!"
    print(f"[PASS] Matchmaking (216 combos) + 8 bottom details 1-page A4 PDF ({len(pdf_bytes)} bytes)")


def test_configurable_branding():
    """Verify fork-friendly env-var branding across /api/config, GET /, PDF HTML, and XSS escaping."""
    import os
    from pdf_renderer import render_jadhagam_print_html
    from server import api_config, index, reload_security_config

    brand_keys = (
        "APP_NAME",
        "APP_SUBTITLE",
        "PDF_TITLE",
        "SITE_DOMAIN",
        "PDF_DEFAULT_FOOTER",
        "PDF_FILENAME_PREFIX",
        "SOURCE_REPO_URL",
    )
    old_env = {k: os.environ.get(k) for k in brand_keys}
    try:
        # 1. Domain-based auto footer + custom prefix + AGPL Source Code link
        os.environ["APP_NAME"] = "EasyJathagam"
        os.environ["APP_SUBTITLE"] = "Free Single-Page Tamil Jadhagam"
        os.environ["PDF_TITLE"] = "ஈஸி ஜாதகம்"
        os.environ["SITE_DOMAIN"] = "easyjathagam.in"
        os.environ["PDF_DEFAULT_FOOTER"] = ""
        os.environ["PDF_FILENAME_PREFIX"] = "EasyJathagam!! 2026"
        os.environ["SOURCE_REPO_URL"] = "https://github.com/example/my-jadhagam-fork"
        cfg = reload_security_config()
        assert cfg.effective_pdf_footer == "easyjathagam.in · திருக்கணித கம்ப்யூட்டர் ஜாதகம்"
        assert cfg.pdf_filename_prefix == "easyjathagam_2026"

        pub = api_config()
        assert pub["app_name"] == "EasyJathagam"
        assert pub["pdf_title"] == "ஈஸி ஜாதகம்"
        assert pub["site_domain"] == "easyjathagam.in"
        assert pub["pdf_default_footer"] == "easyjathagam.in · திருக்கணித கம்ப்யூட்டர் ஜாதகம்"
        assert pub["pdf_filename_prefix"] == "easyjathagam_2026"
        assert pub["source_repo_url"] == "https://github.com/example/my-jadhagam-fork"

        html_body = index().body.decode("utf-8")
        assert "{{" not in html_body, "Unreplaced template placeholder found in index HTML!"
        assert "<title>EasyJathagam —" in html_body
        assert 'id="out-sheet-title">ஈஸி ஜாதகம்</div>' in html_body
        assert 'data-site-domain="easyjathagam.in"' in html_body
        assert 'data-pdf-filename-prefix="easyjathagam_2026"' in html_body
        assert 'href="https://github.com/example/my-jadhagam-fork"' in html_body and ">Source Code</a>" in html_body

        # 2. Explicit PDF_DEFAULT_FOOTER + XSS escaping & non-http URL rejection
        os.environ["APP_NAME"] = 'Fork<script>alert(1)</script>"Brand'
        os.environ["PDF_TITLE"] = "<b>My Astro Center</b>"
        os.environ["PDF_DEFAULT_FOOTER"] = "myastro.in · <img src=x onerror=alert(1)>"
        os.environ["SOURCE_REPO_URL"] = "javascript:alert(1)"
        reload_security_config()

        xss_index = index().body.decode("utf-8")
        assert "<script>alert(1)</script>" not in xss_index
        assert "javascript:alert(1)" not in xss_index
        assert "Fork&lt;script&gt;alert(1)&lt;/script&gt;&quot;Brand" in xss_index
        assert "&lt;b&gt;My Astro Center&lt;/b&gt;" in xss_index

        sample_data = compute_jadhagam(
            birth_date_str="2000-01-15",
            birth_time_str="09:30:00",
            lat=13.0827,
            lon=80.2707,
            place_name="Chennai",
            tz_name="Asia/Kolkata",
        )
        pdf_html = render_jadhagam_print_html(
            sample_data,
            pdf_title="<b>My Astro Center</b>",
            default_footer="myastro.in · <img src=x onerror=alert(1)>",
            app_name='Fork<script>alert(1)</script>',
        )
        assert "<script>alert(1)</script>" not in pdf_html
        assert "<img src=x" not in pdf_html
        assert '<div class="sheet-title">&lt;b&gt;My Astro Center&lt;/b&gt;</div>' in pdf_html
        assert "myastro.in · &lt;img src=x onerror=alert(1)&gt;" in pdf_html
    finally:
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        reload_security_config()

    print("[PASS] Configurable branding (env overrides, auto-footer, prefix sanitization, XSS escaping)")


if __name__ == "__main__":
    test_lahiri_chennai_synthetic()
    test_sabhari_madurai_synthetic()
    test_presunrise_vedic_day()
    test_tamil_new_year_and_pongal()
    test_international_dst_and_southern_hemisphere()
    test_corner_cases()
    test_security_and_rate_limits()
    test_matchmaking_and_bottom_details_pdf()
    test_configurable_branding()
    print("\nALL TESTS PASSED SUCCESSFULLY!")
