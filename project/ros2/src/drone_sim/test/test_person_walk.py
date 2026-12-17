"""Tests for the simulated person's walking: plain Python, no ROS needed."""

import math

from drone_sim.person_walk import (load_missions, Mission, Settings, steer, Walker,
                                   Waypoint, wrap)
import pytest

DT = 0.05


def simulate(walker, x=0.0, y=0.0, yaw=0.0, seconds=30.0, wall=None):
    """Move a person as the guide does (body-frame twist); return its path and statuses."""
    path, statuses, t = [(x, y, yaw)], [], 0.0
    while t < seconds:
        speed, turn = walker.update(x, y, yaw, t)
        yaw = wrap(yaw + turn * DT)
        nx, ny = x + speed * math.cos(yaw) * DT, y + speed * math.sin(yaw) * DT
        if wall is None or nx < wall:
            x, y = nx, ny
        path.append((x, y, yaw))
        if not statuses or statuses[-1] != walker.status():
            statuses.append(walker.status())
        t += DT
        if not walker.active:
            break
    return path, statuses, t


def test_wrap():
    assert wrap(math.pi + 0.1) == pytest.approx(-math.pi + 0.1)
    assert wrap(-3 * math.pi / 2) == pytest.approx(math.pi / 2)


def test_turns_in_place_when_facing_away():
    speed, turn = steer(0, 0, 0, -2, 0.01, Settings())
    assert speed == 0 and turn == pytest.approx(Settings().turn_rate)


def test_walks_to_a_point_behind_it():
    w = Walker()
    w.go(Mission('goal', [Waypoint(-3.0, 2.0)]), 0.0)
    path, statuses, t = simulate(w)
    x, y, _ = path[-1]
    assert math.hypot(x + 3.0, y - 2.0) <= Settings().tolerance
    assert statuses == ['walking to (-3.00, 2.00)', 'arrived (-3.00, 2.00)']
    assert t < 8.0                      # 3.6 m at 1 m/s, plus the turn
    assert w.update(x, y, 0.0, t) == (0.0, 0.0)


def test_mission_waits_and_faces():
    w = Walker()
    w.go(Mission('m', [Waypoint(2.0, 0.0, wait_s=2.0, yaw=math.pi), Waypoint(2.0, 2.0)]), 0.0)
    path, statuses, t = simulate(w)
    assert statuses == ['m 1/2: walking to (2.00, 0.00)', 'm 1/2: turning at (2.00, 0.00)',
                        'm 1/2: waiting 2 s at (2.00, 0.00)', 'm 2/2: walking to (2.00, 2.00)',
                        'done: m']
    # it faced -x while waiting: the heading it had when it set off again
    w2 = Walker()
    w2.go(Mission('m', [Waypoint(2.0, 0.0, wait_s=2.0, yaw=math.pi)]), 0.0)
    path, _, _ = simulate(w2)
    assert abs(wrap(path[-1][2] - math.pi)) <= Settings().yaw_tolerance + 0.01


def test_loop_starts_again():
    w = Walker()
    w.go(Mission('m', [Waypoint(1.0, 0.0), Waypoint(0.0, 0.0)], loop=True), 0.0)
    _, statuses, _ = simulate(w, seconds=20.0)
    assert w.active
    assert statuses.count('m 1/2: walking to (1.00, 0.00)') >= 2


def test_blocked_by_a_wall():
    w = Walker()
    w.go(Mission('goal', [Waypoint(4.0, 0.0)]), 0.0)
    path, statuses, t = simulate(w, wall=2.0)
    assert statuses[-1] == 'blocked: cannot reach (4.00, 0.00)'
    assert 3.0 < t < 6.0
    assert w.update(*path[-1], t) == (0.0, 0.0)


def test_stop():
    w = Walker()
    w.go(Mission('goal', [Waypoint(4.0, 0.0)]), 0.0)
    w.stop()
    assert not w.active and w.status() == 'idle' and w.update(0, 0, 0, 1.0) == (0.0, 0.0)


def test_load_missions():
    missions = load_missions({
        'points': {'a': [1, 2]},
        'missions': {
            'm': {'loop': True, 'steps': ['a', [3, 4], {'to': 'a', 'wait': 2, 'yaw_deg': 90}]},
        }})
    m = missions['m']
    assert m.loop and [(p.x, p.y, p.wait_s) for p in m.points] == [
        (1, 2, 0), (3, 4, 0), (1, 2, 2)]
    assert m.points[2].yaw == pytest.approx(math.pi / 2) and m.points[0].yaw is None
    with pytest.raises(ValueError, match='unknown point b'):
        load_missions({'missions': {'m': {'steps': ['b']}}})
    with pytest.raises(ValueError, match='no steps'):
        load_missions({'missions': {'m': {'steps': []}}})
