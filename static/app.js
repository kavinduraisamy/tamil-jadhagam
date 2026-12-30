(() => {
  const form = document.getElementById('jadhagam-form');

  // Custom Day/Month/Year date controls (no stuck browser calendar popups)
  const birthDayEl = document.getElementById('birth-day');
  const birthMonthEl = document.getElementById('birth-month');
  const birthYearEl = document.getElementById('birth-year');
  const birthDateEl = document.getElementById('birth-date');

  const refDayEl = document.getElementById('ref-day');
  const refMonthEl = document.getElementById('ref-month');
  const refYearEl = document.getElementById('ref-year');
  const refDateInputEl = document.getElementById('ref-date-input');
  const btnRefToday = document.getElementById('btn-ref-today');

  const birthTimeEl = document.getElementById('birth-time');
  const placeInputEl = document.getElementById('place-input');
  const placeDropdownEl = document.getElementById('place-dropdown');
  const coordsSummaryEl = document.getElementById('coords-summary');
  const toggleCoordsBtn = document.getElementById('toggle-coords');
  const manualCoordsBox = document.getElementById('manual-coords-box');
  const latInputEl = document.getElementById('lat-input');
  const lonInputEl = document.getElementById('lon-input');
  const tzInputEl = document.getElementById('tz-input');

  const nameInputEl = document.getElementById('name-input');
  const genderRadios = Array.from(document.querySelectorAll('input[name="gender"]'));
  const fatherInputEl = document.getElementById('father-input');
  const motherInputEl = document.getElementById('mother-input');

  // Separate optional bottom additional details inputs
  const DETAIL_INPUTS = [
    { key: 'address', label: 'முகவரி / ஊர்', el: document.getElementById('detail-address') },
    { key: 'occupation', label: 'வேலை / தொழில்', el: document.getElementById('detail-occupation') },
    { key: 'other_details', label: 'இதர விபரம்', el: document.getElementById('detail-other') },
    { key: 'community', label: 'இனம் / குலம்', el: document.getElementById('detail-community') },
    { key: 'kuladeivam', label: 'குலதெய்வம்', el: document.getElementById('detail-kuladeivam') },
    { key: 'siblings', label: 'உடன்பிறந்தோர்', el: document.getElementById('detail-siblings') },
    { key: 'property_details', label: 'சொத்து விபரம்', el: document.getElementById('detail-property') },
    { key: 'contact', label: 'தொடர்புக்கு', el: document.getElementById('detail-contact') },
  ];

  const footerNoteInputEl = document.getElementById('footer-note-input');
  const ayanamsaSelectEl = document.getElementById('ayanamsa-select');
  const nodeSelectEl = document.getElementById('node-select');
  const sunriseSelectEl = document.getElementById('sunrise-select');
  const includeMandiEl = document.getElementById('include-mandi');

  const btnGenerate = document.getElementById('btn-generate');
  const btnSample = document.getElementById('btn-sample');
  const btnPrint = document.getElementById('btn-print');
  const btnPdf = document.getElementById('btn-pdf');
  const btnDasaModal = document.getElementById('btn-dasa-modal');
  const btnCloseDasa = document.getElementById('btn-close-dasa');
  const dasaModal = document.getElementById('dasa-modal');
  const dasaModalBody = document.getElementById('dasa-modal-body');
  const statusBanner = document.getElementById('status-banner');

  const accuracyAlertBox = document.getElementById('accuracy-alert-box');
  const accuracyAlertTa = document.getElementById('accuracy-alert-ta');
  const accuracyAlertEn = document.getElementById('accuracy-alert-en');
  const accuracyAlertReason = document.getElementById('accuracy-alert-reason');
  const accuracyBugLink = document.getElementById('accuracy-bug-link');
  const jadhagamSheetEl = document.getElementById('jadhagam-sheet');
  const sheetScaleOuter = document.getElementById('sheet-scale-outer');
  const previewToolbar = document.getElementById('preview-toolbar');
  const previewColumn = document.querySelector('.preview-column');
  const btnZoomToggle = document.getElementById('btn-zoom-toggle');
  const btnWhatsapp = document.getElementById('btn-whatsapp');
  const btnWhatsappMobile = document.getElementById('btn-whatsapp-mobile');
  const btnPdfMobile = document.getElementById('btn-pdf-mobile');
  const btnDasaMobile = document.getElementById('btn-dasa-mobile');

  let lastData = null;
  let searchTimer = null;
  let autoCalcTimer = null;
  let calcSeq = 0;
  let isSheetZoomed = false;

  // Dynamic branding loaded synchronously from server-rendered data attributes (+ synced via /api/config)
  const _ds = document.body.dataset || {};
  const brandConfig = {
    appName: (_ds.appName && !_ds.appName.includes('{{')) ? _ds.appName : 'EasyJathagam',
    appSubtitle: (_ds.appSubtitle && !_ds.appSubtitle.includes('{{'))
      ? _ds.appSubtitle
      : 'தமிழ் ஒரு பக்க ஜாதகம் · திருக்கணிதம் · Swiss Ephemeris 3 (DE441)',
    pdfTitle: (_ds.pdfTitle && !_ds.pdfTitle.includes('{{')) ? _ds.pdfTitle : 'திருக்கணித ஜாதகம்',
    siteDomain: (_ds.siteDomain && !_ds.siteDomain.includes('{{')) ? _ds.siteDomain : '',
    pdfDefaultFooter: (_ds.pdfDefaultFooter && !_ds.pdfDefaultFooter.includes('{{'))
      ? _ds.pdfDefaultFooter
      : 'EasyJathagam · திருக்கணித கம்ப்யூட்டர் ஜாதகம்',
    pdfFilenamePrefix: (_ds.pdfFilenamePrefix && !_ds.pdfFilenamePrefix.includes('{{'))
      ? _ds.pdfFilenamePrefix
      : 'jadhagam',
    repoIssuesUrl: '',
    sourceRepoUrl: '',
  };

  async function loadAppConfig() {
    try {
      const resp = await fetch('/api/config');
      if (!resp.ok) return;
      const cfg = await resp.json();
      if (cfg.app_name) brandConfig.appName = cfg.app_name;
      if (cfg.app_subtitle) brandConfig.appSubtitle = cfg.app_subtitle;
      if (cfg.pdf_title) brandConfig.pdfTitle = cfg.pdf_title;
      if (typeof cfg.site_domain === 'string') brandConfig.siteDomain = cfg.site_domain;
      if (cfg.pdf_default_footer) brandConfig.pdfDefaultFooter = cfg.pdf_default_footer;
      if (cfg.pdf_filename_prefix) brandConfig.pdfFilenamePrefix = cfg.pdf_filename_prefix;
      if (typeof cfg.repo_issues_url === 'string') brandConfig.repoIssuesUrl = cfg.repo_issues_url;
      if (typeof cfg.source_repo_url === 'string') brandConfig.sourceRepoUrl = cfg.source_repo_url;

      const sheetTitleEl = document.getElementById('out-sheet-title');
      if (sheetTitleEl) sheetTitleEl.textContent = brandConfig.pdfTitle;
      if (footerNoteInputEl && !footerNoteInputEl.value.trim()) {
        footerNoteInputEl.placeholder = `உதா: ${brandConfig.pdfDefaultFooter}`;
        renderFooterDom('');
      }
    } catch (_) {
      // Fall back silently to server-injected data attributes
    }
  }

  // User's local calendar date
  const _now = new Date();
  const todayIso = `${_now.getFullYear()}-${String(_now.getMonth() + 1).padStart(2, '0')}-${String(_now.getDate()).padStart(2, '0')}`;

  function daysInMonth(year, month) {
    const y = Number.isInteger(year) && year >= 1201 && year <= 2398 ? year : 2000;
    const m = Math.min(12, Math.max(1, month || 1));
    return new Date(y, m, 0).getDate();
  }

  function populateDaySelect(dayEl, maxDays, selectedDay) {
    const clamped = Math.min(maxDays, Math.max(1, selectedDay || 1));
    const currentCount = dayEl.options.length;
    if (currentCount !== maxDays) {
      dayEl.innerHTML = '';
      for (let d = 1; d <= maxDays; d++) {
        const opt = document.createElement('option');
        opt.value = String(d).padStart(2, '0');
        opt.textContent = String(d).padStart(2, '0');
        dayEl.appendChild(opt);
      }
    }
    dayEl.value = String(clamped).padStart(2, '0');
  }

  function setDatePartsFromIso(dayEl, monthEl, yearEl, hiddenEl, isoStr) {
    const parts = String(isoStr || '').split('-');
    if (parts.length !== 3) return;
    const y = parseInt(parts[0], 10);
    const m = parseInt(parts[1], 10);
    const d = parseInt(parts[2], 10);
    if (isNaN(y) || isNaN(m) || isNaN(d)) return;
    yearEl.value = String(y);
    monthEl.value = String(m).padStart(2, '0');
    populateDaySelect(dayEl, daysInMonth(y, m), d);
    hiddenEl.value = `${String(y).padStart(4, '0')}-${monthEl.value}-${dayEl.value}`;
  }

  function syncDateParts(dayEl, monthEl, yearEl, hiddenEl) {
    const rawYear = yearEl.value.trim();
    const y = parseInt(rawYear, 10);
    const m = parseInt(monthEl.value, 10) || 1;
    const curD = parseInt(dayEl.value, 10) || 1;
    const maxD = daysInMonth(y, m);
    populateDaySelect(dayEl, maxD, curD);
    if (/^\d{4}$/.test(rawYear) && y >= 1201 && y <= 2398) {
      hiddenEl.value = `${rawYear}-${monthEl.value}-${dayEl.value}`;
      return true;
    }
    return false;
  }

  function wireDateParts(dayEl, monthEl, yearEl, hiddenEl, initialIso) {
    setDatePartsFromIso(dayEl, monthEl, yearEl, hiddenEl, initialIso);
    dayEl.addEventListener('change', () => {
      if (syncDateParts(dayEl, monthEl, yearEl, hiddenEl)) scheduleAutoCalc(0);
    });
    monthEl.addEventListener('change', () => {
      if (syncDateParts(dayEl, monthEl, yearEl, hiddenEl)) scheduleAutoCalc(0);
    });
    yearEl.addEventListener('input', () => {
      if (syncDateParts(dayEl, monthEl, yearEl, hiddenEl)) scheduleAutoCalc(240);
    });
    yearEl.addEventListener('change', () => {
      if (syncDateParts(dayEl, monthEl, yearEl, hiddenEl)) scheduleAutoCalc(0);
    });
  }

  wireDateParts(birthDayEl, birthMonthEl, birthYearEl, birthDateEl, '2000-01-15');
  wireDateParts(refDayEl, refMonthEl, refYearEl, refDateInputEl, todayIso);

  if (btnRefToday) {
    btnRefToday.addEventListener('click', () => {
      setDatePartsFromIso(refDayEl, refMonthEl, refYearEl, refDateInputEl, todayIso);
      scheduleAutoCalc(0);
    });
  }

  function getSelectedGender() {
    const checked = genderRadios.find((r) => r.checked);
    return checked ? checked.value : '';
  }

  function setSelectedGender(val) {
    genderRadios.forEach((r) => {
      r.checked = r.value === val;
    });
  }

  function setStatus(msg, type = '') {
    if (!msg) {
      statusBanner.className = 'status-banner';
      statusBanner.textContent = '';
      return;
    }
    statusBanner.className = `status-banner ${type}`;
    statusBanner.textContent = msg;
  }

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function updateCoordsSummary() {
    const lat = parseFloat(latInputEl.value);
    const lon = parseFloat(lonInputEl.value);
    const tz = tzInputEl.value.trim() || 'Auto';
    if (!isNaN(lat) && !isNaN(lon)) {
      const latStr = `${Math.abs(lat).toFixed(4)}° ${lat >= 0 ? 'N' : 'S'}`;
      const lonStr = `${Math.abs(lon).toFixed(4)}° ${lon >= 0 ? 'E' : 'W'}`;
      coordsSummaryEl.innerHTML = `<strong>${latStr}, ${lonStr}</strong> · ${escapeHtml(tz)}`;
    }
  }

  function getAdditionalRowsFromForm() {
    return DETAIL_INPUTS
      .map((item) => ({
        key: item.key,
        label: item.label,
        value: item.el ? item.el.value.trim() : '',
      }))
      .filter((row) => row.value.length > 0);
  }

  function buildPayload() {
    let timeVal = birthTimeEl.value.trim();
    if (timeVal.length === 5) timeVal += ':00';
    const payload = {
      birth_date: birthDateEl.value,
      birth_time: timeVal,
      lat: parseFloat(latInputEl.value),
      lon: parseFloat(lonInputEl.value),
      place_name: placeInputEl.value.trim(),
      tz_name: tzInputEl.value.trim() || null,
      ayanamsa: ayanamsaSelectEl.value,
      node_type: nodeSelectEl.value,
      sunrise_mode: sunriseSelectEl.value,
      include_mandi: includeMandiEl.checked,
      ref_date: refDateInputEl.value || null,
      name: nameInputEl.value.trim(),
      gender: getSelectedGender(),
      father_name: fatherInputEl.value.trim(),
      mother_name: motherInputEl.value.trim(),
      footer_note: footerNoteInputEl.value.trim(),
    };
    DETAIL_INPUTS.forEach((item) => {
      payload[item.key] = item.el ? item.el.value.trim() : '';
    });
    return payload;
  }

  function applySheetDensity(additionalCount, hasPorutham, hasFooter) {
    const sheetInner = document.querySelector('#jadhagam-sheet .sheet-inner');
    if (!sheetInner) return;
    const extraWeight = additionalCount + (hasPorutham ? 3 : 0) + (hasFooter ? 1 : 0);
    sheetInner.classList.remove('density-compact', 'density-dense');
    if (extraWeight >= 7) {
      sheetInner.classList.add('density-dense');
    } else if (extraWeight >= 2) {
      sheetInner.classList.add('density-compact');
    }
  }

  function renderAdditionalDetailsDom(rows) {
    const grid = document.getElementById('out-additional-grid');
    const tbody = document.getElementById('out-additional-tbody');
    if (!grid || !tbody) return;
    if (rows && rows.length > 0) {
      tbody.innerHTML = rows
        .map(
          (row) => `
          <tr>
            <td class="add-label">${escapeHtml(row.label)}</td>
            <td class="add-colon">:</td>
            <td class="add-val">${escapeHtml(row.value)}</td>
          </tr>
        `
        )
        .join('');
      grid.style.display = 'table';
    } else {
      tbody.innerHTML = '';
      grid.style.display = 'none';
    }
  }

  function renderFooterDom(footerText) {
    const footOut = document.getElementById('out-footer-note');
    if (!footOut) return false;
    const effective = (footerText || '').trim() || brandConfig.pdfDefaultFooter;
    footOut.innerHTML = effective
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean)
      .map(escapeHtml)
      .join('<br/>');
    footOut.style.display = 'block';
    return true;
  }

  // Instant 0ms live preview update for pure text/display fields (zero extra API calls)
  function syncDisplayFieldsLive() {
    if (!lastData) return;
    const nameVal = nameInputEl.value.trim();
    const gender = getSelectedGender();
    const genderTa = gender === 'male' ? 'ஆண்' : gender === 'female' ? 'பெண்' : '';
    const nameDisplay = nameVal
      ? (genderTa ? `${nameVal} (${genderTa})` : nameVal)
      : (genderTa || '-');

    document.getElementById('out-name').textContent = nameDisplay;
    document.getElementById('out-father').textContent = fatherInputEl.value.trim() || '-';
    document.getElementById('out-mother').textContent = motherInputEl.value.trim() || '-';

    const rows = getAdditionalRowsFromForm();
    renderAdditionalDetailsDom(rows);
    const hasFooter = renderFooterDom(footerNoteInputEl.value.trim());
    const hasPorutham = Boolean(lastData.matchmaking && lastData.matchmaking.text);

    lastData.meta.name = nameVal;
    lastData.meta.father_name = fatherInputEl.value.trim();
    lastData.meta.mother_name = motherInputEl.value.trim();
    lastData.meta.footer_note = footerNoteInputEl.value.trim();
    lastData.meta.additional_details = rows;

    applySheetDensity(rows.length, hasPorutham, hasFooter);
    requestAnimationFrame(updateSheetScale);
  }

  function renderSouthIndianChart(boxes, lagnaIdx, title) {
    const cell = (rasiIdx) => {
      const items = boxes[String(rasiIdx)] || boxes[rasiIdx] || [];
      const isLagna = rasiIdx === lagnaIdx;
      const chips = items
        .map((it) => {
          const cls = it.key === 'lagna' ? 'p-lagna' : 'p-graha';
          return `<span class="${cls}">${escapeHtml(it.short)}</span>`;
        })
        .join('');
      const diag = isLagna ? '<span class="lagna-mark" aria-hidden="true"></span>' : '';
      return `<td class="chart-cell${isLagna ? ' has-lagna' : ''}">${diag}<div class="cell-planets">${chips}</div></td>`;
    };

    return `
      <table class="si-chart" cellspacing="0" cellpadding="0">
        <tr>
          ${cell(11)}${cell(0)}${cell(1)}${cell(2)}
        </tr>
        <tr>
          ${cell(10)}
          <td colspan="2" rowspan="2" class="chart-center">${escapeHtml(title)}</td>
          ${cell(3)}
        </tr>
        <tr>
          ${cell(9)}
          ${cell(4)}
        </tr>
        <tr>
          ${cell(8)}${cell(7)}${cell(6)}${cell(5)}
        </tr>
      </table>
    `;
  }

  function renderJadhagam(data) {
    lastData = data;
    const m = data.meta;
    const p = data.panchangam;

    const nameDisplay = m.name
      ? (m.gender_ta ? `${m.name} (${m.gender_ta})` : m.name)
      : (m.gender_ta || '-');

    document.getElementById('out-gen-date').textContent = m.generated_date;
    document.getElementById('out-name').textContent = nameDisplay;
    document.getElementById('out-father').textContent = m.father_name || '-';
    document.getElementById('out-mother').textContent = m.mother_name || '-';
    document.getElementById('out-place').textContent = p.place;
    document.getElementById('out-lat').textContent = p.latitude;
    document.getElementById('out-lon').textContent = p.longitude;
    document.getElementById('out-bdate').textContent = p.birth_date;
    document.getElementById('out-tdate').textContent = p.tamil_date;
    document.getElementById('out-btime').textContent = p.birth_time;
    document.getElementById('out-lst').textContent = p.nakshatra_horai;
    document.getElementById('out-ayanamsa').textContent = p.ayanamsa;
    document.getElementById('out-sunrise').textContent = p.sunrise;
    document.getElementById('out-sunset').textContent = p.sunset;
    document.getElementById('out-timecorr').textContent = p.time_correction;
    document.getElementById('out-udayadhi').textContent = p.udayadhi_nazhigai;

    document.getElementById('out-nak').textContent = p.janma_nakshatra;
    document.getElementById('out-rasi').textContent = p.janma_rasi;
    document.getElementById('out-lagna').textContent = p.janma_lagnam;
    document.getElementById('out-tithi').textContent = p.tithi;
    document.getElementById('out-yogam').textContent = p.yogam;
    document.getElementById('out-karanam').textContent = p.karanam;
    document.getElementById('out-ayanam').textContent = p.ayanam;
    document.getElementById('out-tz').textContent = p.timezone;

    // Graha Spudam 5x2 table (+ optional Mandi row)
    const tbody = document.getElementById('out-graha-tbody');
    const grahas = data.grahas;
    let rowsHtml = '';
    for (let i = 0; i < 5; i++) {
      const lg = grahas[i];
      const rg = grahas[i + 5];
      const lRetro = lg.retro ? '<span class="retro-tag">(வ)</span>' : '';
      const rRetro = rg.retro ? '<span class="retro-tag">(வ)</span>' : '';
      rowsHtml += `
        <tr>
          <td class="g-name">${escapeHtml(lg.name)} ${lRetro}</td>
          <td class="g-deg">${escapeHtml(lg.dms)}</td>
          <td class="g-nak">${escapeHtml(lg.nakshatra)}</td>
          <td class="g-pada">${escapeHtml(lg.pada)}</td>
          <td class="g-gap"></td>
          <td class="g-name">${escapeHtml(rg.name)} ${rRetro}</td>
          <td class="g-deg">${escapeHtml(rg.dms)}</td>
          <td class="g-nak">${escapeHtml(rg.nakshatra)}</td>
          <td class="g-pada">${escapeHtml(rg.pada)}</td>
        </tr>
      `;
    }
    if (grahas.length > 10) {
      const mg = grahas[10];
      rowsHtml += `
        <tr>
          <td class="g-name"></td><td class="g-deg"></td><td class="g-nak"></td><td class="g-pada"></td>
          <td class="g-gap"></td>
          <td class="g-name">${escapeHtml(mg.name)}</td>
          <td class="g-deg">${escapeHtml(mg.dms)}</td>
          <td class="g-nak">${escapeHtml(mg.nakshatra)}</td>
          <td class="g-pada">${escapeHtml(mg.pada)}</td>
        </tr>
      `;
    }
    tbody.innerHTML = rowsHtml;

    // Equal-size Rasi & Navamsam Charts
    document.getElementById('rasi-chart-container').innerHTML = renderSouthIndianChart(
      data.charts.rasi,
      data.charts.lagna_rasi_idx,
      'ராசி'
    );
    document.getElementById('navamsa-chart-container').innerHTML = renderSouthIndianChart(
      data.charts.navamsa,
      data.charts.lagna_navamsa_idx,
      'நவாம்சம்'
    );

    // Bottom Summary
    document.getElementById('out-bhava').textContent = data.bhava_shift_text;
    document.getElementById('out-dasa-bal').textContent = data.dasa.balance.text;
    document.getElementById('out-dasa-curr').textContent = data.dasa.current.text;
    document.getElementById('out-numerology').textContent = data.numerology.text;
    document.getElementById('out-letters').textContent = data.naming_letters;

    // Matchmaking (பொருந்தும் நட்சத்திரம்)
    const poruthamBox = document.getElementById('out-porutham-box');
    const poruthamText = document.getElementById('out-porutham');
    const hasPorutham = Boolean(data.matchmaking && data.matchmaking.text);
    if (poruthamBox && poruthamText) {
      if (hasPorutham) {
        poruthamText.textContent = data.matchmaking.text;
        poruthamBox.style.display = 'block';
      } else {
        poruthamText.textContent = '';
        poruthamBox.style.display = 'none';
      }
    }

    // Bottom Structured Additional Details
    const addRows = m.additional_details || [];
    renderAdditionalDetailsDom(addRows);
    const hasFooter = renderFooterDom(m.footer_note || '');
    applySheetDensity(addRows.length, hasPorutham, hasFooter);

    renderDasaModal(data.dasa);
  }

  function renderDasaModal(dasa) {
    const currDasa = dasa.current.dasa_lord;
    const currBukthi = dasa.current.bukthi_lord;
    const currEnd = dasa.current.end_date;

    dasaModalBody.innerHTML = dasa.timeline
      .map((d) => {
        const isCurrDasa = d.lord === currDasa && d.bukthis.some((b) => b.end === currEnd);
        const bukthiItems = d.bukthis
          .map((b) => {
            const isCurrB = isCurrDasa && b.lord === currBukthi && b.end === currEnd;
            return `<li class="${isCurrB ? 'current-bukthi' : ''}">
              <span>${escapeHtml(b.lord)}</span>
              <span>${escapeHtml(b.end)}</span>
            </li>`;
          })
          .join('');
        return `
          <div class="dasa-card${isCurrDasa ? ' current-dasa' : ''}">
            <div class="dasa-card-head">
              <strong>${escapeHtml(d.lord)} தசா (${d.years} வ)</strong>
              <span>${escapeHtml(d.start)} – ${escapeHtml(d.end)}</span>
            </div>
            <ul class="bukthi-list">${bukthiItems}</ul>
          </div>
        `;
      })
      .join('');
  }

  function updateSheetScale() {
    if (!sheetScaleOuter || !jadhagamSheetEl || !previewColumn) return;
    if (jadhagamSheetEl.style.display === 'none') return;

    const sheetWidth = jadhagamSheetEl.offsetWidth || 794;
    const sheetHeight = jadhagamSheetEl.offsetHeight || 1123;
    const viewportPad = window.innerWidth <= 560 ? 20 : 32;
    const availableWidth = Math.max(
      260,
      Math.min(
        previewColumn.clientWidth || window.innerWidth - viewportPad,
        document.documentElement.clientWidth - viewportPad
      )
    );

    if (isSheetZoomed || availableWidth >= sheetWidth) {
      jadhagamSheetEl.style.transform = 'none';
      jadhagamSheetEl.style.transformOrigin = 'top left';
      sheetScaleOuter.style.width = isSheetZoomed ? '100%' : `${sheetWidth}px`;
      sheetScaleOuter.style.height = 'auto';
      sheetScaleOuter.classList.toggle('zoomed', isSheetZoomed && availableWidth < sheetWidth);
    } else {
      const scale = Math.max(0.32, availableWidth / sheetWidth);
      sheetScaleOuter.classList.remove('zoomed');
      sheetScaleOuter.scrollLeft = 0;
      sheetScaleOuter.scrollTop = 0;
      jadhagamSheetEl.style.transform = `scale(${scale})`;
      jadhagamSheetEl.style.transformOrigin = 'top left';
      sheetScaleOuter.style.width = `${Math.floor(sheetWidth * scale)}px`;
      sheetScaleOuter.style.height = `${Math.ceil(sheetHeight * scale)}px`;
    }
  }

  if (btnZoomToggle) {
    btnZoomToggle.addEventListener('click', () => {
      isSheetZoomed = !isSheetZoomed;
      btnZoomToggle.textContent = isSheetZoomed ? 'Fit to Screen' : 'Zoom 100%';
      if (sheetScaleOuter) {
        sheetScaleOuter.scrollLeft = 0;
        sheetScaleOuter.scrollTop = 0;
      }
      updateSheetScale();
      requestAnimationFrame(() => {
        if (sheetScaleOuter && !isSheetZoomed) {
          sheetScaleOuter.scrollLeft = 0;
        }
        updateSheetScale();
      });
    });
  }

  window.addEventListener('resize', updateSheetScale);
  if (typeof ResizeObserver !== 'undefined' && previewColumn) {
    new ResizeObserver(updateSheetScale).observe(previewColumn);
  }

  function showAccuracyAlert(errObj) {
    lastData = null;
    jadhagamSheetEl.style.display = 'none';
    if (previewToolbar) previewToolbar.style.display = 'none';
    accuracyAlertBox.style.display = 'block';
    btnPrint.disabled = true;
    btnPdf.disabled = true;
    btnDasaModal.disabled = true;
    if (btnWhatsapp) btnWhatsapp.disabled = true;
    if (btnWhatsappMobile) btnWhatsappMobile.disabled = true;

    accuracyAlertTa.textContent =
      errObj.detail_ta ||
      'துல்லியத்தை உறுதிப்படுத்த முடியாததால் ஜாதகக் கணக்கீடு உடனடியாக நிறுத்தப்பட்டது. தயவுசெய்து நிர்வாகியைத் தொடர்பு கொள்ளவும் அல்லது களஞ்சியத்தில் பிழை அறிக்கை (Bug Report) பதிவு செய்யவும்.';
    accuracyAlertEn.textContent =
      errObj.detail ||
      'Calculation stopped to protect accuracy. Please contact an administrator or open a bug report in the repository.';
    accuracyAlertReason.textContent = errObj.reason ? `Reason: ${errObj.reason}` : '';
    accuracyAlertReason.style.display = errObj.reason ? 'block' : 'none';

    if (errObj.bug_report_url) {
      accuracyBugLink.href = errObj.bug_report_url;
      accuracyBugLink.style.display = 'inline-flex';
    } else {
      accuracyBugLink.style.display = 'none';
    }
  }

  function clearAccuracyAlert() {
    accuracyAlertBox.style.display = 'none';
    jadhagamSheetEl.style.display = '';
    if (previewToolbar) previewToolbar.style.display = '';
    btnPrint.disabled = false;
    btnPdf.disabled = false;
    btnDasaModal.disabled = false;
    if (btnWhatsapp) btnWhatsapp.disabled = false;
    if (btnWhatsappMobile) btnWhatsappMobile.disabled = false;
  }

  function scheduleAutoCalc(delayMs = 180) {
    clearTimeout(autoCalcTimer);
    if (delayMs <= 0) {
      calculateJadhagam(false);
    } else {
      autoCalcTimer = setTimeout(() => calculateJadhagam(false), delayMs);
    }
  }

  async function calculateJadhagam(scrollToSheet = false) {
    const reqSeq = ++calcSeq;
    setStatus('');
    btnGenerate.disabled = true;
    btnGenerate.textContent = 'கணக்கிடுகிறது...';
    try {
      const payload = buildPayload();
      if (!payload.birth_date || !payload.birth_time || isNaN(payload.lat) || isNaN(payload.lon)) {
        return;
      }
      const resp = await fetch('/api/jadhagam', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (reqSeq !== calcSeq) return; // Discard stale out-of-order response
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        if (resp.status === 429 || err.error_type === 'RATE_LIMITED') {
          setStatus(err.detail || 'Too many requests. Please wait a few seconds and try again.', 'error');
          return;
        }
        if (err.error_type === 'ACCURACY_GUARD' || resp.status === 422 || resp.status >= 500) {
          showAccuracyAlert(err);
          setStatus('Calculation halted to protect accuracy. Contact an admin or open a bug report.', 'error');
          if (scrollToSheet && window.innerWidth <= 900) {
            accuracyAlertBox.scrollIntoView({ behavior: 'smooth', block: 'start' });
          }
          return;
        }
        throw new Error(err.detail || `Server error (${resp.status})`);
      }
      const data = await resp.json();
      if (reqSeq !== calcSeq) return;
      clearAccuracyAlert();
      renderJadhagam(data);
      requestAnimationFrame(updateSheetScale);
      if (scrollToSheet && window.innerWidth <= 900) {
        const target = previewToolbar && previewToolbar.offsetParent ? previewToolbar : sheetScaleOuter;
        if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    } catch (err) {
      if (reqSeq !== calcSeq) return;
      showAccuracyAlert({
        detail: err.message || 'Calculation stopped due to an unexpected error. Please contact an administrator or open a bug report.',
        reason: err.message || 'Network or unexpected failure',
      });
      setStatus(err.message || 'Calculation halted', 'error');
    } finally {
      if (reqSeq === calcSeq) {
        btnGenerate.disabled = false;
        btnGenerate.textContent = 'ஜாதகம் உருவாக்கு (Generate Jadhagam)';
      }
    }
  }

  // Wire consistent live auto-updates on ALL calculation controls
  birthTimeEl.addEventListener('change', () => scheduleAutoCalc(0));
  birthTimeEl.addEventListener('input', () => scheduleAutoCalc(240));
  ayanamsaSelectEl.addEventListener('change', () => scheduleAutoCalc(0));
  nodeSelectEl.addEventListener('change', () => scheduleAutoCalc(0));
  sunriseSelectEl.addEventListener('change', () => scheduleAutoCalc(0));
  includeMandiEl.addEventListener('change', () => scheduleAutoCalc(0));
  genderRadios.forEach((r) => r.addEventListener('change', () => scheduleAutoCalc(0)));

  // Wire instant 0ms live updates on ALL text / optional detail fields
  [nameInputEl, fatherInputEl, motherInputEl, footerNoteInputEl].forEach((el) => {
    if (el) el.addEventListener('input', syncDisplayFieldsLive);
  });
  DETAIL_INPUTS.forEach((item) => {
    if (item.el) item.el.addEventListener('input', syncDisplayFieldsLive);
  });

  // Place Search Autocomplete
  async function fetchPlaces(q) {
    try {
      const resp = await fetch(`/api/places?q=${encodeURIComponent(q)}`);
      if (!resp.ok) return;
      const { places } = await resp.json();
      if (!places || places.length === 0) {
        placeDropdownEl.classList.remove('open');
        return;
      }
      placeDropdownEl.innerHTML = places
        .map(
          (pl, idx) => `
        <div class="place-option" role="option" data-idx="${idx}">
          <div>
            <div class="place-opt-name">${escapeHtml(pl.name)}</div>
            ${pl.tamil_name ? `<div class="place-opt-ta">${escapeHtml(pl.tamil_name)}</div>` : ''}
          </div>
          <div class="place-opt-meta">${pl.lat.toFixed(2)}°, ${pl.lon.toFixed(2)}°<br/>${escapeHtml(pl.tz)}</div>
        </div>
      `
        )
        .join('');

      placeDropdownEl.querySelectorAll('.place-option').forEach((el) => {
        el.addEventListener('pointerdown', (e) => {
          e.preventDefault();
          const pl = places[parseInt(el.dataset.idx, 10)];
          placeInputEl.value = pl.name;
          latInputEl.value = pl.lat.toFixed(4);
          lonInputEl.value = pl.lon.toFixed(4);
          tzInputEl.value = pl.tz;
          updateCoordsSummary();
          placeDropdownEl.classList.remove('open');
          scheduleAutoCalc(0);
        });
      });
      placeDropdownEl.classList.add('open');
    } catch (_) {
      // ignore transient lookup failures
    }
  }

  placeInputEl.addEventListener('input', () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => fetchPlaces(placeInputEl.value), 180);
    if (lastData && placeInputEl.value.trim()) {
      document.getElementById('out-place').textContent = placeInputEl.value.trim();
    }
  });

  placeInputEl.addEventListener('focus', () => {
    fetchPlaces(placeInputEl.value);
  });

  placeInputEl.addEventListener('blur', () => {
    setTimeout(() => placeDropdownEl.classList.remove('open'), 180);
  });

  toggleCoordsBtn.addEventListener('click', () => {
    const isHidden = manualCoordsBox.style.display === 'none';
    manualCoordsBox.style.display = isHidden ? 'grid' : 'none';
    toggleCoordsBtn.textContent = isHidden ? 'Hide' : 'Edit';
  });

  async function onManualCoordsChange() {
    const lat = parseFloat(latInputEl.value);
    const lon = parseFloat(lonInputEl.value);
    if (!isNaN(lat) && !isNaN(lon)) {
      try {
        const resp = await fetch(`/api/timezone?lat=${lat}&lon=${lon}`);
        if (resp.ok) {
          const { tz } = await resp.json();
          if (tz) tzInputEl.value = tz;
        }
      } catch (_) {}
      updateCoordsSummary();
      scheduleAutoCalc(0);
    }
  }

  latInputEl.addEventListener('change', onManualCoordsChange);
  lonInputEl.addEventListener('change', onManualCoordsChange);
  tzInputEl.addEventListener('change', () => {
    updateCoordsSummary();
    scheduleAutoCalc(0);
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    syncDateParts(birthDayEl, birthMonthEl, birthYearEl, birthDateEl);
    syncDateParts(refDayEl, refMonthEl, refYearEl, refDateInputEl);
    await calculateJadhagam(true);
    if (window.innerWidth <= 860 && previewToolbar) {
      previewToolbar.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  });

  // Load Neutral Demo Preset (Synthetic Example with authentic Tamil names)
  btnSample.addEventListener('click', () => {
    setDatePartsFromIso(birthDayEl, birthMonthEl, birthYearEl, birthDateEl, '2000-01-15');
    birthTimeEl.value = '09:30:00';
    placeInputEl.value = 'Chennai, T.N., India';
    latInputEl.value = '13.0827';
    lonInputEl.value = '80.2707';
    tzInputEl.value = 'Asia/Kolkata';
    nameInputEl.value = 'தமிழ்ச்செல்வன்';
    setSelectedGender('male');
    fatherInputEl.value = 'இளங்கோவன்';
    motherInputEl.value = 'மலர்விழி';
    DETAIL_INPUTS.forEach((item) => {
      if (item.el) item.el.value = '';
    });
    const addrItem = DETAIL_INPUTS.find((i) => i.key === 'address');
    if (addrItem && addrItem.el) addrItem.el.value = 'அண்ணா நகர், சென்னை';
    footerNoteInputEl.value = '';
    setDatePartsFromIso(refDayEl, refMonthEl, refYearEl, refDateInputEl, todayIso);
    ayanamsaSelectEl.value = 'lahiri';
    nodeSelectEl.value = 'mean';
    sunriseSelectEl.value = 'center';
    includeMandiEl.checked = true;
    updateCoordsSummary();
    calculateJadhagam(true);
  });

  if (btnPrint) {
    btnPrint.addEventListener('click', () => {
      window.print();
    });
  }

  // Per-payload PDF blob cache so repeated PDF downloads / WhatsApp PDF shares are instant
  // and mobile navigator.share({ files }) can run synchronously within a fresh user gesture.
  let cachedPdf = null; // { key, blob, filename }
  let pendingShare = null; // { pdfFile, blob, filename }

  const shareModal = document.getElementById('share-modal');
  const btnCloseShare = document.getElementById('btn-close-share');
  const btnSharePdfNow = document.getElementById('btn-share-pdf-now');
  const btnShareDownloadPdf = document.getElementById('btn-share-download-pdf');

  async function fetchPdfBlob() {
    const payload = buildPayload();
    const key = JSON.stringify(payload);
    if (cachedPdf && cachedPdf.key === key) {
      return { blob: cachedPdf.blob, filename: cachedPdf.filename };
    }
    const resp = await fetch('/api/pdf', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: key,
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      if (err.error_type === 'ACCURACY_GUARD') {
        showAccuracyAlert(err);
      }
      throw new Error(err.detail || 'PDF export failed');
    }
    const rawBlob = await resp.blob();
    const blob = new Blob([rawBlob], { type: 'application/pdf' });
    const prefix = (brandConfig.pdfFilenamePrefix || 'jadhagam').replace(/[^a-z0-9_-]+/gi, '_').toLowerCase() || 'jadhagam';
    const safeDate = String(payload.birth_date || 'chart').replace(/[^0-9-]+/g, '') || 'chart';
    const filename = `${prefix}_${safeDate}.pdf`;
    cachedPdf = { key, blob, filename };
    return { blob, filename };
  }

  function triggerBlobDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function canSharePdfFile(pdfFile) {
    try {
      return Boolean(navigator.share && navigator.canShare && navigator.canShare({ files: [pdfFile] }));
    } catch (_) {
      return false;
    }
  }

  function openShareModal(ctx) {
    pendingShare = ctx;
    if (btnSharePdfNow) {
      btnSharePdfNow.style.display = canSharePdfFile(ctx.pdfFile) ? 'inline-flex' : 'none';
    }
    if (shareModal) {
      shareModal.classList.add('open');
      syncBodyModalLock();
    }
  }

  function syncBodyModalLock() {
    const anyOpen = Boolean(
      (dasaModal && dasaModal.classList.contains('open')) ||
      (shareModal && shareModal.classList.contains('open'))
    );
    document.body.classList.toggle('modal-open', anyOpen);
  }

  function closeShareModal() {
    if (shareModal) shareModal.classList.remove('open');
    syncBodyModalLock();
  }

  function isUserGestureTimeoutError(err) {
    if (!err) return false;
    const msg = String(err.message || '').toLowerCase();
    return msg.includes('user gesture') || msg.includes('activation');
  }

  function fallbackDownloadForShare(blob, filename) {
    triggerBlobDownload(blob, filename);
    closeShareModal();
    setStatus(
      'A4 PDF downloaded. Your browser blocked direct PDF sharing — attach the downloaded PDF in WhatsApp (or open in Google Chrome for 1-tap share).',
      'info'
    );
  }

  async function handlePdfDownload() {
    const pdfBtns = [btnPdf, btnPdfMobile].filter(Boolean);
    const origTexts = pdfBtns.map((b) => b.textContent);
    pdfBtns.forEach((b) => {
      b.disabled = true;
      b.textContent = 'Generating PDF...';
    });
    setStatus('');
    try {
      const { blob, filename } = await fetchPdfBlob();
      triggerBlobDownload(blob, filename);
      setStatus('A4 Single-Page PDF downloaded.', 'info');
    } catch (err) {
      setStatus(err.message || 'PDF download failed', 'error');
    } finally {
      pdfBtns.forEach((b, idx) => {
        b.disabled = false;
        b.textContent = origTexts[idx];
      });
    }
  }

  if (btnPdf) btnPdf.addEventListener('click', handlePdfDownload);
  if (btnPdfMobile) btnPdfMobile.addEventListener('click', handlePdfDownload);

  async function handleWhatsAppPdfShare() {
    if (!lastData) return;
    const payloadKey = JSON.stringify(buildPayload());

    // Fast path: PDF is already cached -> invoke navigator.share({ files }) synchronously
    // inside this click gesture (files only, no text summary).
    if (cachedPdf && cachedPdf.key === payloadKey) {
      const { blob, filename } = cachedPdf;
      const pdfFile = new File([blob], filename, { type: 'application/pdf' });
      if (canSharePdfFile(pdfFile)) {
        try {
          await navigator.share({ files: [pdfFile] });
          setStatus('Shared Jadhagam A4 PDF.', 'info');
        } catch (err) {
          if (err && err.name === 'AbortError') {
            setStatus('');
          } else {
            fallbackDownloadForShare(blob, filename);
          }
        }
      } else {
        fallbackDownloadForShare(blob, filename);
      }
      return;
    }

    // Slow path: Generate PDF first, then try native PDF share if user gesture is still active;
    // if gesture expired while generating, open the 1-tap Share Modal for a fresh tap gesture.
    const btns = [btnWhatsapp, btnWhatsappMobile].filter(Boolean);
    btns.forEach((b) => (b.disabled = true));
    setStatus('Preparing A4 PDF for sharing...', 'info');
    try {
      const { blob, filename } = await fetchPdfBlob();
      const pdfFile = new File([blob], filename, { type: 'application/pdf' });
      const ctx = { pdfFile, blob, filename };

      if (canSharePdfFile(pdfFile)) {
        const gestureStillActive = !navigator.userActivation || navigator.userActivation.isActive;
        if (gestureStillActive) {
          try {
            await navigator.share({ files: [pdfFile] });
            setStatus('Shared Jadhagam A4 PDF.', 'info');
            return;
          } catch (err) {
            if (err && err.name === 'AbortError') {
              setStatus('');
              return;
            }
            if (isUserGestureTimeoutError(err)) {
              setStatus('A4 PDF ready — tap "Share A4 PDF via WhatsApp".', 'info');
              openShareModal(ctx);
              return;
            }
            fallbackDownloadForShare(blob, filename);
            return;
          }
        } else {
          setStatus('A4 PDF ready — tap "Share A4 PDF via WhatsApp".', 'info');
          openShareModal(ctx);
          return;
        }
      } else {
        fallbackDownloadForShare(blob, filename);
      }
    } catch (err) {
      if (err && err.name === 'AbortError') {
        setStatus('');
      } else {
        setStatus(err.message || 'PDF share failed', 'error');
      }
    } finally {
      btns.forEach((b) => (b.disabled = false));
    }
  }

  if (btnSharePdfNow) {
    btnSharePdfNow.addEventListener('click', () => {
      if (!pendingShare) return;
      const { pdfFile, blob, filename } = pendingShare;
      // Called synchronously inside click handler — guaranteed fresh user gesture, PDF file only.
      navigator
        .share({ files: [pdfFile] })
        .then(() => {
          closeShareModal();
          setStatus('Shared Jadhagam A4 PDF.', 'info');
        })
        .catch((err) => {
          if (err && err.name === 'AbortError') {
            setStatus('');
          } else {
            fallbackDownloadForShare(blob, filename);
          }
        });
    });
  }

  if (btnShareDownloadPdf) {
    btnShareDownloadPdf.addEventListener('click', () => {
      if (!pendingShare) return;
      triggerBlobDownload(pendingShare.blob, pendingShare.filename);
      closeShareModal();
      setStatus('A4 Single-Page PDF downloaded.', 'info');
    });
  }

  if (btnCloseShare) btnCloseShare.addEventListener('click', closeShareModal);
  if (shareModal) {
    shareModal.addEventListener('click', (e) => {
      if (e.target === shareModal) closeShareModal();
    });
  }

  if (btnWhatsapp) btnWhatsapp.addEventListener('click', handleWhatsAppPdfShare);
  if (btnWhatsappMobile) btnWhatsappMobile.addEventListener('click', handleWhatsAppPdfShare);

  function openDasaModal() {
    if (!lastData) return;
    dasaModal.classList.add('open');
    syncBodyModalLock();
    if (dasaModalBody) dasaModalBody.scrollTop = 0;
  }
  function closeDasaModal() {
    dasaModal.classList.remove('open');
    syncBodyModalLock();
  }
  if (btnDasaModal) btnDasaModal.addEventListener('click', openDasaModal);
  if (btnDasaMobile) btnDasaMobile.addEventListener('click', openDasaModal);

  btnCloseDasa.addEventListener('click', closeDasaModal);
  dasaModal.addEventListener('click', (e) => {
    if (e.target === dasaModal) closeDasaModal();
  });

  // Initial load with default synthetic demo so page renders immediately
  loadAppConfig();
  updateCoordsSummary();
  calculateJadhagam(false);
})();
