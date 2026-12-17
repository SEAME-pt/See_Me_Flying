const IS_LATEST = location.pathname.startsWith('/latest');
const ID = IS_LATEST ? 'latest' : decodeURIComponent(location.pathname.split('/').pop());
header(IS_LATEST ? 'latest' : 'logs');
if (IS_LATEST) document.getElementById('latestBanner').style.display = '';

let REC = null, S = null, charts = [], rawOffset = 0;
const PAGE = 100;
const DEFAULT_COLS = ['loopIteration', 'time (us)', 'navPos[2]', 'surfaceRaw', 'BaroAlt (cm)', 'navVel[2]', 'navTgtVel[2]',
  'accVib', 'accSmooth[2]', 'rcData[0]', 'rcData[1]', 'rcData[2]', 'rcData[3]', 'rcCommand[3]',
  'motor[0]', 'motor[1]', 'motor[2]', 'motor[3]', 'vbat (V)', 'flightModeFlags (flags)', 'failsafePhase (flags)'];
let COLS = [];

const pts = (key, scale = 1) => S[key] ? S.t.map((t, i) => ({ x: t, y: S[key][i] === null ? null : S[key][i] * scale })) : null;

const CHARTS = [
  { title: 'Height', desc: 'Black = MTF-02P rangefinder (real height; gaps = no valid reading near the floor). Blue = what INAV believes. Orange = barometer.', unit: 'cm', tall: true, zoom: true,
    lines: [['surfaceRaw', 'Rangefinder', C.ink, 2.6], ['navPos[2]', 'INAV altitude estimate', C.blue, 2], ['BaroAlt (cm)', 'Barometer', C.orange, 1.2]] },
  { title: 'Vertical speed', desc: 'Blue = INAV\'s estimated climb (+) / descent (−). Green dashed = the speed ALTHOLD is asking for.', unit: 'cm/s',
    lines: [['navVel[2]', 'INAV vertical speed', C.blue, 2], ['navTgtVel[2]', 'Target vertical speed', C.green, 1.5, [6, 4]]] },
  { title: 'Throttle and motors', desc: 'Black = throttle stick, grey dashed = throttle sent to the mixer (what ALTHOLD outputs), coloured = the four motors.', unit: '',
    lines: [['rcData[3]', 'Throttle stick', C.ink, 2.2], ['rcCommand[3]', 'Throttle command', C.gray, 1.5, [6, 4]],
      ['motor[0]', 'Motor 1', C.motors[0], 1], ['motor[1]', 'Motor 2', C.motors[1], 1], ['motor[2]', 'Motor 3', C.motors[2], 1], ['motor[3]', 'Motor 4', C.motors[3], 1]] },
  { title: 'Sticks', desc: 'Roll, pitch and yaw stick positions (1500 = centre). Flat lines at 1500 mean nobody was steering.', unit: '',
    lines: [['rcData[0]', 'Roll', C.blue, 1.5], ['rcData[1]', 'Pitch', C.orange, 1.5], ['rcData[2]', 'Yaw', C.aqua, 1.5]] },
  { title: 'Attitude', desc: 'Roll and pitch angle in degrees. Large swings = wobble or loss of control.', unit: '°',
    lines: [['attitude[0]', 'Roll', C.blue, 1.5, null, 0.1], ['attitude[1]', 'Pitch', C.orange, 1.5, null, 0.1]] },
  { title: 'Vibration', desc: 'accVib: how hard the flight controller is being shaken. Props off ≈ 100–150, idle with props ≈ 400.', unit: '',
    lines: [['accVib', 'Vibration', C.blue, 1.5]] },
  { title: 'Accelerometer Z', desc: 'Should sit at 1.00 g when still. Readings above 1 g that last are read by INAV as a climb.', unit: 'g',
    lines: [['accSmooth[2]', 'Accel Z', C.blue, 1.5, null, 1 / 2048]] },
  { title: 'Battery', desc: 'Pack voltage.', unit: 'V', lines: [['vbat (V)', 'Voltage', C.green, 1.8]] },
];

function kpis() {
  const m = REC.metrics;
  const k = [
    ['Length', fmt(m.duration_s, 1), 's'], ['Time in the air', fmt(m.airborne_s, 1), 's'],
    ['Max height', m.max_height_cm > 5 ? fmt(m.max_height_cm) : '—', m.max_height_cm > 5 ? 'cm' : ''],
    ['Height error vs MTF', fmt(m.height_err_cm), m.height_err_cm != null ? 'cm' : ''],
    ['During ALTHOLD', fmt(m.althold_err_cm), m.althold_err_cm != null ? 'cm' : ''],
    ['ALTHOLD switched on', m.althold_on_s != null ? `${fmt(m.althold_on_s, 1)} s` : '—', m.althold_on_height_cm != null ? `at ${m.althold_on_height_cm} cm` : ''],
    ['Vibration in the air', fmt(m.vib_air_median), ''], ['Accel Z armed', fmt(m.accz_armed_g, 3), 'g'],
    ['Wobble roll / pitch', m.wobble_roll_sd != null ? `${m.wobble_roll_sd} / ${m.wobble_pitch_sd}` : '—', m.wobble_roll_sd != null ? '°/s' : ''],
    ['Failsafe', m.failsafe_at_s != null ? `at ${fmt(m.failsafe_at_s, 1)} s` : 'none', m.failsafe_to_end_s != null ? `motors off +${fmt(m.failsafe_to_end_s, 2)} s` : ''],
    ['Battery min', fmt(m.vbat_min, 2), m.vbat_min != null ? 'V' : ''],
  ];
  if (m.est_after_25s_cm != null) k.splice(3, 0, ['Fake climb after 25 s', fmt(m.est_after_25s_cm), 'cm']);
  document.getElementById('kpis').innerHTML = k.map(([l, v, u]) => `<div class="kpi"><div class="label">${l}</div><div class="value">${v}<small>${u}</small></div></div>`).join('');
}

function head() {
  document.title = `${REC.filename} · Blackbox dashboard`;
  document.getElementById('title').textContent = REC.filename;
  const d = new Date(REC.flight_time || REC.uploaded_at);
  document.getElementById('meta').innerHTML =
    `${d.toLocaleString('en-GB', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' })}` +
    `${REC.seq ? ' · flight #' + REC.seq : ''} · ${fmt(REC.rows)} rows · uploaded ${new Date(REC.uploaded_at).toLocaleString('en-GB')}` +
    `${REC.uploaded_by ? ' by ' + esc(REC.uploaded_by) : ''}${REC.raw_name ? ' · decoded from ' + esc(REC.raw_name) : ''} · ${modeTags(REC.metrics.modes_seen)}`;
  const at = REC.flight_time || REC.uploaded_at;
  api('/api/configs/at?t=' + encodeURIComponent(at)).then(c => {
    if (c && c.id) document.getElementById('meta').innerHTML +=
      ` · <a href="/config?id=${c.id}" title="The last diff all uploaded before this flight">config from ${esc(new Date(c.taken_at).toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }))}</a>`;
  }).catch(() => {});
  // The live dashboard's replay of this flight, from the ROS bag (flight_replay, port 8081).
  fetch(`http://${location.hostname}:8081/api/replay?log=${REC.id}`).then(r => r.ok ? r.json() : null).then(r => {
    if (!r) return;
    const b = document.getElementById('replay');
    b.href = r.url;
    b.title = `ROS bag ${r.bag}, armed at ${new Date(r.armed_at).toLocaleTimeString('en-GB')}`;
    b.style.display = '';
  }).catch(() => {});
  api('/api/bags?log=' + REC.id).then(bs => {
    if (bs.length) document.getElementById('meta').innerHTML += ' · ' + bs.map(b =>
      `<a href="/bag/${b.id}" title="ROS bag recorded during this flight">ROS bag ${esc(new Date(b.start_time).toLocaleTimeString('en-GB'))}</a>`).join(', ');
  }).catch(() => {});
  document.getElementById('kind').value = REC.kind || 'flight';
  document.getElementById('when').value = (REC.flight_time || REC.uploaded_at || '').slice(0, 19);
  document.getElementById('notes').value = REC.notes || '';
  document.getElementById('tags').value = REC.tags || '';
  document.getElementById('download').href = `/api/logs/${REC.id}/download`;
  const dr = document.getElementById('downloadRaw');
  dr.style.display = REC.has_raw ? '' : 'none'; dr.href = `/api/logs/${REC.id}/download-raw`;
  if (REC.has_raw) dr.title = `Original ${REC.raw_name} (open in Blackbox Explorer)`;
  document.getElementById('events').innerHTML = (REC.events || []).map(e =>
    `<tr><td class="num">${fmt(e.t, 2)} s</td><td>${esc(e.modes)}</td><td class="num muted">${e.height_cm != null && e.height_cm > 5 ? e.height_cm + ' cm' : ''}</td></tr>`).join('') || '<tr><td class="muted">No mode data</td></tr>';
}

function drawCharts() {
  charts.forEach(c => c.destroy()); charts = [];
  const box = document.getElementById('charts');
  const defs = CHARTS.filter(c => c.lines.some(l => S[l[0]]));
  box.innerHTML = defs.map((c, i) => `<div class="card"><div style="display:flex;justify-content:space-between;gap:10px;align-items:flex-start">
      <div><h2>${c.title}</h2><p class="desc">${c.desc}</p></div>
      ${c.zoom ? '<label class="muted" style="white-space:nowrap"><input type="checkbox" id="zoom" checked> Zoom to real height</label>' : ''}</div>
      <div class="chartbox ${c.tall ? 'tall' : ''}"><canvas id="lc${i}"></canvas></div></div>`).join('');
  const tMax = S.t[S.t.length - 1];
  defs.forEach((c, i) => {
    const datasets = c.lines.filter(l => S[l[0]]).map(([key, label, color, w, dash, scale]) => ({
      label, data: pts(key, scale || 1), borderColor: color, backgroundColor: color, borderWidth: w, borderDash: dash || [], spanGaps: false,
    }));
    const opts = {
      parsing: false, normalized: true,
      interaction: { mode: 'index', intersect: false },
      scales: { x: { type: 'linear', min: 0, max: tMax, title: { display: true, text: 'seconds since arming' }, ticks: { maxTicksLimit: 16 } },
        y: { title: { display: !!c.unit, text: c.unit } } },
      plugins: { modeBands: { t: S.t, modes: S.modes || [] }, legend: { display: datasets.length > 1 },
        tooltip: { callbacks: { title: it => `${fmt(it[0].parsed.x, 2)} s`, label: it => ` ${it.dataset.label}: ${fmt(it.parsed.y, c.unit === 'g' ? 3 : 0)} ${c.unit}` } } },
    };
    if (c.zoom) {
      const rf = (S.surfaceRaw || []).filter(v => v !== null);
      const est = (S['navPos[2]'] || []).filter(v => v !== null);
      const rfMax = rf.length ? Math.max(...rf) : 0, estMax = est.length ? Math.max(...est) : 0;
      c._zoomMax = rfMax > 20 ? Math.ceil((rfMax * 1.4) / 50) * 50 : null;
      if (c._zoomMax && estMax > c._zoomMax) { opts.scales.y.max = c._zoomMax; }
      else document.getElementById('zoom').closest('label').style.display = 'none';
    }
    const ch = new Chart(document.getElementById('lc' + i), { type: 'line', data: { datasets }, options: opts });
    charts.push(ch);
    if (c.zoom && c._zoomMax) document.getElementById('zoom').addEventListener('change', e => {
      ch.options.scales.y.max = e.target.checked ? c._zoomMax : undefined; ch.update();
    });
  });
}

// ---- raw data table
function colPicker() {
  const avail = REC.columns || [];
  COLS = JSON.parse(localStorage.getItem('bbxCols') || 'null') || DEFAULT_COLS;
  COLS = COLS.filter(c => avail.includes(c));
  if (!COLS.length) COLS = avail.slice(0, 20);
  document.getElementById('colpick').innerHTML = avail.map(c =>
    `<label style="display:block;font-size:12.5px;white-space:nowrap"><input type="checkbox" value="${esc(c)}" ${COLS.includes(c) ? 'checked' : ''}> ${esc(c)}</label>`).join('');
  document.getElementById('colpick').onchange = () => {
    COLS = [...document.querySelectorAll('#colpick input:checked')].map(x => x.value);
    localStorage.setItem('bbxCols', JSON.stringify(COLS)); loadRaw();
  };
}
async function loadRaw() {
  const r = await api(`/api/logs/${REC.id}/raw?offset=${rawOffset}&limit=${PAGE}&cols=${encodeURIComponent(COLS.join(','))}`);
  document.getElementById('rawhead').innerHTML = '<tr>' + r.columns.map(c => `<th>${esc(c)}</th>`).join('') + '</tr>';
  document.getElementById('rawbody').innerHTML = r.rows.map(row => '<tr>' + row.map(v => `<td>${esc(v)}</td>`).join('') + '</tr>').join('');
  document.getElementById('pageinfo').textContent = `rows ${fmt(rawOffset + 1)}–${fmt(Math.min(rawOffset + PAGE, r.total))} of ${fmt(r.total)}`;
  document.getElementById('prev').disabled = rawOffset === 0;
  document.getElementById('next').disabled = rawOffset + PAGE >= r.total;
}
document.getElementById('prev').onclick = () => { rawOffset = Math.max(0, rawOffset - PAGE); loadRaw(); };
document.getElementById('next').onclick = () => { rawOffset += PAGE; loadRaw(); };
document.getElementById('jump').onchange = e => {
  const s = parseFloat(e.target.value); if (Number.isNaN(s)) return;
  rawOffset = Math.max(0, Math.min(REC.rows - PAGE, Math.round(s / REC.metrics.duration_s * REC.rows))); loadRaw();
};

// ---- edits
document.getElementById('save').onclick = async () => {
  await api(`/api/logs/${REC.id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ notes: document.getElementById('notes').value, tags: document.getElementById('tags').value }) });
  document.getElementById('saved').textContent = 'Saved'; setTimeout(() => (document.getElementById('saved').textContent = ''), 2000);
};
document.getElementById('kind').onchange = e => api(`/api/logs/${REC.id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ kind: e.target.value }) });
document.getElementById('when').onchange = async e => {
  if (!e.target.value) return;
  REC = { ...REC, ...(await api(`/api/logs/${REC.id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ flight_time: e.target.value }) })) }; head();
};
document.getElementById('del').onclick = async () => {
  if (!confirm(`Delete ${REC.filename} for everyone? The CSV is removed from the Pi.`)) return;
  await api(`/api/logs/${REC.id}`, { method: 'DELETE' }); location.href = '/logs';
};

async function load() {
  try {
    REC = await api(`/api/logs/${ID}`);
    S = await api(`/api/logs/${REC.id}/series`);
  } catch (e) {
    document.getElementById('title').textContent = e.message;
    document.getElementById('meta').innerHTML = '<a href="/upload">Upload a log</a>';
    return;
  }
  rawOffset = 0; head(); kpis(); drawCharts(); colPicker(); loadRaw(); loadHealth();
}
load();
live({
  log_added: d => { if (IS_LATEST) { toast(`Now showing the new upload: ${esc(d.filename)}`); load(); } else toast(`New log uploaded: <a href="/log/${d.id}">${esc(d.filename)}</a>`); },
  log_updated: d => { if (REC && d.id === REC.id) api(`/api/logs/${REC.id}`).then(r => { REC = { ...REC, ...r }; head(); }); },
  log_deleted: d => { if (REC && d.id === REC.id) { if (IS_LATEST) load(); else toast('This log was deleted by someone else.'); } },
});


// ---- ALTHOLD health
let healthCharts = [];
async function loadHealth() {
  const box = document.getElementById('health');
  healthCharts.forEach(c => c.destroy()); healthCharts = [];
  let h;
  try { h = await api(`/api/logs/${REC.id}/health`); } catch { box.style.display = 'none'; return; }
  if (!h.has_althold) { box.style.display = 'none'; return; }
  box.style.display = '';
  const n = l => h.verdicts.filter(v => v.level === l).length;
  document.getElementById('healthSub').textContent =
    `ALTHOLD from ${fmt(h.engaged_at_s, 1)} s for ${fmt(h.hold_s, 1)} s · ${n('ok')} ok, ${n('warn')} warning, ${n('bad')} problem`;
  const icon = { ok: '✓', warn: '!', bad: '✕', unknown: '?' }, word = { ok: 'ok', warn: 'check', bad: 'problem', unknown: 'no data' };
  document.getElementById('verdicts').innerHTML = h.verdicts.map(v =>
    `<li class="${v.level}"><span class="ic">${icon[v.level]}</span><span class="lb">${esc(v.label)}<span class="lvl">${word[v.level]}</span></span><span class="tx">${esc(v.text)}</span></li>`).join('');
  const s = h.series, P = k => s.t.map((t, i) => ({ x: t, y: s[k][i] }));
  const bands = { t: s.t, modes: s.t.map(t => (t >= s.hold[0] && t <= s.hold[1]) ? MODE_BITS.NAVALTHOLD : 0) };
  const opts = (unit, legend = true) => ({
    parsing: false, normalized: true, spanGaps: true, animation: false, interaction: { mode: 'nearest', axis: 'x', intersect: false },
    scales: { x: { type: 'linear', title: { display: true, text: 'seconds' } }, y: { title: { display: true, text: unit }, grace: '5%' } },
    plugins: { legend: { display: legend }, modeBands: bands,
      tooltip: { callbacks: { title: it => `${it[0].parsed.x.toFixed(2)} s`, label: it => `${it.dataset.label}: ${it.parsed.y == null ? '—' : it.parsed.y.toFixed(1)} ${unit}` } } },
  });
  const ds = (label, key, color, width, dash) => ({ label, data: P(key), borderColor: color, backgroundColor: color, borderWidth: width, borderDash: dash || [], pointRadius: 0 });
  const real = [...s.rf, ...s.tgt].filter(v => v != null);
  const hOpts = opts('cm');
  if (real.length) { hOpts.scales.y.min = 0; hOpts.scales.y.max = Math.ceil((Math.max(...real) * 1.3 + 10) / 10) * 10; }
  healthCharts.push(new Chart(document.getElementById('hHeight'), { type: 'line',
    data: { datasets: [ds('Rangefinder (real)', 'rf', C.ink, 2.4), ds('INAV estimate', 'pos', C.blue, 2), ds('ALTHOLD target', 'tgt', C.green, 1.6, [6, 4])] }, options: hOpts }));
  healthCharts.push(new Chart(document.getElementById('hSpeed'), { type: 'line',
    data: { datasets: [ds('Real (from rangefinder)', 'vrf', C.ink, 2.2), ds('INAV estimate', 'vel', C.blue, 2)] }, options: opts('cm/s') }));
}
