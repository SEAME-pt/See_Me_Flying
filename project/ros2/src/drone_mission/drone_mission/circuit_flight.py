
"""
demo_flight: a scripted client of the mission action servers.

Takeoff, a square of side `side` (forward, then a quarter turn left, four
times), then Land. Each step waits for the previous one; after a rejected or
failed step it skips to Land. Stands in for whatever will plan real missions later.
"""
import math
import time

from drone_interfaces.action import Goto, Land, Takeoff
import rclpy
from rclpy._rclpy_pybind11 import RCLError
from rclpy.action import ActionClient
from rclpy.node import Node

ROUTE = [
    Goto.Goal(forward=5.0),            # side 1: 5 m ahead
    Goto.Goal(yaw=-math.pi / 2),        # corner: quarter turn right
    Goto.Goal(forward=3.0),            # side 2: 3 m
    Goto.Goal(yaw=-math.pi / 2),        # corner
    Goto.Goal(forward=5.0),            # side 3: 5 m
    Goto.Goal(yaw=-math.pi / 2),        # corner
    Goto.Goal(forward=3.0),            # side 4: 3 m, back at the start
    Goto.Goal(yaw=-math.pi / 2),        # face the original direction again
]


class CircuitFlight(Node):
    def __init__(self):
        super().__init__('circuit_flight')
        self.height = self.declare_parameter('height', 1.2).value
        self.side = self.declare_parameter('side', 1.0).value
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
        for step in ROUTE:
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
