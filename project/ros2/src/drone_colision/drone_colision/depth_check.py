"""
depth_check: how right is the sweep's depth map? Simulation only.

Pairs obstacle/depth (sweep_view) with sim/camera_depth (Gazebo's depth camera:
the answer key, at the fpv camera's place and view, exact distances) by their
time, and writes one row per pair to <out_dir>/<name>_<date>.csv:

  t                 s, sim time of the image
  frames            1 (in the summary: frames compared)
  answered          share of all pixels the sweep gave a distance for
  coverage          share of the pixels truly between nearest and farthest that it did
  compared_px       pixels compared: answered, and with a true distance
  no_truth_px       pixels answered where nothing is there (no true distance within
                    50 m, e.g. the background above room_world, which has no walls):
                    every such answer is wrong, and not in the RMSE
  rmse_m            root mean square error (m) of the compared pixels
  mae_m, bias_m     mean |error| and mean error (sweep - true; > 0: says farther)
  rel_median        median of |error| / true distance
  rmse_<band>_m     RMSE of the pixels truly near (< 1.5 m), mid (1.5-4 m), far (> 4 m)
  <band>_px         how many pixels that was

When stopped, the same over every pixel of every frame goes to <name>_<date>_summary.csv
and the log. Frames where no sweep ran (turning, hovering) have answered = 0.
"""
import csv
import math
import os
import time

from cv_bridge import CvBridge
from drone_colision.depth_error import compare, Sums
from drone_colision.sweep import Config
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image


def seconds(stamp):
    return stamp.sec + stamp.nanosec * 1e-9


class DepthCheck(Node):
    def __init__(self):
        super().__init__('depth_check')
        out_dir = os.path.expanduser(self.declare_parameter('out_dir', 'sweep_depth').value)
        name = self.declare_parameter('name', 'sweep_depth').value
        self.max_dt = self.declare_parameter('max_dt', 0.01).value      # s, pair tolerance
        self.nearest = self.declare_parameter('nearest', Config.nearest).value
        self.farthest = self.declare_parameter('farthest', Config.farthest).value
        os.makedirs(out_dir, exist_ok=True)
        base = os.path.join(out_dir, f'{name}_{time.strftime("%Y%m%d-%H%M%S")}')
        self.path, self.summary_path = base + '.csv', base + '_summary.csv'
        self.file = open(self.path, 'w', newline='')
        self.writer = None
        self.total = Sums(frames=0)
        self.bridge = CvBridge()
        self.sweeps = {}                  # time: depth map, waiting for the true one
        self.truths = {}
        self.create_subscription(Image, 'obstacle/depth', self.on_sweep, 10)
        self.create_subscription(Image, 'sim/camera_depth', self.on_true,
                                 qos_profile_sensor_data)
        self.get_logger().info(f'Comparing obstacle/depth with sim/camera_depth into {self.path}')

    def on_sweep(self, msg):
        self.add(self.sweeps, self.truths, msg, sweep_first=True)

    def on_true(self, msg):
        self.add(self.truths, self.sweeps, msg, sweep_first=False)

    def add(self, mine, theirs, msg, sweep_first):
        """Pair msg with the other side's map of the same time, or keep it for later."""
        t = seconds(msg.header.stamp)
        for other in list(theirs):
            if other < t - 2.0:
                del theirs[other]         # never paired: dropped by the other side
        match = min(theirs, key=lambda o: abs(o - t), default=None)
        image = self.bridge.imgmsg_to_cv2(msg, '32FC1')
        if match is None or abs(match - t) > self.max_dt:
            mine[t] = image
            return
        other = theirs.pop(match)
        est, true = (image, other) if sweep_first else (other, image)
        self.record(t, compare(est, true, self.nearest, self.farthest))

    def record(self, t, sums):
        self.total += sums
        row = {'t': round(t, 3), **sums.row()}
        if self.writer is None:
            self.writer = csv.DictWriter(self.file, fieldnames=list(row))
            self.writer.writeheader()
        self.writer.writerow(row)
        self.file.flush()                 # a crash keeps what was measured

    def finish(self):
        self.file.close()
        if not self.total.frames:
            self.get_logger().warn('No frame was compared: is sweep_view running, and '
                                   'the sim publishing sim/camera_depth?')
            return
        row = self.total.row()
        with open(self.summary_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerow(row)

        def m(key):
            return 'n/a' if math.isnan(row[key]) else f'{row[key]:.3f}'
        self.get_logger().info(
            f'{row["frames"]} frames: RMSE {m("rmse_m")} m (near {m("rmse_near_m")}, '
            f'mid {m("rmse_mid_m")}, far {m("rmse_far_m")}), median error '
            f'{m("rel_median")}, coverage {m("coverage")}. Rows: {self.path}')


def main(args=None):
    rclpy.init(args=args)
    node = DepthCheck()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.finish()
        node.destroy_node()
        rclpy.try_shutdown()
