"""Where the drone really was vs where its estimate (fc/odom) said, through a flight bag.

python3 track.py BAG [FROM_S] [TO_S] [EVERY_S]   (seconds from the start of the bag)
"""
import math
import sys

from drone_interfaces.msg import OpticalFlow
from nav_msgs.msg import Odometry
from rclpy.serialization import deserialize_message
import rosbag2_py

bag = sys.argv[1]
start, end = (float(a) for a in (sys.argv[2:4] or ['0', '1e9']))
every = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
reader = rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=bag), rosbag2_py.ConverterOptions('', ''))
kinds = {'/sim/ground_truth': Odometry, '/fc/odom': Odometry, '/fc/optical_flow': OpticalFlow}
seen = {k: [] for k in kinds}
t0 = None
while reader.has_next():
    topic, data, t = reader.read_next()
    if topic not in kinds:
        continue
    t = t * 1e-9
    t0 = t if t0 is None else t0
    seen[topic].append((t - t0, deserialize_message(data, kinds[topic])))


def at(topic, t):
    return min(seen[topic], key=lambda s: abs(s[0] - t))[1] if seen[topic] else None


print('   t s    true x  true y  true z    est x   est y   est-true   flow quality')
t = start
last = min(end, max(s[0] for s in seen['/sim/ground_truth']))
while t <= last:
    tr, es, fl = at('/sim/ground_truth', t), at('/fc/odom', t), at('/fc/optical_flow', t)
    p, q = tr.pose.pose.position, es.pose.pose.position
    quality = getattr(fl, 'quality', '-') if fl else '-'
    print(f'{t:7.1f} {p.x:8.2f} {p.y:7.2f} {p.z:7.2f} {q.x:8.2f} {q.y:7.2f} '
          f'{math.hypot(q.x - p.x, q.y - p.y):9.3f}   {quality}')
    t += every
