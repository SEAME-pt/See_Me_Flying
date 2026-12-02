"""
dashboard: fc_bridge's topics as ready-to-show values for the Foxglove dashboard.

Lichtblick (make dashboard) can only show what a topic holds, and keeps a
topic's last message forever. This node turns fc_bridge's topics into what the
layout in monitoring/lichtblick/ shows, ten times a second:

  dashboard/fc_state         ARMED, READY, BLOCKED, NO DATA or TWO FC_BRIDGES
  dashboard/link             LINK OK, NO LINK or NO DATA
  dashboard/battery_percent  0-100, INAV's estimate or from the cell voltage
  dashboard/cell_voltage     V per cell
  dashboard/battery_state    OK, LOW, CRITICAL or NO DATA
  dashboard/drone            a drone (MarkerArray) with a bar per motor
  /tf                        dashboard -> dashboard_drone: the drone's attitude

The labels are in view.py. Started by sim.launch.py with foxglove:=true.
Only listens: nothing here can command the drone.
"""
import math
from typing import Dict, Optional

from drone_dashboard import view
from drone_interfaces.msg import FcStatus, MotorOutputs
from geometry_msgs.msg import Point, QuaternionStamped, TransformStamped
import rclpy
from rclpy._rclpy_pybind11 import RCLError
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState
from std_msgs.msg import ColorRGBA, Float32, String
from tf2_ros import TransformBroadcaster
from visualization_msgs.msg import Marker, MarkerArray

PARENT_FRAME = 'dashboard'
DRONE_FRAME = 'dashboard_drone'
BAR_MAX_M = 0.15   # a motor bar at full throttle


def color(rgba: view.RGBA) -> ColorRGBA:
    return ColorRGBA(r=rgba[0], g=rgba[1], b=rgba[2], a=rgba[3])


class Dashboard(Node):

    def __init__(self):
        super().__init__('dashboard')
        self.stale_after_s = self.declare_parameter('stale_after_s', 2.0).value
        rate_hz = self.declare_parameter('rate_hz', 10.0).value

        # Arrival times on the node clock: Gazebo's in the sim, which often runs
        # slower than real time (fc_bridge's once-a-second status then comes
        # less often than once a wall second); wall time on the drone.
        self.arrived: Dict[str, float] = {}
        self.status: Optional[view.Status] = None
        self.attitude: Optional[QuaternionStamped] = None
        self.battery: Optional[BatteryState] = None
        self.motors: Optional[MotorOutputs] = None

        sub = qos_profile_sensor_data   # takes reliable and best-effort publishers alike
        self.create_subscription(FcStatus, 'fc/status', self.on_status, sub)
        self.create_subscription(QuaternionStamped, 'fc/attitude', self.keep('attitude'), sub)
        self.create_subscription(BatteryState, 'fc/battery', self.keep('battery'), sub)
        self.create_subscription(MotorOutputs, 'fc/motors', self.keep('motors'), sub)

        self.fc_state_pub = self.create_publisher(String, 'dashboard/fc_state', 10)
        self.link_pub = self.create_publisher(String, 'dashboard/link', 10)
        self.percent_pub = self.create_publisher(Float32, 'dashboard/battery_percent', 10)
        self.cell_pub = self.create_publisher(Float32, 'dashboard/cell_voltage', 10)
        self.battery_state_pub = self.create_publisher(String, 'dashboard/battery_state', 10)
        self.drone_pub = self.create_publisher(MarkerArray, 'dashboard/drone', 10)
        self.tf = TransformBroadcaster(self)

        steady = Clock(clock_type=ClockType.STEADY_TIME)
        self.create_timer(1.0 / rate_hz, self.update, clock=steady)

    def keep(self, name: str):
        def store(msg) -> None:
            setattr(self, name, msg)
            self.arrived[name] = self.now_s()
        return store

    def on_status(self, msg: FcStatus) -> None:
        self.status = view.Status(msg.armed, msg.link_ok, list(msg.arming_blockers))
        self.arrived['status'] = self.now_s()

    def now_s(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    def age(self, name: str) -> Optional[float]:
        t = self.arrived.get(name)
        return None if t is None else self.now_s() - t

    def fresh(self, name: str) -> bool:
        return view.is_fresh(self.age(name), self.stale_after_s)

    def update(self) -> None:
        bridges = self.count_publishers('fc/status')
        self.fc_state_pub.publish(String(data=view.fc_state(
            self.status, self.age('status'), self.stale_after_s, bridges)))
        self.link_pub.publish(String(data=view.link_state(
            self.status, self.age('status'), self.stale_after_s)))
        self.publish_battery()
        stamp = self.get_clock().now().to_msg()
        self.publish_attitude(stamp)
        self.publish_drone(stamp)

    def publish_battery(self) -> None:
        b = self.battery if self.fresh('battery') else None
        cell_v = math.nan
        if b is not None:
            cell_v = view.cell_voltage(b.voltage, len(b.cell_voltage))
            percent = view.battery_percent(b.percentage, cell_v)
            # Only real numbers: a gauge or plot cannot show NaN.
            if math.isfinite(percent):
                self.percent_pub.publish(Float32(data=percent))
            if math.isfinite(cell_v):
                self.cell_pub.publish(Float32(data=cell_v))
        self.battery_state_pub.publish(String(data=view.battery_state(cell_v, b is not None)))

    def publish_attitude(self, stamp) -> None:
        t = TransformStamped()
        t.header.stamp = stamp
        t.header.frame_id = PARENT_FRAME
        t.child_frame_id = DRONE_FRAME
        t.transform.translation.z = 0.1   # above the grid
        if self.fresh('attitude') and self.attitude is not None:
            t.transform.rotation = self.attitude.quaternion
        else:
            t.transform.rotation.w = 1.0  # level, until fc/attitude arrives
        self.tf.sendTransform(t)

    def marker(self, stamp, marker_id: int, kind: int, rgba: view.RGBA,
               xyz=(0.0, 0.0, 0.0), size=(0.01, 0.01, 0.01)) -> Marker:
        m = Marker()
        m.header.stamp = stamp
        m.header.frame_id = DRONE_FRAME
        m.ns = 'drone'
        m.id = marker_id
        m.type = kind
        m.action = Marker.ADD
        m.frame_locked = True
        m.pose.position.x, m.pose.position.y, m.pose.position.z = xyz
        m.pose.orientation.w = 1.0
        m.scale.x, m.scale.y, m.scale.z = size
        m.color = color(rgba)
        return m

    def publish_drone(self, stamp) -> None:
        motors = self.motors if self.fresh('motors') else None
        fractions = view.motor_fractions(None if motors is None else motors.motors,
                                         fresh=motors is not None)
        dark = (0.2, 0.2, 0.22, 1.0)
        markers = [self.marker(stamp, 0, Marker.CUBE, dark, size=(0.07, 0.05, 0.03))]
        # The two arms of the X, motor to motor.
        length = 2.0 * math.hypot(view.ARM_M, view.ARM_M)
        for i, yaw in enumerate((math.pi / 4, -math.pi / 4)):
            arm = self.marker(stamp, 1 + i, Marker.CUBE, dark, size=(length, 0.012, 0.008))
            arm.pose.orientation.z = math.sin(yaw / 2)
            arm.pose.orientation.w = math.cos(yaw / 2)
            markers.append(arm)
        # The nose: a red arrow pointing forward (+x), like INAV Configurator.
        nose = self.marker(stamp, 3, Marker.ARROW, (0.9, 0.1, 0.1, 1.0), size=(0.012, 0.02, 0.02))
        nose.points = [Point(x=0.04), Point(x=0.16)]
        markers.append(nose)
        for i, ((x, y), f) in enumerate(zip(view.MOTOR_XY, fractions)):
            rgba = view.motor_color(f)
            prop = (rgba[0], rgba[1], rgba[2], 0.6)
            markers.append(self.marker(stamp, 10 + i, Marker.CYLINDER, prop, (x, y, 0.02),
                                       (0.1, 0.1, 0.005)))
            height = max(0.003, BAR_MAX_M * (f or 0.0))
            markers.append(self.marker(stamp, 20 + i, Marker.CUBE, rgba,
                                       (x, y, 0.03 + height / 2), (0.025, 0.025, height)))
            label = self.marker(stamp, 30 + i, Marker.TEXT_VIEW_FACING, (1.0, 1.0, 1.0, 1.0),
                                (x, y, 0.06 + BAR_MAX_M), (0.0, 0.0, 0.03))
            label.text = f'M{i + 1} ' + ('--' if f is None else f'{f * 100:.0f}%')
            markers.append(label)
        self.drone_pub.publish(MarkerArray(markers=markers))


def main(args=None):
    rclpy.init(args=args)
    node = Dashboard()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except RCLError:
        # Ctrl-C can shut the context down between two waits (same as safety_manager).
        if rclpy.ok():
            raise
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
