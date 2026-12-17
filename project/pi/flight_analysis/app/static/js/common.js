// Shared helpers: header, live updates (SSE), formatting, chart defaults.
const C = {
  blue: '#257DE0', orange: '#F47230', ink: '#2B2B2B', green: '#008A17', red: '#C62828',
  violet: '#6A4CE2', yellow: '#F2A600', aqua: '#00B894', pink: '#EE7FAC', gray: '#9AA3AD',
  motors: ['#257DE0', '#F47230', '#00B894', '#6A4CE2'],
};

const MODE_BITS = { ARM: 1, ANGLE: 2, NAVALTHOLD: 4, SURFACE: 8, NAVPOSHOLD: 16, FAILSAFE: 32, MSPRCOVERRIDE: 64, MANUAL: 128 };
const BANDS = [
  { bit: MODE_BITS.NAVALTHOLD, color: 'rgba(37,125,224,0.10)', label: 'ALTHOLD' },
  { bit: MODE_BITS.MSPRCOVERRIDE, color: 'rgba(106,76,226,0.12)', label: 'MSP override' },
  { bit: MODE_BITS.FAILSAFE, color: 'rgba(198,40,40,0.16)', label: 'FAILSAFE' },
];

function header(active) {
  const links = [['/', 'Overview', 'overview'], ['/logs', 'All logs', 'logs'], ['/latest', 'Latest', 'latest'], ['/bags', 'ROS bags', 'bags'], ['/upload', 'Upload', 'upload'], ['/config', 'Config', 'config']];
  const el = document.createElement('header');
  el.className = 'top';
  el.innerHTML = `<div class="wrap">
    <div class="brand">See_Me_Flying <small>Blackbox</small></div>
    <nav>${links.map(([h, t, k]) => `<a href="${h}" class="${k === active ? 'active' : ''}">${t}</a>`).join('')}</nav>
    <div class="live" id="live"><span class="dot"></span><span id="liveText">connecting…</span></div></div>`;
  document.body.prepend(el);
  const t = document.createElement('div'); t.id = 'toast'; document.body.append(t);
}

function live(handlers) {
  let es;
  const L = document.getElementById('live'), T = document.getElementById('liveText');
  const connect = () => {
    es = new EventSource('/api/stream');
    es.addEventListener('hello', () => { L.classList.add('on'); T.textContent = 'live'; });
    for (const [ev, fn] of Object.entries(handlers || {})) es.addEventListener(ev, e => fn(JSON.parse(e.data)));
    es.onerror = () => { L.classList.remove('on'); T.textContent = 'reconnecting…'; };
  };
  connect();
}

function toast(html, ms = 6000) {
  const t = document.getElementById('toast');
  t.innerHTML = html; t.style.display = 'block';
  clearTimeout(toast._t); toast._t = setTimeout(() => (t.style.display = 'none'), ms);
}

async function api(url, opts) {
  const r = await fetch(url, opts);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = (v, d = 0, unit = '') => (v === null || v === undefined || Number.isNaN(v)) ? '—' : `${Number(v).toLocaleString('en-GB', { minimumFractionDigits: d, maximumFractionDigits: d })}${unit}`;

function when(rec) {
  const iso = rec.flight_time || rec.uploaded_at;
  const d = new Date(iso);
  return d.toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
}
function dayLabel(rec) {
  const d = new Date(rec.flight_time || rec.uploaded_at);
  return d.toLocaleDateString('en-GB', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric' });
}
function shortLabel(rec) { return `${when(rec)}${rec.seq ? ' #' + rec.seq : ''}`; }
function kindBadge(k, m) {
  const names = { flight: 'Flight', hand: 'Hand test', bench: 'Bench', short: 'Short arm' };
  const low = k === 'flight' && m && m.low_flight
    ? ` <span class="muted" title="Hovered in the ground cushion (median ${m.hover_median_cm} cm)">low, ~${m.hover_median_cm} cm</span>` : '';
  return `<span class="badge ${esc(k)}">${esc(names[k] || k || '—')}</span>${low}`;
}
function modeTags(list) { return (list || []).map(m => `<span class="mode ${esc(m)}">${esc(m === 'NAVALTHOLD' ? 'ALTHOLD' : m === 'MSPRCOVERRIDE' ? 'OVERRIDE' : m)}</span>`).join(''); }

// ---- Chart defaults
Chart.defaults.font.family = getComputedStyle(document.documentElement).fontFamily;
Chart.defaults.font.size = 12;
Chart.defaults.color = '#4b5560';
Chart.defaults.borderColor = '#e8ebef';
Chart.defaults.plugins.legend.labels.boxWidth = 12;
Chart.defaults.plugins.legend.labels.boxHeight = 2;
Chart.defaults.plugins.legend.position = 'bottom';
Chart.defaults.animation = false;
Chart.defaults.maintainAspectRatio = false;
Chart.defaults.elements.line.borderWidth = 2;
Chart.defaults.elements.point.radius = 0;
Chart.defaults.elements.bar.borderRadius = 4;

// Shades the background where flight modes were active (ALTHOLD / override / failsafe).
const modeBands = {
  id: 'modeBands',
  beforeDatasetsDraw(chart, _args, opts) {
    if (!opts || !opts.t || !opts.modes) return;
    const { ctx, chartArea: a, scales: { x } } = chart;
    ctx.save();
    for (const band of BANDS) {
      let start = null;
      for (let i = 0; i <= opts.t.length; i++) {
        const on = i < opts.t.length && (opts.modes[i] & band.bit);
        if (on && start === null) start = opts.t[i];
        if (!on && start !== null) {
          const x0 = Math.max(a.left, x.getPixelForValue(start)), x1 = Math.min(a.right, x.getPixelForValue(opts.t[Math.min(i, opts.t.length - 1)]));
          ctx.fillStyle = band.color; ctx.fillRect(x0, a.top, Math.max(1, x1 - x0), a.bottom - a.top);
          start = null;
        }
      }
    }
    ctx.restore();
  },
};
Chart.register(modeBands);
