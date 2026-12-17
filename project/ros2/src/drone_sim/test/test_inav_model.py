"""
Tests for the INAV model: plain Python, no ROS needed.

The numbers come from fc_bridge's inav_sticks.cpp, INAV 9.1.0's source and the
11 Dec flight log: if one changes, check where it came from before changing
the test.
"""

from dataclasses import replace
import math

from drone_sim.inav_model import (cruise_speed, InavModel, rc_command, rc_lookup, Settings,
                                  sticks_from_setpoint, surface_target, throttle_command,
                                  throttle_mid)
from drone_sim.inav_response import main as response
import pytest

DT = 0.01

# What the drone's 11 Dec diff all says about flying (the rest makes no difference here).
DRONE = """
aux 0 0 0 1700 2100
aux 2 1 0 1700 2100
aux 3 3 3 1900 2050
aux 4 33 3 1900 2050
aux 6 50 2 1700 2100
set inav_max_surface_altitude = 400
set nav_mc_manual_climb_rate = 30
control_profile 1
set rc_expo = 80
set rc_yaw_expo = 80
set yaw_rate = 60
control_profile 2
set rc_expo = 10
control_profile 1
"""
# On top of it, what our stack needs (project/hardware/flight-controller/INAV_for_ROS_flight.txt).
ROS = """
aux 4 11 3 1900 2050
set nav_user_control_mode = CRUISE
set nav_manual_speed = 50
control_profile 1
set rc_expo = 0
set rc_yaw_expo = 0
set yaw_rate = 6
set thr_mid = 44
"""
NOW = Settings.from_diff(DRONE)
FOR_ROS = Settings.from_diff(DRONE, ROS)


def fly(model, seconds, x=0.0, y=0.0, z=0.0, yaw_rate=0.0):
    """Hold one setpoint for a while; return every state."""
    return [model.step(DT, x, y, z, yaw_rate) for _ in range(int(round(seconds / DT)))]


# ---------- reading the drone's diff all ----------

def test_the_diff_gives_the_drones_settings_and_modes():
    assert (NOW.rc_expo, NOW.rc_yaw_expo, NOW.yaw_rate) == (80, 80, 60)   # profile 1, not 2
    assert (NOW.poshold, NOW.surface) == (False, True)     # ALTHOLD + SURFACE on AUX4 high
    assert NOW.nav_user_control_mode == 'ATTI' and NOW.nav_manual_speed == 750   # defaults
    assert (FOR_ROS.poshold, FOR_ROS.surface) == (True, False)
    assert FOR_ROS.nav_user_control_mode == 'CRUISE'


def test_a_diff_without_althold_is_refused():
    with pytest.raises(ValueError, match='ALTHOLD'):
        Settings.from_diff('aux 0 0 0 1700 2100')


# ---------- fc_bridge's sticks ----------

def test_sticks_are_fc_bridges():
    s = Settings()
    assert sticks_from_setpoint(0.3, 0.0, 0.0, 0.0, s) == (1500, 1800, 1500, 1500)
    # left is roll below 1500, counter-clockwise is yaw below 1500
    assert sticks_from_setpoint(0.0, 0.25, 0.0, 0.5, s) == (1250, 1500, 1500, 1250)
    assert sticks_from_setpoint(0.0, 0.0, 0.3, 0.0, s).throttle == 2000
    assert sticks_from_setpoint(2.0, 0.0, -2.0, 0.0, s)[1:3] == (2000, 1000)    # clamped
    assert sticks_from_setpoint(math.nan, 0.3, 0.0, 0.0, s) == (1500, 1500, 1500, 1500)


# ---------- INAV reading them ----------

def test_expo_is_inavs():
    assert rc_lookup(300, 0) == 300
    assert rc_lookup(300, 80) == 146          # 500 * (0.2 * 0.6 + 0.8 * 0.6^3)
    assert rc_lookup(-500, 80) == -500
    assert rc_command(1502, 0, 2) == 0        # inside the deadband
    assert rc_command(1800, 0, 2) == 299      # 298 stretched back to 500 at full stick


def test_a_stick_is_a_speed_in_cruise():
    stick = sticks_from_setpoint(0.3, 0.0, 0.0, 0.0, FOR_ROS).pitch
    assert cruise_speed(stick, FOR_ROS) == pytest.approx(0.30, abs=0.002)
    # Expo 80 (EZ Tune), and INAV's default full-stick speed.
    assert cruise_speed(stick, Settings(rc_expo=80, nav_manual_speed=50)) == pytest.approx(
        0.14, abs=0.002)
    assert cruise_speed(stick, Settings(rc_expo=0)) == pytest.approx(4.5, abs=0.02)


def test_small_speeds_are_lost_in_the_deadband():
    s = Settings(rc_expo=80, nav_manual_speed=50)
    stick = sticks_from_setpoint(0.04, 0.0, 0.0, 0.0, s).pitch
    assert cruise_speed(stick, s) == 0.0


def test_centred_throttle_is_not_inavs_hold_point():
    # min_check 1100 shifts the throttle stick: fc_bridge's 1500 reads as 1488,
    # while ALTHOLD holds at 1540, 52 away: just outside its deadband of 50.
    s = Settings()
    assert throttle_command(1500, s) == 1488
    assert throttle_mid(s) == 1540
    assert throttle_command(1550, s) == 1540
    assert (throttle_command(1000, s), throttle_command(2000, s)) == (1080, 2000)


def test_thr_mid_44_puts_the_hold_point_at_centred():
    # INAV_for_ROS_flight.txt: the hold point moves to 1484, 4 from the centred 1488.
    assert throttle_mid(FOR_ROS) == 1484
    assert throttle_command(1500, FOR_ROS) == 1488


def test_in_surface_mode_the_throttle_is_a_height():
    # The 11 Dec flight: throttle stick 1360, INAV's target (navTgtPos) 28 cm.
    assert surface_target(1360, NOW) == 0.28
    assert surface_target(1500, NOW) == 0.44     # fc_bridge's centred throttle
    assert surface_target(2000, NOW) == 1.00     # nav_max_terrain_follow_alt


# ---------- sideways ----------

def test_holding_a_stick_flies_its_speed():
    states = fly(InavModel(FOR_ROS), 8.0, x=0.3)
    # 6 % under the stick at 60 % stick: INAV's position expo (nav_mc_pos_expo).
    assert states[-1].vx == pytest.approx(0.3 * 0.936, abs=0.01)
    assert max(abs(s.vy) for s in states) < 1e-9


def test_letting_go_glides_on_then_holds():
    model = InavModel(FOR_ROS)
    fly(model, 6.0, x=0.3)
    released = model.state()
    after = fly(model, 12.0)
    # INAV aims for speed x 1.2 s further on (nav_mc_pos_deceleration_time).
    assert after[-1].x - released.x == pytest.approx(released.vx * 1.2, rel=0.25)
    assert abs(after[-1].vx) < 0.005


def test_without_poshold_a_stick_is_a_tilt_and_nothing_stops_it():
    model = InavModel(NOW, z=1.2)
    fly(model, 3.0, x=0.3)
    assert model.state().vx > 1.5                # 13 deg of tilt (expo 80), for 3 s
    after = fly(model, 3.0)
    assert after[-1].vx > 0.5                    # only drag slows it


def test_in_atti_only_centred_sticks_hold():
    model = InavModel(Settings.from_diff(DRONE, ROS, 'set nav_user_control_mode = ATTI'))
    fly(model, 1.0, x=0.3)
    assert model.state().vx > 1.0                # a tilt while the stick is out
    assert abs(fly(model, 10.0)[-1].vx) < 0.05   # then the stop point, held


def test_it_never_asks_for_more_than_inavs_limits():
    model = InavModel(Settings(nav_user_control_mode='CRUISE'))     # 7.5 m/s full stick
    bank = math.tan(math.radians(35)) * 9.80665
    last = [0.0, 0.0]
    for _ in range(300):
        model.step(DT, 2.0, 2.0, 0.0, 0.0)
        accel = model.last_accel
        assert math.hypot(*accel) <= 9.8 + 1e-6
        assert all(abs(a - b) <= 17.0 * DT + 1e-9 for a, b in zip(accel, last))   # jerk
        assert all(abs(t) <= bank * 1.01 for t in model.tilt)
        last = accel


def test_forward_is_where_the_drone_faces():
    facing_x = fly(InavModel(FOR_ROS), 6.0, x=0.3)[-1]
    facing_y = fly(InavModel(FOR_ROS, yaw=math.pi / 2), 6.0, x=0.3)[-1]
    assert facing_y.vy == pytest.approx(facing_x.vx, abs=1e-6)
    assert abs(facing_y.vx) < 1e-6


# ---------- height ----------

def test_climbs_at_the_stick_rate():
    assert fly(InavModel(FOR_ROS), 3.0, z=0.3)[-1].vz == pytest.approx(0.3, abs=0.005)


def test_with_thr_mid_50_small_climbs_are_lost_but_not_small_descents():
    # The shifted throttle (above): up to about 0.06 m/s up does nothing.
    s = replace(FOR_ROS, thr_mid=50)
    assert fly(InavModel(s, z=1.0), 3.0, z=0.05)[-1].vz == 0.0
    assert fly(InavModel(s, z=1.0), 3.0, z=0.1)[-1].vz == pytest.approx(0.05, abs=0.005)
    descent = fly(InavModel(s, z=1.0), 3.0, z=-0.03)[-1].vz
    assert descent == pytest.approx(-0.03, abs=0.005)


def test_with_thr_mid_44_small_climbs_and_descents_are_lost_alike():
    for z in (0.02, -0.02):
        assert fly(InavModel(FOR_ROS, z=1.0), 3.0, z=z)[-1].vz == 0.0
    assert fly(InavModel(FOR_ROS, z=1.0), 3.0, z=0.1)[-1].vz == pytest.approx(0.08, abs=0.005)
    assert fly(InavModel(FOR_ROS, z=1.0), 3.0, z=-0.1)[-1].vz == pytest.approx(-0.09, abs=0.005)


def test_holds_the_height_from_the_start():
    states = fly(InavModel(FOR_ROS, z=1.2), 5.0)
    assert all(abs(s.z - 1.2) < 1e-9 for s in states)


def test_surface_mode_goes_to_the_sticks_height():
    states = fly(InavModel(NOW, z=1.2), 10.0)         # centred: 44 cm above the floor
    assert states[-1].z == pytest.approx(0.44, abs=0.02)
    model = InavModel(NOW, z=0.44)
    model.ground = 0.76                                # over a table top
    assert fly(model, 10.0)[-1].z == pytest.approx(0.76 + 0.44, abs=0.02)


def test_rests_on_the_ground():
    states = fly(InavModel(FOR_ROS, z=0.2), 3.0, z=-0.3)
    assert states[-1].z == 0.0 and states[-1].vz == 0.0


# ---------- yaw ----------

def test_yaw_stick_is_a_turn_rate():
    # yaw_rate 6: full stick (fc_bridge's 1.0 rad/s) turns at 60 deg/s = 1.047 rad/s.
    assert fly(InavModel(FOR_ROS), 2.0, yaw_rate=0.5)[-1].yaw_rate == pytest.approx(
        0.52, abs=0.01)
    # Inside pos_hold_deadband INAV holds the heading instead.
    assert fly(InavModel(FOR_ROS), 2.0, yaw_rate=0.01)[-1].yaw_rate == pytest.approx(
        0.0, abs=1e-3)


def test_todays_yaw_settings_turn_too_fast_or_not_at_all():
    assert fly(InavModel(NOW), 2.0, yaw_rate=0.5)[-1].yaw_rate == pytest.approx(2.07, abs=0.02)
    assert fly(InavModel(NOW), 2.0, yaw_rate=0.09)[-1].yaw_rate == pytest.approx(0.0, abs=1e-3)


def test_heading_hold_brings_it_back():
    model = InavModel(FOR_ROS)
    model.yaw = 0.2          # pushed 11 deg off the heading it holds
    assert abs(fly(model, 5.0)[-1].yaw) < math.radians(1.5)   # whole degrees, like INAV


# ---------- the command ----------

def test_response_command_runs(capsys, tmp_path):
    drone = tmp_path / 'drone.txt'
    drone.write_text(DRONE)
    assert response(['goto', '--diff', str(drone), '--set', 'rc_expo=0',
                     '--seconds', '3']) == 0
    out = capsys.readouterr().out
    assert 'top speed' in out and 'NAV ALTHOLD + SURFACE' in out
    assert response(['step', '--axis', 'z', '--speed', '0.3', '--hold', '1',
                     '--seconds', '2']) == 0
    with pytest.raises(SystemExit):
        response(['goto', '--set', 'no_such_setting=1'])
    with pytest.raises(SystemExit):
        response(['step', '--hold', '4', '--seconds', '3'])      # lets go after the end
    with pytest.raises(SystemExit):
        response(['goto', '--diff', str(tmp_path / 'missing.txt')])
