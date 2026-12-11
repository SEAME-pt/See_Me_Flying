"""
How the real drone will fly our velocity commands: fc_bridge's sticks, then INAV 9.1.0.

No ROS here: plain Python, so it runs in unit tests and in inav_response.

On the real drone, fc_bridge turns each velocity setpoint into four sticks
(drone_fc_bridge/src/inav_sticks.cpp) and INAV flies them in the modes its
switches turn on. This module does both, one INAV loop per step(), copied
from INAV's source (fc_core.c, rc_curves.c, rc_controls.c, navigation.c,
navigation_multicopter.c, fp_pid.c, pid.c):

1. sticks: 1500 + 500 * v / full for each axis, as fc_bridge sends them;
2. INAV reads them: a small deadband, then expo (rc_expo), with its own
   integer arithmetic. Below min_check the throttle reads as zero;
3. sideways, with NAV POSHOLD and nav_user_control_mode = CRUISE, a stick
   past pos_hold_deadband is a speed (nav_manual_speed at full stick). Let
   go, and INAV aims for a point speed x nav_mc_pos_deceleration_time
   further on, and holds it. Its position (P) and velocity (PID +
   feed-forward) controllers ask for an acceleration, limited to 9.8 m/s^2,
   a jerk of 17 m/s^3 and nav_mc_bank_angle. In ATTI a stick is a tilt and
   only centred sticks hold position; without POSHOLD a stick is always a
   tilt (ANGLE mode) and nothing holds position;
4. ANGLE mode tilts the drone with a lag (mc_p_level), and its drag slows it;
5. height, in NAV ALTHOLD: the throttle stick past alt_hold_deadband is a
   climb rate (nav_mc_manual_climb_rate); centred, INAV holds the height it
   was let go at. With SURFACE too, the throttle stick is a height above
   the ground instead (0 to nav_max_terrain_follow_alt);
6. yaw: the stick past pos_hold_deadband is a turn rate (yaw_rate); centred,
   INAV holds the heading.

What comes out is the velocity INAV would fly. In the sim, Gazebo's
controller follows it (step 4 of #285).

Settings use INAV's own names, units and defaults, so the drone's `diff all`
can be read as it is (Settings.from_diff). Which modes are on comes from its
aux lines: the modes on the NAV ALTHOLD switch.

Left out: INAV's estimate (the model flies on its own state, as if INAV's
estimate were perfect, which a real baro and flow sensor are not), takeoff
and landing logic, braking mode, and INAV's vertical speed controller, which
depends on the drone's thrust: here it is a lag (climb_tau).
"""

from dataclasses import dataclass, field, fields, replace
import math
from typing import Any, Dict, Iterable, List, NamedTuple, Optional, Tuple

G = 9.80665              # m/s^2, INAV's GRAVITY_CMSS / 100
ACCEL_LIMIT = 9.8        # m/s^2, NAV_ACCELERATION_XY_MAX
JERK_LIMIT = 17.0        # m/s^3, MC_POS_CONTROL_JERK_LIMIT_CMSSS
LEVEL_P_SCALE = 1 / 6.56   # FP_PID_LEVEL_P_MULTIPLIER: angle error (deg) -> rate (deg/s)
HEADING_LPF_HZ = 2.0     # HEADING_HOLD_ERROR_LPF_FREQ
CENTRE_US, HALF_US = 1500, 500
MIN_COMMAND, MAX_THROTTLE = 1000, 2000    # INAV 9: motor range, MAX_THROTTLE
# INAV's mode numbers in aux lines (fc_msp_box.c, permanentId)
NAV_ALTHOLD, NAV_POSHOLD, SURFACE = 3, 11, 33


@dataclass
class Settings:
    """
    What shapes the flight: fc_bridge's full stick, INAV's settings and modes, the drone.

    INAV settings by their CLI names, in their units, with INAV 9.1.0's
    defaults: read the drone's own values with Settings.from_diff().
    """

    # fc_bridge's full stick (sim.yaml, fc_bridge)
    max_speed_xy: float = 0.5        # m/s, forward and sideways separately
    max_speed_z: float = 0.3         # m/s
    max_yaw_rate: float = 1.0        # rad/s
    # INAV: which navigation modes the ALTHOLD switch turns on (from aux lines)
    poshold: bool = True
    surface: bool = False
    # INAV: reading the sticks
    deadband: int = 2
    yaw_deadband: int = 2
    rc_expo: int = 70
    rc_yaw_expo: int = 20
    yaw_rate: int = 20               # x10 deg/s at full stick
    pos_hold_deadband: int = 10
    alt_hold_deadband: int = 50
    min_check: int = 1100            # throttle below this reads as zero
    thr_mid: int = 50                # %
    thr_expo: int = 0
    throttle_idle: float = 8.0       # %
    max_angle_inclination_rll: int = 450   # deci-deg at full stick, in ANGLE
    max_angle_inclination_pit: int = 450
    # INAV: position hold
    nav_user_control_mode: str = 'ATTI'    # or CRUISE
    nav_manual_speed: int = 750      # cm/s at full stick (CRUISE)
    nav_mc_pos_deceleration_time: int = 120   # 1/100 s
    nav_mc_pos_expo: int = 10
    nav_mc_pos_xy_p: int = 65
    nav_mc_vel_xy_p: int = 40
    nav_mc_vel_xy_i: int = 15
    nav_mc_vel_xy_d: int = 100
    nav_mc_vel_xy_ff: int = 40
    nav_mc_vel_xy_dterm_lpf_hz: float = 2.0
    nav_mc_vel_xy_dterm_attenuation: int = 90
    nav_mc_vel_xy_dterm_attenuation_start: int = 10
    nav_mc_vel_xy_dterm_attenuation_end: int = 60
    nav_mc_bank_angle: int = 35      # deg
    mc_p_level: int = 20
    nav_mc_heading_p: int = 60
    heading_hold_rate_limit: int = 90   # deg/s
    # INAV: height
    nav_mc_manual_climb_rate: int = 200   # cm/s at full stick
    nav_mc_pos_z_p: int = 50
    nav_max_terrain_follow_alt: int = 100   # cm, SURFACE: full throttle stick
    inav_max_surface_altitude: int = 200    # cm, the rangefinder is trusted below
    # The drone, not INAV: estimates until flight logs say better
    drag: float = 0.4                # 1/s: rotors and ducts slow it by drag x speed
    climb_tau: float = 0.3           # s: how fast INAV's climb rate follows its target
    yaw_tau: float = 0.1             # s: how fast the turn rate follows its target
    # set lines from a diff that are not fields here (for a reader's information)
    ignored: List[str] = field(default_factory=list, compare=False, repr=False)

    @classmethod
    def from_diff(cls, *texts: str) -> 'Settings':
        """Return INAV's defaults with `diff all` texts (or set/aux lines) applied in order."""
        return apply_diff(cls(), *texts)


def apply_diff(settings: Settings, *texts: str) -> Settings:
    """
    Apply INAV CLI text: `set` lines for the active profiles, and `aux` lines for the modes.

    Profiles: only the control and battery profile active at the end (as
    `diff all` restores them last; 1 if never named). Modes: after the aux
    lines, NAV ALTHOLD's switch must exist; poshold and surface say whether
    NAV POSHOLD and SURFACE are on that same switch position.
    """
    types = {f.name: f.type for f in fields(Settings) if f.name != 'ignored'}
    changes: Dict[str, Any] = {}
    ignored = list(settings.ignored)
    aux: Dict[int, Tuple[int, int, int, int]] = {}
    for text in texts:
        lines = [ln.split('#', 1)[0].strip() for ln in text.splitlines()]
        lines = [ln for ln in lines if ln]
        active = {'control_profile': '1', 'battery_profile': '1', 'mixer_profile': '1'}
        for ln in lines:      # the last selection wins (diff all restores it at the end)
            words = ln.split()
            if words[0] in active and len(words) == 2:
                active[words[0]] = words[1]
        section = None
        for ln in lines:
            words = ln.split()
            if words[0] in active and len(words) == 2:
                section = (words[0], words[1])
            elif words[0] == 'aux' and len(words) >= 6:
                index, mode, channel, low, high = (int(w) for w in words[1:6])
                aux[index] = (mode, channel, low, high)
            elif words[0] == 'set' and '=' in ln:
                if section is not None and active[section[0]] != section[1]:
                    continue          # another profile's value
                name, value = (part.strip() for part in ln[3:].split('=', 1))
                if name not in types:
                    ignored.append(name)
                elif types[name] in (bool, 'bool'):
                    changes[name] = value.upper() in ('ON', 'TRUE', '1')
                elif types[name] in (str, 'str'):
                    changes[name] = value.upper()
                else:
                    changes[name] = (int if types[name] in (int, 'int') else float)(
                        float(value))
    if aux:
        changes.update(modes_from_aux(aux.values()))
    return replace(settings, ignored=ignored, **changes)


def modes_from_aux(aux: Iterable[Tuple[int, int, int, int]]) -> Dict[str, bool]:
    """Return poshold and surface: whether each is on wherever NAV ALTHOLD's switch is on."""
    ranges = list(aux)
    althold = [(c, lo, hi) for m, c, lo, hi in ranges if m == NAV_ALTHOLD and hi > lo]
    if not althold:
        raise ValueError('no NAV ALTHOLD switch in the aux lines: the model flies in '
                         'NAV ALTHOLD only (fc_bridge holds the throttle at idle without it)')

    def with_althold(mode: int) -> bool:
        return any(m == mode and c == ac and lo <= alo and hi >= ahi
                   for m, c, lo, hi in ranges for ac, alo, ahi in althold)
    return {'poshold': with_althold(NAV_POSHOLD), 'surface': with_althold(SURFACE)}


class Sticks(NamedTuple):
    """Stick positions in microseconds, as MSP_SET_RAW_RC sends them."""

    roll: int
    pitch: int
    throttle: int
    yaw: int


CENTRED = Sticks(CENTRE_US, CENTRE_US, CENTRE_US, CENTRE_US)


class State(NamedTuple):
    """Where the drone is and what it does, in the world frame (x, y, z up, yaw CCW)."""

    x: float
    y: float
    z: float
    vx: float
    vy: float
    vz: float
    ax: float
    ay: float
    az: float
    yaw: float
    yaw_rate: float


# ---------- fc_bridge: velocity setpoint -> sticks (inav_sticks.cpp) ----------

def stick(v: float, full: float, sign: int) -> int:
    """Return one stick: 1500 + 500 * v / full, clamped, rounded like std::lround."""
    frac = max(-1.0, min(1.0, sign * v / full))
    return int(math.floor(CENTRE_US + HALF_US * frac + 0.5))


def sticks_from_setpoint(x: float, y: float, z: float, yaw_rate: float,
                         s: Settings) -> Sticks:
    """Return the sticks fc_bridge sends for a body-frame setpoint (m/s, rad/s, FLU)."""
    if not all(math.isfinite(v) for v in (x, y, z, yaw_rate)):
        return CENTRED     # one bad axis means the rest can't be trusted either
    return Sticks(roll=stick(y, s.max_speed_xy, -1), pitch=stick(x, s.max_speed_xy, +1),
                  throttle=stick(z, s.max_speed_z, +1), yaw=stick(yaw_rate, s.max_yaw_rate, -1))


# ---------- INAV: reading the sticks (integer arithmetic, as in C) ----------

def c_div(a: int, b: int) -> int:
    """C's integer division: rounds toward zero."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def scale_range(x: int, src_from: int, src_to: int, dest_from: int, dest_to: int) -> int:
    """Scale x from one range to another, as INAV's scaleRange (maths.c)."""
    return c_div((dest_to - dest_from) * (x - src_from), src_to - src_from) + dest_from


def apply_deadband(value: int, deadband: int) -> int:
    """Zero inside the deadband, moved toward 0 by its width outside (applyDeadband)."""
    if abs(value) < deadband:
        return 0
    return value - deadband if value > 0 else value + deadband


def deadband_rescaled(value: int, deadband: int, limit: int = HALF_US) -> int:
    """Zero inside the deadband, stretched back to +-limit outside (applyDeadbandRescaled)."""
    if abs(value) < deadband:
        return 0
    if value > 0:
        return scale_range(value - deadband, 0, limit - deadband, 0, limit)
    return scale_range(value + deadband, -limit + deadband, 0, -limit, 0)


def rc_lookup(deflection: int, expo: int) -> int:
    """Apply expo to a stick deflection (-500..500), as INAV's rcLookup."""
    t = deflection / 100.0
    return int(round((2500.0 + expo * (t * t - 25.0)) * t / 25.0))


def rc_command(stick_us: int, expo: int, deadband: int) -> int:
    """Return INAV's rcCommand for roll, pitch or yaw (-500..500): deadband, then expo."""
    deflection = max(-HALF_US, min(HALF_US, stick_us - CENTRE_US))
    return rc_lookup(deadband_rescaled(deflection, deadband), expo)


def throttle_idle(s: Settings) -> int:
    """Return the idle throttle (us), as INAV's getThrottleIdleValue."""
    return int(MIN_COMMAND + (MAX_THROTTLE - MIN_COMMAND) / 100.0 * s.throttle_idle)


def throttle_curve(s: Settings) -> List[int]:
    """Return INAV's throttle lookup table (generateThrottleCurve), 11 points."""
    idle, mid, expo = throttle_idle(s), s.thr_mid, s.thr_expo
    table = []
    for i in range(11):
        tmp = 10 * i - mid
        y = 100 - mid if tmp > 0 else (mid if tmp < 0 else 1)
        value = 10 * mid + c_div(tmp * (100 - expo + c_div(expo * tmp * tmp, y * y)), 10)
        table.append(idle + c_div((MAX_THROTTLE - idle) * value, 1000))
    return table


def throttle_command(stick_us: int, s: Settings) -> int:
    """Return INAV's rcCommand[THROTTLE] (us) for a throttle stick (throttleStickMixedValue)."""
    value = max(s.min_check, min(2000, stick_us))
    value = c_div((value - s.min_check) * 1000, 2000 - s.min_check)
    if value > 999:
        return MAX_THROTTLE
    table, step = throttle_curve(s), value // 100
    return table[step] + c_div((value - step * 100) * (table[step + 1] - table[step]), 100)


def throttle_mid(s: Settings) -> int:
    """Return ALTHOLD's hold point when it starts with the stick low (rcLookupThrottleMid)."""
    idle = throttle_idle(s)
    return idle + c_div((MAX_THROTTLE - idle) * s.thr_mid, 100)


def surface_target(stick_us: int, s: Settings) -> float:
    """Return the height above the ground (m) a throttle stick asks for in SURFACE mode."""
    cm = scale_range(throttle_command(stick_us, s), throttle_idle(s), MAX_THROTTLE, 0,
                     s.nav_max_terrain_follow_alt)
    return cm / 100.0


def cruise_speed(stick_us: int, s: Settings) -> float:
    """Return the speed (m/s) INAV flies for a pitch or roll stick in CRUISE."""
    adjustment = deadband_rescaled(rc_command(stick_us, s.rc_expo, s.deadband),
                                   s.pos_hold_deadband)
    return adjustment * s.nav_manual_speed / 100.0 / (HALF_US - s.pos_hold_deadband)


# ---------- INAV: flying them ----------

def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def sign(v: float) -> int:
    """Return 1 or -1, with 0 counted as positive, like INAV's SIGN()."""
    return 1 if v >= 0 else -1


def lowpass(state: float, value: float, hz: float, dt: float) -> float:
    """Low-pass one step, as INAV's pt1FilterApply4."""
    rc = 1.0 / (2.0 * math.pi * hz)
    return state + dt / (rc + dt) * (value - state)


def sqrt_controller(error: float, kp: float, derivative_max: float, output_max: float,
                    dt: float) -> float:
    """Return a climb rate for a height error, as INAV's sqrtControllerApply."""
    linear = derivative_max / (kp * kp)
    if error > linear:
        rate = math.sqrt(2.0 * derivative_max * (error - linear / 2.0))
    elif error < -linear:
        rate = -math.sqrt(2.0 * derivative_max * (-error - linear / 2.0))
    else:
        rate = error * kp
    rate = clamp(rate, -abs(error) / dt, abs(error) / dt)
    return clamp(rate, -output_max, output_max)


class VelocityPid:
    """INAV's navPidApply3 for one horizontal axis: measurement D-term, back-calculation."""

    def __init__(self, s: Settings, measurement: float):
        self.kp = s.nav_mc_vel_xy_p / 20.0
        self.ki = s.nav_mc_vel_xy_i / 100.0
        self.kd = s.nav_mc_vel_xy_d / 100.0
        self.kff = s.nav_mc_vel_xy_ff / 100.0
        self.lpf_hz = s.nav_mc_vel_xy_dterm_lpf_hz
        self.kt = 2.0 / (self.kp / self.ki + self.kd / self.kp) if self.ki > 1e-6 else 0.0
        self.integrator = 0.0
        self.derivative = 0.0
        self.last = measurement

    def apply(self, setpoint: float, measurement: float, dt: float, lo: float, hi: float,
              d_scale: float) -> float:
        error = setpoint - measurement
        raw = -(measurement - self.last) / dt
        self.last = measurement
        if self.lpf_hz > 0:
            raw = lowpass(self.derivative, raw, self.lpf_hz, dt)
        self.derivative = raw
        out = (error * self.kp + self.integrator + self.kd * self.derivative * d_scale
               + setpoint * self.kff)
        limited = clamp(out, lo, hi)
        back = limited - out
        if sign(back) == sign(self.integrator):
            back = 0.0      # it may only shrink the integrator
        self.integrator += error * self.ki * dt + back * self.kt * dt
        return limited


class InavModel:
    """
    INAV in NAV ALTHOLD (with POSHOLD and SURFACE as set) flying a drone.

    One step() is one INAV loop. ground: the height (m) of whatever is under
    the drone, the floor or a table top: the drone rests on it, and SURFACE
    measures from it.
    """

    def __init__(self, settings: Optional[Settings] = None, x: float = 0.0, y: float = 0.0,
                 z: float = 0.0, yaw: float = 0.0):
        self.s = settings or Settings()
        if self.s.nav_user_control_mode not in ('ATTI', 'CRUISE'):
            raise ValueError(f'nav_user_control_mode {self.s.nav_user_control_mode}: '
                             'ATTI or CRUISE')
        self.ground = 0.0
        self.reset(x, y, z, yaw)

    def reset(self, x: float = 0.0, y: float = 0.0, z: float = 0.0, yaw: float = 0.0) -> None:
        """Still, here: INAV holding where its modes switched on."""
        self.pos = [x, y, z]
        self.vel = [0.0, 0.0, 0.0]
        self.tilt = [0.0, 0.0]          # m/s^2: the horizontal push the tilt gives now
        self.acc = [0.0, 0.0, 0.0]
        self.yaw, self.yaw_rate = yaw, 0.0
        self.target_xy = [x, y]
        self.adjusting_xy = False
        self.pids = [VelocityPid(self.s, 0.0), VelocityPid(self.s, 0.0)]
        self.last_accel = [0.0, 0.0]    # INAV's lastAccelTargetX/Y, for the jerk limit
        self.target_z, self.adjusting_z = z, False
        self.climb_demand, self.climb_constant = 0.0, False
        self.vz_target = 0.0
        self.heading_target, self.heading_rate = yaw, 0.0
        self.speed_target = [0.0, 0.0]  # m/s: what INAV's position controller asks for

    def state(self) -> State:
        (x, y, z), (vx, vy, vz), (ax, ay, az) = self.pos, self.vel, self.acc
        return State(x, y, z, vx, vy, vz, ax, ay, az, self.yaw, self.yaw_rate)

    def step(self, dt: float, x: float, y: float, z: float, yaw_rate: float) -> State:
        """Fly dt seconds of a body-frame velocity setpoint, as fc_bridge would send it."""
        return self.step_sticks(dt, sticks_from_setpoint(x, y, z, yaw_rate, self.s))

    def step_sticks(self, dt: float, sticks: Sticks) -> State:
        """Fly dt seconds holding these sticks (e.g. replayed from a flight log)."""
        if dt <= 0.0:
            raise ValueError(f'dt must be > 0, got {dt}')
        self._fly_xy(dt, sticks)
        self._fly_z(dt, sticks)
        self._fly_yaw(dt, sticks)
        return self.state()

    # ----- horizontal: POSHOLD (CRUISE or ATTI), or ANGLE only -----

    def _fly_xy(self, dt: float, sticks: Sticks) -> None:
        s = self.s
        x, y = self.pos[0], self.pos[1]
        vx, vy = self.vel[0], self.vel[1]
        cos_yaw, sin_yaw = math.cos(self.yaw), math.sin(self.yaw)
        pitch_rc = rc_command(sticks.pitch, s.rc_expo, s.deadband)
        roll_rc = rc_command(sticks.roll, s.rc_expo, s.deadband)
        moved = bool(deadband_rescaled(pitch_rc, s.pos_hold_deadband)
                     or deadband_rescaled(roll_rc, s.pos_hold_deadband))
        cruise = s.nav_user_control_mode == 'CRUISE'

        if s.poshold and moved:
            if cruise:
                # The target moves so the P controller asks for exactly the stick's
                # speed (adjustMulticopterPositionFromRCInput).
                kp = s.nav_mc_pos_xy_p / 100.0
                forward, right = cruise_speed(sticks.pitch, s), cruise_speed(sticks.roll, s)
                wx = forward * cos_yaw + right * sin_yaw       # body -> world
                wy = forward * sin_yaw - right * cos_yaw
                self.target_xy = [x + wx / kp, y + wy / kp]
            self.adjusting_xy = True
        elif s.poshold and self.adjusting_xy:
            # Let go: hold a point speed x deceleration time ahead (setMulticopterStopPosition).
            stop_time = s.nav_mc_pos_deceleration_time / 100.0
            self.target_xy = [x + vx * stop_time, y + vy * stop_time]
            self.adjusting_xy = False

        if s.poshold and not (moved and not cruise):
            pitch, roll = self._hold_position(dt, cos_yaw, sin_yaw)
        else:
            # ANGLE mode: the stick is the tilt (ATTI while moved, or no POSHOLD at all).
            pitch = math.radians(pitch_rc / HALF_US * s.max_angle_inclination_pit / 10.0)
            roll = math.radians(roll_rc / HALF_US * s.max_angle_inclination_rll / 10.0)

        # The push those angles give, back in world axes.
        push_forward = G * math.tan(pitch)
        push_right = G * math.tan(roll) / math.cos(pitch)
        push = [push_forward * cos_yaw + push_right * sin_yaw,
                push_forward * sin_yaw - push_right * cos_yaw]
        # ANGLE mode reaches the tilt with a lag; the drone's drag slows it.
        lag = min(dt * s.mc_p_level * LEVEL_P_SCALE, 1.0)
        for axis in range(2):
            self.tilt[axis] += (push[axis] - self.tilt[axis]) * lag
            self.acc[axis] = self.tilt[axis] - s.drag * self.vel[axis]
            self.vel[axis] += self.acc[axis] * dt
            self.pos[axis] += self.vel[axis] * dt

    def _hold_position(self, dt: float, cos_yaw: float, sin_yaw: float) -> Tuple[float, float]:
        """Return the pitch and roll (rad) INAV's position hold asks for."""
        s = self.s
        x, y, vx, vy = self.pos[0], self.pos[1], self.vel[0], self.vel[1]
        kp = s.nav_mc_pos_xy_p / 100.0
        max_speed = s.nav_manual_speed / 100.0

        # Position -> speed (updatePositionVelocityController_MC).
        sx, sy = kp * (self.target_xy[0] - x), kp * (self.target_xy[1] - y)
        total = math.hypot(sx, sy)
        if total > max_speed:
            sx, sy, total = sx * max_speed / total, sy * max_speed / total, max_speed
        expo = clamp(s.nav_mc_pos_expo / 100.0, 0.0, 1.0)
        scale = clamp(total / max_speed, 0.01, 1.0)
        factor = 1.0 - expo * (1.0 - scale * scale)
        sx, sy = sx * factor, sy * factor
        self.speed_target = [sx, sy]

        # Speed -> acceleration (updatePositionAccelController_MC).
        ex, ey = sx - vx, sy - vy
        error = math.hypot(ex, ey)
        if error > 0.001:
            limits = [ACCEL_LIMIT / error * abs(ex), ACCEL_LIMIT / error * abs(ey)]
        else:
            limits = [ACCEL_LIMIT / 1.414213] * 2
        jerk = JERK_LIMIT * dt
        d_scale = 1.0 - min(self._attenuation(math.hypot(sx, sy), max_speed),
                            self._attenuation(math.hypot(vx, vy), max_speed))
        accel = []
        for axis, (setpoint, measured) in enumerate(((sx, vx), (sy, vy))):
            last, limit = self.last_accel[axis], limits[axis]
            lo = clamp(last - jerk, -limit, limit)
            hi = clamp(last + jerk, -limit, limit)
            accel.append(self.pids[axis].apply(setpoint, measured, dt, lo, hi, d_scale))
        self.last_accel = accel

        # Acceleration -> bank angles, limited to nav_mc_bank_angle.
        forward_acc = accel[0] * cos_yaw + accel[1] * sin_yaw
        right_acc = accel[0] * sin_yaw - accel[1] * cos_yaw
        bank = math.radians(s.nav_mc_bank_angle)
        pitch = clamp(math.atan2(forward_acc, G), -bank, bank)
        roll = clamp(math.atan2(right_acc * math.cos(pitch), G), -bank, bank)
        return pitch, roll

    def _attenuation(self, speed: float, max_speed: float) -> float:
        """Return how much of the D-term goes at this speed (computeVelocityScale)."""
        s = self.s
        normalized = clamp(abs(speed) / max_speed, 0.0, 1.0)
        start = s.nav_mc_vel_xy_dterm_attenuation_start / 100.0
        end = s.nav_mc_vel_xy_dterm_attenuation_end / 100.0
        most = s.nav_mc_vel_xy_dterm_attenuation / 100.0
        return clamp((normalized - start) / (end - start) * most, 0.0, most)

    # ----- height: NAV ALTHOLD, or SURFACE -----

    def _fly_z(self, dt: float, sticks: Sticks) -> None:
        s = self.s
        climb_max = s.nav_mc_manual_climb_rate / 100.0
        height = self.pos[2] - self.ground      # what SURFACE measures (the rangefinder)
        if s.surface:
            # adjustMulticopterAltitudeFromRCInput, terrain following: the stick is a height.
            target = surface_target(sticks.throttle, s)
            trusted = 0.0 <= height <= s.inav_max_surface_altitude / 100.0
            if trusted and target > 0.10:
                rate = sqrt_controller(target - height, s.nav_mc_pos_z_p / 100.0,
                                       climb_max, climb_max, dt)
            elif trusted:
                rate = -0.5
            else:
                idle, mid = throttle_idle(s), throttle_mid(s)
                thr = clamp(throttle_command(sticks.throttle, s), idle, mid)
                rate = scale_range(int(thr), idle, mid, -200, -50) / 100.0
            # Always a constant climb in INAV's terms: limited to the manual climb rate.
            target_rate = clamp(rate, -climb_max, climb_max)
        else:
            zero = throttle_mid(s)
            adjustment = apply_deadband(throttle_command(sticks.throttle, s) - zero,
                                        s.alt_hold_deadband)
            if adjustment:
                # int16 arithmetic, as in INAV.
                span = (MAX_THROTTLE - zero if adjustment > 0 else zero - throttle_idle(s))
                span -= s.alt_hold_deadband
                self.climb_demand = c_div(adjustment * s.nav_mc_manual_climb_rate, span) / 100.0
                self.climb_constant = self.adjusting_z = True
            elif self.adjusting_z:
                self.target_z = self.pos[2]     # hold where the stick was let go
                self.climb_demand, self.climb_constant, self.adjusting_z = 0.0, False, False
            if self.climb_constant:
                target_rate = clamp(self.climb_demand, -climb_max, climb_max)
            else:
                target_rate = sqrt_controller(self.target_z - self.pos[2],
                                              s.nav_mc_pos_z_p / 100.0, climb_max, climb_max, dt)
        # Limit the change of the target to +0.5 g / -0.8 g (updateAltitudeVelocityController_MC).
        change = target_rate - self.vz_target
        if change <= -dt * G * 0.1:
            self.vz_target = max(target_rate, self.vz_target - dt * G * 0.8)
        elif change >= dt * G * 0.1:
            self.vz_target = min(target_rate, self.vz_target + dt * G * 0.5)
        else:
            self.vz_target = target_rate
        self.acc[2] = (self.vz_target - self.vel[2]) / max(s.climb_tau, dt)
        self.vel[2] += self.acc[2] * dt
        self.pos[2] += self.vel[2] * dt
        if self.pos[2] < self.ground:           # resting on the floor or a table
            self.pos[2], self.vel[2], self.acc[2] = self.ground, max(self.vel[2], 0.0), 0.0

    # ----- yaw: rate from the stick, or heading hold -----

    def _fly_yaw(self, dt: float, sticks: Sticks) -> None:
        s = self.s
        # INAV negates the yaw stick; fc_bridge sends counter-clockwise below 1500.
        command = -rc_command(sticks.yaw, s.rc_yaw_expo, s.yaw_deadband)
        if abs(command) > s.pos_hold_deadband:
            self.heading_target = self.yaw     # adjustMulticopterHeadingFromRCInput
            self.heading_rate = 0.0
            target = math.radians(command / HALF_US * s.yaw_rate * 10.0)
        else:
            # pidHeadingHold: whole degrees, P / 30, limited, low-passed at 2 Hz.
            error = math.remainder(self.heading_target - self.yaw, 2.0 * math.pi)
            rate = clamp(math.trunc(math.degrees(error)) * s.nav_mc_heading_p / 30.0,
                         -s.heading_hold_rate_limit, s.heading_hold_rate_limit)
            self.heading_rate = lowpass(self.heading_rate, rate, HEADING_LPF_HZ, dt)
            target = math.radians(self.heading_rate)
        self.yaw_rate += (target - self.yaw_rate) * min(dt / max(s.yaw_tau, dt), 1.0)
        self.yaw = math.remainder(self.yaw + self.yaw_rate * dt, 2.0 * math.pi)
