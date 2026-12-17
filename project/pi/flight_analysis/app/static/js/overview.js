header('overview');

// Each chart: which metric(s), which logs, and how to read it.
const CHARTS = [
  { id: 'vib', title: 'Vibration in the air', desc: 'Median accVib while above 25 cm. Lower is better; well under 1,000 is the goal for altitude hold.',
    kinds: ['flight'], series: [{ key: 'vib_air_median', label: 'Vibration (median)', color: C.blue }], type: 'bar', ref: { y: 1000, label: 'goal: under 1,000' } },
  { id: 'herr', title: 'Height error: INAV vs rangefinder', desc: 'Median |INAV altitude − MTF-02P| in cm. Blue: whole airborne time. Orange: only while ALTHOLD was on. Lower is better.',
    kinds: ['flight', 'hand'], series: [{ key: 'height_err_cm', label: 'Whole log', color: C.blue }, { key: 'althold_err_cm', label: 'During ALTHOLD', color: C.orange }], type: 'bar', log: true },
  { id: 'drift', title: 'Bench drift: fake climb after 25 s', desc: 'Drone sitting still: how far INAV thought it had climbed after 25 s (cm). The right answer is 0.',
    kinds: ['bench'], series: [{ key: 'est_after_25s_cm', label: 'Altitude estimate after 25 s', color: C.blue }, { key: 'vz_after_25s_cms', label: 'Vertical speed after 25 s (cm/s)', color: C.orange }], type: 'bar' },
  { id: 'accz', title: 'Accelerometer Z while armed', desc: 'Average Z reading in g. Sitting still it should be 1.000; above that INAV sees a fake upward push.',
    kinds: ['flight', 'hand', 'bench'], series: [{ key: 'accz_armed_g', label: 'Accel Z (g)', color: C.blue }], type: 'line', ref: { y: 1, label: '1.000 g' }, dec: 3 },
  { id: 'wobble', title: 'Wobble in the air', desc: 'Gyro standard deviation (deg/s) while airborne, roll and pitch. Lower = steadier.',
    kinds: ['flight'], series: [{ key: 'wobble_roll_sd', label: 'Roll', color: C.blue }, { key: 'wobble_pitch_sd', label: 'Pitch', color: C.orange }], type: 'bar' },
  { id: 'height', title: 'Max height', desc: 'Highest rangefinder reading per log (cm). Hover a bar for the time spent above 25 cm.',
    kinds: ['flight', 'hand'], series: [{ key: 'max_height_cm', label: 'Max height (cm)', color: C.blue }], type: 'bar' },
  { id: 'fs', title: 'Failsafe: motors running after it started', desc: 'Seconds from FAILSAFE starting to the end of the log (= disarm). 1.0 s means failsafe_off_delay cut the motors.',
    kinds: ['flight', 'hand', 'bench', 'short'], series: [{ key: 'failsafe_to_end_s', label: 'Seconds', color: C.red }], type: 'bar', dec: 2 },
];

let LOGS = [], FILTER = 'all';
const charts = {};

function build() {
  const box = document.getElementById('charts');
  box.innerHTML = CHARTS.map(c => `<div class="card"><h2>${c.title}</h2><p class="desc">${c.desc}</p>
    <div class="chartbox"><canvas id="c_${c.id}"></canvas><div class="empty" id="e_${c.id}" style="display:none">No logs of this kind yet.</div></div></div>`).join('');
}

function render() {
  const logs = LOGS.filter(l => FILTER === 'all' || l.kind === FILTER);
  document.getElementById('count').textContent = `${logs.length} log${logs.length === 1 ? '' : 's'}`;
  for (const c of CHARTS) {
    const rows = logs.filter(l => c.kinds.includes(l.kind) && c.series.some(s => l.metrics[s.key] !== undefined && l.metrics[s.key] !== null));
    const canvas = document.getElementById('c_' + c.id), empty = document.getElementById('e_' + c.id);
    charts[c.id]?.destroy();
    canvas.style.display = rows.length ? '' : 'none'; empty.style.display = rows.length ? 'none' : '';
    if (!rows.length) continue;
    const labels = rows.map(shortLabel);
    const datasets = c.series.map(s => ({
      type: c.type, label: s.label, data: rows.map(r => r.metrics[s.key] ?? null),
      backgroundColor: s.color, borderColor: s.color, pointRadius: c.type === 'line' ? 4 : 0, pointBackgroundColor: s.color, spanGaps: true,
      maxBarThickness: 34,
    }));
    if (c.ref) datasets.push({ type: 'line', label: c.ref.label, data: rows.map(() => c.ref.y), borderColor: C.gray, borderDash: [6, 4], borderWidth: 1.5, pointRadius: 0 });
    charts[c.id] = new Chart(canvas, {
      data: { labels, datasets },
      options: {
        interaction: { mode: 'index', intersect: false },
        scales: {
          x: { ticks: { maxRotation: 50, autoSkip: true, maxTicksLimit: 18 }, grid: { display: false } },
          y: { type: c.log ? 'logarithmic' : 'linear', beginAtZero: !c.log && c.id !== 'accz', ticks: { callback: v => fmt(v, c.dec && v % 1 ? c.dec : 0) } },
        },
        plugins: {
          legend: { display: datasets.length > 1 },
          tooltip: { callbacks: {
            title: items => `${rows[items[0].dataIndex].filename}  (${labels[items[0].dataIndex]})`,
            label: it => ` ${it.dataset.label}: ${fmt(it.raw, c.dec || 0)}`,
            footer: items => { const r = rows[items[0].dataIndex]; return [c.id === 'height' ? `In the air: ${fmt(r.metrics.airborne_s, 1)} s` : '', r.notes ? '📝 ' + r.notes : ''].filter(Boolean).join('\n'); },
          } },
        },
        onClick: (_e, els) => { if (els.length) location.href = '/log/' + rows[els[0].index].id; },
        onHover: (e, els) => { e.native.target.style.cursor = els.length ? 'pointer' : 'default'; },
      },
    });
  }
  kpis();
}

function kpis() {
  const flights = LOGS.filter(l => l.kind === 'flight');
  const air = flights.reduce((s, l) => s + (l.metrics.airborne_s || 0), 0);
  const latest = window.LATEST;
  const lastAlt = [...flights].reverse().find(l => l.metrics.althold_err_cm != null);
  document.getElementById('kpis').innerHTML = `
    <div class="kpi"><div class="label">Logs stored</div><div class="value">${LOGS.length}</div></div>
    <div class="kpi"><div class="label">Flights</div><div class="value">${flights.length}</div></div>
    <div class="kpi"><div class="label">Total time in the air</div><div class="value">${fmt(air / 60, 1)}<small>min</small></div></div>
    <div class="kpi"><div class="label">Last ALTHOLD height error</div><div class="value">${lastAlt ? fmt(lastAlt.metrics.althold_err_cm) + '<small>cm</small>' : '—'}</div></div>
    <div class="kpi"><div class="label">Latest upload</div><div class="value" style="font-size:15px;margin-top:6px">${latest ? `<a href="/latest">${esc(latest.filename)}</a>` : '—'}</div></div>`;
}

async function load() { LOGS = await api('/api/logs'); window.LATEST = LOGS.length ? await api('/api/logs/latest') : null; render(); }

document.getElementById('filters').addEventListener('click', e => {
  const b = e.target.closest('.chip'); if (!b) return;
  FILTER = b.dataset.k;
  document.querySelectorAll('#filters .chip').forEach(x => x.classList.toggle('on', x === b));
  render();
});

build(); load();
live({
  log_added: d => { toast(`New log uploaded: <a href="/log/${d.id}">${esc(d.filename)}</a>`); load(); },
  log_updated: load, log_deleted: load,
});
