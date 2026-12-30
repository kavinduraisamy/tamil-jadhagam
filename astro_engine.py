"""
High-precision Tamil Astrology (Thirukanitha Panchangam) Calculation Engine
powered by official Astrodienst Swiss Ephemeris 3 (pyswisseph3) with built-in
NASA JPL DE441 ephemeris (1200 CE - 2400 CE) and thread-safe per-request Context.

Fail-closed design: if any astronomical or cross-consistency accuracy check is
in doubt, raises AccuracyGuardError immediately rather than outputting an
approximated or questionable Jadhagam.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import swisseph3 as swe


class AccuracyGuardError(ValueError):
    """Raised immediately whenever calculation accuracy cannot be guaranteed."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        self.message_en = (
            f"Calculation stopped to protect accuracy ({reason}). "
            "Please contact an administrator or open a bug report in the repository."
        )
        self.message_ta = (
            "துல்லியத்தை உறுதிப்படுத்த முடியாததால் ஜாதகக் கணக்கீடு உடனடியாக நிறுத்தப்பட்டது. "
            "தயவுசெய்து நிர்வாகியைத் தொடர்பு கொள்ளவும் அல்லது களஞ்சியத்தில் (Repository) "
            "பிழை அறிக்கை (Bug Report) பதிவு செய்யவும்."
        )
        super().__init__(self.message_en)


# ---------------------------------------------------------------------------
# Tamil Astrology Constants
# ---------------------------------------------------------------------------

TAMIL_WEEKDAYS = [
    "திங்கள்",   # Monday (0 in Python weekday())
    "செவ்வாய்",  # Tuesday (1)
    "புதன்",     # Wednesday (2)
    "வியாழன்",   # Thursday (3)
    "வெள்ளி",    # Friday (4)
    "சனி",       # Saturday (5)
    "ஞாயிறு",    # Sunday (6)
]

TAMIL_MONTHS = [
    "சித்திரை",   # 0 - Mesham
    "வைகாசி",     # 1 - Rishabam
    "ஆனி",        # 2 - Mithunam
    "ஆடி",        # 3 - Katakam
    "ஆவணி",       # 4 - Simmam
    "புரட்டாசி",  # 5 - Kanni
    "ஐப்பசி",     # 6 - Thulam
    "கார்த்திகை", # 7 - Vrichikam
    "மார்கழி",    # 8 - Dhanusu
    "தை",         # 9 - Makaram
    "மாசி",       # 10 - Kumbam
    "பங்குனி",    # 11 - Meenam
]

# 60-year Tamil Prabhava cycle (Index 0 = 1987-88, 1927-28, 2047-48)
TAMIL_YEARS_60 = [
    "பிரபவ", "விபவ", "சுக்ல", "பிரமோதூத", "பிரஜோத்பத்தி",
    "ஆங்கீரச", "ஸ்ரீமுக", "பவ", "யுவ", "தாது",
    "ஈஸ்வர", "வெகுதானிய", "பிரமாதி", "விக்கிரம", "விஷு",
    "சித்ரபானு", "சுபானு", "தாரண", "பார்த்திப", "விய",
    "சர்வஜித்", "சர்வதாரி", "விரோதி", "விக்ருதி", "கர",
    "நந்தன", "விஜய", "ஜய", "மன்மத", "துன்முகி",
    "ஹேவிளம்பி", "விளம்பி", "விகாரி", "சார்வரி", "பிலவ",
    "சுபகிருது", "சோபகிருது", "குரோதி", "விசுவாவசு", "பராபவ",
    "பிலவங்க", "கீலக", "சௌமிய", "சாதாரண", "விரோதிகிருது",
    "பரிதாபி", "பிரமாதீச", "ஆனந்த", "ராட்சச", "நள",
    "பிங்கள", "காளயுக்தி", "சித்தார்த்தி", "ரௌத்ரி", "துன்மதி",
    "துந்துபி", "ருத்ரோத்காரி", "ரக்தாக்ஷி", "குரோதன", "அக்ஷய",
]

RASI_TAMIL = [
    "மேஷம்",      # 0
    "ரிஷபம்",     # 1
    "மிதுனம்",    # 2
    "கடகம்",      # 3
    "சிம்மம்",    # 4
    "கன்னி",      # 5
    "துலாம்",     # 6
    "விருச்சிகம்", # 7
    "தனுசு",      # 8
    "மகரம்",      # 9
    "கும்பம்",    # 10
    "மீனம்",      # 11
]

NAKSHATRA_TAMIL = [
    "அசுவனி",     # 0
    "பரணி",       # 1
    "கார்த்திகை", # 2
    "ரோகிணி",     # 3
    "மிருகசீரிடம்", # 4
    "திருவாதிரை", # 5
    "புனர்பூசம்", # 6
    "பூசம்",      # 7
    "ஆயில்யம்",   # 8
    "மகம்",       # 9
    "பூரம்",      # 10
    "உத்திரம்",   # 11
    "அஸ்தம்",     # 12
    "சித்திரை",   # 13
    "சுவாதி",     # 14
    "விசாகம்",    # 15
    "அனுஷம்",     # 16
    "கேட்டை",     # 17
    "மூலம்",      # 18
    "பூராடம்",    # 19
    "உத்திராடம்", # 20
    "திருவோணம்",  # 21
    "அவிட்டம்",   # 22
    "சதயம்",      # 23
    "பூரட்டாதி",  # 24
    "உத்திரட்டாதி", # 25
    "ரேவதி",      # 26
]

# Traditional Tamil naming syllables per Nakshatra (4 padas + phonetic variants)
NAKSHATRA_LETTERS = [
    "சு - சே - சோ - லா - ( ச - சு - ல )",          # 0 Aswini
    "லீ - லூ - லே - லோ - ( லி - லு - லெ - லொ )",    # 1 Bharani
    "அ - இ - உ - ஏ - ( ஆ - ஈ - ஊ - எ )",            # 2 Karthigai
    "ஓ - வா - வீ - வூ - ( ஒ - வ - வி - வு )",      # 3 Rohini
    "வே - வோ - கா - கீ - ( வெ - வொ - க - கி )",     # 4 Mrigasiridam
    "கூ - கம் - ங - ச - ( கு - க - ச )",            # 5 Thiruvathirai
    "கே - கோ - ஹா - ஹீ - ( கெ - கொ - அ - ஹ )",     # 6 Punarpoosam
    "ஹூ - ஹே - ஹோ - டா - ( ஹு - ஹெ - ஹொ - ட )",     # 7 Poosam
    "டீ - டூ - டே - டோ - ( டி - டு - டெ - டொ )",    # 8 Ayilyam
    "மா - மீ - மூ - மே - ( ம - மி - மு - மெ )",     # 9 Magam
    "மோ - டா - டீ - டூ - ( மொ - ட - டி - டு )",     # 10 Pooram
    "டே - டோ - பா - பீ - ( டெ - டொ - ப - பி )",     # 11 Uthiram
    "பூ - ஷ - ண - ட - ( பு - ச - ந )",              # 12 Hastham
    "பே - போ - ரா - ரீ - ( பெ - பொ - ர - ரி )",     # 13 Chithirai
    "ரூ - ரே - ரோ - தா - ( ரு - ரெ - ரொ - த )",     # 14 Swathi
    "தீ - தூ - தே - தோ - ( தி - து - தெ - தொ )",    # 15 Visakam
    "நா - நீ - நூ - நே - ( ந - நி - நு - நெ )",     # 16 Anusham
    "நோ - யா - யீ - யூ - ( நொ - ய - யி - யு )",     # 17 Kettai
    "யே - யோ - பா - பீ - ( யெ - யொ - ப - பி )",     # 18 Moolam
    "பூ - தா - பா - டா - ( பு - த - ப - ட )",       # 19 Pooradam
    "பே - போ - ஜா - ஜீ - ( பெ - பொ - ச - சி )",     # 20 Uthiradam
    "ஜூ - ஜே - ஜோ - கா - ( சு - செ - சொ - க )",     # 21 Thiruvonam
    "கா - கீ - கூ - கே - ( க - கி - கு - கெ )",     # 22 Avittam
    "கோ - ஸா - ஸீ - ஸூ - ( கொ - ச - சி - சு )",     # 23 Sathayam
    "ஸே - ஸோ - தா - தீ - ( சே - சோ - த )",          # 24 Purattadhi
    "தூ - தம் - ஞ - தா - ( து - த - ஞ )",           # 25 Uthirattadhi
    "தே - தோ - சா - சீ - ( தெ - தொ - ச - சி )",     # 26 Revathi
]

TITHI_TAMIL = [
    "பிரதமை",     # 1
    "துவிதியை",   # 2
    "திருதியை",   # 3
    "சதுர்த்தி",  # 4
    "பஞ்சமி",     # 5
    "சஷ்டி",      # 6
    "சப்தமி",     # 7
    "அஷ்டமி",     # 8
    "நவமி",       # 9
    "தசமி",       # 10
    "ஏகாதசி",     # 11
    "துவாதசி",    # 12
    "திரயோதசி",   # 13
    "சதுர்த்தசி", # 14
    "பௌர்ணமி",    # 15 (Sukla)
]

YOGA_TAMIL = [
    "விஷ்கம்பம்",  # 1
    "ப்ரீதி",      # 2
    "ஆயுஷ்மான்",   # 3
    "சௌபாக்கியம்", # 4
    "சோபனம்",      # 5
    "அதிகண்டம்",   # 6
    "சுகர்மம்",    # 7
    "திருதி",      # 8
    "சூலம்",       # 9
    "கண்டம்",      # 10
    "விருத்தி",    # 11
    "துருவம்",     # 12
    "வியாகாதம்",   # 13
    "ஹர்ஷணம்",     # 14
    "வஜ்ரம்",      # 15
    "சித்தி",      # 16
    "வியதீபாதம்",  # 17
    "வரியான்",     # 18
    "பரிகம்",      # 19
    "சிவம்",       # 20
    "சித்தம்",     # 21
    "சாத்தியம்",   # 22
    "சுபம்",       # 23
    "சுப்பிரம்",   # 24
    "பிராம்மியம்", # 25
    "மாஹேந்திரம்", # 26
    "வைதிருதி",    # 27
]

KARANA_MOVABLE_TAMIL = [
    "பவம்",    # Bava
    "பாலவம்",  # Balava
    "கௌலவம்",  # Kaulava
    "தைதுலம்", # Taitila
    "கரசை",    # Garaja
    "வணிசை",   # Vanija
    "பத்திரை", # Vishti / Bhadra
]

# Vimsottari Dasa order & durations (starting from Ketu = Aswini)
DASA_ORDER: List[Tuple[str, int]] = [
    ("கேது", 7),
    ("சுக்கிரன்", 20),
    ("சூரியன்", 6),
    ("சந்திரன்", 10),
    ("செவ்வாய்", 7),
    ("ராகு", 18),
    ("குரு", 16),
    ("சனி", 19),
    ("புதன்", 17),
]

AYANAMSA_MODES = {
    "lahiri": (swe.SIDM_LAHIRI, "லகரி"),
    "sabhari": (swe.SIDM_USER, "சபரி"),
    "kp": (swe.SIDM_KRISHNAMURTI, "கே.பி"),
    "raman": (swe.SIDM_RAMAN, "ராமன்"),
    "true_citra": (swe.SIDM_TRUE_CITRA, "சித்ரபட்சம்"),
}

# Sabhari (C.G. Rajan) Ayanamsa reference at standard J2000.0 epoch (JD 2451545.0)
# Equivalent to Lahiri minus 8'31.5" mean offset using IAU precession
_SABHARI_EPOCH_JD = 2451545.0
_SABHARI_MEAN_AT_EPOCH = 23.7150161520

# Built-in NASA JPL DE441 ephemeris range in Swiss Ephemeris 3 (high precision without external files)
MIN_SUPPORTED_YEAR = 1201
MAX_SUPPORTED_YEAR = 2399

# South Indian Phaladeepika Mandi (மாந்தி) rising ghatis (out of 30)
# Indexed by Python weekday(): 0=Mon, 1=Tue, 2=Wed, 3=Thu, 4=Fri, 5=Sat, 6=Sun
MANDI_DAY_GHATIS = [22, 18, 14, 10, 6, 2, 26]
MANDI_NIGHT_GHATIS = [6, 2, 26, 22, 18, 14, 10]

# Tamil / Chaldean Numerology: auspicious compound numbers grouped by root digit (1..9)
# Standard South Indian Tamil astrology software convention
AUSPICIOUS_COMPOUNDS_BY_ROOT: Dict[int, List[int]] = {
    1: [19, 37, 46, 55, 64],
    2: [29, 38, 47, 56],
    3: [21, 39, 48, 57],
    4: [13, 22, 31, 49],
    5: [14, 23, 32, 41, 59],
    6: [15, 24, 33, 42, 51],
    7: [16, 25, 34, 43, 52],
    8: [17, 26, 35, 44, 53],
    9: [18, 27, 36, 45, 54],
}

# Friendly root numbers for each Birth Number (1..9) in Tamil Numerology
FRIENDLY_ROOTS: Dict[int, List[int]] = {
    1: [1, 5, 9, 3],
    2: [2, 1, 5, 7],
    3: [3, 1, 5, 9],
    4: [1, 6, 5],
    5: [5, 1, 6, 9],
    6: [6, 5, 9, 1],
    7: [7, 1, 5, 2],
    8: [5, 6, 1],
    9: [9, 1, 3, 5, 6],
}


# ---------------------------------------------------------------------------
# Formatting Helpers
# ---------------------------------------------------------------------------

def deg_to_dms_tuple(deg: float) -> Tuple[int, int, int]:
    if not math.isfinite(deg):
        raise AccuracyGuardError("Non-finite planetary longitude encountered")
    deg = deg % 360.0
    orig_rasi = int(deg // 30.0)
    d = int(deg)
    m_float = (deg - d) * 60.0
    m = int(m_float)
    s = int(round((m_float - m) * 60.0))
    if s >= 60:
        s -= 60
        m += 1
    if m >= 60:
        m -= 60
        d = (d + 1) % 360
    # Never let sub-arcsecond rounding display a degree in the next Rasi sign
    if int(d // 30) != orig_rasi:
        d = (orig_rasi * 30 + 29) % 360
        m = 59
        s = 59
    return d, m, s


def fmt_dms_space(deg: float) -> str:
    d, m, s = deg_to_dms_tuple(deg)
    return f"{d:03d} {m:02d} {s:02d}"


def fmt_dms_colon(deg: float) -> str:
    d, m, s = deg_to_dms_tuple(deg)
    return f"{d:02d}:{m:02d}:{s:02d}"


def fmt_lat(lat: float) -> str:
    hemi = "N" if lat >= 0 else "S"
    val = abs(lat)
    d = int(val)
    m = int(round((val - d) * 60.0))
    if m == 60:
        m = 0
        d += 1
    return f"{d:02d}:{m:02d} {hemi}"


def fmt_lon(lon: float) -> str:
    hemi = "E" if lon >= 0 else "W"
    val = abs(lon)
    d = int(val)
    m = int(round((val - d) * 60.0))
    if m == 60:
        m = 0
        d += 1
    return f"{d:03d}:{m:02d} {hemi}"


def fmt_time_12h(hours: float) -> str:
    hours = hours % 24.0
    total_sec = int(round(hours * 3600)) % 86400
    hh = total_sec // 3600
    mm = (total_sec % 3600) // 60
    ss = total_sec % 60
    ampm = "AM" if hh < 12 else "PM"
    hh12 = hh % 12
    if hh12 == 0:
        hh12 = 12
    return f"{hh12:02d}:{mm:02d}:{ss:02d} {ampm}"


def fmt_time_24h(hours: float) -> str:
    hours = hours % 24.0
    total_sec = int(round(hours * 3600)) % 86400
    hh = total_sec // 3600
    mm = (total_sec % 3600) // 60
    ss = total_sec % 60
    return f"{hh:02d}:{mm:02d}:{ss:02d}"


def fmt_tz_offset(offset_hours: float, tz_label: str = "") -> str:
    hemi = "E" if offset_hours >= 0 else "W"
    val = abs(offset_hours)
    hh = int(val)
    mm = int(round((val - hh) * 60))
    if mm == 60:
        mm = 0
        hh += 1
    base = f"{hh:02d}.{mm:02d}{hemi}"
    if tz_label:
        return f"{base} {tz_label}"
    return base


# ---------------------------------------------------------------------------
# Core Astronomical Functions (Swiss Ephemeris 3 + Strict Accuracy Guards)
# ---------------------------------------------------------------------------

def _make_context(ayanamsa_key: str) -> Tuple[Any, str]:
    """Create an isolated, thread-safe Swiss Ephemeris 3 Context for this request."""
    if ayanamsa_key not in AYANAMSA_MODES:
        raise AccuracyGuardError(f"Unsupported Ayanamsa mode: {ayanamsa_key}")
    ayan_const, ayan_tamil = AYANAMSA_MODES[ayanamsa_key]
    ctx = swe.Context()
    if ayanamsa_key == "sabhari":
        ctx.set_sid_mode(swe.SIDM_USER, _SABHARI_EPOCH_JD, _SABHARI_MEAN_AT_EPOCH)
    else:
        ctx.set_sid_mode(ayan_const)
    return ctx, ayan_tamil


def _verified_calc_ut(ctx: Any, jd_ut: float, body: int, flags: int, label: str) -> Tuple[float, float]:
    """
    Execute ctx.calc_ut with strict accuracy verification:
    - Rejects any non-JPL/non-SWIEPH fallback or missing sidereal flag
    - Rejects NaN/Inf values
    """
    try:
        res, retflag = ctx.calc_ut(jd_ut, body, flags)
    except Exception as exc:
        raise AccuracyGuardError(f"Ephemeris computation failed for {label}: {exc}") from exc

    if retflag < 0 or not (retflag & swe.FLG_SWIEPH):
        raise AccuracyGuardError(f"High-precision DE441 ephemeris was not used for {label} (flag={retflag})")
    if (flags & swe.FLG_SIDEREAL) and not (retflag & swe.FLG_SIDEREAL):
        raise AccuracyGuardError(f"Sidereal transformation flag missing for {label}")

    lon, spd = float(res[0]), float(res[3])
    if not (math.isfinite(lon) and math.isfinite(spd)):
        raise AccuracyGuardError(f"Non-finite planetary coordinate returned for {label}")
    return lon % 360.0, spd


def get_navamsa_rasi(sidereal_lon: float) -> int:
    """Returns Navamsa Rasi index (0=Mesham .. 11=Meenam)."""
    pada_index = int((sidereal_lon % 360.0) / (360.0 / 108.0))
    return pada_index % 12


def get_nakshatra_pada(sidereal_lon: float) -> Tuple[int, int]:
    """Returns (nakshatra_idx 0..26, pada 1..4)."""
    lon = sidereal_lon % 360.0
    nak_span = 360.0 / 27.0  # 13°20'
    nak_idx = int(lon / nak_span)
    if nak_idx >= 27:
        nak_idx = 26
    pos_in_nak = lon - nak_idx * nak_span
    pada = int(pos_in_nak / (nak_span / 4.0)) + 1
    if pada > 4:
        pada = 4
    return nak_idx, pada


def calc_sunrise_sunset(
    ctx: Any,
    civil_date: date,
    lat: float,
    lon: float,
    tz_offset_hours: float,
    sunrise_mode: str = "center",
) -> Tuple[float, float]:
    """
    Compute exact astronomical Sunrise and Sunset JD (UT) for a given local civil date.
    Fail-closed: raises AccuracyGuardError if the Sun does not rise or set on that date
    (e.g., polar day/night above ±66.5° latitude), rather than approximating 06:00/18:00.
    """
    if sunrise_mode == "center":
        rsmi_extra = swe.BIT_DISC_CENTER | swe.BIT_NO_REFRACTION
    elif sunrise_mode == "center_refrac":
        rsmi_extra = swe.BIT_DISC_CENTER
    elif sunrise_mode == "upper":
        rsmi_extra = 0
    else:
        raise AccuracyGuardError(f"Unsupported sunrise definition: {sunrise_mode}")

    jd_midnight_ut = swe.julday(civil_date.year, civil_date.month, civil_date.day, 0.0) - tz_offset_hours / 24.0
    try:
        ret_r, tret_r = ctx.rise_trans(
            jd_midnight_ut, swe.SUN, swe.CALC_RISE | rsmi_extra, (lon, lat, 0.0)
        )
    except Exception as exc:
        raise AccuracyGuardError(f"Sunrise calculation error at latitude {lat:.2f}°: {exc}") from exc

    if ret_r != 0 or not math.isfinite(tret_r[0]) or tret_r[0] <= 0.0:
        raise AccuracyGuardError(
            f"Astronomical sunrise does not occur on {civil_date.isoformat()} at latitude {lat:.2f}° (polar region)"
        )
    sunrise_jd = float(tret_r[0])

    # Search strictly AFTER sunrise_jd so high-latitude post-midnight sunsets never precede sunrise
    try:
        ret_s, tret_s = ctx.rise_trans(
            sunrise_jd, swe.SUN, swe.CALC_SET | rsmi_extra, (lon, lat, 0.0)
        )
    except Exception as exc:
        raise AccuracyGuardError(f"Sunset calculation error at latitude {lat:.2f}°: {exc}") from exc

    if ret_s != 0 or not math.isfinite(tret_s[0]) or tret_s[0] <= sunrise_jd:
        raise AccuracyGuardError(
            f"Astronomical sunset does not occur after sunrise on {civil_date.isoformat()} at latitude {lat:.2f}° (polar region)"
        )
    sunset_jd = float(tret_s[0])

    dinamana = sunset_jd - sunrise_jd
    if not (0.04 <= dinamana <= 0.96):
        raise AccuracyGuardError(
            f"Extreme daytime duration ({dinamana * 24:.2f} hrs) at latitude {lat:.2f}° — sunrise/sunset reliability uncertain"
        )

    return sunrise_jd, sunset_jd


def find_sankranti_ut(ctx: Any, jd_approx: float, target_deg: float, sid_flags: int) -> float:
    """Find exact UT Julian Day when sidereal Sun longitude equals target_deg (with convergence check)."""
    jd = jd_approx
    converged = False
    for _ in range(25):
        lon, spd = _verified_calc_ut(ctx, jd, swe.SUN, sid_flags, "Sun (Sankranti)")
        diff = (target_deg - lon + 180.0) % 360.0 - 180.0
        if abs(diff) < 1e-7:
            converged = True
            break
        if abs(spd) < 0.1:
            raise AccuracyGuardError("Abnormal solar speed during Sankranti calculation")
        jd += diff / spd
    if not converged:
        raise AccuracyGuardError("Tamil solar Sankranti solver failed to converge within tolerance")
    return jd


def calc_tamil_solar_date(
    ctx: Any,
    vedic_date: date,
    lat: float,
    lon: float,
    tz_offset_hours: float,
    sid_flags: int,
    sunrise_mode: str = "center",
    _depth: int = 0,
) -> Tuple[str, str, int]:
    """
    Computes Tamil Solar Year (60-year cycle), Tamil Month name, and Tamil Day (1..32)
    using the South Indian Thirukanitha Sunset Sankranti rule.
    """
    if _depth > 2:
        raise AccuracyGuardError("Tamil solar date boundary recursion did not settle")

    _, sunset_jd = calc_sunrise_sunset(ctx, vedic_date, lat, lon, tz_offset_hours, sunrise_mode)
    sun_at_sunset, _ = _verified_calc_ut(ctx, sunset_jd, swe.SUN, sid_flags, "Sun (Sunset)")
    month_idx = int(sun_at_sunset // 30.0) % 12
    target_deg = month_idx * 30.0

    # Find exact Sankranti instant for this month
    deg_into_sign = (sun_at_sunset - target_deg) % 360.0
    jd_sank = find_sankranti_ut(ctx, sunset_jd - deg_into_sign * 1.015, target_deg, sid_flags)

    # Determine civil date of Sankranti in local timezone
    sank_local_jd = jd_sank + tz_offset_hours / 24.0
    sy, sm, sd, _ = swe.revjul(sank_local_jd)
    sank_civil_date = date(sy, sm, sd)

    # Compare Sankranti UT against Sunset UT of sank_civil_date
    _, sank_day_sunset_jd = calc_sunrise_sunset(ctx, sank_civil_date, lat, lon, tz_offset_hours, sunrise_mode)
    if jd_sank <= sank_day_sunset_jd:
        day1 = sank_civil_date
    else:
        day1 = sank_civil_date + timedelta(days=1)

    tamil_day = (vedic_date - day1).days + 1
    if tamil_day < 1:
        prev_day = vedic_date - timedelta(days=1)
        return calc_tamil_solar_date(ctx, prev_day, lat, lon, tz_offset_hours, sid_flags, sunrise_mode, _depth + 1)

    if tamil_day > 32:
        raise AccuracyGuardError(f"Computed Tamil solar day {tamil_day} is outside valid 1..32 range")

    # Tamil 60-year cycle changes on Chithirai 1 (Mesha Sankranti, mid-April).
    # Months 8..11 (Margazhi in Jan 1-14, Thai, Maasi, Panguni) occur in Jan-Apr
    # BEFORE Chithirai 1, so they belong to the Tamil year that started in the previous Gregorian year.
    if month_idx >= 8 and vedic_date.month <= 4:
        chithirai_greg_year = vedic_date.year - 1
    else:
        chithirai_greg_year = vedic_date.year

    tamil_year_name = TAMIL_YEARS_60[(chithirai_greg_year - 1987) % 60]
    tamil_month_name = TAMIL_MONTHS[month_idx]
    return tamil_year_name, tamil_month_name, tamil_day


# ---------------------------------------------------------------------------
# Bhava Chalit (Sripati System)
# ---------------------------------------------------------------------------

def _angle_mid(a: float, b: float) -> float:
    diff = (b - a) % 360.0
    return (a + diff / 2.0) % 360.0


def _in_arc(x: float, start: float, end: float) -> bool:
    return ((x - start) % 360.0) < ((end - start) % 360.0)


def calc_sripati_bhava_shifts(
    ctx: Any,
    jd_ut: float,
    lat: float,
    lon: float,
    planets_lon: List[Tuple[str, float]],
    lagna_lon: float,
) -> List[Dict[str, Any]]:
    """
    Calculates Sripati Bhava Chalit shifts (பாவக மாற்றம்).
    In Swiss Ephemeris 3, houses_ex returns 13 cusps where cusps[1..12] are Houses 1..12.
    """
    try:
        cusps_por, _ = ctx.houses_ex(jd_ut, lat, lon, b"O", swe.FLG_SIDEREAL)
    except Exception as exc:
        raise AccuracyGuardError(f"Sripati Bhava cusp computation failed: {exc}") from exc

    # Swiss Ephemeris 3 uses 1-based C indexing (len=13, cusps[0]=0.0, cusps[1..12]=H1..H12)
    if len(cusps_por) == 13:
        madhyas = [float(c) % 360.0 for c in cusps_por[1:13]]
    elif len(cusps_por) == 12:
        madhyas = [float(c) % 360.0 for c in cusps_por]
    else:
        raise AccuracyGuardError(f"Unexpected house cusp array length: {len(cusps_por)}")

    if any(not math.isfinite(m) for m in madhyas):
        raise AccuracyGuardError("Non-finite Sripati Bhava cusp detected")

    # Verify strict angular ordering of the 12 house midpoints
    total_arc = sum((madhyas[(i + 1) % 12] - madhyas[i]) % 360.0 for i in range(12))
    if abs(total_arc - 360.0) > 1e-3:
        raise AccuracyGuardError(f"Sripati house cusps do not span 360° cleanly (span={total_arc:.4f}°)")

    sandhis = [_angle_mid(madhyas[(i - 1) % 12], madhyas[i]) for i in range(12)]
    lagna_rasi = int(lagna_lon // 30.0) % 12
    shifts: List[Dict[str, Any]] = []

    for tamil_name, plon in planets_lon:
        rasi_idx = int(plon // 30.0) % 12
        bhava_idx = None
        for i in range(12):
            if _in_arc(plon, sandhis[i], sandhis[(i + 1) % 12]):
                bhava_idx = i
                break
        if bhava_idx is None:
            raise AccuracyGuardError(f"Could not assign Bhava house for {tamil_name} ({plon:.4f}°)")
        bhava_rasi_idx = (lagna_rasi + bhava_idx) % 12
        if bhava_rasi_idx != rasi_idx:
            shifts.append({
                "planet": tamil_name,
                "from_rasi": RASI_TAMIL[rasi_idx],
                "to_rasi": RASI_TAMIL[bhava_rasi_idx],
                "house": bhava_idx + 1,
                "text": f"{tamil_name}({RASI_TAMIL[bhava_rasi_idx]})",
            })
    return shifts


# ---------------------------------------------------------------------------
# Vimsottari Dasa & Bukthi (360-day Savana/Calendar Y-M-D Arithmetic)
# ---------------------------------------------------------------------------

def _add_ymd_calendar(start_date: date, years: int, months: int, days: int) -> date:
    """
    Standard Indian Astrology calendar Y-M-D addition (used by traditional
    South Indian Thirukanitha software):
    Adds (years, months, days) to (Y, M, D) with 30-day month carry on day overflow
    and 12-month carry on month overflow, clamped to valid calendar day if needed.
    """
    d = start_date.day + days
    m = start_date.month + months
    y = start_date.year + years

    while d > 30:
        d -= 30
        m += 1
    while m > 12:
        m -= 12
        y += 1

    while True:
        try:
            return date(y, m, d)
        except ValueError:
            d -= 1


def _years_to_ymd(years_float: float) -> Tuple[int, int, int]:
    """Convert fractional Vimsottari years to (Y, M, D) using 1y=12m, 1m=30d."""
    total_days = int(math.floor(years_float * 360.0 + 1e-9))
    y = total_days // 360
    rem = total_days % 360
    m = rem // 30
    d = rem % 30
    return y, m, d


def calc_vimsottari_dasa(
    moon_lon: float,
    birth_date: date,
    ref_date: date,
) -> Dict[str, Any]:
    """
    Computes:
    - Birth Dasa balance (ஜனன கால தசை இருப்பு)
    - Complete 120-year Mahadasa & Bukthi schedule
    - Current running Dasa & Bukthi end date as of ref_date (நடப்பு தசா புக்தி முடிவு தேதி)
    """
    nak_span = 360.0 / 27.0  # 13°20'
    nak_idx = int((moon_lon % 360.0) / nak_span)
    elapsed_frac = ((moon_lon % 360.0) - nak_idx * nak_span) / nak_span
    remaining_frac = 1.0 - elapsed_frac

    if not (0.0 <= remaining_frac <= 1.0):
        raise AccuracyGuardError(f"Invalid Vimsottari Dasa remaining fraction: {remaining_frac}")

    start_dasa_idx = nak_idx % 9
    birth_dasa_lord, birth_dasa_total_years = DASA_ORDER[start_dasa_idx]

    bal_years_float = birth_dasa_total_years * remaining_frac
    bal_y, bal_m, bal_d = _years_to_ymd(bal_years_float)

    dasa_timeline: List[Dict[str, Any]] = []
    elapsed_total_days = birth_dasa_total_years * 360 - (bal_y * 360 + bal_m * 30 + bal_d)
    curr_dasa_end = _add_ymd_calendar(birth_date, bal_y, bal_m, bal_d)

    for step in range(9):
        d_idx = (start_dasa_idx + step) % 9
        d_lord, d_years = DASA_ORDER[d_idx]

        if step == 0:
            d_start = birth_date
            d_end = curr_dasa_end
        else:
            d_start = dasa_timeline[-1]["end_date_obj"]
            d_end = _add_ymd_calendar(d_start, d_years, 0, 0)

        bukthis: List[Dict[str, Any]] = []
        if step == 0:
            cum_days = 0
            for b_step in range(9):
                b_idx = (d_idx + b_step) % 9
                b_lord, b_years = DASA_ORDER[b_idx]
                b_days = d_years * b_years * 3
                b_start_from_maha = cum_days
                b_end_from_maha = cum_days + b_days
                cum_days = b_end_from_maha

                if b_end_from_maha <= elapsed_total_days:
                    continue

                days_after_birth_start = max(0, b_start_from_maha - elapsed_total_days)
                days_after_birth_end = b_end_from_maha - elapsed_total_days

                bs_y, bs_m, bs_d = (
                    days_after_birth_start // 360,
                    (days_after_birth_start % 360) // 30,
                    days_after_birth_start % 30,
                )
                be_y, be_m, be_d = (
                    days_after_birth_end // 360,
                    (days_after_birth_end % 360) // 30,
                    days_after_birth_end % 30,
                )
                b_start_dt = _add_ymd_calendar(birth_date, bs_y, bs_m, bs_d)
                b_end_dt = _add_ymd_calendar(birth_date, be_y, be_m, be_d)
                if b_step == 8:
                    b_end_dt = d_end

                bukthis.append({
                    "lord": b_lord,
                    "start": b_start_dt.strftime("%d-%m-%Y"),
                    "end": b_end_dt.strftime("%d-%m-%Y"),
                    "start_date_obj": b_start_dt,
                    "end_date_obj": b_end_dt,
                })
            # Edge case: Moon at 13°19'59.9" of Nakshatra (0y 0m 0d balance)
            if not bukthis:
                last_b_lord = DASA_ORDER[(d_idx + 8) % 9][0]
                bukthis.append({
                    "lord": last_b_lord,
                    "start": birth_date.strftime("%d-%m-%Y"),
                    "end": d_end.strftime("%d-%m-%Y"),
                    "start_date_obj": birth_date,
                    "end_date_obj": d_end,
                })
        else:
            cum_days = 0
            for b_step in range(9):
                b_idx = (d_idx + b_step) % 9
                b_lord, b_years = DASA_ORDER[b_idx]
                b_days = d_years * b_years * 3
                bs_y, bs_m, bs_d = cum_days // 360, (cum_days % 360) // 30, cum_days % 30
                cum_days += b_days
                be_y, be_m, be_d = cum_days // 360, (cum_days % 360) // 30, cum_days % 30

                b_start_dt = _add_ymd_calendar(d_start, bs_y, bs_m, bs_d)
                b_end_dt = d_end if b_step == 8 else _add_ymd_calendar(d_start, be_y, be_m, be_d)
                bukthis.append({
                    "lord": b_lord,
                    "start": b_start_dt.strftime("%d-%m-%Y"),
                    "end": b_end_dt.strftime("%d-%m-%Y"),
                    "start_date_obj": b_start_dt,
                    "end_date_obj": b_end_dt,
                })

        dasa_timeline.append({
            "lord": d_lord,
            "years": d_years,
            "start": d_start.strftime("%d-%m-%Y"),
            "end": d_end.strftime("%d-%m-%Y"),
            "start_date_obj": d_start,
            "end_date_obj": d_end,
            "bukthis": bukthis,
        })

    # Integrity check on full 120-year timeline
    if len(dasa_timeline) != 9 or sum(d["years"] for d in dasa_timeline) != 120:
        raise AccuracyGuardError("Vimsottari Dasa 120-year cycle integrity check failed")

    # Find current Dasa & Bukthi on ref_date
    current_dasa_lord = birth_dasa_lord
    current_bukthi_lord = dasa_timeline[0]["bukthis"][0]["lord"]
    current_bukthi_end = dasa_timeline[0]["bukthis"][0]["end"]

    for d_item in dasa_timeline:
        if d_item["start_date_obj"] <= ref_date <= d_item["end_date_obj"]:
            current_dasa_lord = d_item["lord"]
            for b_item in d_item["bukthis"]:
                if b_item["start_date_obj"] <= ref_date <= b_item["end_date_obj"]:
                    current_bukthi_lord = b_item["lord"]
                    current_bukthi_end = b_item["end"]
                    break
            break
    else:
        if ref_date > dasa_timeline[-1]["end_date_obj"]:
            last_d = dasa_timeline[-1]
            current_dasa_lord = last_d["lord"]
            current_bukthi_lord = last_d["bukthis"][-1]["lord"]
            current_bukthi_end = last_d["bukthis"][-1]["end"]

    clean_timeline = []
    for d_item in dasa_timeline:
        clean_timeline.append({
            "lord": d_item["lord"],
            "years": d_item["years"],
            "start": d_item["start"],
            "end": d_item["end"],
            "bukthis": [
                {"lord": b["lord"], "start": b["start"], "end": b["end"]}
                for b in d_item["bukthis"]
            ],
        })

    return {
        "balance": {
            "lord": birth_dasa_lord,
            "years": bal_y,
            "months": bal_m,
            "days": bal_d,
            "text": f"{birth_dasa_lord} {bal_y} வருடம் {bal_m} மாதம் {bal_d} நாள்",
        },
        "current": {
            "dasa_lord": current_dasa_lord,
            "bukthi_lord": current_bukthi_lord,
            "end_date": current_bukthi_end,
            "text": f"{current_dasa_lord} தசா  {current_bukthi_lord} புக்தி  {current_bukthi_end}",
        },
        "timeline": clean_timeline,
    }


# ---------------------------------------------------------------------------
# Tamil Numerology Lucky Compound Numbers
# ---------------------------------------------------------------------------

def _digit_root(n: int) -> int:
    while n > 9:
        n = sum(int(c) for c in str(n))
    return n


def calc_numerology_numbers(birth_date: date) -> Dict[str, Any]:
    """
    Computes Tamil/Chaldean Numerology lucky name compound numbers
    based on Birth Number (பிறந்த எண்) and Destiny Number (விதி எண்).
    """
    birth_num = _digit_root(birth_date.day)
    all_digits = f"{birth_date.day:02d}{birth_date.month:02d}{birth_date.year:04d}"
    destiny_num = _digit_root(sum(int(c) for c in all_digits))

    b_friends = FRIENDLY_ROOTS[birth_num]
    d_friends = FRIENDLY_ROOTS[destiny_num]

    roots: List[int] = []
    for r in b_friends:
        if r in d_friends and r not in roots:
            roots.append(r)
    for r in b_friends:
        if r not in roots and len(roots) < 3:
            roots.append(r)

    compounds: List[int] = []
    for r in roots[:3]:
        for c in AUSPICIOUS_COMPOUNDS_BY_ROOT[r]:
            if c <= 51:
                compounds.append(c)

    return {
        "birth_number": birth_num,
        "destiny_number": destiny_num,
        "compounds": compounds,
        "text": "-".join(str(x) for x in compounds),
    }


# ---------------------------------------------------------------------------
# South Indian Tamil Thirumana Porutham (திருமணப் பொருத்தம் / பொருந்தும் நட்சத்திரம்)
# ---------------------------------------------------------------------------

# Rajju group per Nakshatra (0=Pada, 1=Kati, 2=Nabhi, 3=Kantha, 4=Siro)
_PORUTHAM_RAJJU = [
    0, 1, 2, 3, 4, 3, 2, 1, 0,
    0, 1, 2, 3, 4, 3, 2, 1, 0,
    0, 1, 2, 3, 4, 3, 2, 1, 0,
]

# Classical Tamil Vedhai obstructive star pairs (symmetric)
_PORUTHAM_VEDHAI_PAIRS = (
    (0, 17), (1, 16), (2, 15), (3, 14),
    (5, 21), (6, 20), (7, 19), (8, 18),
    (9, 26), (10, 25), (11, 24), (12, 23),
)
_PORUTHAM_VEDHAI = {
    pair for a, b in _PORUTHAM_VEDHAI_PAIRS for pair in ((a, b), (b, a))
}

# Animal Yoni per Nakshatra (0=Horse..13=Lion) & natural enemy pairs
_PORUTHAM_YONI = [
    0, 1, 2, 3, 3, 4, 5, 2, 5,
    6, 6, 7, 8, 9, 8, 9, 10, 10,
    4, 11, 12, 11, 13, 0, 13, 7, 1,
]
_PORUTHAM_YONI_ENEMIES = {
    pair
    for a, b in ((0, 8), (1, 13), (2, 11), (3, 12), (4, 10), (5, 6), (7, 9))
    for pair in ((a, b), (b, a))
}

# Traditional Tamil spelling used in printed Porunthum Natchathiram lists
_PORUTHAM_NAK_LABEL = [
    "அசுபதி", "பரணி", "கிருத்திகை", "ரோகிணி", "மிருகசீரிஷம்", "திருவாதிரை",
    "புனர்பூசம்", "பூசம்", "ஆயில்யம்", "மகம்", "பூரம்", "உத்திரம்",
    "அஸ்தம்", "சித்திரை", "சுவாதி", "விசாகம்", "அனுஷம்", "கேட்டை",
    "மூலம்", "பூராடம்", "உத்திராடம்", "திருவோணம்", "அவிட்டம்", "சதயம்",
    "பூரட்டாதி", "உத்திரட்டாதி", "ரேவதி",
]

# Structured optional bottom additional details (key -> Tamil label)
ADDITIONAL_DETAIL_FIELDS: List[Tuple[str, str]] = [
    ("address", "முகவரி / ஊர்"),
    ("occupation", "வேலை / தொழில்"),
    ("other_details", "இதர விபரம்"),
    ("community", "இனம் / குலம்"),
    ("kuladeivam", "குலதெய்வம்"),
    ("siblings", "உடன்பிறந்தோர்"),
    ("property_details", "சொத்து விபரம்"),
    ("contact", "தொடர்புக்கு"),
]


def _check_tamil_porutham_pair(
    bride_nak: int,
    bride_pada: int,
    groom_nak: int,
    groom_pada: int,
) -> bool:
    """
    Evaluates core South Indian Tamil Thirumana Porutham eligibility between a
    bride (nakshatra 0..26, pada 1..4) and groom (nakshatra 0..26, pada 1..4):
      1. Rajju Porutham (different Rajju group — essential)
      2. Vedhai Porutham (no mutually obstructive Vedhai pair — essential)
      3. Yoni Porutham (no enemy animal Yoni pair — essential)
      4. No 6-8 Shashtashtaka Rasi dosham
      5. Same-Rasi directional rule: when Bride and Groom share the same Moon
         sign, Groom's Nakshatra must follow Bride's Nakshatra (never precede)
      6. Different birth star (same star already shares Rajju)
    """
    if bride_nak == groom_nak:
        return False
    if _PORUTHAM_RAJJU[bride_nak] == _PORUTHAM_RAJJU[groom_nak]:
        return False
    if (bride_nak, groom_nak) in _PORUTHAM_VEDHAI:
        return False
    if (_PORUTHAM_YONI[bride_nak], _PORUTHAM_YONI[groom_nak]) in _PORUTHAM_YONI_ENEMIES:
        return False

    bride_rasi = (bride_nak * 4 + (bride_pada - 1)) // 9
    groom_rasi = (groom_nak * 4 + (groom_pada - 1)) // 9
    dist_rasi = ((groom_rasi - bride_rasi) % 12) + 1
    if dist_rasi in (6, 8):
        return False

    dist_nak = ((groom_nak - bride_nak) % 27) + 1
    if bride_rasi == groom_rasi and dist_nak > 13:
        return False

    return True


def calc_porunthum_natchathiram(
    nak_idx: int,
    pada: int,
    gender: str,
) -> Optional[Dict[str, Any]]:
    """
    Calculates matching marriage Nakshatras (பொருந்தும் நட்சத்திரம்) with
    Pada-level precision for a given birth star, pada (1..4), and gender
    ('male' or 'female'). Returns None if gender is not specified.
    """
    g = (gender or "").strip().lower()
    if g not in ("male", "female"):
        return None

    matched_entries: List[str] = []
    for cand_nak in range(27):
        ok_padas: List[int] = []
        for cand_pada in range(1, 5):
            if g == "male":
                ok = _check_tamil_porutham_pair(cand_nak, cand_pada, nak_idx, pada)
            else:
                ok = _check_tamil_porutham_pair(nak_idx, pada, cand_nak, cand_pada)
            if ok:
                ok_padas.append(cand_pada)
        if len(ok_padas) == 4:
            matched_entries.append(_PORUTHAM_NAK_LABEL[cand_nak])
        elif ok_padas:
            padas_str = " ".join(str(x) for x in ok_padas)
            matched_entries.append(f"{_PORUTHAM_NAK_LABEL[cand_nak]} பாதம் {padas_str}")

    if not matched_entries:
        raise AccuracyGuardError("Matchmaking Porutham calculation produced an empty star list")

    return {
        "gender": g,
        "gender_ta": "ஆண்" if g == "male" else "பெண்",
        "stars": matched_entries,
        "count": len(matched_entries),
        "text": " , ".join(matched_entries),
    }


# ---------------------------------------------------------------------------
# Main Public Calculation Entry Point
# ---------------------------------------------------------------------------

def compute_jadhagam(
    birth_date_str: str,        # "YYYY-MM-DD"
    birth_time_str: str,        # "HH:MM:SS" or "HH:MM" (24-hour local time)
    lat: float,
    lon: float,
    place_name: str = "",
    tz_name: Optional[str] = None,
    tz_offset_hours: Optional[float] = None,
    ayanamsa_key: str = "lahiri",
    node_type: str = "mean",     # "mean" or "true"
    sunrise_mode: str = "center", # "center" (பிம்ப மத்தி) | "center_refrac" | "upper"
    include_mandi: bool = True,  # Include மாந்தி (மா) in charts & table
    ref_date_str: Optional[str] = None,  # "YYYY-MM-DD" for current Dasa Bukthi
    name: str = "",
    gender: str = "",            # "male" | "female" | ""
    father_name: str = "",
    mother_name: str = "",
    sub_header: str = "",
    family_note: str = "",
    footer_note: str = "",
    additional_details: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Computes the complete single-page Tamil Jadhagam data with strict fail-closed
    accuracy verification. Raises AccuracyGuardError if any check is in doubt.
    """
    # 0. Strict Input & Range Validation
    if not (math.isfinite(lat) and math.isfinite(lon) and -89.9 <= lat <= 89.9 and -180.0 <= lon <= 180.0):
        raise AccuracyGuardError(f"Invalid geographic coordinates: lat={lat}, lon={lon}")

    try:
        parts_d = [int(x) for x in birth_date_str.strip().split("-")]
        b_date = date(parts_d[0], parts_d[1], parts_d[2])
    except Exception as exc:
        raise AccuracyGuardError(f"Invalid birth date '{birth_date_str}': {exc}") from exc

    if not (MIN_SUPPORTED_YEAR <= b_date.year <= MAX_SUPPORTED_YEAR):
        raise AccuracyGuardError(
            f"Birth year {b_date.year} is outside the verified high-precision JPL DE441 range "
            f"({MIN_SUPPORTED_YEAR}–{MAX_SUPPORTED_YEAR})"
        )

    try:
        parts_t = [int(x) for x in birth_time_str.strip().split(":")]
        bh = parts_t[0]
        bm = parts_t[1] if len(parts_t) > 1 else 0
        bs = parts_t[2] if len(parts_t) > 2 else 0
        if not (0 <= bh <= 23 and 0 <= bm <= 59 and 0 <= bs <= 59):
            raise ValueError("Time component out of range")
    except Exception as exc:
        raise AccuracyGuardError(f"Invalid birth time '{birth_time_str}': {exc}") from exc
    local_hours = bh + bm / 60.0 + bs / 3600.0

    # 1. Resolve Timezone & DST correction (fail-closed on invalid timezone!)
    time_correction = "Standard Time (No Correction)"
    tz_display_name = ""
    if tz_name:
        try:
            zi = ZoneInfo(tz_name)
        except Exception as exc:
            raise AccuracyGuardError(f"Unrecognized IANA timezone '{tz_name}'") from exc

        local_dt = datetime(b_date.year, b_date.month, b_date.day, bh, bm, bs, tzinfo=zi)
        utc_off = local_dt.utcoffset()
        dst_off = local_dt.dst()
        if utc_off is None:
            raise AccuracyGuardError(f"Could not determine UTC offset for timezone '{tz_name}'")
        if tz_offset_hours is None:
            tz_offset_hours = utc_off.total_seconds() / 3600.0
        if dst_off and dst_off.total_seconds() != 0:
            dst_mins = int(dst_off.total_seconds() // 60)
            time_correction = f"Daylight Saving Time (+{dst_mins} mins)"
        if tz_name in ("Asia/Kolkata", "Asia/Calcutta"):
            tz_display_name = "Indian Standard Time"
        else:
            tz_display_name = tz_name
    elif tz_offset_hours is not None:
        if not (-12.0 <= tz_offset_hours <= 14.0):
            raise AccuracyGuardError(f"UTC offset {tz_offset_hours} out of valid range (-12..+14)")
        tz_display_name = "Indian Standard Time" if abs(tz_offset_hours - 5.5) < 1e-6 else "UTC Offset"
    else:
        raise AccuracyGuardError("Neither timezone name nor UTC offset was provided for birthplace")

    # Reference date for Current Dasa Bukthi (defaults to today in birthplace timezone)
    if ref_date_str:
        try:
            rp = [int(x) for x in ref_date_str.strip().split("-")]
            r_date = date(rp[0], rp[1], rp[2])
        except Exception as exc:
            raise AccuracyGuardError(f"Invalid reference date '{ref_date_str}': {exc}") from exc
    else:
        r_date = datetime.now(ZoneInfo(tz_name)).date() if tz_name else date.today()

    # 2. Convert to UT Julian Day
    utc_dt = datetime(b_date.year, b_date.month, b_date.day, bh, bm, bs, tzinfo=timezone.utc) - timedelta(
        hours=tz_offset_hours
    )
    ut_hours = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hours)

    # 3. Create isolated Swiss Ephemeris 3 Context & compute True Ayanamsa
    ctx, ayan_tamil = _make_context(ayanamsa_key)
    sid_flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

    ayan_mean = float(ctx.get_ayanamsa_ut(jd_ut))
    nut_res, _ = ctx.calc_ut(jd_ut, swe.ECL_NUT, 0)
    nut_lon = float(nut_res[2])
    ayan_true = ayan_mean + nut_lon
    if not (math.isfinite(ayan_true) and 5.0 <= ayan_true <= 35.0):
        raise AccuracyGuardError(f"Ayanamsa value {ayan_true} outside expected astronomical bounds")

    # 4. Sunrise, Sunset, Vedic Day & Udayadhi Nazhigai
    sunrise_jd, sunset_jd = calc_sunrise_sunset(ctx, b_date, lat, lon, tz_offset_hours, sunrise_mode)
    if jd_ut < sunrise_jd:
        vedic_date = b_date - timedelta(days=1)
        vedic_sunrise_jd, vedic_sunset_jd = calc_sunrise_sunset(
            ctx, vedic_date, lat, lon, tz_offset_hours, sunrise_mode
        )
    else:
        vedic_date = b_date
        vedic_sunrise_jd, vedic_sunset_jd = sunrise_jd, sunset_jd

    _, _, _, sr_ut = swe.revjul(vedic_sunrise_jd)
    _, _, _, ss_ut = swe.revjul(vedic_sunset_jd)
    sunrise_local_h = (sr_ut + tz_offset_hours) % 24.0
    sunset_local_h = (ss_ut + tz_offset_hours) % 24.0
    sunrise_suffix = " (பிம்ப மத்தி)" if sunrise_mode.startswith("center") else " (உதய விளிம்பு)"

    elapsed_since_sunrise_days = jd_ut - vedic_sunrise_jd
    naz_total = elapsed_since_sunrise_days * 60.0
    if not (0.0 <= naz_total < 65.0):
        raise AccuracyGuardError(f"Udayadhi Nazhigai ({naz_total:.2f}) outside valid 0..65 range")

    naz = int(naz_total)
    vinaz_float = (naz_total - naz) * 60.0
    vinaz = int(vinaz_float)
    tharparai = int(round((vinaz_float - vinaz) * 60.0))
    if tharparai >= 60:
        tharparai -= 60
        vinaz += 1
    if vinaz >= 60:
        vinaz -= 60
        naz += 1

    vedic_weekday_ta = TAMIL_WEEKDAYS[vedic_date.weekday()]
    civil_weekday_ta = TAMIL_WEEKDAYS[b_date.weekday()]
    udayadhi_str = (
        f"{naz} நாழிகை {vinaz} விநாழிகை {tharparai} தற்பரை "
        f"{vedic_date.strftime('%d/%m/%Y')} {vedic_weekday_ta}"
    )

    # 5. Local Sidereal Time (நட்சத்திர ஹோரை)
    gmst = float(swe.sidtime(jd_ut))
    if not math.isfinite(gmst):
        raise AccuracyGuardError("Non-finite Greenwich Mean Sidereal Time")
    lst_hours = (gmst + lon / 15.0) % 24.0

    # 6. Tamil Solar Date (தமிழ் தேதி)
    tamil_year, tamil_month, tamil_day = calc_tamil_solar_date(
        ctx, vedic_date, lat, lon, tz_offset_hours, sid_flags, sunrise_mode
    )

    # 7. Planetary Longitudes & Lagna (verified DE441)
    if node_type not in ("mean", "true"):
        raise AccuracyGuardError(f"Unsupported node type: {node_type}")
    node_pid = swe.TRUE_NODE if node_type == "true" else swe.MEAN_NODE
    planet_defs = [
        ("sun", "சூரியன்", "சூரி", swe.SUN, True),
        ("moon", "சந்திரன்", "சந்", swe.MOON, False),
        ("mars", "செவ்வாய்", "செவ்", swe.MARS, True),
        ("mercury", "புதன்", "புத", swe.MERCURY, True),
        ("jupiter", "குரு", "குரு", swe.JUPITER, True),
        ("venus", "சுக்கிரன்", "சுக்", swe.VENUS, True),
        ("saturn", "சனி", "சனி", swe.SATURN, True),
        ("rahu", "ராகு", "ராகு", node_pid, False),
    ]

    grahas: List[Dict[str, Any]] = []
    sun_lon = 0.0
    moon_lon = 0.0
    rahu_lon = 0.0

    for key, ta_name, ta_short, pid, can_retro in planet_defs:
        plon, pspd = _verified_calc_ut(ctx, jd_ut, pid, sid_flags, key)
        is_retro = bool(can_retro and pspd < 0)
        nak_idx, pada = get_nakshatra_pada(plon)
        rasi_idx = int(plon // 30.0) % 12
        nav_idx = get_navamsa_rasi(plon)

        if key == "sun":
            sun_lon = plon
        elif key == "moon":
            moon_lon = plon
        elif key == "rahu":
            rahu_lon = plon

        grahas.append({
            "key": key,
            "name": ta_name,
            "short": ta_short,
            "lon": plon,
            "dms": fmt_dms_space(plon),
            "retro": is_retro,
            "nakshatra": NAKSHATRA_TAMIL[nak_idx],
            "nakshatra_idx": nak_idx,
            "pada": pada,
            "rasi": RASI_TAMIL[rasi_idx],
            "rasi_idx": rasi_idx,
            "navamsa_rasi": RASI_TAMIL[nav_idx],
            "navamsa_idx": nav_idx,
        })

    # Ketu = Rahu + 180°
    ketu_lon = (rahu_lon + 180.0) % 360.0
    if abs(((ketu_lon - rahu_lon) % 360.0) - 180.0) > 1e-4:
        raise AccuracyGuardError("Rahu/Ketu 180° opposition self-check failed")
    k_nak, k_pada = get_nakshatra_pada(ketu_lon)
    k_rasi = int(ketu_lon // 30.0) % 12
    k_nav = get_navamsa_rasi(ketu_lon)
    grahas.append({
        "key": "ketu",
        "name": "கேது",
        "short": "கேது",
        "lon": ketu_lon,
        "dms": fmt_dms_space(ketu_lon),
        "retro": False,
        "nakshatra": NAKSHATRA_TAMIL[k_nak],
        "nakshatra_idx": k_nak,
        "pada": k_pada,
        "rasi": RASI_TAMIL[k_rasi],
        "rasi_idx": k_rasi,
        "navamsa_rasi": RASI_TAMIL[k_nav],
        "navamsa_idx": k_nav,
    })

    # Lagna (Ascendant)
    try:
        _, ascmc = ctx.houses_ex(jd_ut, lat, lon, b"O", swe.FLG_SIDEREAL)
    except Exception as exc:
        raise AccuracyGuardError(f"Ascendant (Lagna) computation failed: {exc}") from exc
    lagna_lon = float(ascmc[0]) % 360.0
    if not math.isfinite(lagna_lon):
        raise AccuracyGuardError("Non-finite Lagna longitude")
    l_nak, l_pada = get_nakshatra_pada(lagna_lon)
    l_rasi = int(lagna_lon // 30.0) % 12
    l_nav = get_navamsa_rasi(lagna_lon)
    grahas.append({
        "key": "lagna",
        "name": "லக்னம்",
        "short": "லக்",
        "lon": lagna_lon,
        "dms": fmt_dms_space(lagna_lon),
        "retro": False,
        "nakshatra": NAKSHATRA_TAMIL[l_nak],
        "nakshatra_idx": l_nak,
        "pada": l_pada,
        "rasi": RASI_TAMIL[l_rasi],
        "rasi_idx": l_rasi,
        "navamsa_rasi": RASI_TAMIL[l_nav],
        "navamsa_idx": l_nav,
    })

    # Mandi / Maandhi (மாந்தி / மா) — South Indian Phaladeepika Dinamana/Ratrimana rule
    v_wd = vedic_date.weekday()
    if jd_ut < vedic_sunset_jd:
        dinamana = vedic_sunset_jd - vedic_sunrise_jd
        mandi_jd = vedic_sunrise_jd + dinamana * (MANDI_DAY_GHATIS[v_wd] / 30.0)
    else:
        next_sr_jd, _ = calc_sunrise_sunset(
            ctx, vedic_date + timedelta(days=1), lat, lon, tz_offset_hours, sunrise_mode
        )
        ratrimana = next_sr_jd - vedic_sunset_jd
        if not (0.04 <= ratrimana <= 0.96):
            raise AccuracyGuardError(f"Extreme nighttime duration ({ratrimana * 24:.2f} hrs) for Mandi calculation")
        mandi_jd = vedic_sunset_jd + ratrimana * (MANDI_NIGHT_GHATIS[v_wd] / 30.0)

    try:
        _, m_ascmc = ctx.houses_ex(mandi_jd, lat, lon, b"O", swe.FLG_SIDEREAL)
    except Exception as exc:
        raise AccuracyGuardError(f"Mandi (மாந்தி) Ascendant computation failed: {exc}") from exc
    mandi_lon = float(m_ascmc[0]) % 360.0
    if not math.isfinite(mandi_lon):
        raise AccuracyGuardError("Non-finite Mandi longitude")
    m_nak, m_pada = get_nakshatra_pada(mandi_lon)
    m_rasi = int(mandi_lon // 30.0) % 12
    m_nav = get_navamsa_rasi(mandi_lon)
    mandi_entry = {
        "key": "mandi",
        "name": "மாந்தி",
        "short": "மா",
        "lon": mandi_lon,
        "dms": fmt_dms_space(mandi_lon),
        "retro": False,
        "nakshatra": NAKSHATRA_TAMIL[m_nak],
        "nakshatra_idx": m_nak,
        "pada": m_pada,
        "rasi": RASI_TAMIL[m_rasi],
        "rasi_idx": m_rasi,
        "navamsa_rasi": RASI_TAMIL[m_nav],
        "navamsa_idx": m_nav,
    }
    if include_mandi:
        grahas.append(mandi_entry)

    # 8. Panchangam: Tithi, Yogam, Karanam, Ayanam
    moon_minus_sun = (moon_lon - sun_lon) % 360.0
    tithi_idx = int(moon_minus_sun / 12.0)  # 0..29
    if tithi_idx < 14:
        tithi_str = f"(சுக்கில) {TITHI_TAMIL[tithi_idx]}"
    elif tithi_idx == 14:
        tithi_str = "பௌர்ணமி"
    elif tithi_idx < 29:
        tithi_str = f"(கிருஷ்ண) {TITHI_TAMIL[tithi_idx - 15]}"
    else:
        tithi_str = "அமாவாசை"

    yoga_idx = int(((sun_lon + moon_lon) % 360.0) / (360.0 / 27.0)) % 27
    yoga_str = YOGA_TAMIL[yoga_idx]

    karana_num = int(moon_minus_sun / 6.0) + 1  # 1..60
    if karana_num == 1:
        karana_str = "கிம்ஸ்துக்னம்"
    elif karana_num <= 57:
        karana_str = KARANA_MOVABLE_TAMIL[(karana_num - 2) % 7]
    elif karana_num == 58:
        karana_str = "சகுனி"
    elif karana_num == 59:
        karana_str = "சதுஷ்பாதம்"
    else:
        karana_str = "நாகவம்"

    ayanam_str = "தட்சிணாயனம்" if (90.0 <= sun_lon < 270.0) else "உத்தராயனம்"

    moon_g = grahas[1]
    janma_nak_str = f"{moon_g['nakshatra']} பாதம் {moon_g['pada']}"
    janma_rasi_str = moon_g["rasi"]
    janma_lagna_str = RASI_TAMIL[l_rasi]

    # 9. Rasi Chart & Navamsam Chart box mappings
    display_order = ["lagna", "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]
    if include_mandi:
        display_order.append("mandi")
    g_by_key = {g["key"]: g for g in grahas}

    rasi_boxes: Dict[int, List[Dict[str, Any]]] = {i: [] for i in range(12)}
    navamsa_boxes: Dict[int, List[Dict[str, Any]]] = {i: [] for i in range(12)}
    for k in display_order:
        g = g_by_key[k]
        entry = {"key": k, "short": g["short"], "retro": g["retro"]}
        rasi_boxes[g["rasi_idx"]].append(entry)
        navamsa_boxes[g["navamsa_idx"]].append(entry)

    # Final chart placement consistency self-check
    expected_count = 11 if include_mandi else 10
    if sum(len(v) for v in rasi_boxes.values()) != expected_count:
        raise AccuracyGuardError("Rasi chart planet placement count mismatch")
    if sum(len(v) for v in navamsa_boxes.values()) != expected_count:
        raise AccuracyGuardError("Navamsam chart planet placement count mismatch")

    # 10. Bhava Chalit (பாவக மாற்றம்) - 9 grahas (excluding Lagna & Mandi)
    bhava_shifts = calc_sripati_bhava_shifts(
        ctx,
        jd_ut,
        lat,
        lon,
        [(g["name"], g["lon"]) for g in grahas[:9]],
        lagna_lon,
    )
    bhava_shift_text = " ".join(s["text"] for s in bhava_shifts) if bhava_shifts else "இல்லை"

    # 11. Vimsottari Dasa & Current Dasa Bukthi
    dasa_info = calc_vimsottari_dasa(moon_lon, b_date, r_date)

    # 12. Numerology, Naming Letters & Matchmaking (பொருந்தும் நட்சத்திரம்)
    numerology = calc_numerology_numbers(b_date)
    naming_letters = NAKSHATRA_LETTERS[moon_g["nakshatra_idx"]]
    norm_gender = (gender or "").strip().lower()
    if norm_gender not in ("", "male", "female"):
        raise AccuracyGuardError(f"Unsupported gender value: {gender}")
    matchmaking = calc_porunthum_natchathiram(
        moon_g["nakshatra_idx"], moon_g["pada"], norm_gender
    )

    # 13. Structured optional bottom additional details (never in the middle)
    raw_details: Dict[str, str] = {}
    if isinstance(additional_details, dict):
        for k, v in additional_details.items():
            if isinstance(v, str) and v.strip():
                raw_details[k] = v.strip()
    # Backward compatibility: route legacy sub_header/family_note to bottom block
    if sub_header and sub_header.strip() and "address" not in raw_details:
        raw_details["address"] = sub_header.strip()
    additional_rows: List[Dict[str, str]] = []
    for key, label in ADDITIONAL_DETAIL_FIELDS:
        val = raw_details.get(key, "")
        if val:
            additional_rows.append({"key": key, "label": label, "value": val})
    if family_note and family_note.strip():
        additional_rows.append({
            "key": "family_note",
            "label": "குடும்ப விபரம்",
            "value": " / ".join(l.strip() for l in family_note.splitlines() if l.strip()),
        })

    return {
        "meta": {
            "generated_date": r_date.strftime("%d/%m/%Y"),
            "ephemeris": "Swiss Ephemeris 3 (NASA JPL DE441)",
            "name": name,
            "gender": norm_gender,
            "gender_ta": "ஆண்" if norm_gender == "male" else ("பெண்" if norm_gender == "female" else ""),
            "father_name": father_name,
            "mother_name": mother_name,
            "sub_header": sub_header,
            "family_note": family_note,
            "footer_note": footer_note,
            "place_name": place_name,
            "additional_details": additional_rows,
        },
        "panchangam": {
            "birth_date": f"{b_date.strftime('%d/%m/%Y')} {civil_weekday_ta}",
            "tamil_date": f"{tamil_year} {tamil_month} {tamil_day}",
            "birth_time": f"{fmt_time_12h(local_hours)} (GMT {fmt_time_12h(ut_hours)})",
            "nakshatra_horai": fmt_time_24h(lst_hours),
            "ayanamsa": f"{fmt_dms_colon(ayan_true)} ({ayan_tamil})",
            "sunrise": f"{fmt_time_12h(sunrise_local_h)}{sunrise_suffix}",
            "sunset": f"{fmt_time_12h(sunset_local_h)}{sunrise_suffix}",
            "time_correction": time_correction,
            "udayadhi_nazhigai": udayadhi_str,
            "place": place_name,
            "latitude": fmt_lat(lat),
            "longitude": fmt_lon(lon),
            "janma_nakshatra": janma_nak_str,
            "janma_rasi": janma_rasi_str,
            "janma_lagnam": janma_lagna_str,
            "tithi": tithi_str,
            "yogam": yoga_str,
            "karanam": karana_str,
            "ayanam": ayanam_str,
            "timezone": fmt_tz_offset(tz_offset_hours, tz_display_name),
        },
        "grahas": grahas,
        "charts": {
            "rasi": rasi_boxes,
            "navamsa": navamsa_boxes,
            "lagna_rasi_idx": l_rasi,
            "lagna_navamsa_idx": l_nav,
        },
        "bhava_shifts": bhava_shifts,
        "bhava_shift_text": bhava_shift_text,
        "dasa": dasa_info,
        "numerology": numerology,
        "naming_letters": naming_letters,
        "matchmaking": matchmaking,
    }
