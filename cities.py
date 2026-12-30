"""
Curated Gazetteer of Tamil Nadu, India, and Major World Cities +
Automatic Timezone Lookup (timezonefinder) + Optional Nominatim Online Fallback.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

from timezonefinder import TimezoneFinder

_tf = TimezoneFinder()

# (display_name, tamil_name, lat, lon, tz_name)
BUILTIN_PLACES: List[tuple[str, str, float, float, str]] = [
    # Tamil Nadu & Puducherry (comprehensive districts, taluks & major towns)
    ("Palani, T.N., India", "பழனி", 10.4500, 77.5000, "Asia/Kolkata"),
    ("Chennai, T.N., India", "சென்னை", 13.0827, 80.2707, "Asia/Kolkata"),
    ("Coimbatore, T.N., India", "கோயம்புத்தூர்", 11.0168, 76.9558, "Asia/Kolkata"),
    ("Madurai, T.N., India", "மதுரை", 9.9252, 78.1198, "Asia/Kolkata"),
    ("Tiruchirappalli, T.N., India", "திருச்சிராப்பள்ளி", 10.7905, 78.7047, "Asia/Kolkata"),
    ("Salem, T.N., India", "சேலம்", 11.6643, 78.1460, "Asia/Kolkata"),
    ("Erode, T.N., India", "ஈரோடு", 11.3410, 77.7172, "Asia/Kolkata"),
    ("Tiruppur, T.N., India", "திருப்பூர்", 11.1085, 77.3411, "Asia/Kolkata"),
    ("Dharapuram, T.N., India", "தாராபுரம்", 10.7383, 77.5322, "Asia/Kolkata"),
    ("Pollachi, T.N., India", "பொள்ளாச்சி", 10.6583, 77.0085, "Asia/Kolkata"),
    ("Udumalpet, T.N., India", "உடுமலைப்பேட்டை", 10.5881, 77.2478, "Asia/Kolkata"),
    ("Dindigul, T.N., India", "திண்டுக்கல்", 10.3673, 77.9803, "Asia/Kolkata"),
    ("Oddanchatram, T.N., India", "ஒட்டன்சத்திரம்", 10.4883, 77.7497, "Asia/Kolkata"),
    ("Karur, T.N., India", "கரூர்", 10.9601, 78.0766, "Asia/Kolkata"),
    ("Namakkal, T.N., India", "நாமக்கல்", 11.2189, 78.1674, "Asia/Kolkata"),
    ("Gobichettipalayam, T.N., India", "கோபிசெட்டிபாளையம்", 11.4547, 77.4422, "Asia/Kolkata"),
    ("Mettupalayam, T.N., India", "மேட்டுப்பாளையம்", 11.2990, 76.9350, "Asia/Kolkata"),
    ("Avinashi, T.N., India", "அவிநாசி", 11.1926, 77.2686, "Asia/Kolkata"),
    ("Kangeyam, T.N., India", "காங்கேயம்", 11.0056, 77.5614, "Asia/Kolkata"),
    ("Palladam, T.N., India", "பல்லடம்", 10.9912, 77.2865, "Asia/Kolkata"),
    ("Sathyamangalam, T.N., India", "சத்தியமங்கலம்", 11.5050, 77.2380, "Asia/Kolkata"),
    ("Bhavani, T.N., India", "பவானி", 11.4457, 77.6845, "Asia/Kolkata"),
    ("Perundurai, T.N., India", "பெருந்துறை", 11.2756, 77.5873, "Asia/Kolkata"),
    ("Tiruchengode, T.N., India", "திருச்செங்கோடு", 11.3806, 77.8944, "Asia/Kolkata"),
    ("Rasipuram, T.N., India", "ராசிபுரம்", 11.4598, 78.1774, "Asia/Kolkata"),
    ("Attur, T.N., India", "ஆத்தூர்", 11.5947, 78.6006, "Asia/Kolkata"),
    ("Mettur, T.N., India", "மேட்டூர்", 11.7863, 77.8008, "Asia/Kolkata"),
    ("Dharmapuri, T.N., India", "தருமபுரி", 12.1211, 78.1582, "Asia/Kolkata"),
    ("Krishnagiri, T.N., India", "கிருஷ்ணகிரி", 12.5186, 78.2137, "Asia/Kolkata"),
    ("Hosur, T.N., India", "ஓசூர்", 12.7409, 77.8253, "Asia/Kolkata"),
    ("Vellore, T.N., India", "வேலூர்", 12.9165, 79.1325, "Asia/Kolkata"),
    ("Ranipet, T.N., India", "ராணிப்பேட்டை", 12.9224, 79.3326, "Asia/Kolkata"),
    ("Tirupattur, T.N., India", "திருப்பத்தூர்", 12.4962, 78.5734, "Asia/Kolkata"),
    ("Tiruvannamalai, T.N., India", "திருவண்ணாமலை", 12.2253, 79.0747, "Asia/Kolkata"),
    ("Kanchipuram, T.N., India", "காஞ்சிபுரம்", 12.8342, 79.7036, "Asia/Kolkata"),
    ("Chengalpattu, T.N., India", "செங்கல்பட்டு", 12.6921, 79.9764, "Asia/Kolkata"),
    ("Tiruvallur, T.N., India", "திருவள்ளூர்", 13.1439, 79.9089, "Asia/Kolkata"),
    ("Villupuram, T.N., India", "விழுப்புரம்", 11.9401, 79.4861, "Asia/Kolkata"),
    ("Kallakurichi, T.N., India", "கள்ளக்குறிச்சி", 11.7384, 78.9639, "Asia/Kolkata"),
    ("Cuddalore, T.N., India", "கடலூர்", 11.7480, 79.7714, "Asia/Kolkata"),
    ("Chidambaram, T.N., India", "சிதம்பரம்", 11.3992, 79.6912, "Asia/Kolkata"),
    ("Neyveli, T.N., India", "நெய்வேலி", 11.5390, 79.4794, "Asia/Kolkata"),
    ("Thanjavur, T.N., India", "தஞ்சாவூர்", 10.7870, 79.1378, "Asia/Kolkata"),
    ("Kumbakonam, T.N., India", "கும்பகோணம்", 10.9602, 79.3845, "Asia/Kolkata"),
    ("Mayiladuthurai, T.N., India", "மயிலாடுதுறை", 11.1018, 79.6526, "Asia/Kolkata"),
    ("Nagapattinam, T.N., India", "நாகப்பட்டினம்", 10.7672, 79.8449, "Asia/Kolkata"),
    ("Tiruvarur, T.N., India", "திருவாரூர்", 10.7661, 79.6344, "Asia/Kolkata"),
    ("Pattukkottai, T.N., India", "பட்டுக்கோட்டை", 10.4239, 79.3189, "Asia/Kolkata"),
    ("Perambalur, T.N., India", "பெரம்பலூர்", 11.2342, 78.8807, "Asia/Kolkata"),
    ("Ariyalur, T.N., India", "அரியலூர்", 11.1401, 79.0786, "Asia/Kolkata"),
    ("Pudukkottai, T.N., India", "புதுக்கோட்டை", 10.3833, 78.8001, "Asia/Kolkata"),
    ("Sivaganga, T.N., India", "சிவகங்கை", 9.8433, 78.4809, "Asia/Kolkata"),
    ("Karaikudi, T.N., India", "காரைக்குடி", 10.0735, 78.7732, "Asia/Kolkata"),
    ("Ramanathapuram, T.N., India", "ராமநாதபுரம்", 9.3639, 78.8395, "Asia/Kolkata"),
    ("Rameswaram, T.N., India", "ராமேஸ்வரம்", 9.2876, 79.3129, "Asia/Kolkata"),
    ("Theni, T.N., India", "தேனி", 10.0104, 77.4768, "Asia/Kolkata"),
    ("Bodinayakanur, T.N., India", "போடிநாயக்கனூர்", 10.0105, 77.3497, "Asia/Kolkata"),
    ("Cumbum, T.N., India", "கம்பம்", 9.7366, 77.2836, "Asia/Kolkata"),
    ("Kodaikanal, T.N., India", "கொடைக்கானல்", 10.2381, 77.4892, "Asia/Kolkata"),
    ("Virudhunagar, T.N., India", "விருதுநகர்", 9.5680, 77.9624, "Asia/Kolkata"),
    ("Sivakasi, T.N., India", "சிவகாசி", 9.4533, 77.8024, "Asia/Kolkata"),
    ("Rajapalayam, T.N., India", "ராஜபாளையம்", 9.4515, 77.5543, "Asia/Kolkata"),
    ("Srivilliputhur, T.N., India", "ஸ்ரீவில்லிபுத்தூர்", 9.5121, 77.6340, "Asia/Kolkata"),
    ("Aruppukkottai, T.N., India", "அருப்புக்கோட்டை", 9.5096, 78.0968, "Asia/Kolkata"),
    ("Thoothukudi, T.N., India", "தூத்துக்குடி", 8.7642, 78.1348, "Asia/Kolkata"),
    ("Kovilpatti, T.N., India", "கோவில்பட்டி", 9.1715, 77.8696, "Asia/Kolkata"),
    ("Tiruchendur, T.N., India", "திருச்செந்தூர்", 8.4946, 78.1219, "Asia/Kolkata"),
    ("Tirunelveli, T.N., India", "திருநெல்வேலி", 8.7139, 77.7567, "Asia/Kolkata"),
    ("Tenkasi, T.N., India", "தென்காசி", 8.9594, 77.3161, "Asia/Kolkata"),
    ("Sankarankovil, T.N., India", "சங்கரன்கோவில்", 9.1713, 77.5426, "Asia/Kolkata"),
    ("Ambasamudram, T.N., India", "அம்பாசமுத்திரம்", 8.7107, 77.4526, "Asia/Kolkata"),
    ("Nagercoil, T.N., India", "நாகர்கோவில்", 8.1833, 77.4119, "Asia/Kolkata"),
    ("Kanyakumari, T.N., India", "கன்னியாகுமரி", 8.0883, 77.5385, "Asia/Kolkata"),
    ("Marthandam, T.N., India", "மார்த்தாண்டம்", 8.3081, 77.2248, "Asia/Kolkata"),
    ("Ooty (Udhagamandalam), T.N., India", "ஊட்டி", 11.4102, 76.6950, "Asia/Kolkata"),
    ("Coonoor, T.N., India", "குன்னூர்", 11.3530, 76.7959, "Asia/Kolkata"),
    ("Puducherry, India", "புதுச்சேரி", 11.9416, 79.8083, "Asia/Kolkata"),
    ("Karaikal, Puducherry, India", "காரைக்கால்", 10.9254, 79.8380, "Asia/Kolkata"),

    # Other Major Indian Cities
    ("Bengaluru, Karnataka, India", "பெங்களூரு", 12.9716, 77.5946, "Asia/Kolkata"),
    ("Mysuru, Karnataka, India", "மைசூரு", 12.2958, 76.6394, "Asia/Kolkata"),
    ("Mangaluru, Karnataka, India", "மங்களூரு", 12.9141, 74.8560, "Asia/Kolkata"),
    ("Kochi, Kerala, India", "கொச்சி", 9.9312, 76.2673, "Asia/Kolkata"),
    ("Thiruvananthapuram, Kerala, India", "திருவனந்தபுரம்", 8.5241, 76.9366, "Asia/Kolkata"),
    ("Kozhikode, Kerala, India", "கோழிக்கோடு", 11.2588, 75.7804, "Asia/Kolkata"),
    ("Thrissur, Kerala, India", "திருச்சூர்", 10.5276, 76.2144, "Asia/Kolkata"),
    ("Palakkad, Kerala, India", "பாலக்காடு", 10.7867, 76.6548, "Asia/Kolkata"),
    ("Kollam, Kerala, India", "கொல்லம்", 8.8932, 76.6141, "Asia/Kolkata"),
    ("Hyderabad, Telangana, India", "ஹைதராபாத்", 17.3850, 78.4867, "Asia/Kolkata"),
    ("Tirupati, A.P., India", "திருப்பதி", 13.6288, 79.4192, "Asia/Kolkata"),
    ("Vijayawada, A.P., India", "விஜயவாடா", 16.5062, 80.6480, "Asia/Kolkata"),
    ("Visakhapatnam, A.P., India", "விசாகப்பட்டினம்", 17.6868, 83.2185, "Asia/Kolkata"),
    ("Mumbai, Maharashtra, India", "மும்பை", 19.0760, 72.8777, "Asia/Kolkata"),
    ("Pune, Maharashtra, India", "புனே", 18.5204, 73.8567, "Asia/Kolkata"),
    ("New Delhi, India", "புது டெல்லி", 28.6139, 77.2090, "Asia/Kolkata"),
    ("Kolkata, W.B., India", "கொல்கத்தா", 22.5726, 88.3639, "Asia/Kolkata"),
    ("Ahmedabad, Gujarat, India", "அகமதாபாத்", 23.0225, 72.5714, "Asia/Kolkata"),
    ("Jaipur, Rajasthan, India", "ஜெய்ப்பூர்", 26.9124, 75.7873, "Asia/Kolkata"),
    ("Bhubaneswar, Odisha, India", "புவனேஸ்வர்", 20.2961, 85.8245, "Asia/Kolkata"),

    # Major Tamil Diaspora & International Cities
    ("Singapore", "சிங்கப்பூர்", 1.3521, 103.8198, "Asia/Singapore"),
    ("Kuala Lumpur, Malaysia", "கோலாலம்பூர்", 3.1390, 101.6869, "Asia/Kuala_Lumpur"),
    ("Penang, Malaysia", "பினாங்கு", 5.4141, 100.3288, "Asia/Kuala_Lumpur"),
    ("Colombo, Sri Lanka", "கொழும்பு", 6.9271, 79.8612, "Asia/Colombo"),
    ("Jaffna, Sri Lanka", "யாழ்ப்பாணம்", 9.6615, 80.0255, "Asia/Colombo"),
    ("Dubai, UAE", "துபாய்", 25.2048, 55.2708, "Asia/Dubai"),
    ("Abu Dhabi, UAE", "அபுதாபி", 24.4539, 54.3773, "Asia/Dubai"),
    ("Doha, Qatar", "தோஹா", 25.2854, 51.5310, "Asia/Qatar"),
    ("Muscat, Oman", "மஸ்கட்", 23.5880, 58.3829, "Asia/Muscat"),
    ("Riyadh, Saudi Arabia", "ரியாத்", 24.7136, 46.6753, "Asia/Riyadh"),
    ("London, UK", "லண்டன்", 51.5074, -0.1278, "Europe/London"),
    ("Paris, France", "பாரிஸ்", 48.8566, 2.3522, "Europe/Paris"),
    ("Frankfurt, Germany", "பிராங்க்பர்ட்", 50.1109, 8.6821, "Europe/Berlin"),
    ("New York, USA", "நியூயார்க்", 40.7128, -74.0060, "America/New_York"),
    ("San Francisco, USA", "சான் பிரான்சிஸ்கோ", 37.7749, -122.4194, "America/Los_Angeles"),
    ("Los Angeles, USA", "லாஸ் ஏஞ்சல்ஸ்", 34.0522, -118.2437, "America/Los_Angeles"),
    ("Chicago, USA", "சிகாகோ", 41.8781, -87.6298, "America/Chicago"),
    ("Dallas, USA", "டல்லாஸ்", 32.7767, -96.7970, "America/Chicago"),
    ("Seattle, USA", "சியாட்டில்", 47.6062, -122.3321, "America/Los_Angeles"),
    ("Toronto, Canada", "டொராண்டோ", 43.6532, -79.3832, "America/Toronto"),
    ("Sydney, Australia", "சிட்னி", -33.8688, 151.2093, "Australia/Sydney"),
    ("Melbourne, Australia", "மெல்போர்ன்", -37.8136, 144.9631, "Australia/Melbourne"),
    ("Auckland, New Zealand", "ஆக்லாந்து", -36.8485, 174.7633, "Pacific/Auckland"),
]


def resolve_timezone(lat: float, lon: float) -> Optional[str]:
    """Resolve IANA timezone name from geographic coordinates, or None if unresolvable."""
    return _tf.timezone_at(lat=lat, lng=lon)


import threading
import time

_nominatim_lock = threading.Lock()
_nominatim_last_call = 0.0
_nominatim_cache: Dict[str, List[Dict[str, Any]]] = {}


def search_places(
    query: str,
    limit: int = 10,
    allow_online: bool = True,
    nominatim_min_interval: float = 1.1,
) -> List[Dict[str, Any]]:
    """
    Search built-in Tamil Nadu / India / World gazetteer first;
    if fewer than 4 local matches and online fallback is enabled, query OpenStreetMap Nominatim
    with global rate throttling and bounded caching.
    """
    global _nominatim_last_call
    q = query.strip().lower()
    results: List[Dict[str, Any]] = []

    if not q:
        for name, ta, lat, lon, tz in BUILTIN_PLACES[:limit]:
            results.append({
                "name": name,
                "tamil_name": ta,
                "lat": lat,
                "lon": lon,
                "tz": tz,
                "source": "builtin",
            })
        return results

    prefix_hits = []
    sub_hits = []
    for name, ta, lat, lon, tz in BUILTIN_PLACES:
        nl = name.lower()
        if nl.startswith(q) or ta.startswith(q):
            prefix_hits.append({"name": name, "tamil_name": ta, "lat": lat, "lon": lon, "tz": tz, "source": "builtin"})
        elif q in nl or q in ta:
            sub_hits.append({"name": name, "tamil_name": ta, "lat": lat, "lon": lon, "tz": tz, "source": "builtin"})

    results = (prefix_hits + sub_hits)[:limit]

    # Online fallback via OpenStreetMap Nominatim with global throttle & cache
    if allow_online and len(results) < 4 and len(q) >= 3:
        cached = _nominatim_cache.get(q)
        if cached is not None:
            data_items = cached
        else:
            # Respect global Nominatim rate limit (non-blocking drop if busy to avoid pile-ups)
            with _nominatim_lock:
                now = time.monotonic()
                if now - _nominatim_last_call < nominatim_min_interval:
                    return results
                _nominatim_last_call = now

            data_items = []
            try:
                url = (
                    "https://nominatim.openstreetmap.org/search?"
                    + urllib.parse.urlencode({"q": query.strip(), "format": "json", "limit": 6, "addressdetails": 1})
                )
                req = urllib.request.Request(url, headers={"User-Agent": "TamilJadhagamApp/1.0"})
                with urllib.request.urlopen(req, timeout=3.0) as resp:
                    raw_data = json.loads(resp.read().decode("utf-8"))
                for item in raw_data:
                    lat = float(item["lat"])
                    lon = float(item["lon"])
                    addr = item.get("address", {})
                    city = (
                        addr.get("city")
                        or addr.get("town")
                        or addr.get("village")
                        or addr.get("municipality")
                        or item.get("name")
                        or ""
                    )
                    state = addr.get("state", "")
                    country = addr.get("country", "")
                    short_name = ", ".join(p for p in [city, state, country] if p) or item.get("display_name", "")
                    tz = resolve_timezone(lat, lon)
                    if not tz:
                        continue
                    data_items.append({
                        "name": short_name,
                        "tamil_name": "",
                        "lat": round(lat, 5),
                        "lon": round(lon, 5),
                        "tz": tz,
                        "source": "nominatim",
                    })
                with _nominatim_lock:
                    if len(_nominatim_cache) >= 256:
                        _nominatim_cache.pop(next(iter(_nominatim_cache)))
                    _nominatim_cache[q] = data_items
            except Exception:
                return results

        existing_coords = [(round(r["lat"], 2), round(r["lon"], 2)) for r in results]
        for entry in data_items:
            coord = (round(entry["lat"], 2), round(entry["lon"], 2))
            if coord in existing_coords:
                continue
            results.append(entry)
            existing_coords.append(coord)
            if len(results) >= limit:
                break

    return results
