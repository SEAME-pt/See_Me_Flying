"""ROS 2 bags (.mcap): index topics, extract numeric fields as time series, align with a Blackbox log.

Uses the pure-Python `rosbags` library, so the Pi needs no ROS install. Message definitions are read
from the bag itself (Jazzy stores them in the .mcap), so custom message types decode too.
"""
from __future__ import annotations

import dataclasses
import json
from datetime import datetime
from pathlib import Path

import numpy as np

MAX_ARRAY = 16          # arrays longer than this (images, point clouds, covariances…) are skipped
MAX_FIELDS = 200        # per topic
MAX_POINTS = 4000       # per series sent to the browser


class NotABag(ValueError):
    pass


def _reader(path: Path):
    from rosbags.highlevel import AnyReader
    from rosbags.typesys import Stores, get_typestore
    return AnyReader([path], default_typestore=get_typestore(Stores.ROS2_JAZZY))


# ---------------------------------------------------------------- field flattening
def _flatten(obj, prefix: str, out: list[tuple[str, tuple]], path: tuple) -> None:
    if len(out) >= MAX_FIELDS:
        return
    if isinstance(obj, (bool, np.bool_)):
        out.append((prefix, path))
    elif isinstance(obj, (int, float, np.integer, np.floating)):
        out.append((prefix, path))
    elif isinstance(obj, np.ndarray):
        if obj.dtype.kind in "biuf" and obj.size <= MAX_ARRAY:
            for i in range(obj.size):
                out.append((f"{prefix}[{i}]", path + (i,)))
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj[:4]):
            _flatten(v, f"{prefix}[{i}]", out, path + (i,))
    elif dataclasses.is_dataclass(obj):
        for f in dataclasses.fields(obj):
            if f.name.startswith("__"):
                continue
            _flatten(getattr(obj, f.name), f"{prefix}.{f.name}" if prefix else f.name, out, path + (f.name,))


def _get(obj, path: tuple):
    for p in path:
        obj = obj[p] if isinstance(p, int) else getattr(obj, p)
    return float(obj)


def _fields(msg) -> list[tuple[str, tuple]]:
    out: list[tuple[str, tuple]] = []
    _flatten(msg, "", out, ())
    # header.stamp.sec / nanosec are not useful to plot; keep everything else
    return [(n, p) for n, p in out if not n.startswith("header.stamp")]


# ---------------------------------------------------------------- index
def index(path: Path) -> dict:
    try:
        with _reader(path) as r:
            start_ns, end_ns = r.start_time, r.end_time
            topics = []
            for conn in r.connections:
                count = conn.msgcount
                fields: list[str] = []
                if count:
                    for c, _, raw in r.messages(connections=[conn]):
                        try:
                            fields = [n for n, _ in _fields(r.deserialize(raw, c.msgtype))]
                        except Exception:
                            fields = []
                        break
                topics.append({"topic": conn.topic, "type": conn.msgtype, "count": count,
                               "fields": fields})
    except NotABag:
        raise
    except Exception as e:
        raise NotABag(f"Could not read this as a ROS 2 .mcap bag ({e}).")
    dur = max((end_ns - start_ns) / 1e9, 0.0)
    for t in topics:
        t["hz"] = round(t["count"] / dur, 1) if dur > 0 else None
    topics.sort(key=lambda t: t["topic"])
    if not topics:
        raise NotABag("The bag has no topics.")
    return {"start_time": datetime.fromtimestamp(start_ns / 1e9).isoformat(timespec="milliseconds"),
            "start_ns": start_ns, "duration_s": round(dur, 2),
            "messages": int(sum(t["count"] for t in topics)), "topics": topics}


# ---------------------------------------------------------------- series
def _downsample(t: np.ndarray, cols: dict[str, np.ndarray]) -> dict:
    if len(t) > MAX_POINTS:
        edges = np.linspace(t[0], t[-1], MAX_POINTS + 1)
        b = np.clip(np.searchsorted(edges, t, side="right") - 1, 0, MAX_POINTS - 1)
        cnt = np.bincount(b, minlength=MAX_POINTS)
        keep = cnt > 0
        tt = (np.bincount(b, weights=t, minlength=MAX_POINTS)[keep] / cnt[keep])
        out = {"t": np.round(tt, 3).tolist()}
        for k, v in cols.items():
            fin = np.isfinite(v)
            s = np.bincount(b[fin], weights=v[fin], minlength=MAX_POINTS)
            n = np.bincount(b[fin], minlength=MAX_POINTS)
            with np.errstate(invalid="ignore", divide="ignore"):
                vv = (s / n)[keep]
            out[k] = [None if not np.isfinite(x) else round(float(x), 5) for x in vv]
        return out
    out = {"t": np.round(t, 3).tolist()}
    for k, v in cols.items():
        out[k] = [None if not np.isfinite(x) else round(float(x), 5) for x in v]
    return out


def topic_series(path: Path, topic: str, cache: Path | None = None) -> dict:
    """All numeric fields of one topic, time in seconds from the bag start (cached as JSON)."""
    if cache and cache.exists():
        return json.loads(cache.read_text())
    with _reader(path) as r:
        conns = [c for c in r.connections if c.topic == topic]
        if not conns:
            raise KeyError(topic)
        start = r.start_time
        ts: list[float] = []
        spec: list[tuple[str, tuple]] | None = None
        vals: list[list[float]] = []
        for c, stamp, raw in r.messages(connections=conns):
            msg = r.deserialize(raw, c.msgtype)
            if spec is None:
                spec = _fields(msg)
            row = []
            for _, p in spec:
                try:
                    row.append(_get(msg, p))
                except Exception:
                    row.append(np.nan)
            ts.append((stamp - start) / 1e9)
            vals.append(row)
    spec = spec or []
    arr = np.array(vals, dtype=float).reshape(len(ts), len(spec)) if ts else np.zeros((0, len(spec)))
    out = _downsample(np.array(ts, dtype=float), {n: arr[:, i] for i, (n, _) in enumerate(spec)})
    if cache:
        cache.write_text(json.dumps(out))
    return out


# ---------------------------------------------------------------- alignment
def best_offset(t_bb: np.ndarray, v_bb: np.ndarray, t_bag: np.ndarray, v_bag: np.ndarray,
                guess: float = 0.0, search: float = 600.0, hz: float = 20.0) -> tuple[float, float]:
    """Offset (s) such that bag time = Blackbox time + offset, found by cross-correlating the two
    signals (both normalised). Returns (offset, correlation 0..1)."""
    def prep(t, v):
        ok = np.isfinite(v)
        return t[ok], v[ok]
    t_bb, v_bb = prep(np.asarray(t_bb, float), np.asarray(v_bb, float))
    t_bag, v_bag = prep(np.asarray(t_bag, float), np.asarray(v_bag, float))
    if len(t_bb) < 10 or len(t_bag) < 10:
        raise ValueError("Not enough data in one of the two signals.")
    lo = min(t_bb[0], t_bag[0] - guess - search)
    hi = max(t_bb[-1], t_bag[-1] - guess + search)
    grid = np.arange(lo, hi, 1 / hz)
    a = np.interp(grid, t_bb, v_bb, left=np.nan, right=np.nan)
    b = np.interp(grid + guess, t_bag, v_bag, left=np.nan, right=np.nan)

    def norm(x):
        m = np.isfinite(x)
        y = np.zeros_like(x)
        if m.sum() > 1 and np.nanstd(x) > 0:
            y[m] = (x[m] - np.nanmean(x)) / np.nanstd(x)
        return y, m.astype(float)
    a, ma = norm(a)
    b, mb = norm(b)
    n = 1 << int(np.ceil(np.log2(2 * len(grid))))
    fa, fb = np.fft.rfft(a, n), np.fft.rfft(b, n)
    fma, fmb = np.fft.rfft(ma, n), np.fft.rfft(mb, n)
    xc = np.fft.irfft(fb * np.conj(fa), n)          # sum a(t) b(t+lag)
    ov = np.fft.irfft(fmb * np.conj(fma), n)         # overlapping samples per lag
    lags = np.arange(n)
    lags[lags > n // 2] -= n
    maxlag = int(search * hz)
    min_overlap = max(20, 0.3 * min(ma.sum(), mb.sum()))
    ok = (np.abs(lags) <= maxlag) & (ov > min_overlap)
    if not ok.any():
        raise ValueError("The two signals don't overlap within the search window.")
    score = np.where(ok, xc / np.maximum(ov, 1), -np.inf)
    k = int(np.argmax(score))
    return round(float(guess + lags[k] / hz), 2), round(float(min(max(score[k], 0), 1)), 3)
