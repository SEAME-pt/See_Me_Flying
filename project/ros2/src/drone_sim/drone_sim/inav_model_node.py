"""
inav_model node (sim, drone:=brook): INAV between fc_bridge and Gazebo's velocity controller.

sim.launch.py starts it for an airframe with an inav_model.yaml. fc_bridge's
sim backend (through link_model, when link:=true) then sends its Twist to
command_topic instead of Gazebo; this node turns it into the sticks the real
drone's INAV gets, flies them with the INAV model, and makes Gazebo's
velocity controller follow (gz_twist_topic). The logic is in inav_sim.py and
inav_model.py; this file only moves messages.

Inputs: the Twist, fc/status (armed, and whether fc_bridge has a fresh
setpoint), Gazebo's odometry (where the drone really is) and
sim/surface_height (the floor or table under it, from flow_model).
INAV's settings: the airframe's `diff all` files (drone_settings), then,
with proposal true, the changes our stack needs (proposal_settings), read
from airframe_dir. proposal false (sim.launch.py inav:=today) flies the
drone's INAV as it is set up now.
"""
from dataclasses import replace
import os

from drone_interfaces.msg import FcStatus
from drone_sim.inav_model import Settings
from drone_sim.inav_sim import Gains, InavSim, Truth
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.exceptions import ParameterUninitializedException
from rclpy.node import Node
from rclpy.parameter import Parameter
from std_msgs.msg import Float64


class InavModelNode(Node):

    def __init__(self):
        super().__init__('inav_model')
        p = self.declare_parameter
        # Defaults as in sim.yaml and airframes/brook/inav_model.yaml, which is where
        # to change them.
        folder = p('airframe_dir', '').value
        names = self.file_list('drone_settings')
        if not names:
            raise RuntimeError('inav_model: no INAV settings files (parameter drone_settings, '
                               "in the airframe's inav_model.yaml)")
        if p('proposal', True).value:
            names += self.file_list('proposal_settings')
        paths = [os.path.join(folder, n) for n in names]
        texts = []
        for path in paths:
            with open(path) as f:
                texts.append(f.read())
        gains = Gains(track=p('track_gain', 5.0).value, position=p('position_gain', 6.0).value,
                      drag=p('drag', 0.4).value, yaw=p('yaw_gain', 2.0).value,
                      yaw_lag=p('yaw_lag', 0.55).value)
        # fc_bridge's full stick, and the drone's drag also slows INAV's model drone.
        settings = replace(Settings.from_diff(*texts),
                           max_speed_xy=p('max_speed_xy', 0.5).value,
                           max_speed_z=p('max_speed_z', 0.3).value,
                           max_yaw_rate=p('max_yaw_rate', 1.0).value,
                           drag=gains.drag)
        self.sim = InavSim(settings, gains, timeout_s=p('setpoint_timeout_s', 0.3).value,
                           rest_height=p('rest_height', 0.0).value,
                           resync_m=p('resync_m', 0.5).value)
        self.dt = 1.0 / p('rate_hz', 100.0).value
        self.warned_resyncs = 0

        self.create_subscription(Twist, p('command_topic', '/sim/inav/command').value,
                                 self.on_command, 10)
        self.create_subscription(FcStatus, 'fc/status', self.on_status, 10)
        self.create_subscription(Odometry, p('odom_topic', '/X3/odom').value,
                                 self.on_odom, 10)
        self.create_subscription(Float64, 'sim/surface_height', self.on_surface, 10)
        self.pub = self.create_publisher(
            Twist, p('gz_twist_topic', '/X3/gazebo/command/twist').value, 10)
        # The sim clock: INAV pauses with Gazebo.
        self.create_timer(self.dt, self.step)

        modes = 'NAV ALTHOLD' + ' + POSHOLD' * settings.poshold + ' + SURFACE' * settings.surface
        sticks = settings.nav_user_control_mode if settings.poshold else 'ANGLE'
        self.get_logger().info(
            f'INAV from {", ".join(paths)}: {modes}; sticks {sticks}, '
            f'nav_manual_speed {settings.nav_manual_speed} cm/s, climb '
            f'{settings.nav_mc_manual_climb_rate} cm/s, yaw_rate {settings.yaw_rate * 10} deg/s')

    def file_list(self, name):
        """Return a list-of-file-names parameter; empty if it is not given."""
        self.declare_parameter(name, Parameter.Type.STRING_ARRAY)
        try:
            return list(self.get_parameter(name).value or [])
        except ParameterUninitializedException:
            return []

    def on_command(self, msg: Twist) -> None:
        self.sim.on_setpoint(msg.linear.x, msg.linear.y, msg.linear.z, msg.angular.z)

    def on_status(self, msg: FcStatus) -> None:
        self.sim.on_status(msg.armed, msg.following_setpoints, msg.holding, msg.setpoint_age_s)

    def on_odom(self, msg: Odometry) -> None:
        p, q, v = msg.pose.pose.position, msg.pose.pose.orientation, msg.twist.twist.linear
        self.sim.on_truth(Truth((p.x, p.y, p.z), (q.x, q.y, q.z, q.w), (v.x, v.y, v.z)))

    def on_surface(self, msg: Float64) -> None:
        self.sim.on_surface(msg.data)

    def step(self) -> None:
        command = self.sim.step(self.dt)
        if command is None:
            return
        out = Twist()
        out.linear.x, out.linear.y, out.linear.z, out.angular.z = command
        self.pub.publish(out)
        if self.sim.resyncs > self.warned_resyncs:
            self.warned_resyncs = self.sim.resyncs
            self.get_logger().warn(
                'Gazebo could not follow INAV (blocked?): INAV moved to where the drone is',
                throttle_duration_sec=5.0)


def main(args=None):
    rclpy.init(args=args)
    node = InavModelNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
