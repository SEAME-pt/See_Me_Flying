"""
link_model: the drone's Wi-Fi link in the sim (sim.launch.py link:=true).

Without it, ROS sees the sim drone's sensors at 50 Hz the instant they change,
and Gazebo gets every command at once. With it, everything that is on the drone
(fc_bridge's sim backend, flow_model, fc_telemetry, and the estimator standing
in for INAV) publishes on sim/onboard/*, and this node passes it on to fc/* the
way the real link does: at most rate_hz, late, restamped with the time it
arrives (as the inav backend stamps what it receives). Commands go the other
way, from fc_bridge's sim/onboard/command to Gazebo. Rates and delays:
drone_sim/link.py.

Its settings live in sim.yaml (link_model) and can be changed during a flight,
for both directions at once, e.g. ros2 param set /link_model delay_s 0.02
"""

import random

from drone_interfaces.msg import MotorOutputs, OpticalFlow, RcChannels
from drone_sim.link import Link
from geometry_msgs.msg import QuaternionStamped, Twist
from nav_msgs.msg import Odometry
from rcl_interfaces.msg import SetParametersResult
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState, Range

# Drone to ROS: what INAV reports over the link, by fc/ topic name.
STATE = {'odom': Odometry, 'attitude': QuaternionStamped, 'range': Range,
         'optical_flow': OpticalFlow, 'motors': MotorOutputs, 'battery': BatteryState,
         'rc': RcChannels}


class LinkNode(Node):
    """Pass sim/onboard/* to fc/*, and commands to Gazebo, through Link models."""

    def __init__(self):
        super().__init__('link_model')
        # Defaults as in sim.yaml, which is where to change them.
        rate_hz = self.declare_parameter('rate_hz', 10.0).value
        delay_s = self.declare_parameter('delay_s', 0.01).value
        jitter_s = self.declare_parameter('jitter_s', 0.08).value
        seed = self.declare_parameter('seed', -1).value
        gz_twist_topic = self.declare_parameter(
            'gz_twist_topic', '/X3/gazebo/command/twist').value
        rng = random.Random(seed if seed >= 0 else None)
        # (Link, publisher, restamp) per topic
        self.routes = {}
        for name, kind in STATE.items():
            self.add_route(f'sim/onboard/{name}', f'fc/{name}', kind,
                           Link(rate_hz, delay_s, jitter_s, rng), restamp=True)
        self.add_route('sim/onboard/command', gz_twist_topic, Twist,
                       Link(rate_hz, delay_s, jitter_s, rng), restamp=False)
        self.create_timer(0.01, self.deliver)
        self.add_on_set_parameters_callback(self.on_parameters)
        self.describe(rate_hz, delay_s, jitter_s)

    def describe(self, rate_hz, delay_s, jitter_s):
        self.get_logger().info(
            f'link: {rate_hz:g} Hz, {delay_s * 1000:.0f} ms + up to '
            f'{jitter_s * 1000:.0f} ms each way')

    def on_parameters(self, changes):
        """Apply new rate_hz, delay_s or jitter_s to both directions at once."""
        new = {p.name: p.value for p in changes}
        rate_hz, delay_s, jitter_s = (
            float(new.get(name, self.get_parameter(name).value))
            for name in ('rate_hz', 'delay_s', 'jitter_s'))
        try:
            for link, _, _ in self.routes.values():
                link.configure(rate_hz, delay_s, jitter_s)
        except ValueError as e:
            return SetParametersResult(successful=False, reason=str(e))
        self.describe(rate_hz, delay_s, jitter_s)
        return SetParametersResult(successful=True)

    def add_route(self, source, target, kind, link, restamp):
        pub = self.create_publisher(kind, target, 10)
        self.routes[source] = (link, pub, restamp)
        self.create_subscription(
            kind, source, lambda msg, s=source: self.on_message(s, msg), 10)

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def on_message(self, source, msg):
        self.routes[source][0].send(self.now(), msg)

    def deliver(self):
        """Publish what has crossed the link by now."""
        t = self.get_clock().now()
        for link, pub, restamp in self.routes.values():
            for msg in link.receive(t.nanoseconds * 1e-9):
                if restamp:
                    msg.header.stamp = t.to_msg()
                pub.publish(msg)


def main():
    rclpy.init()
    rclpy.spin(LinkNode())
