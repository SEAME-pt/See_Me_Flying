"""
Tests for blackbox_replay: plain Python, no ROS needed.

The logs here are made up, in blackbox_decode's format (INAV 9.1 column
names, with the spaces it puts after the commas): real logs stay on the lab's
Raspberry Pi.
"""

import io
import math

from drone_sim.blackbox_replay import (find_stretches, main, not_modelled, parse_modes,
                                       read_log, replay, smoothed_slope, tilt_of)
from drone_sim.inav_model import Settings, surface_target
import pytest

# The 16 Dec 13:43 diff, the parts that matter here.
DIFF = """
aux 0 0 0 1700 2100
aux 2 1 0 1700 2100
aux 3 3 3 1900 2050
aux 5 33 3 1900 2050
logic 0 1 -1 2 1 7 0 1700 0
set inav_max_surface_altitude = 400
set nav_mc_manual_climb_rate = 30
set throttle_scale = 0.750
control_profile 1
set rc_expo = 80
set rc_yaw_expo = 80
set yaw_rate = 60
"""
HEADER = ('loopIteration, time (us), rcData[0], rcData[1], rcData[2], rcData[3], '
          'attitude[0], attitude[1], attitude[2], navVel[0], navVel[1], surfaceRaw, '
          'flightModeFlags (flags)')
SURFACE_MODES = 'ARM|ANGLE|NAVALTHOLD|SURFACE'


def log_text(rows):
    """Return a CSV log from (t s, modes, throttle, range cm, roll deg, north cm/s) rows."""
    lines = [HEADER]
    for i, (t, modes, throttle, range_cm, roll, north) in enumerate(rows):
        lines.append(f'{i}, {int(t * 1e6)}, 1500, 1500, 1500, {throttle}, '
                     f'{int(roll * 10)}, 0, 0, {north}, 0, {range_cm}, {modes}')
    return '\n'.join(lines) + '\n'


def flight(throttle=1330, range_cm=None, seconds=4.0, rate=500):
    """Half a second in ANGLE, then NAV ALTHOLD + SURFACE holding the stick's height."""
    settings = Settings.from_diff(DIFF)
    held = range_cm if range_cm is not None else round(surface_target(throttle, settings) * 100)
    rows = []
    for i in range(int(seconds * rate)):
        t = i / rate
        modes = 'ARM|ANGLE' if t < 0.5 else SURFACE_MODES
        rows.append((t, modes, throttle, held if t >= 0.4 else 2, 0.0, 0))
    return log_text(rows)


def test_parse_modes():
    assert parse_modes('ARM|ANGLE|NAVALTHOLD|SURFACE') == {'ARM', 'ANGLE', 'NAVALTHOLD',
                                                           'SURFACE'}
    assert parse_modes('0') == {'0'}
    assert parse_modes('') == frozenset()


def test_read_log_units():
    text = log_text([(0.0, 'ARM|ANGLE', 1330, 25, 3.0, 40), (0.002, 'ARM|ANGLE', 1330, -1, 0, 0)])
    first, second = read_log(io.StringIO(text))
    assert first.sticks.throttle == 1330 and first.sticks.roll == 1500
    assert first.height == pytest.approx(0.25)
    assert first.roll == pytest.approx(math.radians(3.0))
    assert first.speed == pytest.approx(0.40)
    assert second.height is None        # -1: the rangefinder had no reading
    assert second.t == pytest.approx(0.002)


def test_read_log_missing_column():
    with pytest.raises(ValueError, match='surfaceRaw'):
        read_log(io.StringIO('loopIteration, time (us)\n0, 0\n'))


def test_stretches_skip_the_takeoff_in_angle():
    samples = read_log(io.StringIO(flight()))
    (stretch,) = find_stretches(samples)
    assert samples[stretch.first].t == pytest.approx(0.5)
    assert stretch.surface and not stretch.poshold


def test_stretches_split_on_a_mode_change_and_drop_short_ones():
    rows = [(i / 100, 'ARM|NAVALTHOLD|SURFACE' if i < 150 else
             'ARM|NAVALTHOLD|NAVPOSHOLD|SURFACE', 1330, 25, 0, 0) for i in range(400)]
    rows += [(4.0 + i / 100, 'ARM|NAVALTHOLD', 1500, 25, 0, 0) for i in range(50)]
    stretches = find_stretches(read_log(io.StringIO(log_text(rows))), min_seconds=1.0)
    assert [(s.surface, s.poshold) for s in stretches] == [(True, False), (True, True)]


def test_no_stretch_without_arm():
    rows = [(i / 100, 'NAVALTHOLD|SURFACE', 1330, 25, 0, 0) for i in range(300)]
    assert find_stretches(read_log(io.StringIO(log_text(rows)))) == []


def test_replay_holding_the_target_matches():
    samples = read_log(io.StringIO(flight()))
    (stretch,) = find_stretches(samples)
    r = replay(samples, stretch, Settings.from_diff(DIFF))
    stats = r.stats()
    assert r.model['height'][0] == pytest.approx(samples[stretch.first].height, abs=0.01)
    assert stats['height'][0] < 0.02          # the model holds the height the log held
    assert stats['climb'][0] < 0.02
    assert stats['tilt'][1] < 0.1 and stats['speed'][1] < 0.01


def test_replay_shows_a_drone_below_its_target():
    # Like 16 Dec 13:51: the stick asks for about 25 cm, the drone sits at 5 cm.
    samples = read_log(io.StringIO(flight(range_cm=5, seconds=8.0)))
    (stretch,) = find_stretches(samples)
    target = surface_target(1330, Settings.from_diff(DIFF))
    r = replay(samples, stretch, Settings.from_diff(DIFF))
    assert r.model['height'][-1] == pytest.approx(target, abs=0.02)
    assert r.stats()['height'][1] == pytest.approx(target - 0.05, abs=0.02)


def test_replay_without_any_height_refuses():
    rows = [(i / 100, SURFACE_MODES, 1330, -1, 0, 0) for i in range(200)]
    samples = read_log(io.StringIO(log_text(rows)))
    (stretch,) = find_stretches(samples)
    with pytest.raises(ValueError, match='rangefinder'):
        replay(samples, stretch, Settings())


def test_smoothed_slope():
    t = [i * 0.01 for i in range(100)]
    y = [0.5 * ti for ti in t]
    slopes = smoothed_slope(t, y, 0.2)
    assert all(s == pytest.approx(0.5) for s in slopes)
    assert smoothed_slope([0.0, 0.01], [None, None], 0.2) == [None, None]


def test_tilt_of():
    assert tilt_of(0.0, 0.0) == 0.0
    assert math.degrees(tilt_of(math.radians(30), 0.0)) == pytest.approx(30)


def test_not_modelled_lists_what_matters():
    notes = not_modelled(Settings.from_diff(DIFF), [DIFF])
    assert 'throttle_scale' in notes
    assert '1 logic lines (the model runs none)' in notes


def test_main(tmp_path, capsys):
    log = tmp_path / 'log.csv'
    log.write_text(flight())
    diff = tmp_path / 'diff.txt'
    diff.write_text(DIFF)
    out_csv = tmp_path / 'steps.csv'
    assert main([str(log), str(diff), '--csv', str(out_csv)]) == 0
    printed = capsys.readouterr().out
    assert '1 stretch(es) in NAV ALTHOLD' in printed
    assert 'NAV ALTHOLD + SURFACE' in printed and 'throttle_scale' in printed
    rows = out_csv.read_text().splitlines()
    assert rows[0].startswith('stretch,t,model_height,flight_height')
    assert len(rows) > 300


def test_main_without_a_stretch(tmp_path, capsys):
    log = tmp_path / 'log.csv'
    log.write_text(log_text([(i / 100, 'ARM|ANGLE', 1330, 25, 0, 0) for i in range(300)]))
    diff = tmp_path / 'diff.txt'
    diff.write_text(DIFF)
    assert main([str(log), str(diff)]) == 1
    assert 'nothing the model can fly' in capsys.readouterr().err
