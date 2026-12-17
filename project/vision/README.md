---
title: Computer Vision
---
# vision: faces and people (C++)

Everything the drone will use to see people: find faces, recognise who they are, and
detect people (bodies) to follow them.

| Program | What it does |
|---|---|
| `enroll` (`enroll.cpp`) | Enrols a person: takes photos and stores their SFace vectors in `gallery.yml`. |
| `yolo_detect` (`yolo_detect.cpp`) | Detects people and 79 other object classes with YOLO11/YOLOv8, on an image, a video or a camera. |
| `follow` (`follow.cpp`) | Recognises an enrolled person by the face (and names everyone enrolled on screen), then follows them by the body with YOLO, with face recognition off. |

Shared code: `face_common.hpp` (camera, face models, gallery), `yolo_detector.hpp` (YOLO) and
`target_tracker.hpp` (follows one person from frame to frame).

## Setup

Needs `g++`, `pkg-config`, `libopencv-dev` (OpenCV 4.5.4 or newer) and `python3`.
Run everything from this folder: the paths are relative.

```bash
./download_models.sh   # face models, ONNX Runtime and, if set up, the YOLO model
make                   # builds the programs
```

`download_models.sh` puts the models in `models/` and ONNX Runtime in `third_party/`
(both git-ignored) and skips whatever is already there, so it is safe to run again.

### YOLO model

Ultralytics publishes only the PyTorch weights (`yolo11n.pt`), so the ONNX models are made by
exporting them with the Ultralytics Python package, once, on the host. Two sizes:
`models/yolo11n.onnx` (640×640, `yolo_detect`'s default) and `models/yolo11n_320.onnx`
(320×320, `follow`'s default, about 3.6 times faster: 16 instead of 58 ms per frame on a Ryzen 7 5700U).

```bash
sudo apt install -y python3-venv
python3 -m venv ~/venvs/yolo && ~/venvs/yolo/bin/pip install ultralytics
./download_models.sh   # now also exports both YOLO models
```

Another model: `cd models && ~/venvs/yolo/bin/yolo export model=yolov8n.pt format=onnx opset=12 imgsz=640 simplify=True`,
then `./yolo_detect ... --model models/yolov8n.onnx`. Any detection model whose output is
`1 × (4 + classes) × anchors` works. A different `venv` path: `YOLO=/path/to/yolo ./download_models.sh`.

## Face recognition

1. **YuNet** finds each face: its box and 5 landmarks (eyes, nose tip, mouth corners).
2. **alignCrop** uses the 5 landmarks to rotate and crop the face to 112×112, always in the same position.
3. **SFace** turns the aligned face into a vector of 128 numbers. Faces of the same person
   give similar vectors.
4. The vector is compared with the gallery's by **cosine similarity**: from **0.363**
   (the threshold OpenCV recommends) on, it is the same person.

There is no training: both networks come trained. `enroll` only stores the vectors of the people you enrol.

```bash
./enroll Matheus       # SPACE captures (only with 1 face on screen), ESC saves and quits
./follow               # names every enrolled face on screen, then follows one (see below)
```

- Enrol about **10 varied photos** per person: facing the camera, slightly to the side,
  smiling, serious, with and without glasses, under different light. Running
  `./enroll Matheus` again adds photos.
- Another person: `./enroll Someone`.
- Another camera: `./enroll Matheus 2` and `./follow 2` (the FPV receiver is usually camera 2).
- Another threshold: `./follow 0 0.5` (stricter) or `./follow 0 0.3` (looser).
  While recognising, the number next to each name on screen is the cosine: use it to check the
  enrolment and choose the threshold.

## People detection (YOLO)

```bash
./yolo_detect photo.jpg            # image: prints the detections, saves out/result.jpg
./yolo_detect video.mp4            # video
./yolo_detect 2                    # camera 2, e.g. the FPV receiver (/dev/video2)
./yolo_detect 0 --size 640x480 --fps 30 --fourcc MJPG   # a laptop webcam
```

Options: `--model models/yolo11n.onnx --conf 0.25 --nms 0.45 --nogui`. In the window: Esc or `q`
quits, `s` saves a snapshot to `out/`. Without a screen (`--nogui`) it runs 60 frames and prints the timing.

On a camera it asks by default for the FPV receiver's native mode, YUYV 720×576 at 25 fps
([FPV video into ROS](../../docs/FPV_Video_Receiver_Setup_UVC_Receiver_to_ROS.md)), and keeps only
the newest frame, so the image does not fall behind when YOLO is slower than the camera.
Only one program can open a camera at a time: stop `usb_cam` (or `follow`) first.

## Follow a person

`follow` joins both halves: the face says **who** it is, the body says **where** they are.

1. **Recognising.** YuNet and SFace look for an enrolled face and name every face on screen. YOLO is off.
   When the same person is recognised in 3 frames in a row, YOLO runs once to find the body
   around that face, and the program locks on it.
2. **Following.** Only YOLO and the tracker run, so face recognition costs nothing: the target is
   followed by the body, also with its back to the camera. YOLO looks only at a square around
   the target (the ROI, below) unless the target is close. Each frame the tracker predicts where the
   target went and picks the YOLO person box that matches both the place (box overlap) and the
   colours of the torso (clothes). The clothes must always match: when the target walks behind
   someone, that person is exactly where the target should be, so the place alone proves nothing.
3. **Hidden.** When the target disappears where another person is, it is behind them. The
   program waits up to `--hidden` seconds (3 s) for it to come out, asking for closer clothes
   while it is next to someone. When it comes out, the face is checked once (YuNet + SFace only
   on the upper part of the body box, every 3rd frame until a face is seen): the same person
   goes on being followed; a different face (in 2 checks) unlocks, which catches someone with
   the same clothes.
4. **Lost.** When the target is missing for longer than `--lost` seconds (1 s by default), or
   the face check fails, face recognition comes back on and the program looks for an enrolled
   face again.

```bash
./follow                     # webcam, follows the first enrolled person it recognises
./follow 2 --name Matheus    # FPV receiver, follows only Matheus
./follow 0 0.5               # webcam, stricter face threshold
./follow 0 --roi-min 160     # smaller ROI: follows people even further away
./follow video.avi --nogui   # a recorded video, prints what happens
```

Options: `--name NAME`, `--threshold T` (SFace cosine, 0.363), `--yolo FILE`
(`models/yolo11n_320.onnx`), `--lost S` (1.0), `--hidden S` (3.0), `--roi-margin M` (1.0),
`--roi-min PX` (320), `--no-roi`, `--gallery FILE` (`gallery.yml`), `--nogui`.
Keys: ESC quits, `r` unlocks. On screen: the target in green with its clothes similarity (orange
while its face check is pending), the ROI in blue, everyone else in grey, and `offset` (-1 left to +1 right) and `height` of the target: what a controller will
use to turn and move towards the person.

The program prints when it locks and loses the target, and at the end the time per frame in each
mode. On a scripted test video (an enrolled face on a body, walking, turning its back, crossing in
front of a second person, leaving and coming back) it locked in 3 frames, followed the back turn
and the crossing without switching to the other person, lost the target 1.0 s after it left, and
locked again when it came back. Time per frame: 33 ms recognising, 21 ms following.

A second test video checks occlusions: the target walks behind a person closer to the camera and
comes out the other side, then goes behind them, stays hidden for 1.6 s and comes back out, and
finally stays hidden while someone with the same clothes and another face walks out. Both times the
target was found again and its face confirmed, and the look-alike was rejected by the face check
(cosine 0.16) instead of being followed. Same result with `models/yolo11n.onnx`.

### Region of interest (ROI)

The YOLO model has a fixed input: 320×320 for `models/yolo11n_320.onnx`. On the whole 640×480
frame the image is shrunk to half, so a far person 40 px tall becomes 20 px, too small to detect.
While following, `follow` gives YOLO only a square around the target (the target plus `--roi-margin`
target sizes on each side, at least `--roi-min` pixels): nothing is shrunk, so far people are still
found, for the same cost. The whole frame is used when the target is close and while recognising.
While the target is missing or hidden, the ROI stays where it should be and grows (going back to the
whole frame would shrink a far target again).

On a test video where the target walks away until it is 14 px tall, the target was lost at:

| Run | Target height when lost | YOLO per frame |
|---|---|---|
| `--no-roi` (whole frame, 320) | ~102 px | 19 ms |
| whole frame, `--yolo models/yolo11n.onnx` (640) | ~47 px | 75 ms |
| ROI (default, 320 px) | ~56 px | 18 ms |
| `--roi-min 160` | ~32 px | 19 ms |

Below 160 px it does not improve (the enlarged crop is too blurry). Still to check on the drone:
a sudden turn of the camera can throw a far target out of a small ROI (raise `--roi-margin`).

## Limitations

- A photo of you on a phone is also recognised as you (no anti-spoofing).
- Small faces (under ~60 px) and profiles are detected worse; with the FPV camera's wide lens,
  faces are only big enough within about 1 m. YOLO finds people much further away.
- Two people with similar clothes can still be swapped while the target's back is turned: the face
  check waits for a visible face. The clothes thresholds (`target_tracker.hpp`) still need tuning
  with the real camera.
- `gallery.yml` holds biometric data: it is in `.gitignore` and must never be committed.

# Tags

#firmware 

# Sprint

[Sprint 3](../../docs/sprints/sprint_3.md)