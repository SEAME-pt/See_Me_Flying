"""
What the dashboard shows, apart from ROS so it can be tested alone.

The dashboard node hands these functions the latest messages; they return
the labels, numbers and colours the Lichtblick panels show. Lichtblick keeps
showing a topic's last message forever, so every label here has a NO DATA
case for a message that is missing or older than stale_after_s: a dead
fc_bridge must not look like a disarmed drone.
"""
from dataclasses import dataclass
import math
from typing import List, Optional, Sequence, Tuple

NO_DATA = 'NO DATA'
TWO_BRIDGES = 'TWO FC_BRIDGES'

# LiPo cell voltage: full, empty under load, and the warning levels.
CELL_FULL_V = 4.2
CELL_EMPTY_V = 3.3
CELL_LOW_V = 3.5
CELL_CRITICAL_V = 3.3

# Motor outputs in µs (MSP_MOTOR): stopped and full throttle.
MOTOR_MIN_US = 1000
MOTOR_MAX_US = 2000

# Where the motors sit in the drone's frame (x forward, y left), in the mixer's
# order on a quad X (drone_interfaces/MotorOutputs): 1 rear right, 2 front
# right, 3 rear left, 4 front left. Half the motor-to-motor distance, in m.
ARM_M = 0.09
MOTOR_XY = [(-ARM_M, -ARM_M), (ARM_M, -ARM_M), (-ARM_M, ARM_M), (ARM_M, ARM_M)]

RGBA = Tuple[float, float, float, float]
GREY: RGBA = (0.55, 0.55, 0.55, 1.0)


@dataclass
class Status:
    """The /fc/status fields the dashboard reads, as last received."""

    armed: bool
    link_ok: bool
    arming_blockers: Sequence[str]


def is_fresh(age_s: Optional[float], stale_after_s: float) -> bool:
    """Return True for a message received at most stale_after_s ago."""
    return age_s is not None and age_s <= stale_after_s


def fc_state(status: Optional[Status], age_s: Optional[float], stale_after_s: float,
             fc_bridges: int) -> str:
    """
    Return the armed label: ARMED, READY, BLOCKED, NO LINK, NO DATA or TWO FC_BRIDGES.

    BLOCKED: disarmed and INAV lists reasons it would refuse to arm. Two
    fc_bridges on one domain (a teammate's sim) mix their fc/status, so
    nothing they say can be trusted: that wins over everything else. With
    the link down, fc_bridge still holds INAV's last answer, so the state is
    unknown: NO LINK says why.
    """
    if fc_bridges > 1:
        return TWO_BRIDGES
    if status is None or not is_fresh(age_s, stale_after_s):
        return NO_DATA
    if not status.link_ok:
        return 'NO LINK'
    if status.armed:
        return 'ARMED'
    return 'BLOCKED' if status.arming_blockers else 'READY'


def link_state(status: Optional[Status], age_s: Optional[float],
               stale_after_s: float) -> str:
    """Return LINK OK, NO LINK or NO DATA."""
    if status is None or not is_fresh(age_s, stale_after_s):
        return NO_DATA
    return 'LINK OK' if status.link_ok else 'NO LINK'


def cell_voltage(voltage_v: float, cells: int) -> float:
    """Return the voltage per cell, or NaN without a cell count."""
    if cells <= 0 or not math.isfinite(voltage_v):
        return math.nan
    return voltage_v / cells


def battery_percent(percentage: float, cell_v: float) -> float:
    """
    Return the charge in percent, 0-100, or NaN when nothing tells.

    INAV's own estimate (BatteryState.percentage, 0-1) when it gives one,
    else a straight line from empty to full cell voltage.
    """
    if math.isfinite(percentage) and percentage >= 0.0:
        return min(100.0, percentage * 100.0)
    if not math.isfinite(cell_v):
        return math.nan
    fraction = (cell_v - CELL_EMPTY_V) / (CELL_FULL_V - CELL_EMPTY_V)
    return 100.0 * min(1.0, max(0.0, fraction))


def battery_state(cell_v: float, fresh: bool) -> str:
    """Return OK, LOW, CRITICAL or NO DATA, from the voltage per cell."""
    if not fresh or not math.isfinite(cell_v):
        return NO_DATA
    if cell_v <= CELL_CRITICAL_V:
        return 'CRITICAL'
    return 'LOW' if cell_v <= CELL_LOW_V else 'OK'


def motor_fraction(us: float) -> float:
    """Return a motor output in µs as 0 (stopped) to 1 (full)."""
    return min(1.0, max(0.0, (us - MOTOR_MIN_US) / (MOTOR_MAX_US - MOTOR_MIN_US)))


def motor_color(fraction: Optional[float]) -> RGBA:
    """Return grey for no data, else green (idle) through yellow to red (full)."""
    if fraction is None:
        return GREY
    if fraction < 0.5:
        return (2.0 * fraction, 0.8, 0.1, 1.0)
    return (1.0, 0.8 * (2.0 - 2.0 * fraction), 0.1, 1.0)


def motor_fractions(motors: Optional[Sequence[int]], fresh: bool) -> List[Optional[float]]:
    """Return one fraction per drawn motor (four), None where there is no data."""
    out: List[Optional[float]] = [None] * len(MOTOR_XY)
    if motors is None or not fresh:
        return out
    for i, us in enumerate(motors[:len(out)]):
        out[i] = motor_fraction(us)
    return out
