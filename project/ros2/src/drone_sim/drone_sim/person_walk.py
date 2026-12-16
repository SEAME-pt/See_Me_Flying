"""
The simulated person's walking: plain Python, no ROS (person_walker_node uses it).

A Walker steers the person's guide (models/person_guide) to points in the world
frame, one after another: turn towards the point, walk to it, correct the heading
on the way, stop when close, wait there, then go on. It walks in straight lines and
does not avoid anything: a mission's points must keep to the aisles.
If the person stops getting closer (a table in the way), the walk ends "blocked".
"""

from dataclasses import dataclass
import math
from typing import List, Optional, Tuple


@dataclass
class Waypoint:
    """A point to walk to (m, world frame), how long to wait there, and where to face."""

    x: float
    y: float
    wait_s: float = 0.0
    yaw: Optional[float] = None   # rad; None: keep the heading it arrives with


@dataclass
class Mission:
    """Waypoints walked in order; loop: start again after the last one."""

    name: str
    points: List[Waypoint]
    loop: bool = False


@dataclass
class Settings:
    """How the person walks."""

    speed: float = 1.0            # m/s, an easy walking pace
    turn_rate: float = 1.5        # rad/s at most
    tolerance: float = 0.15       # m: arrived
    turn_in_place: float = 1.0    # rad: heading error above which it only turns
    yaw_tolerance: float = 0.05   # rad: faces the waypoint's yaw
    blocked_s: float = 3.0        # s without getting 0.1 m closer: blocked


def wrap(angle: float) -> float:
    """Return angle in [-pi, pi)."""
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def steer(x: float, y: float, yaw: float, goal_x: float, goal_y: float,
          s: Settings) -> Tuple[float, float]:
    """Return (forward speed, turn rate) that takes a person at (x, y, yaw) to the goal."""
    dx, dy = goal_x - x, goal_y - y
    distance = math.hypot(dx, dy)
    error = wrap(math.atan2(dy, dx) - yaw)
    turn = max(-s.turn_rate, min(s.turn_rate, 2.0 * error))
    if abs(error) > s.turn_in_place:
        return 0.0, turn
    # Slower when facing away, and in the last metre, to stop on the point
    speed = s.speed * math.cos(error) * min(1.0, 0.2 + distance)
    return speed, turn


def face(yaw: float, target: float, s: Settings) -> float:
    """Return the turn rate that turns a person from yaw to target."""
    return max(-s.turn_rate, min(s.turn_rate, 2.0 * wrap(target - yaw)))


class Walker:
    """Walk a mission, or a single point. Call update() with the person's pose."""

    def __init__(self, settings: Settings = Settings()):
        self.s = settings
        self.mission: Optional[Mission] = None
        self.index = 0
        self.phase = 'idle'       # idle, walking, facing, waiting, done, blocked
        self.since = 0.0          # when this phase (or the last progress) started
        self.best = math.inf      # the closest it got to the point since `since`

    def go(self, mission: Mission, now: float):
        """Start walking a mission (a single point is a mission of one)."""
        if not mission.points:
            raise ValueError(f'mission {mission.name}: no points')
        self.mission, self.index = mission, 0
        self.enter('walking', now)

    def stop(self):
        self.mission, self.phase = None, 'idle'

    @property
    def active(self) -> bool:
        return self.phase in ('walking', 'facing', 'waiting')

    @property
    def point(self) -> Optional[Waypoint]:
        return self.mission.points[self.index] if self.mission else None

    def enter(self, phase: str, now: float):
        self.phase, self.since, self.best = phase, now, math.inf

    def update(self, x: float, y: float, yaw: float, now: float) -> Tuple[float, float]:
        """Return the (forward speed, turn rate) to send now; (0, 0) when not walking."""
        p = self.point
        if not self.active or p is None:
            return 0.0, 0.0
        if self.phase == 'walking':
            distance = math.hypot(p.x - x, p.y - y)
            if distance <= self.s.tolerance:
                self.enter('facing' if p.yaw is not None else 'waiting', now)
                return self.update(x, y, yaw, now)
            if distance < self.best - 0.1:
                self.best, self.since = distance, now
            elif now - self.since > self.s.blocked_s:
                self.phase = 'blocked'
                return 0.0, 0.0
            return steer(x, y, yaw, p.x, p.y, self.s)
        if self.phase == 'facing':
            assert p.yaw is not None
            if abs(wrap(p.yaw - yaw)) <= self.s.yaw_tolerance:
                self.enter('waiting', now)
                return self.update(x, y, yaw, now)
            return 0.0, face(yaw, p.yaw, self.s)
        # waiting
        if now - self.since < p.wait_s:
            return 0.0, 0.0
        self.advance(now)
        return self.update(x, y, yaw, now) if self.active else (0.0, 0.0)

    def advance(self, now: float):
        """Go on to the next point; done after the last one (unless the mission loops)."""
        assert self.mission is not None
        if self.index + 1 < len(self.mission.points):
            self.index += 1
        elif self.mission.loop:
            self.index = 0
        else:
            self.phase = 'done'
            return
        self.enter('walking', now)

    def status(self) -> str:
        """One line on what it is doing, for /person/status."""
        p, m = self.point, self.mission
        if p is None or m is None:
            return 'idle'
        where = f'({p.x:.2f}, {p.y:.2f})'
        step = f'{m.name} {self.index + 1}/{len(m.points)}: ' if len(m.points) > 1 else ''
        if self.phase == 'done':
            return f'done: {m.name}' if len(m.points) > 1 else f'arrived {where}'
        if self.phase == 'blocked':
            return f'blocked: {step}cannot reach {where}'
        if self.phase == 'facing':
            return f'{step}turning at {where}'
        if self.phase == 'waiting':
            return f'{step}waiting {p.wait_s:g} s at {where}'
        return f'{step}walking to {where}'


def load_missions(data: dict) -> dict:
    """
    Return {name: Mission} from a missions file's contents (person_missions.yaml).

    Points are named in `points` ({name: [x, y]}) or given as [x, y] in place.
    Each step of a mission is a point, or {to: point, wait: s, yaw_deg: deg}.
    """
    named = data.get('points') or {}

    def where(p) -> Tuple[float, float]:
        if isinstance(p, str):
            if p not in named:
                raise ValueError(f'unknown point {p}')
            p = named[p]
        if not (isinstance(p, (list, tuple)) and len(p) == 2):
            raise ValueError(f'a point is [x, y] or a name in points: {p}')
        return float(p[0]), float(p[1])

    missions = {}
    for name, m in (data.get('missions') or {}).items():
        steps = []
        for step in m.get('steps') or []:
            if isinstance(step, dict):
                x, y = where(step.get('to'))
                yaw = step.get('yaw_deg')
                steps.append(Waypoint(x, y, float(step.get('wait', 0.0)),
                                      None if yaw is None else math.radians(float(yaw))))
            else:
                steps.append(Waypoint(*where(step)))
        if not steps:
            raise ValueError(f'mission {name}: no steps')
        missions[name] = Mission(name, steps, bool(m.get('loop', False)))
    return missions
