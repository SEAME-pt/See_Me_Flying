#!/usr/bin/env python3
"""
Flatten a flight bag (make drone) into one CSV row per fc/motors message, plus its rosout.

Runs inside the dev container (needs rosbag2_py and drone_interfaces):
    docker compose cp project/scripts/flight_analysis/bag_extract.py dev:/tmp/
    docker compose exec dev bash -c 'source /opt/ros/jazzy/setup.bash && \
        source ~/ros2_ws/install/setup.bash && python3 /tmp/bag_extract.py \
        ~/project/logs/measurements/flights/<bag> /tmp/<bag>.csv'
    docker compose cp dev:/tmp/<bag>.csv dev:/tmp/<bag>_rosout.txt .   (one at a time)

Columns hold the latest value of each topic. range: metres, 'none' when INAV sent -1
(fc/range +inf), '<2cm' for a valid reading under 2 cm (fc/range -inf). aux: ch5..ch12
as INAV sees them, logic-condition overrides included.
"""
import csv, math, sys
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

bag, out = sys.argv[1], sys.argv[2]
r = rosbag2_py.SequentialReader()
r.open(rosbag2_py.StorageOptions(uri=bag, storage_id='mcap'), rosbag2_py.ConverterOptions('cdr', 'cdr'))
types = {t.name: t.type for t in r.get_all_topics_and_types()}
want = ['/fc/status', '/fc/rc', '/fc/motors', '/fc/range', '/fc/odom', '/fc/attitude', '/fc/battery', '/fc/optical_flow']
r.set_filter(rosbag2_py.StorageFilter(topics=want + ['/rosout']))
state, rows, logs = {}, [], []
def quat_rp(q):
    roll = math.degrees(math.atan2(2*(q.w*q.x + q.y*q.z), 1 - 2*(q.x*q.x + q.y*q.y)))
    pitch = math.degrees(math.asin(max(-1, min(1, 2*(q.w*q.y - q.z*q.x)))))
    return roll, pitch
while r.has_next():
    topic, data, t = r.read_next()
    m = deserialize_message(data, get_message(types[topic]))
    ts = t / 1e9
    if topic == '/rosout':
        logs.append((ts, m.name, m.level, m.msg)); continue
    if topic == '/fc/status':
        state.update(armed=int(m.armed), althold=int(m.althold_active), override=int(m.rc_override_active),
                     link=int(m.link_ok), age=round(m.state_age_s, 2), gated=int(m.throttle_gated), sent=int(m.rc_sent))
    elif topic == '/fc/rc':
        state.update(thr=m.throttle, roll_st=m.roll, pitch_st=m.pitch, aux=' '.join(map(str, m.channels[4:12])))
    elif topic == '/fc/motors':
        for i, v in enumerate(m.motors[:4]): state[f'm{i}'] = v
    elif topic == '/fc/range':
        state['range'] = 'none' if m.range == math.inf else '<2cm' if m.range == -math.inf else round(m.range, 3)
    elif topic == '/fc/odom':
        state.update(z=round(m.pose.pose.position.z, 3), vz=round(m.twist.twist.linear.z, 3))
    elif topic == '/fc/attitude':
        rl, pt = quat_rp(m.quaternion); state.update(roll=round(rl, 1), pitch=round(pt, 1))
    elif topic == '/fc/battery':
        state.update(v=round(m.voltage, 2), a=round(m.current, 2))
    elif topic == '/fc/optical_flow':
        state['flowq'] = m.quality
    if topic == '/fc/motors':
        rows.append(dict(t=round(ts, 3), **state))
cols = ['t','armed','althold','override','link','age','gated','sent','thr','roll_st','pitch_st','aux','m0','m1','m2','m3','range','z','vz','roll','pitch','v','a','flowq']
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
with open(out.replace('.csv', '_rosout.txt'), 'w') as f:
    for ts, n, lv, msg in logs: f.write(f'{ts:.3f} {lv} {n}: {msg}\n')
print(bag, len(rows), 'rows', len(logs), 'logs')
