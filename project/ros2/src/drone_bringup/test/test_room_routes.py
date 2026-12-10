"""
Check that circuit_flight's route fits room_world.

Flown from the world's spawn point, it stays on carpet and away from the walls.
The flow sensor reads nothing over the white tables, so over one the position
estimate stops while the drone flies on: a route that crosses a table overshoots,
and in the walled room it flies into a wall. The tables and walls come from
room_world_surfaces.yaml. Reads files only; nothing is started.
"""

import math
from pathlib import Path
from xml.etree import ElementTree

from drone_interfaces.action import Goto
from drone_mission.circuit_flight import LAPS, LENGTH, route, WIDTH
from drone_sim.floor_map import FloorMap
import pytest
import yaml

PACKAGE_DIR = Path(__file__).resolve().parents[1]
WORLD = PACKAGE_DIR / 'worlds' / 'room_world.sdf'
SURFACES = PACKAGE_DIR / 'worlds' / 'room_world_surfaces.yaml'

CARPET_MARGIN = 0.3   # m of carpet kept around the route: the drone's half width, plus drift
WALL_MARGIN = 0.8     # m from the walls: room for the camera to see them


def spawn():
    """(x, y, yaw) of the drone at start in room_world.sdf."""
    for include in ElementTree.parse(WORLD).getroot().iter('include'):
        if 'X3 UAV' in include.findtext('uri', ''):
            x, y, _, _, _, yaw = map(float, include.findtext('pose').split())
            return x, y, yaw
    raise AssertionError('no X3 UAV in room_world.sdf')


def flown(goals, start):
    """Return the points along the route, every 5 cm, with the heading at each."""
    x, y, yaw = start
    points = [(x, y, yaw)]
    for goal in goals:
        yaw += goal.yaw
        for k in range(1, int(goal.forward / 0.05) + 1):
            d = k * 0.05
            points.append((x + d * math.cos(yaw), y + d * math.sin(yaw), yaw))
        x, y = x + goal.forward * math.cos(yaw), y + goal.forward * math.sin(yaw)
    return points


def test_route_is_laps_of_four_sides_and_turns():
    goals = route(LENGTH, WIDTH, LAPS)
    assert len(goals) == 8 * LAPS
    assert [g.forward for g in goals[:8:2]] == [LENGTH, WIDTH, LENGTH, WIDTH]
    assert all(g.yaw == pytest.approx(-math.pi / 2) for g in goals[1::2])
    assert all(isinstance(g, Goto.Goal) for g in goals)


def test_route_ends_where_it_started():
    start = spawn()
    x, y, yaw = flown(route(LENGTH, WIDTH, 1), start)[-1]
    assert (x, y) == pytest.approx(start[:2], abs=1e-6)


def test_route_stays_on_carpet():
    room = FloorMap.load(SURFACES)
    carpet = room.quality(-100.0, -100.0)   # far outside every area: the default surface
    for x, y, yaw in flown(route(LENGTH, WIDTH, 1), spawn()):
        for along in (0.0, CARPET_MARGIN):              # ahead too: overshoot
            for side in (-CARPET_MARGIN, 0.0, CARPET_MARGIN):
                px = x + along * math.cos(yaw) - side * math.sin(yaw)
                py = y + along * math.sin(yaw) + side * math.cos(yaw)
                assert room.quality(px, py) == carpet, f'not carpet at ({px:.2f}, {py:.2f})'
                assert room.height(px, py) == 0.0


def test_route_keeps_away_from_the_walls():
    walls = [o for o in yaml.safe_load(SURFACES.read_text())['obstacles']
             if o['name'].startswith('wall')]
    assert len(walls) == 4
    x0 = max(w['x'][1] for w in walls if w['name'] == 'wall -x')
    x1 = min(w['x'][0] for w in walls if w['name'] == 'wall +x')
    y0 = max(w['y'][1] for w in walls if w['name'] == 'wall -y')
    y1 = min(w['y'][0] for w in walls if w['name'] == 'wall +y')
    for x, y, _ in flown(route(LENGTH, WIDTH, 1), spawn()):
        assert x0 + WALL_MARGIN < x < x1 - WALL_MARGIN
        assert y0 + WALL_MARGIN < y < y1 - WALL_MARGIN
