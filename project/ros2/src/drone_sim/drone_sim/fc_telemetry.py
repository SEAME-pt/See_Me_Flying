"""
The telemetry INAV sends that Gazebo has no part for: motor outputs, battery, RC.

Plain Python, used by fc_telemetry_node, so the sim publishes fc/motors,
fc/battery and fc/rc in the same units as fc_bridge's inav backend (MSP_MOTOR
and MSP_RC in µs, BatteryState in V and A), and the dashboard and
metrics_exporter show the sim as they show the drone.

The battery is a model, not a measurement: a 4S LiPo whose open-circuit
voltage follows its charge, sagging under a current that grows with the motor
outputs. Rough numbers, only so the gauge drains and the warnings can be seen.
"""
from typing import List, Optional, Sequence

# Gazebo's X3 rotors in INAV's motor order (quad X, drone_interfaces/MotorOutputs):
# M1 rear right = rotor_3, M2 front right = rotor_0, M3 rear left = rotor_1,
# M4 front left = rotor_2 (rotor poses in Fuel's X3 UAV model).
INAV_FROM_ROTOR = [3, 0, 1, 2]

MOTOR_STOP_US = 1000
MOTOR_FULL_US = 2000

# The longest step the battery takes as flight time; more is a clock jump.
MAX_STEP_S = 1.0

# LiPo open-circuit voltage per cell against charge (0-1).
OCV_TABLE = [(0.0, 3.30), (0.1, 3.60), (0.3, 3.75), (0.5, 3.82), (0.7, 3.92),
             (0.9, 4.08), (1.0, 4.20)]


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def motor_us(rad_s: float, max_rad_s: float) -> int:
    """Return a rotor speed as INAV's motor output: 1000 stopped, 2000 at max_rad_s."""
    fraction = clamp(abs(rad_s) / max_rad_s, 0.0, 1.0) if max_rad_s > 0 else 0.0
    return round(MOTOR_STOP_US + fraction * (MOTOR_FULL_US - MOTOR_STOP_US))


def inav_motors(rotor_rad_s: Sequence[float], max_rad_s: float) -> List[int]:
    """Return the four motor outputs in INAV's order from the rotor speeds in Gazebo's."""
    return [motor_us(rotor_rad_s[r], max_rad_s) for r in INAV_FROM_ROTOR]


def ocv_per_cell(charge: float) -> float:
    """Return the open-circuit cell voltage at this charge (0-1), from OCV_TABLE."""
    charge = clamp(charge, 0.0, 1.0)
    for (c0, v0), (c1, v1) in zip(OCV_TABLE, OCV_TABLE[1:]):
        if charge <= c1:
            return v0 + (v1 - v0) * (charge - c0) / (c1 - c0)
    return OCV_TABLE[-1][1]


class Battery:
    """A LiPo drained by the motors: charge, current and voltage under load."""

    def __init__(self, cells: int = 4, capacity_mah: float = 1300.0, idle_a: float = 0.5,
                 full_a: float = 60.0, cell_resistance_ohm: float = 0.01, charge: float = 1.0):
        self.cells = cells
        self.capacity_mah = capacity_mah
        self.idle_a = idle_a
        self.full_a = full_a          # all four motors at full output
        self.cell_resistance_ohm = cell_resistance_ohm
        self.charge = charge          # 0-1
        self.current_a = idle_a

    def step(self, dt_s: float, motors_us: Sequence[int]) -> None:
        """
        Advance dt_s seconds with these motor outputs.

        A step back or over MAX_STEP_S is a clock jump, not flight time: a sim
        reset, or another sim's /clock on the same ROS domain. It is skipped,
        or one jump would empty the battery.
        """
        if not 0 < dt_s <= MAX_STEP_S:
            return
        fractions = [clamp((m - MOTOR_STOP_US) / (MOTOR_FULL_US - MOTOR_STOP_US), 0.0, 1.0)
                     for m in motors_us] or [0.0]
        # Propeller power grows faster than linearly with the output.
        load = sum(f ** 1.5 for f in fractions) / len(fractions)
        self.current_a = self.idle_a + self.full_a * load
        used_mah = self.current_a * dt_s / 3.6
        self.charge = clamp(self.charge - used_mah / self.capacity_mah, 0.0, 1.0)

    @property
    def voltage_v(self) -> float:
        per_cell = ocv_per_cell(self.charge) - self.current_a * self.cell_resistance_ohm
        return self.cells * per_cell


def rc_us(axis: float) -> int:
    """
    Return a joystick axis as an RC channel in µs.

    The RadioMaster over USB reads -1 at full right, up and switch on, while
    INAV's channels read 2000 there (above 1500: right, forward, on).
    """
    return round(1500 - 500 * clamp(axis, -1.0, 1.0))


def rc_channels(axes: Sequence[float], roll: int, pitch: int, yaw: int, throttle: int,
                arm: int, takeover: int) -> List[int]:
    """
    Return channels in INAV's order: roll, pitch, yaw, throttle, AUX1-AUX4.

    The sim's radio has no prearm, and its takeover switch plays the part of
    the drone's MSP RC OVERRIDE switch (AUX3): it hands the drone to ROS or the
    radio. An axis index the joystick does not have reads as centred (1500),
    a switch as off (1000).
    """
    def stick(i: int) -> int:
        return rc_us(axes[i]) if 0 <= i < len(axes) else 1500

    def switch(i: int) -> int:
        return rc_us(axes[i]) if 0 <= i < len(axes) else MOTOR_STOP_US

    return [stick(roll), stick(pitch), stick(yaw), stick(throttle),
            switch(arm), MOTOR_STOP_US, switch(takeover), MOTOR_STOP_US]


def rotor_speeds(names: Sequence[str], velocities: Sequence[float],
                 slowdown: float) -> List[Optional[float]]:
    """
    Return the four rotor speeds in rad/s from a JointState, by joint name.

    The world's JointStatePublisher sends the rotor joints X3/rotor_<n>_joint.
    The motor model spins those joints slowdown times slower than the motor
    (rotorVelocitySlowdownSim in the world), so the motor speed is scaled back.
    None for a rotor missing from the message.
    """
    out: List[Optional[float]] = [None] * len(INAV_FROM_ROTOR)
    for name, v in zip(names, velocities):
        for n in range(len(out)):
            if name.endswith(f'rotor_{n}_joint'):
                out[n] = v * slowdown
    return out


def latest_or_zero(values: Sequence[Optional[float]]) -> List[float]:
    """Return the rotor speeds, 0 for a rotor not heard from yet."""
    return [0.0 if v is None else v for v in values]
