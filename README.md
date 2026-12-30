# EasyJathagam — தமிழ் ஒரு பக்க ஜாதகம் (Single-Page Tamil Jadhagam)

An open-source, high-precision **Thirukanitha Panchangam** single-page Tamil Jadhagam web application using **Swiss Ephemeris 3 (`pyswisseph3`)** with built-in **NASA JPL DE441** ephemeris (`1201–2398 CE`), producing an authentic double-bordered single-page A4 printable horoscope matching traditional South Indian Tamil Jadhagam conventions.

## Features & Astronomical Accuracy
- **Ephemeris**: **Swiss Ephemeris 3 (`pyswisseph3`)** with built-in NASA JPL DE441 planetary ephemeris, thread-safe per-request `Context()`, and exact IERS $\Delta T$ corrections.
- **Fail-Closed Accuracy Guard**: Every Jadhagam runs strict self-checks (DE441 ephemeris flags, astronomical sunrise/sunset validity, Sankranti convergence, timezone resolution, Rasi/Navamsam placement counts, Bhava span, and 120-year Dasa integrity). If accuracy is ever in doubt (e.g., polar day/night without sunrise/sunset or unsupported historical years), calculation halts immediately and prompts the user to contact an administrator or open a bug report (`REPO_ISSUES_URL` env var).
- **Ayanamsas**: **Lahiri / Chitrapaksha (`லகரி`)** (default), **Sabhari / C.G. Rajan (`சபரி`)**, **Krishnamurti (KP)**, **B.V. Raman**, and **True Citra**.
- **Planetary Positions (`திருக்கணித கிரக ஸ்புடம்`)**: Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu (Mean or True Node), Ketu, Lagna, and **Mandi (`மாந்தி / மா`)** (Phaladeepika Dinamana/Ratrimana rule, toggleable), including retrograde `(வ)` markers, Nakshatra, and Pada.
- **Panchangam**: Tamil Solar Date (exact Newton–Raphson Sankranti sunset rule + 60-year Prabhava cycle), Tithi with Paksha, Nitya Yogam, Karanam, Ayanam, Sunrise/Sunset (`பிம்ப மத்தி` or upper limb), Local Sidereal Time (`நட்சத்திர ஹோரை`), and Udayadhi Nazhigai with pre-sunrise Vedic day handling.
- **Charts, Matchmaking & Computations**:
  - Side-by-side equal-sized South Indian **ராசி (Rasi)** & **நவாம்சம் (Navamsam)** 4×4 charts with traditional Lagna corner markings and optional `மா` (Mandi).
  - **பாவக மாற்றம்** (Sripati Bhava Chalit shifts).
  - **ஜனன கால தசை இருப்பு** & **நடப்பு தசா புக்தி முடிவு தேதி** (Vimsottari Dasa + full 120-year 9×9 Bukthi modal).
  - **நியூமராலஜிப்படி பெயரின் கூட்டு எண்** & **நட்சத்திரப்படி பெயரின் முதல் எழுத்து**.
  - **பொருந்தும் நட்சத்திரம்** (South Indian Tamil Thirumana Porutham matchmaking list with gender & Pada-level Rasi precision: Rajju, Vedhai, Yoni, 6–8 Rasi, and Same-Rasi directionality).
  - **Structured Optional Bottom Details** (Address/Village, Occupation, Other Details, Community/Kulam, Kuladeivam, Siblings, Property Details, Contact).
- **Places & Timezones**: Built-in offline gazetteer of Tamil Nadu, India, and international cities, optional OpenStreetMap Nominatim lookup, automatic IANA timezone & historical DST detection via `timezonefinder`, and manual Lat/Lon entry.
- **Single-Page A4 Export & Mobile Sharing**: Double-bordered A4 single-page print (`@media print`), server-side headless Chromium PDF download (`POST /api/pdf`), and 1-tap WhatsApp sharing.
- **Fork-Friendly Configurable Branding**: Rebrand the app name, subtitle, PDF heading, domain, default PDF footer, and PDF filename prefix via environment variables — no code edits needed.

## Running Locally

```bash
pip install -r requirements.txt
uvicorn server:app --host 127.0.0.1 --port 8000
```

## Running with Docker (PC / Raspberry Pi / Cloud Run / VPS)

### Docker Compose (Recommended)
```bash
docker compose up --build
```
Then open `http://localhost:8000` in your browser. To run in the background, use `docker compose up -d --build` (and `docker compose down` to stop).

To customize branding, rate limits, port, or Turnstile keys, copy `.env.example` to `.env` before starting:
```bash
cp .env.example .env
docker compose up -d --build
```

### Plain Docker CLI
```bash
docker build -t tamil-jadhagam .
docker run -p 8000:8080 -e APP_NAME="MyJathagam" -e SITE_DOMAIN="myjathagam.in" tamil-jadhagam
```

## Running Tests & Stress Tests

```bash
python3 test_jadhagam.py
python3 stress_test.py
```

## Configuration, Branding & Anti-Bot Protection
All branding, rate limits, PDF concurrency caps, payload limits, and optional Cloudflare Turnstile checks are configurable via environment variables (see [.env.example](.env.example)):

### Branding (Fork / Self-Hosting)
| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME` | `EasyJathagam` | App name shown in browser title, topbar, WhatsApp share, and PDF metadata |
| `APP_SUBTITLE` | `தமிழ் ஒரு பக்க ஜாதகம் · திருக்கணிதம் · Swiss Ephemeris 3 (DE441)` | Subtitle shown in the header and SEO meta description |
| `PDF_TITLE` | `திருக்கணித ஜாதகம்` | Centered title printed at the top of the A4 preview and exported PDF |
| `SITE_DOMAIN` | *(empty)* | Optional public domain (e.g., `easyjathagam.in`) shown in the default footer & WhatsApp share |
| `PDF_DEFAULT_FOOTER` | *(auto)* | Optional custom default footer (defaults to `<SITE_DOMAIN or APP_NAME> · திருக்கணித கம்ப்யூட்டர் ஜாதகம்`) |
| `PDF_FILENAME_PREFIX` | `jadhagam` | Prefix for downloaded PDF filenames (e.g., `easyjathagam` → `easyjathagam_2000-01-15.pdf`) |

### Security & Anti-Bot Guardrails
| Variable | Default | Purpose |
|---|---|---|
| `RATE_LIMIT_ENABLED` | `true` | Toggle per-IP sliding-window rate limiting |
| `TRUST_PROXY_HEADERS` | `true` | Read `CF-Connecting-IP` / `X-Forwarded-For` behind Cloudflare or Cloud Run |
| `RATE_LIMIT_JADHAGAM_PER_MIN` | `30` | Max chart calculations per minute per IP |
| `RATE_LIMIT_PDF_PER_MIN` / `_PER_HOUR` | `5` / `30` | Max Chromium A4 PDF exports per minute & hour per IP |
| `RATE_LIMIT_PLACES_PER_MIN` | `40` | Max place/timezone lookups per minute per IP |
| `PDF_MAX_CONCURRENT` | `2` | Max simultaneous Chromium renders (prevents OOM on Cloud Run / Raspberry Pi) |
| `MAX_BODY_BYTES` | `8192` | Reject oversized POST payloads (`413 Payload Too Large`) |
| `NOMINATIM_ENABLED` / `NOMINATIM_MIN_INTERVAL_SEC` | `true` / `1.1` | Global OpenStreetMap Nominatim throttle & toggle |
| `TURNSTILE_SITE_KEY` / `TURNSTILE_SECRET_KEY` | *(empty)* | Optional invisible Cloudflare Turnstile bot check on `/api/pdf` |
| `REPO_ISSUES_URL` / `SOURCE_REPO_URL` | *(empty)* | Links shown in Accuracy Guard alerts & AGPL footer |

## License & Attribution
- Licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** — see [LICENSE](LICENSE).
- Astronomical calculations powered by **Swiss Ephemeris** (`pyswisseph`, © Astrodienst AG, AGPL-3.0).
- Optional place geocoding fallback powered by **OpenStreetMap Nominatim** (© OpenStreetMap contributors, ODbL).
- If you host a modified version of this web application publicly, you must provide users access to the corresponding source code under AGPL-3.0.
