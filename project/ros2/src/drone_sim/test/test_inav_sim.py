"""
Tests for INAV in the sim (inav_sim.py): plain Python, no ROS or Gazebo needed.

Gazebo's velocity controller is stood in for by what the follower assumes of
it: the velocity pulled towards the command at the track gain, slowed by the
drag, and a turn rate that lags its command by yaw_lag. Gazebo adds the tilt
dynamics on top (a few cm more, checked in the flight test).
"""

import math

from drone_sim.inav_model import Settings
from drone_sim.inav_sim import (Gains, InavSim, rotate, setpoint_timed_out, THROTTLE_LOW, Truth,
                                unrotate, yaw_of)
import pytest

DT = 0.01
REST = 0.055
# INAV for ROS flight: POSHOLD in CRUISE, no expo, the drone's climb rate,
# and the hold point at centred throttle (thr_mid 44).
ROS = Settings.from_diff("""
aux 3 3 3 1900 2050
aux 4 11 3 1900 2050
set nav_user_control_mode = CRUISE
set nav_manual_speed = 50
set nav_mc_manual_climb_rate = 30
set rc_expo = 0
set rc_yaw_expo = 0
set yaw_rate = 6
set thr_mid = 44
""")


def level(yaw):
    return (0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0))


class Gazebo:
    """Gazebo's velocity controller as the follower sees it, on a level drone."""

    def __init__(self, gains, x=0.0, y=0.0, z=REST, yaw=0.0, wall_x=math.inf):
        self.g = gains
        self.p = [x, y, z]
        self.v = [0.0, 0.0, 0.0]
        self.yaw, self.rate = yaw, 0.0
        self.wall_x = wall_x

    def truth(self):
        q = level(self.yaw)
        return Truth(tuple(self.p), q, unrotate(q, tuple(self.v)))

    def step(self, dt, body):
        world = rotate(level(self.yaw), body[:3])
        for i in range(3):
            drag = self.g.drag if i < 2 else 0.0
            self.v[i] += (self.g.track * (world[i] - self.v[i]) - drag * self.v[i]) * dt
            self.p[i] += self.v[i] * dt
        if self.p[0] > self.wall_x:
            self.p[0], self.v[0] = self.wall_x, 0.0
        if self.p[2] < REST:
            self.p[2], self.v[2] = REST, max(self.v[2], 0.0)
        self.rate += (body[3] - self.rate) * dt / self.g.yaw_lag
        self.yaw = math.remainder(self.yaw + self.rate * dt, 2.0 * math.pi)


def flying(z=1.2, yaw=0.0, wall_x=math.inf):
    """INAV and Gazebo, armed and hovering at z, with fresh setpoints."""
    gains = Gains()
    gz = Gazebo(gains, z=z, yaw=yaw, wall_x=wall_x)
    sim = InavSim(ROS, gains, rest_height=REST)
    sim.on_surface(0.0)
    sim.on_truth(gz.truth())
    sim.on_status(True, True, False, 0.05)
    return sim, gz


def fly(sim, gz, seconds, setpoint=(0.0, 0.0, 0.0, 0.0)):
    """Hold one setpoint; return the worst distance between Gazebo and INAV."""
    sim.on_setpoint(*setpoint)
    worst = 0.0
    for _ in range(int(round(seconds / DT))):
        command = sim.step(DT)
        assert command is not None
        gz.step(DT, command)
        sim.on_truth(gz.truth())
        m = sim.model
        worst = max(worst, math.dist(gz.p, m.pos))
    return worst


# ---------- pieces ----------

def test_rotations():
    facing_left = level(math.pi / 2)
    assert rotate(facing_left, (1.0, 0.0, 0.0)) == pytest.approx((0.0, 1.0, 0.0))
    assert unrotate(facing_left, (0.0, 1.0, 0.0)) == pytest.approx((1.0, 0.0, 0.0))
    assert yaw_of(facing_left) == pytest.approx(math.pi / 2)
    pitched = (0.0, math.sin(0.2), 0.0, math.cos(0.2))      # nose down 0.4 rad
    v = (0.3, -0.2, 0.1)
    assert unrotate(pitched, rotate(pitched, v)) == pytest.approx(v)


def test_timeout_from_fc_bridges_status():
    assert not setpoint_timed_out(True, False, 0.05, 0.3)
    assert setpoint_timed_out(False, False, 0.05, 0.3)       # stale
    assert not setpoint_timed_out(False, True, 0.05, 0.3)    # fc/hold, setpoints still come
    assert setpoint_timed_out(False, True, 0.5, 0.3)         # fc/hold, and they stopped
    assert setpoint_timed_out(False, True, -1.0, 0.3)        # none yet


def test_sticks_are_fc_bridges_and_the_timeout_is_throttle_1000():
    sim, _ = flying()
    sim.on_setpoint(0.25, 0.0, -0.15, 0.0)
    assert sim.sticks() == (1500, 1750, 1250, 1500)     # roll, pitch, throttle, yaw
    sim.on_status(True, False, False, 0.4)
    assert sim.sticks() == (1500, 1500, THROTTLE_LOW, 1500)


# ---------- starting, arming ----------

def test_nothing_until_it_knows_where_the_drone_and_the_ground_are():
    sim = InavSim(ROS, Gains(), rest_height=REST)
    sim.on_status(True, True, False, 0.05)
    assert sim.step(DT) is None
    sim.on_truth(Gazebo(Gains()).truth())
    assert sim.step(DT) is None
    sim.on_surface(0.0)
    assert sim.step(DT) is not None


def test_disarmed_it_sends_zero_and_waits_where_the_drone_is():
    gz = Gazebo(Gains(), x=1.0, y=2.0, yaw=0.5)
    sim = InavSim(ROS, Gains(), rest_height=REST)
    sim.on_surface(0.0)
    sim.on_truth(gz.truth())
    sim.on_status(False, False, False, -1.0)
    assert sim.step(DT) == (0.0, 0.0, 0.0, 0.0)
    assert sim.model.pos == pytest.approx([1.0, 2.0, REST])
    assert sim.model.yaw == pytest.approx(0.5)
    gz.p[0] = 1.5                                       # pushed while disarmed
    sim.on_truth(gz.truth())
    sim.on_status(True, True, False, 0.05)
    sim.step(DT)
    assert sim.model.pos[0] == pytest.approx(1.5)       # INAV starts from there


def test_climbs_from_the_ground_and_holds():
    sim, gz = flying(z=REST)
    assert fly(sim, gz, 3.0, (0.0, 0.0, 0.3, 0.0)) < 0.01
    assert gz.p[2] == pytest.approx(REST + 0.85, abs=0.05)   # 30 cm/s, after INAV's lag
    height = gz.p[2]
    fly(sim, gz, 3.0)
    assert gz.p[2] == pytest.approx(height, abs=0.02)


# ---------- following ----------

def test_gazebo_follows_inavs_glide_and_stop():
    sim, gz = flying()
    worst = fly(sim, gz, 3.0, (0.3, 0.0, 0.0, 0.0))
    let_go = gz.p[0]
    worst = max(worst, fly(sim, gz, 5.0))
    assert worst < 0.01
    assert gz.p[0] == pytest.approx(sim.model.pos[0], abs=0.005)
    assert gz.p[0] - let_go > 0.2        # glides on: INAV stops 1.2 s of speed further
    assert math.hypot(*gz.v) < 0.03     # and has all but stopped


def test_forward_is_where_the_drone_faces():
    sim, gz = flying(yaw=math.pi / 2)
    fly(sim, gz, 2.0, (0.3, 0.0, 0.0, 0.0))
    assert gz.p[1] > 0.3 and abs(gz.p[0]) < 0.01


def test_turns_with_inav():
    sim, gz = flying()
    worst_heading = 0.0
    sim.on_setpoint(0.0, 0.0, 0.0, 0.5)
    for i in range(400):
        if i == 200:
            sim.on_setpoint(0.0, 0.0, 0.0, 0.0)
        gz.step(DT, sim.step(DT))
        sim.on_truth(gz.truth())
        worst_heading = max(worst_heading,
                            abs(math.remainder(gz.yaw - sim.model.yaw, 2.0 * math.pi)))
    assert sim.model.yaw == pytest.approx(1.0, abs=0.1)      # 2 s at 0.5 rad/s, then held
    assert worst_heading < math.radians(2.0)


def test_without_setpoints_it_comes_down_to_the_ground():
    sim, gz = flying(z=1.0)
    fly(sim, gz, 0.5, (0.2, 0.0, 0.0, 0.0))
    sim.on_status(True, False, False, 0.4)               # fc_bridge timed out
    fly(sim, gz, 3.0)
    assert gz.v[2] == pytest.approx(-0.3, abs=0.01)      # the manual climb rate
    fly(sim, gz, 3.0)
    assert gz.p[2] == pytest.approx(REST, abs=0.01)      # resting on the floor
    assert math.hypot(*gz.v[:2]) < 0.01                  # and it stopped sideways


def test_rests_on_a_table_too():
    sim, gz = flying(z=1.0)
    sim.on_surface(0.75)
    sim.on_status(True, False, False, 0.4)
    fly(sim, gz, 2.0)
    assert sim.model.pos[2] == pytest.approx(0.75 + REST)


def test_inav_goes_where_the_drone_is_when_gazebo_is_blocked():
    sim, gz = flying(wall_x=0.2)
    fly(sim, gz, 6.0, (0.3, 0.0, 0.0, 0.0))
    assert sim.resyncs > 0
    assert abs(sim.model.pos[0] - gz.p[0]) <= sim.resync_m
