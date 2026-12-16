"""
Print how the real drone would fly a command, by INAV's rules (inav_model), no Gazebo.

  ros2 run drone_sim inav_response goto --diff DRONE.txt
  ros2 run drone_sim inav_response goto --diff DRONE.txt --diff ROS.txt
  ros2 run drone_sim inav_response step --axis z --diff DRONE.txt --set rc_expo=0

DRONE.txt: the drone's `diff all` (project/hardware/flight-controller/), ROS.txt
the settings our stack needs (INAV_for_ROS_flight.txt there). Each --diff is
applied in order over INAV's defaults, then each --set name=value (any field of
inav_model.Settings, by INAV's CLI name).

goto: the mission's Goto from a hover at 1.2 m (sim.yaml defaults: speed 0.3 m/s,
kp_xy 1.0, tolerance 0.10 m): speed = min(speed, kp_xy x distance left), sticks
centred once within the tolerance. step: one axis (x, z or yaw) at --speed for
--hold seconds, then centred. Both send a command every 0.1 s, like the Wi-Fi
link, and fly it at 100 Hz.
"""

import argparse
from dataclasses import fields
import math
import sys
from typing import Callable, List, Optional, Tuple

from drone_sim.inav_model import apply_diff, InavModel, Settings, State

DT = 0.01          # s, one INAV loop
LINK_PERIOD = 0.1  # s, fc_bridge sends sticks once per poll cycle
PRINT_EVERY = 0.5  # s
SETTLED = 0.01     # m/s (rad/s for yaw): slower than this counts as stopped
HOVER = 1.2        # m, where both start: the mission's target_h

Setpoint = Tuple[float, float, float, float]     # x, y, z (m/s), yaw rate (rad/s)
Log = List[Tuple[float, Setpoint, State]]       # time, setpoint held, state


def settings_from(diffs: List[str], pairs: List[str]) -> Settings:
    """Return INAV's defaults with the diff files, then the name=value pairs, applied."""
    texts = []
    for path in diffs:
        try:
            with open(path) as f:
                texts.append(f.read())
        except OSError as e:
            raise SystemExit(f'--diff {path}: {e.strerror}')
    names = {f.name for f in fields(Settings)} - {'ignored'}
    for pair in pairs:
        name, _, value = pair.partition('=')
        if name not in names or not value:
            raise SystemExit(f'--set {pair}: expected name=value, name one of: '
                             + ', '.join(sorted(names)))
        texts.append(f'set {name} = {value}')
    try:
        return apply_diff(Settings(), *texts)
    except ValueError as e:
        raise SystemExit(str(e))


def fly(settings: Settings, command: Callable[[float, State], Setpoint],
        seconds: float, z: float = 0.0) -> Log:
    """Fly command(t, state) -> (x, y, z, yaw_rate), sent every LINK_PERIOD; log every step."""
    model = InavModel(settings, z=z)
    log: Log = []
    held: Setpoint = (0.0, 0.0, 0.0, 0.0)
    next_send = 0.0
    state = model.state()
    for i in range(int(round(seconds / DT))):
        t = i * DT
        if t >= next_send - 1e-9:
            held = command(t, state)
            next_send += LINK_PERIOD
        state = model.step(DT, *held)
        log.append((t + DT, held, state))
    return log


def goto(args) -> List[str]:
    done: List[Optional[float]] = [None]

    def command(t: float, state: State) -> Setpoint:
        left = args.distance - state.x
        if done[0] is None and abs(left) <= args.tolerance:
            done[0] = t
        if done[0] is not None:
            return (0.0, 0.0, 0.0, 0.0)
        return (math.copysign(min(args.speed, args.kp * abs(left)), left), 0.0, 0.0, 0.0)

    log = fly(args.settings, command, args.seconds, z=HOVER)
    rows = [(t, held[0], s.vx, s.x, s.z) for t, held, s in log]
    print_table(('commanded m/s', 'flies m/s', 'flown m', 'height m'), rows)
    end = log[-1][2].x
    still = max((t for t, _, s in log if abs(s.vx) > SETTLED), default=0.0)
    return [f'top speed {max(s.vx for _, _, s in log):.3f} m/s (asked {args.speed} m/s)',
            'within the tolerance after '
            + (f'{done[0]:.1f} s' if done[0] is not None else 'never'),
            f'ends at {end:.3f} m ({end - args.distance:+.3f} m from the goal), '
            f'furthest {max(s.x for _, _, s in log):.3f} m',
            f'still moving until {still:.1f} s, height {log[-1][2].z:.2f} m '
            f'(started at {HOVER} m)']


def step(args) -> List[str]:
    axis = {'x': 0, 'z': 2, 'yaw': 3}[args.axis]

    def command(t: float, state: State) -> Setpoint:
        held = [0.0, 0.0, 0.0, 0.0]
        if t < args.hold:
            held[axis] = args.speed
        return (held[0], held[1], held[2], held[3])

    def measured(s: State) -> Tuple[float, float]:
        return {'x': (s.vx, s.x), 'z': (s.vz, s.z), 'yaw': (s.yaw_rate, s.yaw)}[args.axis]

    log = fly(args.settings, command, args.seconds, z=HOVER)
    unit = 'rad' if args.axis == 'yaw' else 'm'
    rows = [(t, held[axis], *measured(s)) for t, held, s in log]
    print_table((f'commanded {unit}/s', f'flies {unit}/s', f'{unit}'), rows)
    at_release = next(measured(s)[1] for t, _, s in log if t >= args.hold - 1e-9)
    end = measured(log[-1][2])[1]
    still = max((t for t, _, s in log if abs(measured(s)[0]) > SETTLED), default=0.0)
    return [f'top {max(abs(measured(s)[0]) for _, _, s in log):.3f} {unit}/s '
            f'(asked {abs(args.speed)} {unit}/s)',
            f'after letting go at {args.hold:.1f} s: {end - at_release:+.3f} {unit} more, '
            f'still moving until {still:.1f} s']


def print_table(names, rows) -> None:
    print(f'{"t s":>6}' + ''.join(f'{n:>16}' for n in names))
    every = int(round(PRINT_EVERY / DT))
    for i, row in enumerate(rows):
        if (i + 1) % every == 0:
            print(f'{row[0]:6.1f}' + ''.join(f'{v:16.3f}' for v in row[1:]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--diff', action='append', default=[], metavar='FILE',
                        help='INAV CLI text (diff all, or set/aux lines), applied in order')
    common.add_argument('--set', action='append', default=[], metavar='NAME=VALUE',
                        help='change a setting (INAV CLI name), e.g. rc_expo=80')
    common.add_argument('--seconds', type=float, default=12.0, help='how long to fly')
    sub = parser.add_subparsers(dest='what', required=True)
    g = sub.add_parser('goto', parents=[common], help='a Goto, as the mission flies it')
    g.add_argument('--distance', type=float, default=1.0, help='m, forward')
    g.add_argument('--speed', type=float, default=0.3, help='m/s, the Goto speed')
    g.add_argument('--kp', type=float, default=1.0, help='1/s, mission kp_xy')
    g.add_argument('--tolerance', type=float, default=0.10, help='m, mission pos_tolerance')
    s = sub.add_parser('step', parents=[common], help='hold one axis, then let go')
    s.add_argument('--axis', choices=['x', 'z', 'yaw'], default='x')
    s.add_argument('--speed', type=float, default=0.3, help='m/s (rad/s for yaw)')
    s.add_argument('--hold', type=float, default=4.0, help='s before letting go')
    args = parser.parse_args(argv)
    if args.what == 'step' and args.seconds <= args.hold:
        parser.error(f'--seconds ({args.seconds:g}) must be longer than --hold ({args.hold:g})')
    args.settings = flown = settings_from(args.diff, args.set)
    print('settings: INAV defaults' + ''.join(f' + {p}' for p in args.diff + args.set))
    modes = 'NAV ALTHOLD' + ' + POSHOLD' * flown.poshold + ' + SURFACE' * flown.surface
    sticks = flown.nav_user_control_mode if flown.poshold else 'ANGLE'
    print(f'modes: {modes}; sticks: {sticks}, rc_expo {flown.rc_expo}, nav_manual_speed '
          f'{flown.nav_manual_speed} cm/s, climb {flown.nav_mc_manual_climb_rate} cm/s, '
          f'yaw_rate {flown.yaw_rate * 10} deg/s')
    for line in (goto if args.what == 'goto' else step)(args):
        print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
