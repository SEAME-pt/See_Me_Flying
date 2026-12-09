"""Run several YOLO ONNX models on the same frames of a bag and compare them.

Usage, in the container from ~/ros2_ws:
    python3 tools/compare_models.py bags/compare_01 2 yolov8n yolo11n
The second argument keeps one frame in N; the models are read from models/<name>.onnx.
Preprocessing, decoding and thresholds match drone_perception/yolo_detector.py.
"""
import ast
import sys
import time
from collections import Counter, defaultdict

import cv2
import numpy as np
import onnxruntime as ort
from rclpy.serialization import deserialize_message
import rosbag2_py
from sensor_msgs.msg import Image

CONF, IOU, WARMUP = 0.4, 0.5, 5
bag, step, models = sys.argv[1], int(sys.argv[2]), sys.argv[3:]

reader = rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=bag, storage_id='mcap'),
            rosbag2_py.ConverterOptions('cdr', 'cdr'))
reader.set_filter(rosbag2_py.StorageFilter(topics=['/image_raw']))
frames, total = [], 0
while reader.has_next():
    _, data, _ = reader.read_next()
    if total % step == 0:
        m = deserialize_message(data, Image)
        img = np.frombuffer(m.data, np.uint8).reshape(m.height, m.width, 3)
        frames.append(cv2.cvtColor(img, cv2.COLOR_RGB2BGR) if m.encoding == 'rgb8' else img.copy())
    total += 1
n = len(frames)
print(f'{total} frames in the bag, {n} used, {sum(f.std() < 1 for f in frames)} black')


def run(path):
    """Return inference times, per-frame class counts and per-class scores for one model."""
    session = ort.InferenceSession(path, providers=['CPUExecutionProvider'])
    name, size = session.get_inputs()[0].name, session.get_inputs()[0].shape[2]
    names = ast.literal_eval(session.get_modelmeta().custom_metadata_map['names'])
    times, per_frame, scores = [], [], defaultdict(list)
    for k, frame in enumerate(frames):
        h, w = frame.shape[:2]
        r = size / max(h, w)
        nh, nw = round(h * r), round(w * r)
        top, left = (size - nh) // 2, (size - nw) // 2
        canvas = np.full((size, size, 3), 114, np.uint8)
        canvas[top:top + nh, left:left + nw] = cv2.resize(frame, (nw, nh))
        blob = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB).transpose(2, 0, 1)[None]
        blob = blob.astype(np.float32) / 255.0

        t0 = time.perf_counter()
        pred = session.run(None, {name: blob})[0][0].T
        if k >= WARMUP:
            times.append((time.perf_counter() - t0) * 1000.0)

        cls = pred[:, 4:].argmax(axis=1)
        conf = pred[:, 4:].max(axis=1)
        keep = conf > CONF
        boxes, cls, conf = pred[keep, :4], cls[keep], conf[keep]
        xywh = np.empty_like(boxes)
        xywh[:, 0] = (boxes[:, 0] - boxes[:, 2] / 2 - left) / r
        xywh[:, 1] = (boxes[:, 1] - boxes[:, 3] / 2 - top) / r
        xywh[:, 2] = boxes[:, 2] / r
        xywh[:, 3] = boxes[:, 3] / r
        idx = np.array(cv2.dnn.NMSBoxes(xywh.tolist(), conf.tolist(), CONF, IOU),
                       dtype=int).flatten()
        per_frame.append(Counter(names[int(cls[j])] for j in idx))
        for j in idx:
            scores[names[int(cls[j])]].append(float(conf[j]))
    return np.array(times), per_frame, scores


results = {m: run(f'models/{m}.onnx') for m in models}

print(f'\nInference, ms per frame ({n - WARMUP} frames, first {WARMUP} skipped)')
for m, (t, _, _) in results.items():
    print(f'  {m:10s} median {np.median(t):6.1f}  mean {t.mean():6.1f}  '
          f'p95 {np.percentile(t, 95):6.1f}  max {t.max():6.1f}')

classes = sorted({c for _, _, s in results.values() for c in s},
                 key=lambda c: -max(len(s.get(c, [])) for _, _, s in results.values()))
print(f'\nFrames with the class (% of {n}) | median score')
print('  ' + 'class'.ljust(14) + ''.join(m.rjust(24) for m in models))
for c in classes:
    row = ''
    for _, per_frame, scores in results.values():
        hits = sum(1 for pf in per_frame if pf[c])
        med = np.median(scores[c]) if scores.get(c) else 0.0
        row += f'{hits:5d} ({100 * hits / n:4.1f}%) | {med:.2f}'.rjust(24)
    print('  ' + c.ljust(14) + row)

print()
for m, (_, per_frame, _) in results.items():
    objects = sum(sum(pf.values()) for pf in per_frame)
    empty = sum(1 for pf in per_frame if not pf)
    print(f'{m:10s} objects per frame {objects / n:.2f}, frames with nothing {empty}')
