#!/usr/bin/env python3
"""
mtf_still.py - the MTF-02P at rest, at one measured height: noise for the sim.

`make bench-mtf HEIGHT=100 SURFACE=carpet` runs it. With the drone held still,
level, at a height measured with a tape (sensor to surface), it polls only the
rangefinder and the optical flow, as fast as the link allows (10-30 readings a
second instead of the 1-3 of the full bench), for SECONDS (60 by default), and
reports what the sim's sim.yaml needs:

  rangefinder  noise (std at rest, cm), bias (median minus the measured height),
               valid share, and how many readings were really new (INAV repeats
               a reading until the sensor sends the next one)
  flow         quality, and the spread of the flow rates at rest per axis. INAV
               sends whole degrees per second, so at rest they are usually all 0:
               that only bounds the noise (under about 0.5 deg/s, 0.009 rad/s)

Each run is kept in project/logs/measurements/mtf_still/<date>_<commit>/ with a line
in its history.csv. `make bench-mtf-summary` (--summary) groups every run by
surface and height. Commit the run folders: the team's earlier bench runs never
reached git.

Props off, battery in, drone level on something rigid (not held by hand), nothing
moving under the sensor, nothing else on the link (close the Configurator, the
dashboard, msp_gateway).
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import platform
import statistics
import struct
import sys
import time
from collections import defaultdict

import msp_bench as b

DEG = math.pi / 180.0
# INAV sends flow in whole deg/s: an all-zero axis at rest only says |noise| < 0.5 deg/s
FLOW_STEP_DPS = 1.0


def rel_uncertainty(n):
    """Relative uncertainty of a std from n independent readings (normal noise)."""
    return 1.0 / math.sqrt(2.0 * (n - 1)) if n > 1 else float("inf")


def still_stats(rf_codes, flow, height_cm=None):
    """
    Summarise one run at rest.

    rf_codes: INAV's rangefinder replies in cm, in order (<= 0 means no distance).
    flow: (quality, x_dps, y_dps) per reply. Returns the values for history.csv.
    """
    out = {}
    dist = [c for c in rf_codes if c > 0]
    out["rf_readings"] = len(rf_codes)
    out["rf_valid_pct"] = round(100.0 * len(dist) / len(rf_codes), 1) if rf_codes else 0.0
    if len(dist) >= 2:
        changes = sum(1 for a, c in zip(dist, dist[1:]) if a != c)
        out["rf_new_readings"] = changes + 1
        out["rf_median_cm"] = statistics.median(dist)
        out["rf_noise_cm"] = round(statistics.pstdev(dist), 3)
        out["rf_noise_unc_pct"] = round(100.0 * rel_uncertainty(changes + 1), 1)
        if height_cm is not None:
            out["rf_bias_cm"] = round(out["rf_median_cm"] - height_cm, 2)
    out["flow_readings"] = len(flow)
    if flow:
        out["flow_quality_median"] = statistics.median(q for q, _, _ in flow)
        for axis, i in (("x", 1), ("y", 2)):
            vals = [f[i] for f in flow]
            out[f"flow_{axis}_std_dps"] = round(statistics.pstdev(vals), 3)
            out[f"flow_{axis}_nonzero_pct"] = round(100.0 * sum(v != 0 for v in vals) / len(vals), 1)
        spread = max(out["flow_x_std_dps"], out["flow_y_std_dps"])
        if spread > 0:
            out["flow_noise_rad_s"] = round(spread * DEG, 4)
        else:   # every reading 0: below INAV's 1 deg/s step
            out["flow_noise_below_rad_s"] = round(FLOW_STEP_DPS / 2 * DEG, 4)
    return out


def collect(c, seconds, timeout, on_tick=None):
    """Poll the rangefinder and the flow in turn for `seconds`; return (rf_codes, flow, samples)."""
    cmds = [(b.MSP_SONAR_ALTITUDE, b.dec_sonar), (b.MSP2_INAV_OPTICAL_FLOW, b.dec_opflow)]
    rf, flow, samples = [], [], []
    t0 = last = time.perf_counter()
    while time.perf_counter() - t0 < seconds:
        for cmd, dec in cmds:
            try:
                p, _ = c.request(cmd, timeout=timeout)
                vals = dec(p)
            except b.MspTimeout:
                c.drain(0.02, 0.2)
                continue
            except (b.MspError, struct.error):
                continue
            t = time.perf_counter() - t0
            if cmd == b.MSP_SONAR_ALTITUDE:
                rf.append(vals["_rf_code"])
                samples.append((t, "rangefinder_cm", vals["_rf_code"]))
            else:
                flow.append((vals["flow_quality"], vals["flow_rate_x_dps"], vals["flow_rate_y_dps"]))
                for k in ("flow_quality", "flow_rate_x_dps", "flow_rate_y_dps"):
                    samples.append((t, k, vals[k]))
        if on_tick and time.perf_counter() - last >= 5.0:
            last = time.perf_counter()
            on_tick(time.perf_counter() - t0, len(rf), len(flow))
    return rf, flow, samples


def record(values, samples, a, link_name):
    """New run folder in the logbook: meta.json, samples.csv, values.json, a history line."""
    if str(b.SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(b.SCRIPTS_DIR))
    import logbook   # noqa: E402  (project/scripts/logbook.py)
    run = logbook.new_run("measurements", "mtf_still", {
        "note": a.note, "tool": "project/telemetry/mtf_still.py", "args": sys.argv[1:],
        "machine": platform.node(), "link": link_name,
        "height_cm": a.height_cm, "surface": a.surface})
    with open(os.path.join(run, "samples.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "item", "value"])
        w.writerows((f"{t:.4f}", k, v) for t, k, v in samples)
    logbook.write_json(os.path.join(run, "values.json"), values)
    logbook.append_history(run, {**values, "note": a.note})
    return run


def summary(history):
    """Print every run grouped by surface and height."""
    if not os.path.exists(history):
        print(f"No runs yet: {history}")
        return 1
    with open(history, newline="") as f:
        rows = list(csv.DictReader(f))
    groups = defaultdict(list)
    for r in rows:
        groups[(r.get("surface", "?"), float(r.get("height_cm") or 0))].append(r)

    def num(rs, key):
        vals = [float(r[key]) for r in rs if r.get(key) not in (None, "")]
        return statistics.median(vals) if vals else None

    def show(v, fmt):
        return format(v, fmt) if v is not None else "-"

    print(f"{'surface':10} {'height':>7} {'runs':>4} {'rf noise':>9} {'bias':>7} {'valid':>6} "
          f"{'new rf':>7} {'flow q':>6} {'flow noise':>14}")
    for (surface, h), rs in sorted(groups.items()):
        noise = num(rs, "flow_noise_rad_s")
        flow = f"{noise:.4f} rad/s" if noise is not None else (
            f"< {num(rs, 'flow_noise_below_rad_s') or 0:.4f}" if num(rs, "flow_noise_below_rad_s") else "-")
        print(f"{surface:10} {h:6.0f}  {len(rs):>4} {show(num(rs, 'rf_noise_cm'), '8.2f')}  "
              f"{show(num(rs, 'rf_bias_cm'), '+6.1f')} {show(num(rs, 'rf_valid_pct'), '5.0f')}% "
              f"{show(num(rs, 'rf_new_readings'), '7.0f')} {show(num(rs, 'flow_quality_median'), '6.0f')} "
              f"{flow:>14}")
    print("rf noise and bias in cm (medians over the runs); sim.yaml takes range_noise in m, "
          "flow_noise in rad/s")
    return 0


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--height-cm", type=float, help="sensor to surface, measured with a tape")
    ap.add_argument("--surface", help="what is under the sensor: carpet, table, ...")
    ap.add_argument("--seconds", type=float, default=60.0, help="how long to sample")
    ap.add_argument("--note", default="", help="anything else worth keeping (light, stand, ...)")
    ap.add_argument("--tcp", default=None, help="host:port (default 192.168.4.1:23, esp-link)")
    ap.add_argument("--serial", default=None, help="serial device instead of TCP")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--settle", type=float, default=0.2, help="seconds after opening the serial port")
    ap.add_argument("--force", action="store_true", help="open the serial port even if in use")
    ap.add_argument("--timeout", type=float, default=0.5, help="per-request timeout (s)")
    ap.add_argument("--connect-wait", type=float, default=15.0, help="seconds to wait for the first reply")
    ap.add_argument("--no-logbook", action="store_true", help="print only, keep nothing")
    ap.add_argument("--summary", action="store_true", help="print every kept run, grouped, and exit")
    a = ap.parse_args(argv)
    if not a.summary and (a.height_cm is None or not a.surface):
        ap.error("give --height-cm and --surface (make bench-mtf HEIGHT=100 SURFACE=carpet)")
    return a


def main(argv=None):
    a = parse_args(argv)
    if a.summary:
        return summary(str(b.TELEMETRY_DIR.parent / "logs" / "measurements" / "mtf_still" / "history.csv"))
    try:
        link = b.open_link(a)
    except OSError as e:
        print(f"Could not open the link: {e}")
        return 2
    c = b.MspClient(link)
    try:
        t_start = time.perf_counter()
        while c.exchange(b.MSP_API_VERSION, timeout=a.timeout)[0] is None:
            if time.perf_counter() - t_start > a.connect_wait:
                print(f"No reply from the flight controller on {link.name}")
                return 2
        print(f"MTF-02P at rest: {a.surface}, {a.height_cm:g} cm, {a.seconds:g} s on {link.name}. Keep it still.")
        rf, flow, samples = collect(c, a.seconds, a.timeout, on_tick=lambda t, n_rf, n_fl: print(
            f"  {t:4.0f} s: {n_rf} rangefinder, {n_fl} flow readings"))
    finally:
        link.close()
    values = {"height_cm": a.height_cm, "surface": a.surface, "seconds": a.seconds,
              **still_stats(rf, flow, a.height_cm)}
    for k, v in values.items():
        print(f"  {k:24} {v}")
    if not rf or values["rf_valid_pct"] == 0:
        print("No rangefinder distance: is the MTF-02P powered and set up (rangefinder_hardware = MSP)?")
    if not a.no_logbook:
        print(f"Kept in {record(values, samples, a, link.name)}  (commit it)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
