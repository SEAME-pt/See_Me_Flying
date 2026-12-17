"""Parse a decoded INAV Blackbox CSV: per-log metrics + downsampled series for charts.

Everything here is pure: give it a path, get back dicts. No database, no web.
"""
from __future__ import annotations

import re
from datetime import datetime

import numpy as np
import pandas as pd

ACC_1G = 2048.0          # accSmooth units per 1 g (INAV)
SERIES_HZ = 20           # chart resolution
AIRBORNE_CM = 25         # rangefinder reading above this = clearly in the air
SPIN_MOTOR = 1180        # average motor output above this = motors driving, not idling
PROPS_ON_VIB = 1500      # accVib with motors driving: props on ~2000+, props off ~600-900
ANALYSIS_VERSION = 2     # bump when the classification below changes (stored logs are re-checked)
RF_VALID = (15, 500)     # rangefinder readings trusted for height comparisons

# Columns we use if present (INAV 9 blackbox_decode names)
WANTED = [
    "time (us)", "navPos[2]", "navVel[2]", "navTgtPos[2]", "navTgtVel[2]", "navEPV",
    "BaroAlt (cm)", "surfaceRaw", "accSmooth[0]", "accSmooth[1]", "accSmooth[2]", "accVib",
    "gyroADC[0]", "gyroADC[1]", "gyroADC[2]", "attitude[0]", "attitude[1]", "attitude[2]",
    "rcData[0]", "rcData[1]", "rcData[2]", "rcData[3]", "rcCommand[3]",
    "motor[0]", "motor[1]", "motor[2]", "motor[3]",
    "vbat (V)", "amperage (A)", "flightModeFlags (flags)", "failsafePhase (flags)",
    "mspOverrideFlags", "stateFlags (flags)",
]

# Flight modes we highlight in charts (bit -> name)
MODE_BITS = {
    "ARM": 1, "ANGLE": 2, "NAVALTHOLD": 4, "SURFACE": 8, "NAVPOSHOLD": 16,
    "FAILSAFE": 32, "MSPRCOVERRIDE": 64, "MANUAL": 128,
}

FILENAME_TIME = re.compile(r"(\d{4}-\d{2}-\d{2})[_ T](\d{2})(\d{2})(\d{2})(?:\.(\d+))?")


class NotABlackboxCSV(ValueError):
    pass


def flight_time_from_name(name: str) -> tuple[str | None, int]:
    """'blackbox_log_2026-12-14_140158.02.csv' -> ('2026-12-14T14:01:58', 2)."""
    m = FILENAME_TIME.search(name)
    if not m:
        m2 = re.search(r"\.(\d+)\.csv$", name)
        return None, int(m2.group(1)) if m2 else 0
    d, hh, mm, ss, seq = m.groups()
    return f"{d}T{hh}:{mm}:{ss}", int(seq) if seq else 0


def _read(path: str) -> pd.DataFrame:
    with open(path, "r", errors="replace") as f:
        header = [c.strip() for c in f.readline().split(",")]
    if "time (us)" not in header or "loopIteration" not in header:
        raise NotABlackboxCSV("This does not look like a decoded INAV Blackbox CSV "
                              "(no 'loopIteration' / 'time (us)' columns).")
    use = [c for c in WANTED if c in header]
    df = pd.read_csv(path, skipinitialspace=True, usecols=lambda c: c.strip() in use,
                     low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    if len(df) < 2:
        raise NotABlackboxCSV("The CSV has no data rows.")
    df["t"] = (df["time (us)"] - df["time (us)"].iloc[0]) / 1e6
    return df


def _modes(df: pd.DataFrame) -> pd.Series:
    if "flightModeFlags (flags)" not in df:
        return pd.Series(0, index=df.index)
    s = df["flightModeFlags (flags)"].astype(str)
    out = pd.Series(0, index=df.index, dtype="int64")
    for name, bit in MODE_BITS.items():
        out |= s.str.contains(rf"(?:^|\|){name}(?:\||$)", regex=True).astype("int64") * bit
    if "failsafePhase (flags)" in df:
        fs = ~df["failsafePhase (flags)"].astype(str).isin(["IDLE", "0", "nan"])
        out |= fs.astype("int64") * MODE_BITS["FAILSAFE"]
    return out


def _med(s) -> float | None:
    s = pd.Series(s).dropna()
    return None if s.empty else float(s.median())


def _r(x, nd=0):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    return round(float(x), nd) if nd else int(round(float(x)))


def analyse(path: str) -> dict:
    """Return {'metrics': {...}, 'events': [...], 'series': {...}, 'rows': n, 'columns': [...]}"""
    df = _read(path)
    t = df["t"]
    dur = float(t.iloc[-1])
    modes = _modes(df)
    df["modes"] = modes
    motors = [c for c in ("motor[0]", "motor[1]", "motor[2]", "motor[3]") if c in df]
    if motors:
        df["motAvg"] = df[motors].mean(axis=1)

    armed = df[(t > 2) | (dur <= 4)]
    rf = df["surfaceRaw"] if "surfaceRaw" in df else pd.Series(np.nan, index=df.index)
    fs_hz = 1 / max(float(np.median(np.diff(t.values))), 1e-4)
    # smooth out single-sample rangefinder spikes before deciding "airborne"
    rf_s = rf.rolling(max(3, int(fs_hz * 0.2)), center=True, min_periods=1).median()
    high = rf_s > AIRBORNE_CM
    spin = (df["motAvg"] > SPIN_MOTOR) if motors else pd.Series(False, index=df.index)
    spin_s = float(spin.sum() / fs_hz)
    vib_spin = float(df.loc[spin, "accVib"].median()) if ("accVib" in df and spin.any()) else None
    props_on = vib_spin is None or vib_spin >= PROPS_ON_VIB

    m: dict = {"duration_s": _r(dur, 2), "rows": int(len(df)), "analysis_version": ANALYSIS_VERSION}
    m["max_height_cm"] = _r(rf_s.max()) if rf.notna().any() else None
    m["props_on"] = bool(props_on) if spin.any() else None
    # kind:
    #   flight = props on and motors driving for >= 0.4 s (includes hovers in the ground cushion, 2-10 cm)
    #   hand   = moved above 25 cm or motors driving with props off (carried / held / props-off tests)
    #   bench  = props-off motor runs on the table, or a long arm that never left the floor
    #   short  = brief arm, nothing happened
    if spin_s >= 0.4 and props_on:
        m["kind"] = "flight"
        air = df[spin]
    elif high.sum() > fs_hz * 0.3:
        m["kind"] = "hand"
        air = df[high]
    elif spin_s >= 0.4:
        m["kind"] = "bench"
        air = df.iloc[0:0]
    else:
        m["kind"] = "bench" if dur >= 10 else "short"
        air = df.iloc[0:0]
    m["airborne"] = m["kind"] == "flight"
    m["airborne_s"] = _r(spin_s if m["airborne"] else 0, 1)
    if m["airborne"]:
        hov = float(rf_s[spin].median()) if rf.notna().any() else None
        m["hover_median_cm"] = _r(hov)
        m["low_flight"] = bool(hov is not None and hov < 10 and high.sum() <= fs_hz * 0.3)
    if "accVib" in df:
        m["vib_median"] = _r(armed["accVib"].median())
        m["vib_air_median"] = _r(air["accVib"].median()) if m["airborne"] else None
    if "accSmooth[2]" in df:
        m["accz_armed_g"] = _r(armed["accSmooth[2]"].mean() / ACC_1G, 3)
    if motors:
        m["motor_avg"] = _r(armed["motAvg"].mean())
        m["motor_max"] = _r(df[motors].max().max())
    if "vbat (V)" in df and df["vbat (V)"].notna().any():
        m["vbat_min"] = _r(df["vbat (V)"].min(), 2)

    # height estimate vs rangefinder
    if "navPos[2]" in df and rf.notna().any():
        v = df[(rf > RF_VALID[0]) & (rf < RF_VALID[1])]
        if len(v) > fs_hz * 0.5:
            m["height_err_cm"] = _r(_med((v["navPos[2]"] - v["surfaceRaw"]).abs()))
            if "BaroAlt (cm)" in df:
                m["baro_err_cm"] = _r(_med((v["BaroAlt (cm)"] - v["surfaceRaw"]).abs()))
        alt = (modes & MODE_BITS["NAVALTHOLD"]) > 0
        if alt.any():
            t_on = float(t[alt].iloc[0])
            m["althold_on_s"] = _r(t_on, 2)
            m["althold_on_height_cm"] = _r(rf[alt].iloc[0])
            va = df[alt & (t > t_on + 0.5) & (rf > RF_VALID[0]) & (rf < RF_VALID[1])]
            if len(va) > fs_hz * 0.5:
                m["althold_err_cm"] = _r(_med((va["navPos[2]"] - va["surfaceRaw"]).abs()))

    # bench drift (sat still): estimate after 25 s
    if not m["airborne"] and dur >= 25 and "navPos[2]" in df:
        row = df.iloc[(t - 25).abs().argmin()]
        m["est_after_25s_cm"] = _r(row["navPos[2]"])
        if "navVel[2]" in df:
            m["vz_after_25s_cms"] = _r(row["navVel[2]"])

    # wobble while airborne
    if m["kind"] == "flight" and "gyroADC[0]" in df and len(air) > 256:
        g = air["gyroADC[0]"].values - air["gyroADC[0]"].mean()
        sp = np.abs(np.fft.rfft(g * np.hanning(len(g))))
        fr = np.fft.rfftfreq(len(g), 1 / fs_hz)
        k = fr > 3
        m["wobble_roll_sd"] = _r(air["gyroADC[0]"].std())
        m["wobble_pitch_sd"] = _r(air["gyroADC[1]"].std()) if "gyroADC[1]" in df else None
        m["wobble_peak_hz"] = _r(fr[k][np.argmax(sp[k])], 1) if k.any() else None

    # failsafe
    fsm = (modes & MODE_BITS["FAILSAFE"]) > 0
    if fsm.any():
        t0 = float(t[fsm].iloc[0])
        m["failsafe_at_s"] = _r(t0, 2)
        m["failsafe_to_end_s"] = _r(dur - t0, 2)

    seen = [n for n, b in MODE_BITS.items() if ((modes & b) > 0).any() and n != "ARM"]
    m["modes_seen"] = seen

    # mode-change events
    events = []
    prev = None
    raw_modes = df["flightModeFlags (flags)"].astype(str) if "flightModeFlags (flags)" in df else None
    if raw_modes is not None:
        changes = raw_modes.ne(raw_modes.shift())
        for i in df.index[changes]:
            val = raw_modes[i]
            if val != prev:
                events.append({"t": _r(t[i], 2), "modes": val.replace("|", " · ") if val not in ("0", "nan") else "disarmed",
                               "height_cm": _r(rf[i]) if pd.notna(rf[i]) else None})
                prev = val
            if len(events) > 200:
                break

    # downsampled series
    step = 1 / SERIES_HZ
    b = (t / step).round().astype(int)
    cols = [c for c in ["surfaceRaw", "navPos[2]", "BaroAlt (cm)", "navVel[2]", "navTgtVel[2]",
                        "accVib", "accSmooth[2]", "gyroADC[0]", "gyroADC[1]", "attitude[0]",
                        "attitude[1]", "rcData[0]", "rcData[1]", "rcData[2]", "rcData[3]",
                        "rcCommand[3]", "vbat (V)", "navEPV", "motAvg"] + motors if c in df]
    g = df.groupby(b)
    s = g[cols].mean()
    s["modes"] = g["modes"].agg(lambda x: int(np.bitwise_or.reduce(x.values)))
    if "surfaceRaw" in s:
        s.loc[s["surfaceRaw"] <= 5, "surfaceRaw"] = np.nan   # no valid reading
    series = {"t": [round(i * step, 2) for i in s.index]}
    for c in s.columns:
        vals = s[c].astype(float).round(3 if c in ("accSmooth[2]", "vbat (V)") else 1)
        series[c] = [None if not np.isfinite(x) else x for x in vals.tolist()]

    return {"metrics": m, "events": events, "series": series,
            "rows": int(len(df)), "columns": list(pd.read_csv(path, nrows=0).columns.str.strip())}


def parse_iso(s: str | None) -> str | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s).isoformat(timespec="seconds")
    except ValueError:
        return None
