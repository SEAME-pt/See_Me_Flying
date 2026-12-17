"""
Replay a blackbox flight log through the INAV model, and say how far apart they fly (#324).

    ros2 run drone_sim blackbox_replay <log.csv> <diff_all.txt> [--csv <out.csv>]

No ROS here: plain Python, like inav_model, so it runs in unit tests too.

The log is a blackbox_decode CSV from the drone; the diff is the `diff all`
in force during that flight (the last one saved before it). Logs and diffs
are kept on the lab's Raspberry Pi, not in the repo.

What it does:

1. finds each stretch where INAV flew in NAV ALTHOLD (with SURFACE and
   POSHOLD as the log says), armed, for at least --min-seconds. The model
   flies only in NAV ALTHOLD and has no thrust model, so the takeoff in
   ANGLE is not replayed: each stretch starts with the model still, at the
   height the rangefinder read when the stretch began;
2. flies the model on the logged sticks (rcData), at --rate Hz;
3. compares, per stretch, the average and worst |model - flight| of:
   - height: model height against the rangefinder, which is what INAV's
     SURFACE height follows (it reads about 2 cm with the drone on the floor);
   - climb rate: against the rangefinder's own slope, smoothed. Not INAV's
     climb estimate, which can be off by several cm/s (16 Dec logs);
   - tilt: the model's tilt against the logged attitude;
   - speed: the model's horizontal speed against INAV's flow-based estimate
     (navVel). An estimate, not a measurement: the only one the log has.

The model takes INAV's estimate as perfect and replaces INAV's vertical speed
controller with a lag, so where the real drone sat below its target (13:51,
14:43 on 16 Dec), the replay shows the gap: that is #325's work.
"""

import argparse
import csv
from dataclasses import dataclass, replace
import math
import sys
from typing import Dict, FrozenSet, List, Optional, Sequence, TextIO, Tuple

from drone_sim.inav_model import G, InavModel, Settings, Sticks

# blackbox_decode column names (INAV 9.1), with the leading spaces stripped
TIME, MODES, RANGE = 'time (us)', 'flightModeFlags (flags)', 'surfaceRaw'
STICKS = ('rcData[0]', 'rcData[1]', 'rcData[2]', 'rcData[3]')    # roll, pitch, yaw, throttle
ATTITUDE = ('attitude[0]', 'attitude[1]', 'attitude[2]')        # deci-degrees
SPEED = ('navVel[0]', 'navVel[1]')                               # cm/s, north and east
NEEDED = (TIME, MODES, RANGE) + STICKS + ATTITUDE + SPEED

# Settings that change how the real drone flies but that the model has no part for yet.
NOT_MODELLED = ('throttle_scale', 'nav_mc_hover_thr', 'nav_mc_vel_z_p', 'nav_mc_vel_z_i',
                'nav_mc_vel_z_d', 'inav_w_z_baro_p', 'inav_w_z_baro_v', 'inav_w_z_surface_p',
                'inav_w_z_surface_v', 'failsafe_procedure')

SIGNALS = ('height', 'climb', 'tilt', 'speed')
UNITS = {'height': 'cm', 'climb': 'cm/s', 'tilt': 'deg', 'speed': 'cm/s'}
SCALE = {'height': 100.0, 'climb': 100.0, 'tilt': 1.0, 'speed': 100.0}


@dataclass(frozen=True)
class Sample:
    """One line of the log, in SI units (m, m/s, rad) and INAV's stick microseconds."""

    t: float                     # s since the first line
    sticks: Sticks
    modes: FrozenSet[str]
    height: Optional[float]      # m, the rangefinder; None when it had no reading
    roll: float
    pitch: float
    yaw: float
    speed: float                 # m/s, INAV's horizontal speed estimate


@dataclass
class Stretch:
    """Lines first..last (inclusive) flown in one set of navigation modes."""

    first: int
    last: int
    surface: bool
    poshold: bool


def parse_modes(text: str) -> FrozenSet[str]:
    """Return the mode names in a flightModeFlags cell ('ARM|ANGLE|NAVALTHOLD|SURFACE')."""
    return frozenset(word.strip() for word in text.split('|') if word.strip())


def read_log(stream: TextIO) -> List[Sample]:
    """Read a blackbox_decode CSV. Raises ValueError when a needed column is missing."""
    reader = csv.reader(stream)
    header = [name.strip() for name in next(reader)]
    missing = [name for name in NEEDED if name not in header]
    if missing:
        raise ValueError(f'not a blackbox_decode CSV with these columns: {", ".join(missing)}')
    col = {name: header.index(name) for name in NEEDED}
    samples: List[Sample] = []
    t0: Optional[float] = None
    for row in reader:
        if len(row) < len(header):
            continue        # a cut-off last line
        t_us = float(row[col[TIME]])
        t0 = t_us if t0 is None else t0
        roll, pitch, yaw, throttle = (int(float(row[col[name]])) for name in STICKS)
        cm = float(row[col[RANGE]])
        samples.append(Sample(
            t=(t_us - t0) / 1e6,
            sticks=Sticks(roll=roll, pitch=pitch, throttle=throttle, yaw=yaw),
            modes=parse_modes(row[col[MODES]]),
            height=cm / 100.0 if cm >= 0 else None,
            roll=math.radians(float(row[col[ATTITUDE[0]]]) / 10.0),
            pitch=math.radians(float(row[col[ATTITUDE[1]]]) / 10.0),
            yaw=math.radians(float(row[col[ATTITUDE[2]]]) / 10.0),
            speed=math.hypot(float(row[col[SPEED[0]]]), float(row[col[SPEED[1]]])) / 100.0))
    return samples


def find_stretches(samples: Sequence[Sample], min_seconds: float = 1.0) -> List[Stretch]:
    """Return the stretches flown armed in NAV ALTHOLD, each in one set of modes."""
    stretches: List[Stretch] = []
    current: Optional[Stretch] = None

    def close() -> None:
        if current is not None and \
                samples[current.last].t - samples[current.first].t >= min_seconds:
            stretches.append(current)

    for i, s in enumerate(samples):
        key = ('SURFACE' in s.modes, 'NAVPOSHOLD' in s.modes)
        flying = 'ARM' in s.modes and 'NAVALTHOLD' in s.modes
        if current is not None and flying and key == (current.surface, current.poshold):
            current.last = i
            continue
        close()
        current = Stretch(i, i, *key) if flying else None
    close()
    return stretches


def tilt_of(roll: float, pitch: float) -> float:
    """Return the angle (rad) between the drone's up axis and the vertical."""
    return math.acos(max(-1.0, min(1.0, math.cos(roll) * math.cos(pitch))))


def smoothed_slope(t: Sequence[float], y: Sequence[Optional[float]],
                   window: float) -> List[Optional[float]]:
    """Return dy/dt at each point: a straight-line fit over +-window/2 s. None without data."""
    out: List[Optional[float]] = []
    lo = hi = 0
    n = len(t)
    for i in range(n):
        while t[lo] < t[i] - window / 2:
            lo += 1
        while hi + 1 < n and t[hi + 1] <= t[i] + window / 2:
            hi += 1
        pts: List[Tuple[float, float]] = []
        for j in range(lo, hi + 1):
            yj = y[j]
            if yj is not None:
                pts.append((t[j], yj))
        if len(pts) < 3:
            out.append(None)
            continue
        mt = sum(p[0] for p in pts) / len(pts)
        my = sum(p[1] for p in pts) / len(pts)
        den = sum((p[0] - mt) ** 2 for p in pts)
        out.append(sum((p[0] - mt) * (p[1] - my) for p in pts) / den if den > 0 else None)
    return out


@dataclass
class Replay:
    """One stretch flown by the model beside the log, at the model's steps."""

    stretch: Stretch
    t: List[float]
    model: Dict[str, List[float]]
    flight: Dict[str, List[Optional[float]]]

    def stats(self) -> Dict[str, Tuple[float, float, float]]:
        """Return, per signal, (average |diff|, worst |diff|, time of the worst) in SI units."""
        out = {}
        for name in SIGNALS:
            pairs = [(t, abs(m - f)) for t, m, f in
                     zip(self.t, self.model[name], self.flight[name]) if f is not None]
            if not pairs:
                out[name] = (math.nan, math.nan, math.nan)
                continue
            worst = max(pairs, key=lambda p: p[1])
            out[name] = (sum(p[1] for p in pairs) / len(pairs), worst[1], worst[0])
        return out


def replay(samples: Sequence[Sample], stretch: Stretch, settings: Settings,
           rate_hz: float = 100.0, smooth_s: float = 0.3) -> Replay:
    """Fly the model through one stretch of the log. Raises ValueError with no height at all."""
    lines = samples[stretch.first:stretch.last + 1]
    start = next((s.height for s in lines if s.height is not None), None)
    if start is None:
        raise ValueError('no rangefinder reading in this stretch: nowhere to start the model')
    model = InavModel(replace(settings, surface=stretch.surface, poshold=stretch.poshold),
                      z=start, yaw=lines[0].yaw)
    step = 1.0 / rate_hz
    times: List[float] = []
    model_out: Dict[str, List[float]] = {name: [] for name in SIGNALS}
    flight_out: Dict[str, List[Optional[float]]] = {'height': [], 'tilt': [], 'speed': []}
    t_last = lines[0].t
    for s in lines[1:]:
        if s.t - t_last < step - 1e-9:
            continue
        state = model.step_sticks(s.t - t_last, s.sticks)
        t_last = s.t
        times.append(s.t)
        model_out['height'].append(state.z - model.ground)
        model_out['climb'].append(state.vz)
        model_out['tilt'].append(math.degrees(math.atan(math.hypot(*model.tilt) / G)))
        model_out['speed'].append(math.hypot(state.vx, state.vy))
        flight_out['height'].append(s.height)
        flight_out['tilt'].append(math.degrees(tilt_of(s.roll, s.pitch)))
        flight_out['speed'].append(s.speed)
    flight_out['climb'] = smoothed_slope(times, flight_out['height'], smooth_s)
    return Replay(stretch, times, model_out, flight_out)


def not_modelled(settings: Settings, diff_texts: Sequence[str]) -> List[str]:
    """Return what the diffs set that the model leaves out, worth a reader's notice."""
    notes = sorted({name for name in settings.ignored if name in NOT_MODELLED})
    logic = sum(1 for text in diff_texts for ln in text.splitlines()
                if ln.strip().startswith('logic '))
    if logic:
        notes.append(f'{logic} logic lines (the model runs none)')
    return notes


def write_csv(stream: TextIO, replays: Sequence[Replay]) -> None:
    """Write every step of every replay, for plotting: SI units, empty where the log had none."""
    out = csv.writer(stream)
    out.writerow(['stretch', 't'] + [f'{side}_{name}' for name in SIGNALS
                                     for side in ('model', 'flight')])
    for k, r in enumerate(replays, 1):
        for i, t in enumerate(r.t):
            row: List[object] = [k, f'{t:.3f}']
            for name in SIGNALS:
                f = r.flight[name][i]
                row += [f'{r.model[name][i]:.4f}', '' if f is None else f'{f:.4f}']
            out.writerow(row)


def report(replays: Sequence[Replay], samples: Sequence[Sample]) -> str:
    """Return the per-stretch table that main prints."""
    out = []
    for k, r in enumerate(replays, 1):
        st = r.stretch
        modes = 'NAV ALTHOLD' + ' + SURFACE' * st.surface + ' + POSHOLD' * st.poshold
        t0, t1 = samples[st.first].t, samples[st.last].t
        heights = [h for h in r.flight['height'] if h is not None]
        out.append(f'stretch {k}: {t0:.1f}-{t1:.1f} s, {modes}; '
                   f'model starts still at {r.model["height"][0] * 100:.0f} cm' if r.t else
                   f'stretch {k}: {t0:.1f}-{t1:.1f} s, too short to replay')
        if not r.t:
            continue
        out.append(f'  height, average: flight {sum(heights) / len(heights) * 100:.0f} cm, '
                   f'model {sum(r.model["height"]) / len(r.t) * 100:.0f} cm'
                   if heights else '  height: no rangefinder reading')
        out.append(f'  {"signal":<8}{"average |diff|":>16}{"worst |diff|":>14}{"at":>9}')
        for name, (avg, worst, when) in r.stats().items():
            if math.isnan(avg):
                out.append(f'  {name:<8}{"no data":>16}')
                continue
            unit, scale = UNITS[name], SCALE[name]
            out.append(f'  {name:<8}{avg * scale:>11.1f} {unit:<4}{worst * scale:>9.1f} {unit:<4}'
                       f'{when:>7.1f} s')
    return '\n'.join(out)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog='blackbox_replay',
        description='Replay a blackbox log through the INAV model and compare (#324).')
    parser.add_argument('log', help='blackbox_decode CSV')
    parser.add_argument('diff', nargs='+',
                        help="the drone's diff all for that flight (more files apply in order)")
    parser.add_argument('--rate', type=float, default=100.0, help='model steps per second')
    parser.add_argument('--min-seconds', type=float, default=1.0,
                        help='shortest NAV ALTHOLD stretch to replay')
    parser.add_argument('--csv', help='also write every step here, for plotting')
    args = parser.parse_args(argv)

    texts = []
    for path in args.diff:
        with open(path) as f:
            texts.append(f.read())
    try:
        settings = Settings.from_diff(*texts)
    except ValueError as e:
        print(f'blackbox_replay: {e}', file=sys.stderr)
        return 1
    try:
        with open(args.log, newline='') as f:
            samples = read_log(f)
    except ValueError as e:
        print(f'blackbox_replay: {args.log}: {e}', file=sys.stderr)
        return 1
    stretches = find_stretches(samples, args.min_seconds)
    if not stretches:
        print(f'blackbox_replay: {args.log}: no armed NAV ALTHOLD stretch of at least '
              f'{args.min_seconds} s: nothing the model can fly', file=sys.stderr)
        return 1
    replays = []
    for st in stretches:
        try:
            replays.append(replay(samples, st, settings, args.rate))
        except ValueError as e:
            print(f'blackbox_replay: stretch at {samples[st.first].t:.1f} s skipped: {e}',
                  file=sys.stderr)

    print(f'{args.log}: {samples[-1].t:.1f} s, {len(stretches)} stretch(es) in NAV ALTHOLD')
    notes = not_modelled(settings, texts)
    if notes:
        print('not modelled, set in the diff: ' + ', '.join(notes))
    print(report(replays, samples))
    if args.csv:
        with open(args.csv, 'w', newline='') as f:
            write_csv(f, replays)
        print(f'steps written to {args.csv}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
