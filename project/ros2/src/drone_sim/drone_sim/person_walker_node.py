"""
person_walker: walks the simulated person (sim.launch.py person:=true) to points.

  /person/goal     geometry_msgs/Point   walk to (x, y), world frame (z is ignored)
  /person/mission  std_msgs/String       walk a mission from missions_file by name;
                                         "stop" stops the person where it is
  /person/status   std_msgs/String       what it is doing (latched)

It reads where the person is from /sim/person/ground_truth and drives it on
/person/cmd_vel, the topic the keyboard also uses: it publishes only while walking,
so the keyboard works when it is idle (send "stop" before taking over).
Walking itself (straight lines, no avoidance): drone_sim/person_walk.py.
"""

import math
from typing import Optional, Tuple, Union

from drone_sim.person_walk import load_missions, Mission, Settings, Walker, Waypoint
from geometry_msgs.msg import Point, Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String
import yaml  # type: ignore[import-untyped]


class PersonWalker(Node):
    """Drive /person/cmd_vel from goals and missions."""

    def __init__(self):
        super().__init__('person_walker')
        settings = Settings(
            speed=self.declare_parameter('speed', 1.0).value,
            turn_rate=self.declare_parameter('turn_rate', 1.5).value,
            tolerance=self.declare_parameter('tolerance', 0.15).value)
        missions_file = self.declare_parameter('missions_file', '').value
        start = self.declare_parameter('mission', '').value
        self.walker = Walker(settings)
        self.missions = {}
        if missions_file:
            with open(missions_file) as f:
                self.missions = load_missions(yaml.safe_load(f) or {})
            self.get_logger().info(
                f'missions: {", ".join(self.missions) or "none"} ({missions_file})')
        if start and start not in self.missions:
            raise ValueError(f'mission:={start}: not in {missions_file or "no missions_file"}')
        # started once the person's pose is known
        self.pending: Union[str, Mission, None] = start
        self.pose: Optional[Tuple[float, float, float]] = None   # ground truth (x, y, yaw)
        self.was_active = False
        self.last_status = ''

        self.cmd = self.create_publisher(Twist, '/person/cmd_vel', 10)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.status_pub = self.create_publisher(String, '/person/status', latched)
        self.create_subscription(Odometry, '/sim/person/ground_truth', self.on_pose, 10)
        self.create_subscription(Point, '/person/goal', self.on_goal, 10)
        self.create_subscription(String, '/person/mission', self.on_mission, 10)
        self.create_timer(0.05, self.step)
        self.report()

    def now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    def on_pose(self, msg: Odometry):
        q = msg.pose.pose.orientation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        self.pose = (msg.pose.pose.position.x, msg.pose.pose.position.y, yaw)

    def on_goal(self, msg: Point):
        self.start(Mission('goal', [Waypoint(msg.x, msg.y)]))

    def on_mission(self, msg: String):
        name = msg.data.strip()
        if name == 'stop':
            self.walker.stop()
            self.get_logger().info('stopped')
        elif name in self.missions:
            self.start(self.missions[name])
        else:
            self.get_logger().error(
                f'no mission {name}: {", ".join(self.missions) or "no missions_file"}')

    def start(self, mission: Mission):
        if self.pose is None:
            self.get_logger().warn(
                f'{mission.name}: no /sim/person/ground_truth yet; starts once it comes')
            self.pending = mission
            return
        self.walker.go(mission, self.now())

    def step(self):
        if self.pose is None:
            return
        if self.pending:
            pending, self.pending = self.pending, None
            self.start(self.missions[pending] if isinstance(pending, str) else pending)
        speed, turn = self.walker.update(*self.pose, self.now())
        if self.walker.active or self.was_active:
            # One last zero when it stops: the guide keeps the last command it got
            twist = Twist()
            twist.linear.x, twist.angular.z = speed, turn
            self.cmd.publish(twist)
        self.was_active = self.walker.active
        self.report()

    def report(self):
        status = self.walker.status()
        if status != self.last_status:
            self.last_status = status
            self.status_pub.publish(String(data=status))
            # Two calls: rclpy refuses one call site logging at two severities
            if status.startswith('blocked'):
                self.get_logger().warn(status)
            else:
                self.get_logger().info(status)


def main():
    rclpy.init()
    rclpy.spin(PersonWalker())
