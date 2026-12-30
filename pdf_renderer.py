"""
Standalone Single-Page A4 HTML & PDF Renderer for Tamil Jadhagam.
Uses local Tamil fonts (Lohit Tamil / Noto Sans Tamil / FreeSans) and headless
Google Chrome (--print-to-pdf) to guarantee a razor-sharp 1-page A4 PDF.
"""

from __future__ import annotations

import html
import os
import subprocess
import tempfile
from typing import Any, Dict, List

# South Indian 4x4 chart sign mapping:
# Row 0: Meenam(11), Mesham(0), Rishabam(1), Mithunam(2)
# Row 1: Kumbam(10), [CENTER], [CENTER], Katakam(3)
# Row 2: Makaram(9), [CENTER], [CENTER], Simmam(4)
# Row 3: Dhanusu(8), Vrichikam(7), Thulam(6), Kanni(5)


def _esc(val: Any) -> str:
    return html.escape(str(val or ""))


def _render_chart_cell(
    boxes: Dict[int, List[Dict[str, Any]]],
    rasi_idx: int,
    lagna_idx: int,
) -> str:
    items = boxes.get(rasi_idx, [])
    is_lagna = rasi_idx == lagna_idx
    lagna_class = " has-lagna" if is_lagna else ""

    # Format planets neatly in rows (matching traditional South Indian chart layout)
    chips = []
    for item in items:
        short = _esc(item["short"])
        cls = "p-lagna" if item["key"] == "lagna" else "p-graha"
        chips.append(f'<span class="{cls}">{short}</span>')
    inner = '<div class="cell-planets">' + " ".join(chips) + "</div>"
    diag = '<span class="lagna-mark" aria-hidden="true"></span>' if is_lagna else ""
    return f'<td class="chart-cell{lagna_class}">{diag}{inner}</td>'


def _render_south_indian_chart(
    boxes: Dict[int, List[Dict[str, Any]]],
    lagna_idx: int,
    center_title: str,
) -> str:
    c = lambda idx: _render_chart_cell(boxes, idx, lagna_idx)
    return f"""
    <table class="si-chart" cellspacing="0" cellpadding="0">
      <tr>
        {c(11)}{c(0)}{c(1)}{c(2)}
      </tr>
      <tr>
        {c(10)}
        <td colspan="2" rowspan="2" class="chart-center">{_esc(center_title)}</td>
        {c(3)}
      </tr>
      <tr>
        {c(9)}
        {c(4)}
      </tr>
      <tr>
        {c(8)}{c(7)}{c(6)}{c(5)}
      </tr>
    </table>
    """


def render_jadhagam_print_html(
    data: Dict[str, Any],
    *,
    pdf_title: str = "திருக்கணித ஜாதகம்",
    default_footer: str = "",
    app_name: str = "EasyJathagam",
) -> str:
    """Renders a complete standalone A4 single-page HTML document for PDF export."""
    m = data["meta"]
    p = data["panchangam"]
    grahas = data["grahas"]
    charts = data["charts"]

    # Convert string keys if deserialized from JSON
    rasi_boxes = {int(k): v for k, v in charts["rasi"].items()}
    nav_boxes = {int(k): v for k, v in charts["navamsa"].items()}

    # Build Graha Spudam rows (Left: Sun..Jupiter, Right: Venus..Lagna [+ Mandi if included])
    graha_rows_html = []
    for i in range(5):
        lg = grahas[i]
        rg = grahas[i + 5]
        l_retro = '<span class="retro">(வ)</span>' if lg["retro"] else ""
        r_retro = '<span class="retro">(வ)</span>' if rg["retro"] else ""
        graha_rows_html.append(f"""
        <tr>
          <td class="g-name">{_esc(lg["name"])} {l_retro}</td>
          <td class="g-deg">{_esc(lg["dms"])}</td>
          <td class="g-nak">{_esc(lg["nakshatra"])}</td>
          <td class="g-pada">{_esc(lg["pada"])}</td>
          <td class="g-gap"></td>
          <td class="g-name">{_esc(rg["name"])} {r_retro}</td>
          <td class="g-deg">{_esc(rg["dms"])}</td>
          <td class="g-nak">{_esc(rg["nakshatra"])}</td>
          <td class="g-pada">{_esc(rg["pada"])}</td>
        </tr>
        """)
    if len(grahas) > 10:
        mg = grahas[10]
        graha_rows_html.append(f"""
        <tr>
          <td class="g-name"></td><td class="g-deg"></td><td class="g-nak"></td><td class="g-pada"></td>
          <td class="g-gap"></td>
          <td class="g-name">{_esc(mg["name"])}</td>
          <td class="g-deg">{_esc(mg["dms"])}</td>
          <td class="g-nak">{_esc(mg["nakshatra"])}</td>
          <td class="g-pada">{_esc(mg["pada"])}</td>
        </tr>
        """)

    # Gender suffix next to Name if provided
    name_val = m.get("name") or "-"
    if m.get("gender_ta"):
        name_display = f"{_esc(name_val)} ({_esc(m['gender_ta'])})" if m.get("name") else _esc(m["gender_ta"])
    else:
        name_display = _esc(name_val)

    # Matchmaking (பொருந்தும் நட்சத்திரம்) block at bottom
    matchmaking = data.get("matchmaking")
    matchmaking_html = ""
    if matchmaking and matchmaking.get("text"):
        matchmaking_html = (
            '<div class="porutham-box">'
            '<span class="b-label">பொருந்தும் நட்சத்திரம் :</span> '
            f'{_esc(matchmaking["text"])}'
            '</div>'
        )

    # Structured Optional Additional Details strictly at the bottom (never in middle)
    additional_rows = m.get("additional_details") or []
    additional_html = ""
    if additional_rows:
        rows_str = []
        for row in additional_rows:
            rows_str.append(
                f'<tr>'
                f'<td class="add-label">{_esc(row["label"])}</td>'
                f'<td class="add-colon">:</td>'
                f'<td class="add-val">{_esc(row["value"])}</td>'
                f'</tr>'
            )
        additional_html = (
            '<table class="additional-grid">'
            + "".join(rows_str)
            + '</table>'
        )

    resolved_app_name = (app_name or "").strip() or "EasyJathagam"
    resolved_pdf_title = (pdf_title or "").strip() or "திருக்கணித ஜாதகம்"
    resolved_default_footer = (default_footer or "").strip() or f"{resolved_app_name} · திருக்கணித கம்ப்யூட்டர் ஜாதகம்"

    footer_text = (m.get("footer_note") or "").strip() or resolved_default_footer
    footer_lines = [line.strip() for line in footer_text.splitlines() if line.strip()]
    footer_note_html = f'<div class="custom-footer">{"<br/>".join(_esc(l) for l in footer_lines)}</div>'

    rasi_chart_html = _render_south_indian_chart(rasi_boxes, charts["lagna_rasi_idx"], "ராசி")
    nav_chart_html = _render_south_indian_chart(nav_boxes, charts["lagna_navamsa_idx"], "நவாம்சம்")

    # Adaptive 1-page A4 density based on bottom content volume
    extra_weight = len(additional_rows) + (3 if matchmaking_html else 0) + (1 if footer_note_html else 0)
    if extra_weight >= 7:
        sheet_cls = "sheet density-dense"
    elif extra_weight >= 2:
        sheet_cls = "sheet density-compact"
    else:
        sheet_cls = "sheet"

    return f"""<!DOCTYPE html>
<html lang="ta">
<head>
<meta charset="UTF-8" />
<title>{_esc(resolved_app_name)} - {_esc(m.get("name") or p["birth_date"])}</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 7mm 8mm 7mm 8mm;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: "Lohit Tamil", "Noto Sans Tamil", "FreeSans", sans-serif;
    color: #111;
    background: #fff;
    font-size: 9.6pt;
    line-height: 1.4;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .sheet-outer-border {{
    border: 1.8px solid #111;
    padding: 2.5px;
    width: 100%;
  }}
  .sheet {{
    width: 100%;
    min-height: 274mm;
    border: 0.9px solid #111;
    padding: 4mm 6mm 3.5mm 6mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    position: relative;
  }}
  .sheet.density-compact .info-grid td {{
    padding: 1.5px 2px;
    font-size: 9.0pt;
  }}
  .sheet.density-compact .udayadhi-row {{
    font-size: 9.0pt;
    margin-bottom: 3px;
  }}
  .sheet.density-compact .graha-table td {{
    padding: 1.9px 3px;
    font-size: 8.9pt;
  }}
  .sheet.density-compact .chart-cell {{
    height: 56px;
  }}
  .sheet.density-compact .bottom-summary {{
    font-size: 9.0pt;
    line-height: 1.42;
  }}
  .sheet.density-compact .porutham-box {{
    font-size: 8.8pt;
    line-height: 1.38;
  }}
  .sheet.density-dense {{
    padding: 3.5mm 5.5mm 3mm 5.5mm;
  }}
  .sheet.density-dense .sloka-block {{
    margin-bottom: 2px;
  }}
  .sheet.density-dense .sloka-om {{
    font-size: 10.2pt;
  }}
  .sheet.density-dense .sloka-line {{
    font-size: 8.8pt;
    line-height: 1.28;
  }}
  .sheet.density-dense .info-grid {{
    margin-top: 2px;
    margin-bottom: 2px;
  }}
  .sheet.density-dense .info-grid td {{
    padding: 1.0px 2px;
    font-size: 8.4pt;
    line-height: 1.28;
  }}
  .sheet.density-dense .udayadhi-row {{
    font-size: 8.4pt;
    margin-bottom: 2px;
  }}
  .sheet.density-dense .section-title {{
    font-size: 9.6pt;
    margin: 1px 0 3px 0;
  }}
  .sheet.density-dense .graha-table {{
    margin-bottom: 3px;
  }}
  .sheet.density-dense .graha-table th {{
    font-size: 8.4pt;
    padding: 2.2px 3px;
  }}
  .sheet.density-dense .graha-table td {{
    padding: 1.2px 3px;
    font-size: 8.3pt;
    line-height: 1.26;
  }}
  .sheet.density-dense .charts-wrap {{
    margin: 3px 0 4px 0;
  }}
  .sheet.density-dense .chart-cell {{
    height: 49px;
    padding: 3px 4px;
  }}
  .sheet.density-dense .cell-planets {{
    font-size: 8.5pt;
    line-height: 1.28;
  }}
  .sheet.density-dense .chart-center {{
    font-size: 11.2pt;
  }}
  .sheet.density-dense .bottom-summary {{
    margin-top: 2px;
    font-size: 8.4pt;
    line-height: 1.34;
  }}
  .sheet.density-dense .porutham-box {{
    margin-top: 3px;
    padding-top: 3px;
    font-size: 8.2pt;
    line-height: 1.32;
  }}
  .sheet.density-dense .additional-grid {{
    margin-top: 3px;
    padding-top: 3px;
  }}
  .sheet.density-dense .additional-grid td {{
    padding: 0.9px 2px;
    font-size: 8.3pt;
    line-height: 1.28;
  }}
  .sheet.density-dense .subham {{
    margin-top: 3px;
    padding-bottom: 2px;
    font-size: 9pt;
  }}
  .top-date {{
    position: absolute;
    top: 4mm;
    right: 6mm;
    font-size: 8.8pt;
    color: #333;
  }}
  .sloka-block {{
    text-align: center;
    margin-bottom: 4px;
    padding-top: 1px;
  }}
  .sloka-om {{
    font-size: 11pt;
    font-weight: 700;
    margin-bottom: 1px;
  }}
  .sloka-line {{
    font-size: 9.4pt;
    font-weight: 600;
    line-height: 1.35;
  }}
  .info-grid {{
    width: 100%;
    border-collapse: collapse;
    margin-top: 4px;
    margin-bottom: 4px;
  }}
  .info-grid td {{
    padding: 2.0px 2px;
    vertical-align: top;
    font-size: 9.3pt;
  }}
  .info-label {{
    width: 18%;
    font-weight: 600;
    white-space: nowrap;
  }}
  .info-colon {{
    width: 1.5%;
    text-align: center;
  }}
  .info-val {{
    width: 30.5%;
  }}
  .info-label-r {{
    width: 18%;
    font-weight: 600;
    white-space: nowrap;
    padding-left: 8px !important;
  }}
  .info-val-r {{
    width: 30.5%;
  }}
  .udayadhi-row {{
    font-size: 9.3pt;
    margin-top: 1px;
    margin-bottom: 5px;
  }}
  .udayadhi-row .u-label {{
    display: inline-block;
    width: 18%;
    font-weight: 600;
    white-space: nowrap;
  }}
  .section-title {{
    text-align: center;
    font-size: 10.4pt;
    font-weight: 700;
    margin: 2px 0 4px 0;
  }}
  .graha-table {{
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 6px;
  }}
  .graha-table th {{
    font-size: 9.2pt;
    font-weight: 700;
    text-align: left;
    padding: 3.2px 3px;
    border-top: 1.2px solid #111;
    border-bottom: 1.2px solid #111;
  }}
  .graha-table th.center, .graha-table td.g-pada {{
    text-align: center;
  }}
  .graha-table td {{
    font-size: 9.2pt;
    padding: 2.3px 3px;
    vertical-align: middle;
  }}
  .g-name {{ width: 14.5%; white-space: nowrap; }}
  .g-deg {{ width: 13.5%; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .g-nak {{ width: 14%; white-space: nowrap; }}
  .g-pada {{ width: 5.5%; }}
  .g-gap {{ width: 5%; border: none !important; }}
  .retro {{ font-size: 8.3pt; font-weight: 700; margin-left: 2px; }}

  /* Equal-size South Indian Rasi & Navamsam Charts */
  .charts-wrap {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    align-items: stretch;
    gap: 14px;
    margin: 6px 0 7px 0;
  }}
  .chart-box {{
    display: flex;
    width: 100%;
  }}
  .si-chart {{
    width: 100%;
    height: 100%;
    table-layout: fixed;
    border-collapse: collapse;
    border: 1.5px solid #111;
  }}
  .chart-cell {{
    width: 25%;
    height: 62px;
    border: 1.1px solid #111;
    vertical-align: top;
    padding: 4px 5px;
    position: relative;
  }}
  .chart-center {{
    border: 1.1px solid #111;
    text-align: center;
    vertical-align: middle;
    font-size: 12.5pt;
    font-weight: 700;
  }}
  .cell-planets {{
    font-size: 9.4pt;
    font-weight: 600;
    line-height: 1.4;
    word-spacing: 3px;
  }}
  .p-lagna {{
    font-weight: 700;
  }}
  .lagna-mark {{
    position: absolute;
    top: 0;
    left: 0;
    width: 17px;
    height: 17px;
    background: linear-gradient(
      to top left,
      transparent calc(50% - 1.5px),
      #111 calc(50% - 1.5px),
      #111 calc(50% - 0.4px),
      transparent calc(50% - 0.4px),
      transparent calc(50% + 1.5px),
      #111 calc(50% + 1.5px),
      #111 calc(50% + 2.6px),
      transparent calc(50% + 2.6px)
    );
  }}
  .chart-cell.has-lagna .cell-planets {{
    padding-top: 3px;
    padding-left: 6px;
  }}

  .bottom-summary {{
    margin-top: 3px;
    font-size: 9.3pt;
    line-height: 1.52;
  }}
  .bottom-summary .b-row {{
    margin-bottom: 1.5px;
  }}
  .b-label {{
    font-weight: 700;
  }}
  .porutham-box {{
    margin-top: 5px;
    padding-top: 4px;
    border-top: 1px solid #333;
    font-size: 9.1pt;
    line-height: 1.44;
  }}
  .additional-grid {{
    width: 100%;
    border-collapse: collapse;
    margin-top: 5px;
    padding-top: 4px;
    border-top: 1px solid #333;
  }}
  .additional-grid td {{
    padding: 1.5px 2px;
    vertical-align: top;
    font-size: 9.0pt;
    line-height: 1.38;
  }}
  .add-label {{
    width: 22%;
    font-weight: 700;
    white-space: nowrap;
  }}
  .add-colon {{
    width: 2%;
    text-align: center;
    font-weight: 700;
  }}
  .add-val {{
    width: 76%;
  }}
  .custom-footer {{
    text-align: center;
    font-size: 8.4pt;
    margin-top: 5px;
    padding-top: 4px;
    border-top: 1px solid #111;
    line-height: 1.34;
    color: #222;
  }}
  .sheet-title {{
    font-size: 13.5pt;
    font-weight: 700;
    letter-spacing: 0.03em;
    line-height: 1.25;
    padding-bottom: 3px;
    margin-bottom: 4px;
    border-bottom: 1.1px solid #222;
  }}
  .sheet.density-dense .sheet-title {{
    font-size: 12pt;
    padding-bottom: 2px;
    margin-bottom: 2px;
  }}
</style>
</head>
<body>
  <div class="sheet-outer-border">
  <div class="{sheet_cls}">
    <div class="top-date">{_esc(m["generated_date"])}</div>

    <div class="sloka-block">
      <div class="sheet-title">{_esc(resolved_pdf_title)}</div>
      <div class="sloka-line">ஜெனனீ ஜென்ம சௌக்கியானாம் வர்தனீ குல சம்பதாம்</div>
      <div class="sloka-line">பதவீ பூர்வ புண்யானாம் லிக்யதே ஜென்ம பத்ரிகா</div>
    </div>

    <table class="info-grid">
      <tr>
        <td class="info-label">பெயர்</td><td class="info-colon">:</td><td class="info-val"><strong>{name_display}</strong></td>
        <td class="info-label-r">பிறந்த ஊர்</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["place"])}</td>
      </tr>
      <tr>
        <td class="info-label">தந்தை பெயர்</td><td class="info-colon">:</td><td class="info-val">{_esc(m.get("father_name") or "-")}</td>
        <td class="info-label-r">அட்சாம்சம்</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["latitude"])}</td>
      </tr>
      <tr>
        <td class="info-label">தாயார் பெயர்</td><td class="info-colon">:</td><td class="info-val">{_esc(m.get("mother_name") or "-")}</td>
        <td class="info-label-r">தீர்க்காம்சம்</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["longitude"])}</td>
      </tr>
      <tr>
        <td class="info-label">பிறந்த தேதி</td><td class="info-colon">:</td><td class="info-val">{_esc(p["birth_date"])}</td>
        <td class="info-label-r">ஜன்ம நட்சத்திரம்</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["janma_nakshatra"])}</td>
      </tr>
      <tr>
        <td class="info-label">தமிழ் தேதி</td><td class="info-colon">:</td><td class="info-val">{_esc(p["tamil_date"])}</td>
        <td class="info-label-r">ஜன்ம ராசி</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["janma_rasi"])}</td>
      </tr>
      <tr>
        <td class="info-label">பிறந்த நேரம்</td><td class="info-colon">:</td><td class="info-val">{_esc(p["birth_time"])}</td>
        <td class="info-label-r">ஜன்ம லக்னம்</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["janma_lagnam"])}</td>
      </tr>
      <tr>
        <td class="info-label">நட்சத்திர ஹோரை</td><td class="info-colon">:</td><td class="info-val">{_esc(p["nakshatra_horai"])}</td>
        <td class="info-label-r">திதி</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["tithi"])}</td>
      </tr>
      <tr>
        <td class="info-label">அயனாம்சம்</td><td class="info-colon">:</td><td class="info-val">{_esc(p["ayanamsa"])}</td>
        <td class="info-label-r">யோகம்</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["yogam"])}</td>
      </tr>
      <tr>
        <td class="info-label">சூரிய உதயம்</td><td class="info-colon">:</td><td class="info-val">{_esc(p["sunrise"])}</td>
        <td class="info-label-r">கரணம்</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["karanam"])}</td>
      </tr>
      <tr>
        <td class="info-label">சூரிய அஸ்தமனம்</td><td class="info-colon">:</td><td class="info-val">{_esc(p["sunset"])}</td>
        <td class="info-label-r">அயனம்</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["ayanam"])}</td>
      </tr>
      <tr>
        <td class="info-label">நேர திருத்தம்</td><td class="info-colon">:</td><td class="info-val">{_esc(p["time_correction"])}</td>
        <td class="info-label-r">நேர மண்டலம்</td><td class="info-colon">:</td><td class="info-val-r">{_esc(p["timezone"])}</td>
      </tr>
    </table>

    <div class="udayadhi-row">
      <span class="u-label">உதயாதி நாழிகை</span> : &nbsp;{_esc(p["udayadhi_nazhigai"])}
    </div>

    <div class="section-title">திருக்கணித கிரக ஸ்புடம் (நிராயனம்)</div>
    <table class="graha-table">
      <thead>
        <tr>
          <th class="g-name">கிரகம்</th>
          <th class="g-deg">பாகை</th>
          <th class="g-nak">நட்சத்திரம்</th>
          <th class="g-pada center">பாதம்</th>
          <th class="g-gap" style="border:none"></th>
          <th class="g-name">கிரகம்</th>
          <th class="g-deg">பாகை</th>
          <th class="g-nak">நட்சத்திரம்</th>
          <th class="g-pada center">பாதம்</th>
        </tr>
      </thead>
      <tbody>
        {"".join(graha_rows_html)}
      </tbody>
    </table>

    <div class="charts-wrap">
      <div class="chart-box">{rasi_chart_html}</div>
      <div class="chart-box">{nav_chart_html}</div>
    </div>

    <div class="bottom-summary">
      <div class="b-row"><span class="b-label">பாவக மாற்றம் :</span> {_esc(data["bhava_shift_text"])}</div>
      <div class="b-row"><span class="b-label">ஜனன கால தசை இருப்பு :</span> {_esc(data["dasa"]["balance"]["text"])}</div>
      <div class="b-row"><span class="b-label">நடப்பு தசா புக்தி முடிவு தேதி :</span> {_esc(data["dasa"]["current"]["text"])}</div>
      <div class="b-row"><span class="b-label">நியூமராலஜிப்படி பெயரின் கூட்டு எண் :</span> {_esc(data["numerology"]["text"])}</div>
      <div class="b-row"><span class="b-label">நட்சத்திரப்படி பெயரின் முதல் எழுத்து :</span> {_esc(data["naming_letters"])}</div>
    </div>

    {matchmaking_html}
    {additional_html}

    {footer_note_html}
  </div>
  </div>
</body>
</html>
"""


def _find_chrome_binary() -> str:
    import shutil
    for candidate in ("google-chrome", "chromium", "chromium-browser"):
        path = shutil.which(candidate)
        if path:
            return path
    raise RuntimeError("No Chromium/Google Chrome binary found for PDF export.")


def generate_pdf_bytes(
    data: Dict[str, Any],
    *,
    pdf_title: str = "திருக்கணித ஜாதகம்",
    default_footer: str = "",
    app_name: str = "EasyJathagam",
) -> bytes:
    """Renders the single-page Jadhagam HTML to PDF via headless Chrome/Chromium."""
    chrome_bin = _find_chrome_binary()
    html_str = render_jadhagam_print_html(
        data,
        pdf_title=pdf_title,
        default_footer=default_footer,
        app_name=app_name,
    )
    with tempfile.TemporaryDirectory() as tmpdir:
        html_path = os.path.join(tmpdir, "jadhagam.html")
        pdf_path = os.path.join(tmpdir, "jadhagam.pdf")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_str)

        cmd = [
            chrome_bin,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            f"file://{html_path}",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
        if proc.returncode != 0 or not os.path.exists(pdf_path):
            raise RuntimeError(f"PDF generation failed: {proc.stderr}")

        with open(pdf_path, "rb") as f:
            return f.read()
