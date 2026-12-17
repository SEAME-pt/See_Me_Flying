"""
INAV in the sim, between fc_bridge and Gazebo (drone:=brook). No ROS here: it runs in unit tests.

On the real drone, fc_bridge sends INAV four sticks and INAV flies them. In
the sim, fc_bridge's sim backend sends a body-frame velocity (a Twist) that
used to go straight to Gazebo's velocity controller. With an airframe that
has an inav_model.yaml, inav_model_node puts this in between:

1. the Twist becomes the sticks fc_bridge's inav backend would send (with
   the same full-stick speeds), and INAV flies them (inav_model.py);
2. Gazebo's controller is made to follow that flight. It pushes with
       acceleration = track gain x (command - velocity)
   (the airframe's velocityGain / mass) and the rotors drag the drone by
   drag x velocity, so asking for
       command = v + (a + drag x v) / track + position_gain / track x (p - p_true)
   makes the drone fly INAV's velocity v and acceleration a, and pulls it
   back onto INAV's position p. The yaw rate the same way: Gazebo's turn rate
   lags the command by yaw_lag, and yaw_gain pulls it onto INAV's heading.

What fc_bridge's inav backend tells INAV besides the setpoint is copied too:
- no fresh setpoint (its setpoint timeout): centred sticks and throttle 1000,
  which in NAV ALTHOLD is a descent at the manual climb rate, to the ground;
- disarmed: INAV does nothing. Arming starts it from where the drone is.

If Gazebo cannot follow (the drone hits a wall), INAV is moved to where the
drone really is once they are resync_m apart: on the real drone, INAV's
estimate is all it knows.
"""

from dataclasses import dataclass
import math
from typing import NamedTuple, Optional, Tuple

from drone_sim.inav_model import InavModel, Settings, Sticks, sticks_from_setpoint

# us: what fc_bridge's inav backend sends on the throttle without a fresh setpoint
# (msp::RC_MIN_US in fc_bridge.cpp).
THROTTLE_LOW = 1000

Vector = Tuple[float, float, float]
Quaternion = Tuple[float, float, float, float]          # x, y, z, w
Velocity = Tuple[float, float, float, float]            # x, y, z (m/s), yaw rate (rad/s)


class Truth(NamedTuple):
    """Where the drone really is (Gazebo): position, attitude, body-frame velocity."""

    position: Vector
    attitude: Quaternion
    velocity: Vector              # body frame (FLU), as Gazebo's odometry gives it


@dataclass
class Gains:
    """How Gazebo's controller is made to follow INAV (see the module docstring)."""

    track: float = 5.0            # 1/s: the airframe's velocityGain / mass
    position: float = 6.0         # 1/s^2: pull onto INAV's position
    drag: float = 0.4             # 1/s: the airframe's rotor drag
    yaw: float = 2.0              # 1/s: pull onto INAV's heading
    yaw_lag: float = 0.55         # s: Gazebo's turn rate lags its command by this


def rotate(q: Quaternion, v: Vector) -> Vector:
    """Rotate v by the unit quaternion q: body frame to world frame."""
    x, y, z, w = q
    # v + 2w (u x v) + 2 u x (u x v), u = (x, y, z)
    tx = 2.0 * (y * v[2] - z * v[1])
    ty = 2.0 * (z * v[0] - x * v[2])
    tz = 2.0 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + y * tz - z * ty,
            v[1] + w * ty + z * tx - x * tz,
            v[2] + w * tz + x * ty - y * tx)


def unrotate(q: Quaternion, v: Vector) -> Vector:
    """Rotate v by the inverse of q: world frame to body frame."""
    return rotate((-q[0], -q[1], -q[2], q[3]), v)


def yaw_of(q: Quaternion) -> float:
    """Return the heading (rad, CCW from x) of the attitude q."""
    x, y, z, w = q
    return math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))


def setpoint_timed_out(following: bool, holding: bool, setpoint_age_s: float,
                       timeout_s: float) -> bool:
    """
    Return True if fc_bridge has no fresh setpoint, from its fc/status.

    following_setpoints is false both when the setpoints stop and while
    fc/hold is on. Holding with fresh setpoints sends centred sticks (hold
    here); without them, throttle 1000 as well. fc_bridge publishes its
    status whenever freshness changes, so setpoint_age_s tells which.
    """
    if following:
        return False
    if holding:
        return setpoint_age_s < 0.0 or setpoint_age_s > timeout_s
    return True


class Follower:
    """The command that makes Gazebo's velocity controller fly INAV's flight."""

    def __init__(self, gains: Gains):
        self.g = gains

    def command(self, ref, yaw_accel: float, position: Vector, yaw: float) -> Velocity:
        """
        Return the world-frame velocity and yaw rate to ask Gazebo for.

        ref: INAV's State (position, velocity and acceleration, world frame),
        yaw_accel: how fast INAV's turn rate changes (rad/s^2),
        position, yaw: where the drone really is.
        """
        g = self.g
        out = []
        for p, v, a, true_p, drag in ((ref.x, ref.vx, ref.ax, position[0], g.drag),
                                      (ref.y, ref.vy, ref.ay, position[1], g.drag),
                                      (ref.z, ref.vz, ref.az, position[2], 0.0)):
            out.append(v + (a + drag * v) / g.track + g.position / g.track * (p - true_p))
        heading_error = math.remainder(ref.yaw - yaw, 2.0 * math.pi)
        rate = ref.yaw_rate + g.yaw_lag * yaw_accel + g.yaw * heading_error
        return (out[0], out[1], out[2], rate)


class InavSim:
    """
    INAV between fc_bridge's sim backend and Gazebo: feed it messages, step it.

    rest_height: how high the drone's origin is above the ground when it sits
    on it (the bottom of its collision box), so INAV's ground and Gazebo's agree.
    """

    def __init__(self, settings: Settings, gains: Gains, timeout_s: float = 0.3,
                 rest_height: float = 0.0, resync_m: float = 0.5):
        self.model = InavModel(settings)
        self.follower = Follower(gains)
        self.timeout_s = timeout_s
        self.rest_height = rest_height
        self.resync_m = resync_m
        self.setpoint: Velocity = (0.0, 0.0, 0.0, 0.0)   # body frame, from fc_bridge
        self.timed_out = True       # until fc_bridge's status says otherwise
        self.armed = False
        self.truth: Optional[Truth] = None
        self.surface: Optional[float] = None
        self.restart = True         # start INAV again from the truth at the next step
        self.resyncs = 0            # times INAV was moved to the truth (for warnings)

    # ----- inputs -----

    def on_setpoint(self, x: float, y: float, z: float, yaw_rate: float) -> None:
        """fc_bridge's Twist: body-frame velocity (m/s) and yaw rate (rad/s)."""
        self.setpoint = (x, y, z, yaw_rate)

    def on_status(self, armed: bool, following: bool, holding: bool,
                  setpoint_age_s: float) -> None:
        """fc_bridge's fc/status."""
        if armed != self.armed:
            self.restart = True
        self.armed = armed
        self.timed_out = setpoint_timed_out(following, holding, setpoint_age_s,
                                            self.timeout_s)

    def on_truth(self, truth: Truth) -> None:
        self.truth = truth

    def on_surface(self, height: float) -> None:
        """Set the height (m) of what is under the drone: the floor or a table top."""
        self.surface = height

    # ----- output -----

    def sticks(self) -> Sticks:
        """Return the sticks fc_bridge's inav backend would send now."""
        sticks = sticks_from_setpoint(*self.setpoint, self.model.s)
        if self.timed_out:
            sticks = Sticks(1500, 1500, THROTTLE_LOW, 1500)
        return sticks

    def step(self, dt: float) -> Optional[Velocity]:
        """
        Fly INAV for dt seconds; return the body-frame command for Gazebo.

        None until the drone's position and the ground under it are known.
        Disarmed: zero (Gazebo's controller is off anyway).
        """
        truth = self.truth
        if truth is None or self.surface is None:
            return None
        m = self.model
        m.ground = self.surface + self.rest_height
        yaw = yaw_of(truth.attitude)
        if self.restart or not self.armed:
            m.reset(*truth.position, yaw=yaw)
            self.restart = False
        if not self.armed:
            return (0.0, 0.0, 0.0, 0.0)
        rate_before = m.yaw_rate
        ref = m.step_sticks(dt, self.sticks())
        if max(abs(a - b) for a, b in zip((ref.x, ref.y, ref.z), truth.position)) \
                > self.resync_m:
            # Gazebo can't follow (a wall, a table): INAV goes where the drone is.
            m.pos = list(truth.position)
            m.vel = list(rotate(truth.attitude, truth.velocity))
            ref = m.state()
            self.resyncs += 1
        world = self.follower.command(ref, (m.yaw_rate - rate_before) / dt,
                                      truth.position, yaw)
        # Gazebo's controller turns its command by the drone's whole attitude.
        x, y, z = unrotate(truth.attitude, world[:3])
        return (x, y, z, world[3])
