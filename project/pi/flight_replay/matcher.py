"""Match the flights inside a ROS bag to Blackbox logs (copied from the Blackbox dashboard, Dec 15).

A bag from `make drone` covers a whole session; INAV writes one Blackbox log per arm. So the bag is cut
into its armed stretches (fc/status armed) and each stretch is matched to a log.

The Blackbox file names carry the download time, not the flight time, so times can't be compared
directly. What both sides do share is the spacing between arms: `time (us)` in a Blackbox CSV is the
FC's uptime, so every log from one power-on sits on the same clock, and the bag sees the same arms
on its own clock. For each power-on the matcher tries every (stretch, log) pair as the anchor, keeps
the offset that lines up the most arms with similar lengths, then fine-tunes each pair by
cross-correlating motor 1 (Blackbox motor[0] vs bag fc/motors motors[0]).
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

import numpy as np

STATUS_TOPIC = "/fc/status"
MOTORS_TOPIC = "/fc/motors"
START_TOL_S = 1.5        # fc/status comes at ~10 Hz over Wi-Fi, with gaps
MIN_ARM_S = 0.3          # shorter "arms" are status glitches
# A log's flight_time is when it was pulled off the FC: after the flight, usually the same day.
# The slack covers two laptops' clocks disagreeing.
DOWNLOAD_SLACK = timedelta(minutes=10)
DOWNLOAD_WITHIN = timedelta(hours=36)


# ------------------------------------------------ from the Blackbox dashboard's app/bags.py (Dec 15)
def _reader(path: Path):
    from rosbags.highlevel import AnyReader
    from rosbags.typesys import Stores, get_typestore
    return AnyReader([path], default_typestore=get_typestore(Stores.ROS2_JAZZY))


def bag_armed(path: Path) -> list[dict]:
    """Armed stretches of a bag, in seconds from the bag start: [{start_s, end_s}]."""
    with _reader(path) as r:
        conns = [c for c in r.connections if c.topic == STATUS_TOPIC]
        if not conns:
            return []
        start = r.start_time
        segs, on = [], None
        last = 0.0
        for c, stamp, raw in r.messages(connections=conns):
            t = (stamp - start) / 1e9
            armed = bool(getattr(r.deserialize(raw, c.msgtype), "armed", False))
            if armed and on is None:
                on = t
            elif not armed and on is not None:
                segs.append((on, t))
                on = None
            last = t
        if on is not None:
            segs.append((on, last))
    return [{"start_s": round(a, 3), "end_s": round(b, 3)} for a, b in segs if b - a >= MIN_ARM_S]


def log_span(csv_path: str) -> tuple[float, float] | None:
    """First and last `time (us)` of a Blackbox CSV, in seconds of FC uptime. Reads only the ends of the file."""
    with open(csv_path, "rb") as fh:
        header = fh.readline().decode(errors="replace").split(",")
        cols = [c.strip() for c in header]
        if "time (us)" not in cols:
            return None
        i = cols.index("time (us)")
        first = fh.readline().decode(errors="replace").split(",")
        fh.seek(0, 2)
        size = fh.tell()
        fh.seek(max(0, size - 65536))
        lines = [ln for ln in fh.read().decode(errors="replace").splitlines() if ln.strip()]
    try:
        t0 = float(first[i])
        t1 = next(float(ln.split(",")[i]) for ln in reversed(lines) if len(ln.split(",")) > i
                  and ln.split(",")[i].strip().lstrip("-").isdigit())
    except (ValueError, IndexError, StopIteration):
        return None
    return t0 / 1e6, t1 / 1e6


def power_ons(logs: list[dict]) -> list[list[dict]]:
    """Split logs (each with t0/t1 uptime) into power-ons: same download session, uptime keeps growing."""
    logs = sorted(logs, key=lambda l: (l.get("flight_time") or "", l.get("seq") or 0))
    groups: list[list[dict]] = []
    for l in logs:
        g = groups[-1] if groups else None
        if g and g[-1].get("flight_time") == l.get("flight_time") and l["t0"] >= g[-1]["t1"]:
            g.append(l)
        else:
            groups.append([l])
    return groups


def _dur_ok(seg_dur: float, log_dur: float) -> bool:
    # the bag's arm stretch runs ~0.1-0.2 s longer (status polling); allow for a late poll
    return abs(seg_dur - log_dur) <= 0.6 + 0.05 * log_dur


def _downloaded_after(seg: dict, log: dict, bag_start: datetime | None) -> bool:
    if bag_start is None or not log.get("flight_time"):
        return True
    flown = bag_start + timedelta(seconds=seg["start_s"])
    got = datetime.fromisoformat(log["flight_time"])
    return flown - DOWNLOAD_SLACK <= got <= flown + DOWNLOAD_WITHIN


def match_group(segs: list[dict], group: list[dict], bag_start: datetime | None = None) -> list[tuple]:
    """Candidate offsets (bag time = uptime + offset) for one power-on, best first:
    [(key, offset, [(segment index, log index, start error s)])]."""
    cands_out: dict[tuple, tuple] = {}
    for si, s in enumerate(segs):
        for li, l in enumerate(group):
            if not _dur_ok(s["end_s"] - s["start_s"], l["t1"] - l["t0"]):
                continue
            off = s["start_s"] - l["t0"]
            pairs, used = [], set()
            for lj, m in enumerate(group):
                want = m["t0"] + off
                cands = [(abs(x["start_s"] - want), sj) for sj, x in enumerate(segs)
                         if sj not in used and abs(x["start_s"] - want) <= START_TOL_S
                         and _dur_ok(x["end_s"] - x["start_s"], m["t1"] - m["t0"])
                         and _downloaded_after(x, m, bag_start)]
                if cands:
                    err, sj = min(cands)
                    used.add(sj)
                    pairs.append((sj, lj, err))
            # most pairs, then the longest matched time (a lone short arm proves little), then least error
            if not pairs:
                continue
            matched_s = sum(group[lj]["t1"] - group[lj]["t0"] for _, lj, _ in pairs)
            key = (len(pairs), round(matched_s, 1), -round(sum(e for *_, e in pairs), 3))
            sig = tuple(sorted((sj, lj) for sj, lj, _ in pairs))
            if sig not in cands_out or key > cands_out[sig][0]:
                cands_out[sig] = (key, off, pairs)
    return sorted(cands_out.values(), key=lambda c: c[0], reverse=True)


def match(segs: list[dict], logs: list[dict], bag_start: datetime | None = None,
          verify: Callable[[int, str, float], tuple[float, float] | None] | None = None) -> list[dict]:
    """Assign bag stretches to logs. `logs` need id, flight_time, seq, t0, t1.

    `verify(segment index, log id, offset)` cross-correlates the motors around that offset and returns
    (better offset, correlation 0..1), or None. It fine-tunes every pair, and decides between logs
    that only line up one arm (a power-on with a single log matches on its length alone).

    Returns [{seg, log_id, offset_s, arms, score}] where offset_s follows the dashboard's convention
    (bag time = Blackbox time from the log's first row + offset_s), arms is how many arms of that
    power-on lined up, and score the motor correlation (None if not checked)."""
    groups = [(g, match_group(segs, g, bag_start)) for g in power_ons(logs)]
    groups = [(g, c) for g, c in groups if c]
    results, taken, used = [], set(), set()

    def checked(sj: int, log: dict, off: float) -> tuple[float, float | None]:
        guess = log["t0"] + off
        v = verify(sj, log["id"], guess) if verify else None
        if v and v[1] >= 0.5 and abs(v[0] - guess) <= 0.5:
            return v[0], v[1]
        return guess, (v[1] if v else None)

    # power-ons that line up two or more arms: the most arms pick first
    multi = sorted(((g, c) for g, c in groups if c[0][0][0] >= 2), key=lambda gc: gc[1][0][0], reverse=True)
    for g, cands in multi:
        for (n, _, _), off, pairs in cands:
            if n < 2:
                break
            if any(sj in taken for sj, _, _ in pairs):
                continue
            for sj, lj, _ in pairs:
                o, score = checked(sj, g[lj], off)
                taken.add(sj)
                used.add(g[lj]["id"])
                results.append({"seg": sj, "log_id": g[lj]["id"], "offset_s": round(o, 3), "arms": n,
                                "score": score})
            break

    # single arms: every (stretch, log) that fits on length, ranked on the motors
    singles = []
    for g, cands in groups:
        for (n, matched_s, _), off, pairs in cands:
            if n != 1 or matched_s < 3:          # a short lone arm proves nothing
                continue
            sj, lj, err = pairs[0]
            if sj in taken or g[lj]["id"] in used:
                continue
            guess = g[lj]["t0"] + off
            v = verify(sj, g[lj]["id"], guess) if verify else None
            if verify and not v:
                continue
            if v:
                shift = abs(v[0] - guess)
                if v[1] < 0.5 or shift > 1.0:
                    continue
                singles.append((v[1] - 0.3 * shift, sj, g[lj]["id"], v[0], v[1]))
            else:
                singles.append((-err, sj, g[lj]["id"], guess, None))
    for _, sj, log_id, o, score in sorted(singles, reverse=True):
        if sj in taken or log_id in used:
            continue
        taken.add(sj)
        used.add(log_id)
        results.append({"seg": sj, "log_id": log_id, "offset_s": round(o, 3), "arms": 1, "score": score})
    return sorted(results, key=lambda r: r["seg"])


def refine(t_bb, v_bb, t_bag, v_bag, guess: float) -> tuple[float, float] | None:
    """Best offset within 3 s of `guess` on the motor signal, and its correlation."""
    try:
        return best_offset(np.asarray(t_bb, float), np.asarray(v_bb, float),
                           np.asarray(t_bag, float), np.asarray(v_bag, float), guess=guess, search=3.0)
    except ValueError:
        return None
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
