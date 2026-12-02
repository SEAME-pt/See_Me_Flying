"""
view.py without ROS: latest messages in, dashboard labels and numbers out.

Catches: a stale or missing fc/status shown as DISARMED (the dashboard kept the
last message of a dead fc_bridge and said so), two fc_bridges on one domain not
flagged, a battery percent outside 0-100 or made up from nothing, and motor
bars that do not follow the outputs.
"""
import math

from drone_dashboard import view
import pytest

STALE = 2.0


def status(armed=False, link_ok=True, blockers=()):
    return view.Status(armed, link_ok, list(blockers))


@pytest.mark.parametrize('st, age, bridges, label', [
    (status(armed=True), 0.1, 1, 'ARMED'),
    (status(), 0.1, 1, 'READY'),
    (status(blockers=['no_prearm']), 0.1, 1, 'BLOCKED'),
    (status(armed=True), 2.5, 1, view.NO_DATA),     # fc_bridge went quiet
    (status(armed=True, link_ok=False), 0.1, 1, view.NO_DATA),  # INAV's last answer, old
    (None, None, 0, view.NO_DATA),                  # never heard of it
    (status(armed=True), 0.1, 2, view.TWO_BRIDGES),  # a teammate's sim on our domain
])
def test_fc_state(st, age, bridges, label):
    assert view.fc_state(st, age, STALE, bridges) == label


def test_link_needs_a_fresh_status():
    assert view.link_state(status(link_ok=True), 0.5, STALE) == 'LINK OK'
    assert view.link_state(status(link_ok=False), 0.5, STALE) == 'NO LINK'
    assert view.link_state(status(link_ok=True), 5.0, STALE) == view.NO_DATA
    assert view.link_state(None, None, STALE) == view.NO_DATA


def test_cell_voltage():
    assert view.cell_voltage(16.4, 4) == pytest.approx(4.1)
    assert math.isnan(view.cell_voltage(16.4, 0))       # cell count unknown
    assert math.isnan(view.cell_voltage(math.nan, 4))


def test_battery_percent_prefers_inav_and_stays_in_range():
    assert view.battery_percent(0.78, 3.6) == pytest.approx(78.0)   # INAV's estimate
    assert view.battery_percent(math.nan, view.CELL_FULL_V) == pytest.approx(100.0)
    assert view.battery_percent(math.nan, view.CELL_EMPTY_V) == pytest.approx(0.0)
    assert view.battery_percent(math.nan, 4.35) == 100.0      # freshly charged, over 4.2
    assert view.battery_percent(math.nan, 3.0) == 0.0
    assert math.isnan(view.battery_percent(math.nan, math.nan))


@pytest.mark.parametrize('cell_v, fresh, label', [
    (3.9, True, 'OK'), (3.45, True, 'LOW'), (3.2, True, 'CRITICAL'),
    (3.9, False, view.NO_DATA), (math.nan, True, view.NO_DATA),
])
def test_battery_state(cell_v, fresh, label):
    assert view.battery_state(cell_v, fresh) == label


def test_motor_bars_follow_the_outputs():
    assert view.motor_fractions([1000, 1500, 2000, 2100], fresh=True) == [0.0, 0.5, 1.0, 1.0]
    assert view.motor_fractions([1500] * 4, fresh=False) == [None] * 4
    assert view.motor_fractions(None, fresh=True) == [None] * 4
    assert view.motor_fractions([1500, 1500], fresh=True) == [0.5, 0.5, None, None]


def test_motor_colors():
    assert view.motor_color(None) == view.GREY
    idle, full = view.motor_color(0.0), view.motor_color(1.0)
    assert idle[1] > idle[0]        # green
    assert full[0] > full[1]        # red
    for f in (0.0, 0.25, 0.5, 0.75, 1.0):
        assert all(0.0 <= c <= 1.0 for c in view.motor_color(f))
