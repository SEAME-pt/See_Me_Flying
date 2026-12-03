"""
Thrust ramp: raise the raw throttle stick in steps until the rangefinder sees
the drone leave the ground. Run by thrust_ramp.sh in the dev container.

PROPS ON, tethered, NAV ALTHOLD off the SA switch: fc_bridge runs with
throttle_without_althold, so the throttle stick here is thrust, not a climb
rate. Publishes /fc/setpoint_velocity at 20 Hz: throttle 1000 until TMP/go
exists, then start, start + step, ... every `every` seconds up to `max`.

Lift-off: two range readings in a row `lift` above the ground (the highest
reading while it sat still, or 0.02 m, the MTF-02P's minimum, when the ground
is too close to read). Then it keeps that
throttle until the range is `stop` above the ground, and cuts to 1000. It also
cuts on the ceiling, on disarm, on MSP RC OVERRIDE off, on NAV ALTHOLD on, and
on a lost link. Writes TMP/result.json and TMP/done.

If this script dies, fc_bridge gets no setpoint and sends throttle 1000.
"""
import argparse
import json
import math
import os
import time

MAX_SPEED_Z = 0.3   # fc_bridge's max_speed_z: full throttle stick
IDLE = 1000
GROUND_UNREADABLE = 0.02   # m, the MTF-02P's minimum: the ground when it reads nothing closer


def z_for(throttle):
    """The setpoint fc_bridge maps to this throttle stick (1500 + 500 z / max)."""
    return (throttle - 1500) / 500.0 * MAX_SPEED_Z


class Ramp:
    """The steps and the stop rules, without ROS (t in seconds, range in m)."""

    def __init__(self, start, step, every, top, lift, stop):
        self.start, self.step, self.every, self.top = start, step, every, top
        self.lift, self.stop = lift, stop
        self.t0 = None
        self.ground = None      # m; None: nothing finite on the ground (below the sensor's minimum)
        self.liftoff = None     # (throttle, t, range) at lift-off
        self.above = 0          # readings in a row `lift` above the ground
        self.done = None        # why it stopped
        self.max_range = None
        self.steps = []         # (t, throttle) each time the stick changed

    def on_ground(self, r):
        """A range reading before the ramp: the ground is the highest finite one."""
        if math.isfinite(r) and r > 0.0:
            self.ground = r if self.ground is None else max(self.ground, r)

    def throttle(self, t):
        if self.t0 is None:
            self.t0 = t
        if self.done:
            return IDLE
        if self.liftoff:
            return self.liftoff[0]   # hold the lift-off throttle until `stop`
        value = self.start + self.step * int((t - self.t0) // self.every)
        if value > self.top:
            self.done = f'ceiling {self.top} reached without lifting off'
            return IDLE
        if not self.steps or self.steps[-1][1] != value:
            self.steps.append((round(t - self.t0, 2), value))
        return value

    def on_range(self, t, r, current):
        if self.done or self.t0 is None or not math.isfinite(r):
            return
        self.max_range = r if self.max_range is None else max(self.max_range, r)
        base = self.ground if self.ground is not None else GROUND_UNREADABLE
        self.above = self.above + 1 if r >= base + self.lift else 0
        if self.liftoff is None and self.above >= 2:
            self.liftoff = (current, round(t - self.t0, 2), round(r, 3))
        if r >= base + self.stop:
            self.done = f'{r:.3f} m: {self.stop:.2f} m above the ground'

    def abort(self, why):
        if not self.done:
            self.done = why

    def result(self):
        return {'liftoff_throttle': self.liftoff[0] if self.liftoff else None,
                'liftoff_t_s': self.liftoff[1] if self.liftoff else None,
                'liftoff_range_m': self.liftoff[2] if self.liftoff else None,
                'ground_range_m': self.ground, 'max_range_m': self.max_range,
                'stopped': self.done, 'steps': self.steps,
                'settings': {'start': self.start, 'step': self.step, 'every_s': self.every,
                             'max': self.top, 'lift_m': self.lift, 'stop_m': self.stop}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--tmp', required=True, help='folder for go, done and result.json')
    ap.add_argument('--start', type=int, default=1100)
    ap.add_argument('--step', type=int, default=25)
    ap.add_argument('--every', type=float, default=2.0, help='seconds per step')
    ap.add_argument('--max', type=int, default=1500, help='ceiling: stops here without lift-off')
    ap.add_argument('--lift', type=float, default=0.03, help='m above the ground = lift-off')
    ap.add_argument('--stop', type=float, default=0.10, help='m above the ground: cut to idle')
    args = ap.parse_args()
    if not 1000 <= args.start <= args.max <= 1600:
        ap.error('need 1000 <= start <= max <= 1600')

    from drone_interfaces.msg import FcStatus
    from geometry_msgs.msg import TwistStamped
    import rclpy
    from sensor_msgs.msg import Range

    ramp = Ramp(args.start, args.step, args.every, args.max, args.lift, args.stop)
    go = os.path.join(args.tmp, 'go')
    state = {'throttle': IDLE, 'started': False, 'status': None}

    rclpy.init()
    node = rclpy.create_node('thrust_ramp')
    pub = node.create_publisher(TwistStamped, '/fc/setpoint_velocity', 10)

    def on_range(msg):
        if state['started']:
            ramp.on_range(time.monotonic(), msg.range, state['throttle'])
        else:
            ramp.on_ground(msg.range)

    def on_status(msg):
        state['status'] = msg
        if not state['started']:
            return
        if not msg.armed:
            ramp.abort('disarmed')
        elif not msg.rc_override_active:
            ramp.abort('MSP RC OVERRIDE off (SA)')
        elif msg.althold_active:
            ramp.abort('NAV ALTHOLD on: the stick is a climb rate, not thrust')
        elif not msg.link_ok:
            ramp.abort('link to INAV lost')

    node.create_subscription(Range, '/fc/range', on_range, 10)
    node.create_subscription(FcStatus, '/fc/status', on_status, 10)

    def tick():
        now = time.monotonic()
        if not state['started'] and os.path.exists(go):
            state['started'] = True
            print(f'ramp start, ground {ramp.ground}', flush=True)
        if state['started']:
            value = ramp.throttle(now)
            if value != state['throttle']:
                print(f'{now - ramp.t0:6.2f} s  throttle {value}', flush=True)
            state['throttle'] = value
        msg = TwistStamped()
        msg.header.stamp = node.get_clock().now().to_msg()
        msg.header.frame_id = 'base_link'
        msg.twist.linear.z = z_for(state['throttle'])
        pub.publish(msg)

    node.create_timer(0.05, tick)
    try:
        while rclpy.ok() and not ramp.done:
            rclpy.spin_once(node, timeout_sec=0.05)
        end = time.monotonic() + 1.0   # idle for a second, so the bridge sees it
        while rclpy.ok() and time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.05)
    except KeyboardInterrupt:
        ramp.abort('stopped (Ctrl-C)')
    finally:
        result = ramp.result()
        with open(os.path.join(args.tmp, 'result.json'), 'w') as f:
            json.dump(result, f, indent=2)
        open(os.path.join(args.tmp, 'done'), 'w').close()
        print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
