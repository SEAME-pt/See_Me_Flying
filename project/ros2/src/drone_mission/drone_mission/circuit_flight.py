"""
circuit_flight: a scripted client of the mission action servers.

Takeoff, then `laps` times round a rectangle (forward `length`, a quarter turn
right, forward `width`, a quarter turn right, and again), then Land. Each step
waits for the previous one; after a rejected or failed step it skips to Land.

The defaults fit room_world from its spawn point (-3.566, 3.615), facing +x: the
rectangle spans x -3.57 to -1.07 and y 2.32 to 3.62, all carpet. The flow sensor
reads nothing over the white tables, so a route over them leaves the position
estimate behind and the drone overshoots: 1 m of carpet is left before the
nearest table (x -0.07) and 0.47 m before the one below (y 1.85).
room_world_surfaces.yaml has the tables' positions.
"""
import math
import time

from drone_interfaces.action import Goto, Land, Takeoff
import rclpy
from rclpy._rclpy_pybind11 import RCLError
from rclpy.action import ActionClient
from rclpy.node import Node

LENGTH = 2.5   # m, the sides along x at the start
WIDTH = 1.3    # m, the sides along y
LAPS = 2


def route(length, width, laps):
    """Return the Goto goals: `laps` times forward, turn right, forward, turn right, ..."""
    turn = Goto.Goal(yaw=-math.pi / 2)
    lap = [Goto.Goal(forward=length), turn, Goto.Goal(forward=width), turn] * 2
    return lap * laps


class CircuitFlight(Node):
    def __init__(self):
        super().__init__('circuit_flight')
        self.height = self.declare_parameter('height', 1.2).value
        self.length = self.declare_parameter('length', LENGTH).value
        self.width = self.declare_parameter('width', WIDTH).value
        self.laps = self.declare_parameter('laps', LAPS).value
        self.actions = {name: ActionClient(self, kind, f'mission/{name}')
                        for name, kind in [('takeoff', Takeoff), ('goto', Goto),
                                           ('land', Land)]}

    def send(self, name, goal, retry_s=0.0):
        """Send a goal and wait for its result; retry a rejection for retry_s seconds."""
        client = self.actions[name]
        client.wait_for_server()
        deadline = time.monotonic() + retry_s
        while True:
            future = client.send_goal_async(goal)
            rclpy.spin_until_future_complete(self, future)
            handle = future.result()
            if handle.accepted:
                break
            if time.monotonic() >= deadline:
                self.get_logger().error(f'{name} rejected')
                return None
            time.sleep(1.0)
        future = handle.get_result_async()
        rclpy.spin_until_future_complete(self, future)
        result = future.result().result
        self.get_logger().info(f'{name}: {"ok" if result.success else "FAILED"} '
                               f'({result.message})')
        return result if result.success else None

    def run(self):
        ok = self.send('takeoff', Takeoff.Goal(height=self.height), retry_s=120.0) is not None
        for step in route(self.length, self.width, self.laps):
            ok = ok and self.send('goto', step) is not None
            if not ok:
                break
        self.send('land', Land.Goal())     # always land, even after a failed step
        self.get_logger().info('Circuit done' if ok else 'Circuit stopped early, landed')


def main(args=None):
    rclpy.init(args=args)
    node = CircuitFlight()
    try:
        node.run()
    except KeyboardInterrupt:
        pass
    except RCLError:
        # Ctrl-C can shut the context down between two waits; not a crash then.
        if rclpy.ok():
            raise
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
