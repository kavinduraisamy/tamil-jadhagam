(() => {
  const form = document.getElementById('jadhagam-form');
  const birthDateEl = document.getElementById('birth-date');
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
  const fatherInputEl = document.getElementById('father-input');
  const motherInputEl = document.getElementById('mother-input');
  const subHeaderInputEl = document.getElementById('sub-header-input');
  const familyNoteInputEl = document.getElementById('family-note-input');
  const footerNoteInputEl = document.getElementById('footer-note-input');
  const refDateInputEl = document.getElementById('ref-date-input');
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

  let lastData = null;
  let searchTimer = null;

  // Default reference date to today (user's local calendar date)
  const _now = new Date();
  const todayIso = `${_now.getFullYear()}-${String(_now.getMonth() + 1).padStart(2, '0')}-${String(_now.getDate()).padStart(2, '0')}`;
  refDateInputEl.value = todayIso;

  function setStatus(msg, type = '') {
    if (!msg) {
      statusBanner.className = 'status-banner';
      statusBanner.textContent = '';
      return;
    }
    statusBanner.className = `status-banner ${type}`;
    statusBanner.textContent = msg;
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

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function buildPayload() {
    let timeVal = birthTimeEl.value.trim();
    if (timeVal.length === 5) timeVal += ':00';
    return {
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
      father_name: fatherInputEl.value.trim(),
      mother_name: motherInputEl.value.trim(),
      sub_header: subHeaderInputEl.value.trim(),
      family_note: familyNoteInputEl.value.trim(),
      footer_note: footerNoteInputEl.value.trim(),
    };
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

    document.getElementById('out-gen-date').textContent = m.generated_date;
    document.getElementById('out-name').textContent = m.name || '-';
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

    const subHeaderOut = document.getElementById('out-sub-header');
    if (m.sub_header) {
      subHeaderOut.textContent = m.sub_header;
      subHeaderOut.style.display = 'block';
    } else {
      subHeaderOut.style.display = 'none';
    }

    // Graha Spudam 5x2 table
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

    // Optional Family Note
    const famOut = document.getElementById('out-family-note');
    if (m.family_note) {
      famOut.innerHTML = m.family_note
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean)
        .map(escapeHtml)
        .join('<br/>');
      famOut.style.display = 'block';
    } else {
      famOut.style.display = 'none';
    }

    // Charts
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

    // Optional Footer
    const footOut = document.getElementById('out-footer-note');
    if (m.footer_note) {
      footOut.innerHTML = m.footer_note
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean)
        .map(escapeHtml)
        .join('<br/>');
      footOut.style.display = 'block';
    } else {
      footOut.style.display = 'none';
    }

    const sheetInner = document.querySelector('#jadhagam-sheet .sheet-inner');
    if (sheetInner) {
      const hasNotes = Boolean(m.sub_header || m.family_note || m.footer_note);
      sheetInner.classList.toggle('has-notes', hasNotes);
    }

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

  let isSheetZoomed = false;

  function updateSheetScale() {
    if (!sheetScaleOuter || !jadhagamSheetEl || !previewColumn) return;
    if (jadhagamSheetEl.style.display === 'none') return;

    const sheetWidth = jadhagamSheetEl.offsetWidth || 794;
    const sheetHeight = jadhagamSheetEl.offsetHeight || 1123;
    const availableWidth = Math.min(
      previewColumn.clientWidth || window.innerWidth,
      document.documentElement.clientWidth - 20
    );

    if (isSheetZoomed || availableWidth >= sheetWidth) {
      jadhagamSheetEl.style.transform = 'none';
      jadhagamSheetEl.style.transformOrigin = 'top left';
      sheetScaleOuter.style.width = isSheetZoomed ? '100%' : `${sheetWidth}px`;
      sheetScaleOuter.style.height = 'auto';
      sheetScaleOuter.classList.toggle('zoomed', isSheetZoomed && availableWidth < sheetWidth);
    } else {
      const scale = Math.max(0.32, availableWidth / sheetWidth);
      jadhagamSheetEl.style.transform = `scale(${scale})`;
      jadhagamSheetEl.style.transformOrigin = 'top left';
      sheetScaleOuter.style.width = `${Math.floor(sheetWidth * scale)}px`;
      sheetScaleOuter.style.height = `${Math.ceil(sheetHeight * scale)}px`;
      sheetScaleOuter.classList.remove('zoomed');
    }
  }

  if (btnZoomToggle) {
    btnZoomToggle.addEventListener('click', () => {
      isSheetZoomed = !isSheetZoomed;
      btnZoomToggle.textContent = isSheetZoomed ? 'Fit to Screen' : 'Zoom 100%';
      updateSheetScale();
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

  async function calculateJadhagam(scrollToSheet = false) {
    setStatus('');
    btnGenerate.disabled = true;
    btnGenerate.textContent = 'கணக்கிடுகிறது...';
    try {
      const payload = buildPayload();
      const resp = await fetch('/api/jadhagam', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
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
      clearAccuracyAlert();
      renderJadhagam(data);
      requestAnimationFrame(updateSheetScale);
      if (scrollToSheet && window.innerWidth <= 900) {
        const target = previewToolbar && previewToolbar.offsetParent ? previewToolbar : sheetScaleOuter;
        if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    } catch (err) {
      showAccuracyAlert({
        detail: err.message || 'Calculation stopped due to an unexpected error. Please contact an administrator or open a bug report.',
        reason: err.message || 'Network or unexpected failure',
      });
      setStatus(err.message || 'Calculation halted', 'error');
    } finally {
      btnGenerate.disabled = false;
      btnGenerate.textContent = 'ஜாதகம் உருவாக்கு (Generate Jadhagam)';
    }
  }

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
          calculateJadhagam(false);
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
    }
  }

  latInputEl.addEventListener('change', onManualCoordsChange);
  lonInputEl.addEventListener('change', onManualCoordsChange);
  tzInputEl.addEventListener('change', updateCoordsSummary);

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    calculateJadhagam(true);
  });

  // Load Neutral Demo Preset (Synthetic Example)
  btnSample.addEventListener('click', () => {
    birthDateEl.value = '2000-01-15';
    birthTimeEl.value = '09:30:00';
    placeInputEl.value = 'Chennai, T.N., India';
    latInputEl.value = '13.0827';
    lonInputEl.value = '80.2707';
    tzInputEl.value = 'Asia/Kolkata';
    nameInputEl.value = 'அருண் குமார்';
    fatherInputEl.value = 'சுந்தர்ராஜன்';
    motherInputEl.value = 'கவிதா';
    subHeaderInputEl.value = '';
    familyNoteInputEl.value = '';
    footerNoteInputEl.value = 'திருக்கணித கம்ப்யூட்டர் ஜாதகம்';
    refDateInputEl.value = todayIso;
    ayanamsaSelectEl.value = 'lahiri';
    nodeSelectEl.value = 'mean';
    sunriseSelectEl.value = 'center';
    includeMandiEl.checked = true;
    updateCoordsSummary();
    calculateJadhagam(true);
  });

  btnPrint.addEventListener('click', () => {
    window.print();
  });

  async function fetchPdfBlob() {
    const payload = buildPayload();
    const resp = await fetch('/api/pdf', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      if (err.error_type === 'ACCURACY_GUARD') {
        showAccuracyAlert(err);
      }
      throw new Error(err.detail || 'PDF export failed');
    }
    const blob = await resp.blob();
    return { blob, filename: `jadhagam_${payload.birth_date}.pdf` };
  }

  function triggerBlobDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function buildWhatsAppSummary(data) {
    const m = data.meta;
    const p = data.panchangam;
    const lines = [
      'ஓம் நமச்சிவாய',
      '*தமிழ் ஒரு பக்க ஜாதகம் (திருக்கணிதம்)*',
      m.name ? `பெயர்: ${m.name}` : '',
      `பிறந்த தேதி: ${p.birth_date}`,
      `தமிழ் தேதி: ${p.tamil_date}`,
      `பிறந்த நேரம்: ${p.birth_time}`,
      `பிறந்த ஊர்: ${p.place}`,
      `ஜன்ம நட்சத்திரம்: ${p.janma_nakshatra}`,
      `ஜன்ம ராசி: ${p.janma_rasi}`,
      `ஜன்ம லக்னம்: ${p.janma_lagnam}`,
      `திதி: ${p.tithi} | யோகம்: ${p.yogam}`,
      `தசை இருப்பு: ${data.dasa.balance.text}`,
      `நடப்பு தசா புக்தி: ${data.dasa.current.text}`,
    ].filter(Boolean);
    return lines.join('\n');
  }

  btnPdf.addEventListener('click', async () => {
    btnPdf.disabled = true;
    const orig = btnPdf.textContent;
    btnPdf.textContent = 'Generating PDF...';
    setStatus('');
    try {
      const { blob, filename } = await fetchPdfBlob();
      triggerBlobDownload(blob, filename);
      setStatus('A4 Single-Page PDF downloaded.', 'info');
    } catch (err) {
      setStatus(err.message || 'PDF download failed', 'error');
    } finally {
      btnPdf.disabled = false;
      btnPdf.textContent = orig;
    }
  });

  async function handleWhatsAppShare() {
    if (!lastData) return;
    const btns = [btnWhatsapp, btnWhatsappMobile].filter(Boolean);
    btns.forEach((b) => (b.disabled = true));
    setStatus('Preparing A4 PDF for WhatsApp...', 'info');
    try {
      const summary = buildWhatsAppSummary(lastData);
      const { blob, filename } = await fetchPdfBlob();
      const pdfFile = new File([blob], filename, { type: 'application/pdf' });

      // Prefer native OS Share Sheet with PDF file attachment (Android Chrome & iOS Safari)
      if (navigator.canShare && navigator.canShare({ files: [pdfFile] })) {
        await navigator.share({
          files: [pdfFile],
          title: 'தமிழ் ஒரு பக்க ஜாதகம்',
          text: summary,
        });
        setStatus('Shared Jadhagam A4 PDF.', 'info');
      } else {
        // Fallback for desktop / browsers without Web Share file support:
        // Download the 1-page A4 PDF and open WhatsApp with the Tamil summary text
        triggerBlobDownload(blob, filename);
        const waUrl = `https://wa.me/?text=${encodeURIComponent(summary)}`;
        window.open(waUrl, '_blank', 'noopener,noreferrer');
        setStatus('WhatsApp opened with summary & A4 PDF downloaded so you can attach it.', 'info');
      }
    } catch (err) {
      if (err && err.name === 'AbortError') {
        setStatus('');
      } else {
        setStatus(err.message || 'WhatsApp share failed', 'error');
      }
    } finally {
      btns.forEach((b) => (b.disabled = false));
    }
  }

  if (btnWhatsapp) btnWhatsapp.addEventListener('click', handleWhatsAppShare);
  if (btnWhatsappMobile) btnWhatsappMobile.addEventListener('click', handleWhatsAppShare);

  btnDasaModal.addEventListener('click', () => {
    if (lastData) dasaModal.classList.add('open');
  });
  btnCloseDasa.addEventListener('click', () => {
    dasaModal.classList.remove('open');
  });
  dasaModal.addEventListener('click', (e) => {
    if (e.target === dasaModal) dasaModal.classList.remove('open');
  });

  // Initial load with default synthetic demo so page renders immediately
  updateCoordsSummary();
  calculateJadhagam(false);
})();
