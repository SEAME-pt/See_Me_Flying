"""
fc_telemetry node (sim only): fc/motors, fc/battery and fc/rc, as INAV would send them.

On the real drone fc_bridge's inav backend publishes these from MSP. In the sim
fc_bridge talks to Gazebo, which has no battery or radio channels, so this node
fills in: motor outputs from the X3's rotor speeds (sim/rotor_states, bridged
from the world's JointStatePublisher), a modelled battery (fc_telemetry.Battery)
and the RadioMaster's channels from joy (only while the radio is plugged in).
The logic is in fc_telemetry.py.
"""
from typing import List, Optional

from drone_interfaces.msg import MotorOutputs, RcChannels
from drone_sim.fc_telemetry import (Battery, inav_motors, latest_or_zero, rc_channels,
                                    rotor_speeds)
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState, JointState, Joy

ROTORS = 4


class FcTelemetryNode(Node):

    def __init__(self):
        super().__init__('fc_telemetry')
        p = self.declare_parameter
        self.max_rad_s = p('max_rotor_rad_s', 800.0).value
        self.slowdown = p('rotor_slowdown', 10.0).value
        self.battery = Battery(cells=p('cells', 4).value,
                               capacity_mah=p('capacity_mah', 1300.0).value,
                               idle_a=p('idle_current_a', 0.5).value,
                               full_a=p('full_current_a', 60.0).value)
        self.axes = {name: p(f'axis_{name}', default).value for name, default in (
            ('roll', 0), ('pitch', 1), ('throttle', 2), ('yaw', 3), ('arm', 4), ('takeover', 6))}

        self.rotor_rad_s: List[Optional[float]] = [None] * ROTORS
        self.create_subscription(JointState, 'sim/rotor_states', self.on_rotors, 10)
        self.create_subscription(Joy, 'joy', self.on_joy, 10)
        self.motors_pub = self.create_publisher(MotorOutputs, 'fc/motors', 10)
        self.battery_pub = self.create_publisher(BatteryState, 'fc/battery', 10)
        self.rc_pub = self.create_publisher(RcChannels, 'fc/rc', 10)

        self.last_step = None
        # The sim clock: a paused sim drains no battery.
        self.create_timer(1.0 / p('rate_hz', 10.0).value, self.step)

    def on_rotors(self, msg: JointState) -> None:
        speeds = rotor_speeds(msg.name, msg.velocity, self.slowdown)
        self.rotor_rad_s = [new if new is not None else old
                            for new, old in zip(speeds, self.rotor_rad_s)]

    def on_joy(self, msg: Joy) -> None:
        a = self.axes
        ch = rc_channels(msg.axes, a['roll'], a['pitch'], a['yaw'], a['throttle'],
                         a['arm'], a['takeover'])
        rc = RcChannels()
        rc.header.stamp = self.get_clock().now().to_msg()
        rc.roll, rc.pitch, rc.yaw, rc.throttle = ch[:4]
        rc.channels = ch
        self.rc_pub.publish(rc)

    def step(self) -> None:
        now = self.get_clock().now()
        dt = 0.0 if self.last_step is None else (now - self.last_step).nanoseconds * 1e-9
        self.last_step = now
        motors = inav_motors(latest_or_zero(self.rotor_rad_s), self.max_rad_s)
        self.battery.step(dt, motors)
        stamp = now.to_msg()

        out = MotorOutputs()
        out.header.stamp = stamp
        out.motors = motors
        self.motors_pub.publish(out)

        b = self.battery
        msg = BatteryState()
        msg.header.stamp = stamp
        msg.voltage = float(b.voltage_v)
        msg.current = float(-b.current_a)   # ROS: negative while discharging
        msg.percentage = float(b.charge)
        msg.present = True
        msg.power_supply_status = BatteryState.POWER_SUPPLY_STATUS_DISCHARGING
        msg.power_supply_technology = BatteryState.POWER_SUPPLY_TECHNOLOGY_LIPO
        msg.cell_voltage = [float('nan')] * b.cells   # like INAV: the count, no per-cell
        self.battery_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = FcTelemetryNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
