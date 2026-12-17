"""ALTHOLD health check: is the height estimate trustworthy while ALTHOLD is on?

Checks (all during ALTHOLD, from 0.5 s after it engages):
  - height estimate (navPos[2]) vs rangefinder (surfaceRaw)
  - speed estimate bias: navVel[2] minus the vertical speed seen by the rangefinder
  - navFlags trust bits and whether SURFACE is following the rangefinder
  - vibration and the accelerometer's in-flight "extra g"
  - how well the height was held, and whether it sat in the ground cushion
"""
from __future__ import annotations

import numpy as np
import pandas as pd

ACC_1G = 2048.0
SERIES_HZ = 20

# navFlags bits (INAV blackbox). Bits 0-3 checked against our logs: bit 3 is set exactly
# while ALTHOLD+SURFACE is on. Bit 7 is also set during ALTHOLD; its meaning isn't confirmed.
NAV_BITS = {
    "alt_trusted": 0,
    "agl_trusted": 1,
    "pos_trusted": 2,
    "surface_following": 3,
    "heading_trusted": 5,
}

COLS = ["time (us)", "flightModeFlags (flags)", "navFlags", "navPos[2]", "navVel[2]", "navTgtPos[2]",
        "navTgtVel[2]", "surfaceRaw", "accVib", "accSmooth[2]", "motor[0]", "motor[1]", "motor[2]",
        "motor[3]", "mcVelAxisOut[2]", "mcVelAxisI[2]"]


def _r(x, nd=1):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if not np.isfinite(x) else round(x, nd)


def _level(value, ok, warn, absolute=True):
    if value is None:
        return "unknown"
    v = abs(value) if absolute else value
    return "ok" if v <= ok else "warn" if v <= warn else "bad"


def check(path: str) -> dict:
    header = {c.strip(): c for c in pd.read_csv(path, nrows=0).columns}
    use = [header[c] for c in COLS if c in header]
    df = pd.read_csv(path, usecols=use, low_memory=False)
    df.columns = df.columns.str.strip()
    t = (df["time (us)"] - df["time (us)"].iloc[0]).to_numpy(float) / 1e6
    fs = 1 / max(float(np.median(np.diff(t))), 1e-4)
    modes = df.get("flightModeFlags (flags)", pd.Series("", index=df.index)).astype(str)
    armed = modes.str.contains("ARM").to_numpy()
    hold = (modes.str.contains("NAVALTHOLD").to_numpy()) & armed
    out: dict = {"has_althold": bool(hold.sum() > fs * 0.3)}
    if not out["has_althold"]:
        return out

    i0 = int(np.argmax(hold))
    t_on = t[i0]
    i_end = i0 + int(np.argmin(hold[i0:])) if not hold[i0:].all() else len(t)
    seg = np.zeros(len(t), bool)
    seg[i0:i_end] = True
    settled = seg & (t > t_on + 0.5)
    rf = pd.to_numeric(df.get("surfaceRaw"), errors="coerce").to_numpy(float)
    rf_ok = (rf > 0) & (rf < 400)

    # true vertical speed from the rangefinder: median-filter spikes, smooth, differentiate
    w = max(3, int(fs * 0.2))
    rf_s = pd.Series(np.where(rf_ok, rf, np.nan)).rolling(w, center=True, min_periods=1).median() \
        .rolling(w, center=True, min_periods=1).mean().to_numpy()
    v_rf = np.gradient(rf_s, t)

    pos = df["navPos[2]"].to_numpy(float) if "navPos[2]" in df else np.full(len(t), np.nan)
    vel = df["navVel[2]"].to_numpy(float) if "navVel[2]" in df else np.full(len(t), np.nan)
    tgt = df["navTgtPos[2]"].to_numpy(float) if "navTgtPos[2]" in df else np.full(len(t), np.nan)
    m = settled & rf_ok
    n = int(m.sum())

    out["engaged_at_s"] = _r(t_on, 2)
    out["hold_s"] = _r(t[min(i_end, len(t)) - 1] - t_on, 1)
    out["engage_height_cm"] = _r(rf[i0], 0) if rf_ok[i0] else None
    out["target_cm"] = _r(np.nanmedian(tgt[settled]), 0) if settled.any() else None
    if n > fs * 0.3:
        out["height_median_cm"] = _r(np.median(rf[m]), 0)
        out["height_sd_cm"] = _r(np.std(rf[m]))
        out["height_min_cm"] = _r(np.min(rf[m]), 0)
        out["height_max_cm"] = _r(np.max(rf[m]), 0)
        out["below_target_cm"] = _r(out["target_cm"] - out["height_median_cm"], 0) if out["target_cm"] is not None else None
        out["near_floor_pct"] = _r(100 * np.mean(rf[m] < 8), 0)
        out["est_err_cm"] = _r(np.median(np.abs(pos[m] - rf[m])))
        out["speed_bias_cms"] = _r(np.median(vel[m] - v_rf[m]))
        out["speed_est_cms"] = _r(np.mean(vel[m]))
        out["speed_rf_cms"] = _r(np.mean(v_rf[m]))

    if "navFlags" in df:
        f = pd.to_numeric(df["navFlags"], errors="coerce").fillna(0).astype(int).to_numpy()
        out["flags_pct"] = {k: _r(100 * np.mean((f[settled] >> b) & 1), 0) for k, b in NAV_BITS.items()} if settled.any() else {}

    motors = [c for c in ("motor[0]", "motor[1]", "motor[2]", "motor[3]") if c in df]
    if motors and "accVib" in df:
        flying = armed & (df[motors].mean(axis=1).to_numpy() > 1150)
        if flying.any():
            out["vib_air"] = _r(np.median(df["accVib"].to_numpy(float)[flying]), 0)
            if "accSmooth[2]" in df:
                rest = ~flying & (np.arange(len(t)) < max(int(fs * 0.5), 1))
                base = np.mean(df["accSmooth[2]"].to_numpy(float)[rest]) if rest.any() else ACC_1G
                out["extra_g_pct"] = _r(100 * (np.mean(df["accSmooth[2]"].to_numpy(float)[flying]) / base - 1))

    # verdicts
    v = []
    def add(key, label, level, text):
        v.append({"key": key, "label": label, "level": level, "text": text})

    eh = out.get("engage_height_cm")
    add("engage", "Engaged in the air", "unknown" if eh is None else "ok" if eh >= 25 else "warn",
        "No rangefinder reading when ALTHOLD engaged." if eh is None else
        f"ALTHOLD engaged at {eh:.0f} cm." + ("" if eh >= 25 else " That's in the ground cushion: engage above ~30 cm."))
    e = out.get("est_err_cm")
    add("est", "Height estimate follows the rangefinder", _level(e, 5, 15),
        "Not enough rangefinder data." if e is None else f"Estimate and rangefinder differ by {e:.1f} cm (median).")
    b = out.get("speed_bias_cms")
    add("bias", "Speed estimate unbiased", _level(b, 3, 6),
        "Not enough rangefinder data." if b is None else
        f"Speed estimate is off by {b:+.1f} cm/s ({'reads climbing' if b > 0 else 'reads sinking'} when it isn't)."
        + ("" if abs(b) <= 3 else " ALTHOLD will settle away from its target by about this much."))
    fp = out.get("flags_pct", {})
    sf = fp.get("surface_following")
    add("surface", "SURFACE following the rangefinder", "unknown" if sf is None else "ok" if sf >= 95 else "warn" if sf >= 70 else "bad",
        "No navFlags in this log." if sf is None else f"Surface-following flag set {sf:.0f}% of the hold; altitude trusted {fp.get('alt_trusted', 0):.0f}%.")
    vib = out.get("vib_air")
    add("vib", "Vibration", "unknown" if vib is None else "ok" if vib <= 2500 else "warn" if vib <= 3500 else "bad",
        "No vibration data." if vib is None else f"accVib {vib:.0f} in the air (target under 2,500)"
        + (f"; accelerometer reads {out['extra_g_pct']:+.1f}% g." if out.get("extra_g_pct") is not None else "."))
    sd, bt = out.get("height_sd_cm"), out.get("below_target_cm")
    if sd is None:
        add("hold", "Height held", "unknown", "Not enough rangefinder data.")
    else:
        lvl = "ok" if sd <= 5 and abs(bt or 0) <= 8 else "warn" if sd <= 12 and abs(bt or 0) <= 15 else "bad"
        txt = f"Held {out['height_median_cm']:.0f} cm (range {out['height_min_cm']:.0f}–{out['height_max_cm']:.0f}, ±{sd:.0f} cm) against a target of {out['target_cm']:.0f} cm."
        if out.get("near_floor_pct", 0) >= 30:
            lvl, txt = "bad", txt + f" It spent {out['near_floor_pct']:.0f}% of the hold under 8 cm: sitting in the ground cushion."
        add("hold", "Height held", lvl, txt)
    out["verdicts"] = v

    # chart series around the hold, 20 Hz
    lo, hi = max(t_on - 0.3, 0), t[min(i_end, len(t)) - 1] + 0.3   # outside the hold the estimate is baro-based
    win = (t >= lo) & (t <= hi)
    bins = (t[win] * SERIES_HZ).round().astype(int)
    frame = pd.DataFrame({"rf": np.where(rf_ok, rf, np.nan)[win], "pos": pos[win], "tgt": np.where(seg, tgt, np.nan)[win],
                          "vel": vel[win], "vrf": v_rf[win], "b": bins})
    g = frame.groupby("b").mean()
    out["series"] = {"t": [round(i / SERIES_HZ, 2) for i in g.index], "hold": [round(t_on, 2), round(hi - 0.3, 2)]}
    for c in ("rf", "pos", "tgt", "vel", "vrf"):
        out["series"][c] = [None if not np.isfinite(x) else round(float(x), 1) for x in g[c].to_numpy()]
    return out
