"""Replays of make drone's bags in Lichtblick, each flight matched to its Blackbox log.

Runs beside the Blackbox dashboard on the Pi and only reads it: the bags and
Blackbox CSVs it stores, and its database (read-only). Nothing here writes to
the dashboard, so its updates can't break this and this can't break it.

  /replays          every bag, cut into its armed flights, each with its Blackbox
                    log and a Replay link that opens Lichtblick at that flight
  /                 Lichtblick (the same layout as the live dashboard)
  /bag/<id>/<name>  a bag file, with HTTP ranges (Lichtblick reads parts of it)

Matching (matcher.py, the dashboard's Dec 15 code) runs in the background for
new bags, and again for every bag when a Blackbox log is added, so a log
uploaded after its bag still gets matched. Results: flights.json.

    ~/blackbox-dashboard/venv/bin/python replay.py      (port 8081, PORT= to change)
"""
import html
import json
import os
import re
import sqlite3
import threading
import time
import traceback
from datetime import datetime, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import numpy as np

import matcher

HERE = Path(__file__).resolve().parent
WWW = HERE / 'www'
CACHE = HERE / 'flights.json'
DB = Path(os.environ.get('BBX_DB', Path.home() / 'blackbox-dashboard/data/dashboard.sqlite'))
PORT = int(os.environ.get('PORT', 8081))
DASHBOARD_PORT = 8080        # the Blackbox dashboard, for links to its log pages
LEAD_S = 2.0                 # a replay starts this long before the arm

lock = threading.Lock()
results = json.loads(CACHE.read_text()) if CACHE.exists() else {}
status = {'busy': '', 'error': ''}


def query(sql):
    with sqlite3.connect(f'file:{DB}?mode=ro', uri=True) as c:
        c.row_factory = sqlite3.Row
        return [dict(r) for r in c.execute(sql)]


def bags():
    return query('select id, filename, path, start_time, duration_s from bags '
                 'order by start_time desc')


def logs():
    return query('select id, filename, path, flight_time, seq from logs')


# --------------------------------------------------------------------- matching
spans = {}


def with_spans(rows):
    """The logs the matcher can use: their first and last FC uptime (cached)."""
    out = []
    for l in rows:
        if l['id'] not in spans:
            try:
                spans[l['id']] = matcher.log_span(l['path'])
            except OSError:
                spans[l['id']] = None
        if spans[l['id']]:
            t0, t1 = spans[l['id']]
            out.append({**l, 't0': t0, 't1': t1})
    return out


def bag_motor(path):
    """Motor 1 of a bag (/fc/motors motors[0]): seconds from the bag start, values."""
    t, v = [], []
    with matcher._reader(Path(path)) as r:
        conns = [c for c in r.connections if c.topic == matcher.MOTORS_TOPIC]
        for c, stamp, raw in r.messages(connections=conns):
            m = r.deserialize(raw, c.msgtype)
            if len(m.motors):
                t.append((stamp - r.start_time) / 1e9)
                v.append(float(m.motors[0]))
    return np.array(t), np.array(v)


def log_motor(path):
    """Motor 1 of a Blackbox CSV: seconds from its first row, values."""
    with open(path) as f:
        cols = [c.strip() for c in f.readline().split(',')]
    it, im = cols.index('time (us)'), cols.index('motor[0]')
    a = np.genfromtxt(path, delimiter=',', skip_header=1, usecols=(it, im), invalid_raise=False)
    a = a[np.isfinite(a).all(axis=1)]
    return (a[:, 0] - a[0, 0]) / 1e6, a[:, 1]


def match_bag(bag, all_logs):
    segs = matcher.bag_armed(Path(bag['path']))
    out = {'logs_seen': sorted(l['id'] for l in all_logs), 'segs': segs, 'matches': []}
    if not segs:
        return out
    usable = with_spans(all_logs)
    by_id = {l['id']: l for l in usable}
    t_bag, v_bag = bag_motor(bag['path'])
    motors = {}

    def verify(sj, log_id, guess):
        if log_id not in motors:
            try:
                motors[log_id] = log_motor(by_id[log_id]['path'])
            except (OSError, ValueError, IndexError):
                motors[log_id] = None
        if motors[log_id] is None or len(t_bag) < 10:
            return None
        return matcher.refine(*motors[log_id], t_bag, v_bag, guess)

    start = datetime.fromisoformat(bag['start_time']) if bag['start_time'] else None
    out['matches'] = matcher.match(segs, usable, start, verify)
    return out


def worker():
    """Match new bags, and every bag again when the set of Blackbox logs changes."""
    while True:
        try:
            all_logs = logs()
            seen = sorted(l['id'] for l in all_logs)
            for bag in bags():
                old = results.get(bag['id'])
                if old and old.get('logs_seen') == seen:
                    continue
                status['busy'] = bag['filename']
                res = match_bag(bag, all_logs)
                with lock:
                    results[bag['id']] = res
                    CACHE.write_text(json.dumps(results, indent=1))
            status['busy'] = status['error'] = ''
        except Exception:
            status['error'] = traceback.format_exc(limit=3)
            print(status['error'], flush=True)
        time.sleep(30)


# --------------------------------------------------------------------- the pages
def clock(start, s):
    return (start + timedelta(seconds=s)) if start else None


def replay_link(origin, bag, at):
    """Lichtblick on this bag, at `at` (local time). It needs the URL to end in .mcap."""
    url = f'{origin}/bag/{bag["id"]}/{quote(bag["filename"])}'
    link = f'/?ds=remote-file&ds.url={quote(url, safe="")}'
    if at:
        link += '&time=' + quote(at.astimezone().isoformat(timespec='milliseconds'), safe='')
    return link


def replays_page(host):
    origin = f'http://{host}'
    dashboard = f'http://{host.split(":")[0]}:{DASHBOARD_PORT}'
    names = {l['id']: l['filename'] for l in logs()}
    rows = []
    for bag in bags():
        start = datetime.fromisoformat(bag['start_time']) if bag['start_time'] else None
        res = results.get(bag['id'])
        head = (f'<h2>{html.escape(bag["filename"])}</h2><p class="m">'
                f'{start:%Y-%m-%d %H:%M:%S} &middot; {bag["duration_s"] or 0:.0f} s &middot; '
                f'<a href="{replay_link(origin, bag, None)}">replay whole bag</a></p>') if start else ''
        if res is None:
            rows.append(head + '<p class="m">matching flights...</p>')
            continue
        if not res['segs']:
            rows.append(head + '<p class="m">no flights (never armed)</p>')
            continue
        by_seg = {m['seg']: m for m in res['matches']}
        trs = []
        for i, s in enumerate(res['segs']):
            m = by_seg.get(i)
            if m:
                how = f'{m["arms"]} arm{"s" if m["arms"] > 1 else ""} lined up'
                if m.get('score') is not None:
                    how += f', motors {m["score"]:.2f}'
                log = (f'<a href="{dashboard}/log/{m["log_id"]}">'
                       f'{html.escape(names.get(m["log_id"], m["log_id"]))}</a>'
                       f'<span class="m"> ({how})</span>')
            else:
                log = '<span class="m">no Blackbox log matched</span>'
            at = clock(start, s['start_s'] - LEAD_S)
            trs.append(f'<tr><td>{i + 1}</td><td>{clock(start, s["start_s"]):%H:%M:%S}</td>'
                       f'<td>{s["end_s"] - s["start_s"]:.1f} s</td><td>{log}</td>'
                       f'<td><a class="b" href="{replay_link(origin, bag, at)}">Replay</a></td></tr>')
        rows.append(head + '<table><tr><th>Flight</th><th>Armed at</th><th>Length</th>'
                           '<th>Blackbox log</th><th></th></tr>' + ''.join(trs) + '</table>')
    note = f'<p class="m">Matching {html.escape(status["busy"])}...</p>' if status['busy'] else ''
    return f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Flight replays</title>
<style>body{{font:15px system-ui,sans-serif;margin:16px;max-width:1000px;background:#fff;color:#111}}
h2{{font-size:17px;margin:28px 0 2px}}.m{{color:#666;font-size:13px}}table{{border-collapse:collapse;width:100%}}
td,th{{text-align:left;padding:6px 8px;border-bottom:1px solid #ddd}}a.b{{background:#1565c0;color:#fff;
padding:4px 12px;border-radius:4px;text-decoration:none}}
@media (prefers-color-scheme:dark){{body{{background:#121212;color:#eee}}td,th{{border-color:#333}}}}</style>
</head><body><h1>Flight replays</h1><p class="m">Each <code>make drone</code> bag, cut into its flights
(armed stretches), each matched to its Blackbox log. Blackbox logs:
<a href="{dashboard}/logs">{dashboard}</a></p>{note}{"".join(rows)}</body></html>'''


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(WWW), **k)

    def end_headers(self):
        if self.path.split('?')[0] in ('/', '/index.html', '/replays'):
            self.send_header('Cache-Control', 'no-cache')   # a new layout reaches the browser
        super().end_headers()

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == '/' and not u.query:
            self.send_response(302)
            self.send_header('Location', '/replays')
            self.end_headers()
        elif u.path in ('/replays', '/replays/'):
            body = replays_page(self.headers.get('Host', f'localhost:{PORT}')).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif u.path.startswith('/bag/'):
            self.send_bag(u.path.split('/')[2])
        else:
            super().do_GET()

    def send_bag(self, bag_id):
        found = [b for b in bags() if b['id'] == bag_id]
        if not found or not Path(found[0]['path']).is_file():
            self.send_error(404, 'No such bag')
            return
        path = Path(found[0]['path'])
        size = path.stat().st_size
        start, end = 0, size - 1
        m = re.match(r'bytes=(\d*)-(\d*)$', self.headers.get('Range', ''))
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2)))
            self.send_response(206)
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        else:
            self.send_response(200)
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Type', 'application/octet-stream')
        self.send_header('Content-Length', str(end - start + 1))
        self.end_headers()
        with path.open('rb') as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                left -= len(chunk)

    def log_message(self, fmt, *args):
        pass   # quiet: Lichtblick makes many range requests


if __name__ == '__main__':
    threading.Thread(target=worker, daemon=True).start()
    print(f'Replays on http://0.0.0.0:{PORT}/replays, reading {DB}', flush=True)
    ThreadingHTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
