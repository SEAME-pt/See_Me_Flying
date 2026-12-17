---
title: YOLO11n vs YOLOv8n on the Ratel 2
---
# YOLO11n vs YOLOv8n on the Ratel 2

The team switched the perception default from `yolov8n` to `yolo11n` (issue #291), because Ultralytics reports YOLO11n as faster and more accurate. This page checks that on our own camera: both pretrained models, the same recorded frames from the Ratel 2, the same laptop.

**Result in one line.** On the laptop CPU, `yolov8n` is faster (about 64–74 ms against 79–80 ms per frame); `yolo11n` finds more objects (3.1 against 2.2 per frame) but also more false ones. Which one is more accurate is not measured yet: that needs labelled frames (see [What is not measured](#what-is-not-measured)).

## How the comparison was done

### 1. Why not compare the live runs

The first tests ran each model on the live camera, on different days. That cannot compare two models fairly:

- Each run sees different frames: people move, light changes, objects come and go.
- The node logs once every 2 seconds, so a 1-minute run gives about 20 samples, taken at different moments for each model.
- The 25 November `yolov8n` numbers in the [computer vision guide](Computer_Vision_Ratel2.md#step-8-deploy-and-measure) came from another scene and another laptop load.

So the comparison runs both models on **one recording**, frame by frame.

### 2. The recording

| | |
| --- | --- |
| Name | `bags/compare_01` (in `project/ros2`, git-ignored) |
| Date | 8 December 2026 |
| Camera | Ratel 2 through the UVC receiver, 640×480, YUYV, calibration `ratel2.yaml` |
| Length | 72.5 s, 2173 frames of `/image_raw` (about 30 fps), 2.0 GB |
| Scene | The lab room: open and closed laptops, monitors and a TV, chairs, a bottle, a mouse, a keyboard, a cup, a phone, backpacks, suitcases, people |

```bash
ros2 run v4l2_camera v4l2_camera_node --ros-args -p video_device:=/dev/video2 \
  -p image_size:="[640,480]" -p pixel_format:=YUYV \
  -p camera_info_url:=file:///home/dev/ros2_ws/config/camera/ratel2.yaml
cd ~/ros2_ws/bags && ros2 bag record --topics /image_raw /camera_info -o compare_01
```

Check the picture in `rqt_image_view` before recording. A first attempt recorded 3732 frames that were all black (no video reaching the receiver), and the detector reported 0 objects the whole time without any error.

### 3. Replaying the recording through the node

Each model then ran in the real `yolo_detector` node while `ros2 bag play` replayed the recording, with the camera node stopped:

```bash
ros2 run drone_perception yolo_detector --ros-args \
  -p model_path:=/home/dev/ros2_ws/models/yolo11n.onnx 2>&1 | tee ~/ros2_ws/logs_yolo11n_replay.txt
ros2 bag play ~/ros2_ws/bags/compare_01
```

This proved the node runs both models on the recording, but its logs gave only 19 samples per model. In a replay, `frame age` is meaningless: it compares the frame's original timestamp with the current time, so it shows minutes (241 s and 1221 s here).

### 4. The offline comparison

[`tools/compare_models.py`](../project/ros2/tools/compare_models.py) reads the recording directly and runs every model on **exactly the same frames**, with the node's own preprocessing and decoding:

- letterbox to 640×640 with grey padding, RGB, values 0 to 1
- class score above `conf_threshold` 0.4
- non-maximum suppression with IoU 0.5, over all classes together
- `CPUExecutionProvider` only, timing only the `session.run` call, the first 5 frames skipped as warm-up

```bash
cd ~/ros2_ws
python3 tools/compare_models.py bags/compare_01 2 yolov8n yolo11n   # one frame in 2: 1087 frames
python3 tools/compare_models.py bags/compare_01 2 yolo11n yolov8n   # same, other order
```

It ran twice, with the order of the models swapped, so that a CPU warming up or other load during the first model cannot favour the second.

**Setup**

| | |
| --- | --- |
| Computer | Laptop, AMD Ryzen 7 5700U (8 cores, 16 threads), no GPU |
| Software | ROS 2 Jazzy container, onnxruntime 1.20.1, OpenCV 4.6.0 |
| Models | `yolov8n.pt` and `yolo11n.pt` exported with Ultralytics 8.4.216: `yolo export model=<name>.pt format=onnx imgsz=640 opset=12` |
| Input | 640×640, 80 COCO classes, output 1×84×8400 for both |

## Results

### Speed

Inference time per frame, in milliseconds, over 1082 frames:

| Run | Model | Median | Mean | 95 % under | Max |
| --- | --- | --- | --- | --- | --- |
| 1 | yolov8n | 74.0 | 78.6 | 110.2 | 238.8 |
| 1 | yolo11n | 78.9 | 83.5 | 110.5 | 226.2 |
| 2 (order swapped) | yolo11n | 80.1 | 86.1 | 127.0 | 271.2 |
| 2 (order swapped) | yolov8n | 64.0 | 68.2 | 93.3 | 283.1 |

`yolov8n` was faster in both runs, by 5 to 16 ms per frame. Ultralytics' published CPU numbers favour YOLO11n, but they were measured on another CPU; on this laptop the claim does not hold.

The node's replay logs agree: `yolov8n` mostly 67–80 ms, `yolo11n` mostly 73–93 ms.

### Detections

Same 1087 frames (run 1). For each class: in how many frames the model found it, and the median score of those boxes.

| Class | yolov8n frames | yolov8n score | yolo11n frames | yolo11n score | In the scene? |
| --- | --- | --- | --- | --- | --- |
| chair | 566 (52.1 %) | 0.65 | 678 (62.4 %) | 0.60 | Yes |
| laptop | 579 (53.3 %) | 0.81 | 637 (58.6 %) | 0.73 | Yes, open and closed |
| tv | 339 (31.2 %) | 0.64 | 501 (46.1 %) | 0.64 | Yes: a TV and the monitors (COCO has no "monitor" class) |
| mouse | 248 (22.8 %) | 0.52 | 433 (39.8 %) | 0.61 | Yes |
| bottle | 139 (12.8 %) | 0.66 | 169 (15.5 %) | 0.70 | Yes |
| refrigerator | 10 (0.9 %) | 0.49 | 61 (5.6 %) | 0.48 | No |
| person | 41 (3.8 %) | 0.84 | 39 (3.6 %) | 0.69 | Yes |
| keyboard | 40 (3.7 %) | 0.48 | 39 (3.6 %) | 0.49 | Yes |
| cup | 10 (0.9 %) | 0.46 | 23 (2.1 %) | 0.50 | Yes |
| backpack | 24 (2.2 %) | 0.50 | 20 (1.8 %) | 0.55 | Yes |
| cell phone | 10 (0.9 %) | 0.46 | 11 (1.0 %) | 0.44 | Yes |
| bed | 0 | – | 10 (0.9 %) | 0.67 | No |
| suitcase | 6 (0.6 %) | 0.47 | 7 (0.6 %) | 0.45 | Yes |
| clock, sink, oven, dog, car, truck, dining table, bird, remote, airplane | 14 in total | 0.40–0.64 | 7 in total | 0.43–0.53 | No |

| | yolov8n | yolo11n |
| --- | --- | --- |
| Objects per frame (mean) | 2.20 | 3.13 |
| Frames with nothing detected | 165 (15.2 %) | 70 (6.4 %) |
| Black frames (analog dropouts) | 23 (2.1 %) | 23 (2.1 %) |

### What the results mean

- **yolo11n sees the real objects more often.** Mouse in 40 % of frames against 23 %, monitor/TV 46 % against 31 %, and less than half as many empty frames. That points to fewer missed objects, which is what issue #291's recall target is about.
- **yolo11n also invents more.** `refrigerator` appears 6 times as often, and `bed` only with yolo11n. Both score below 0.7, like almost every false class here. `yolov8n` has a longer list of rare false classes (10 classes against 4), each in 1 to 3 frames.
- **Lower median scores for yolo11n do not mean it is worse.** It also boxes harder cases (closed laptops, a mouse at a distance), which score lower and pull the median down. Scores are the model's confidence, not accuracy.
- **Speed matters most on the official ground station, not on this laptop.** The drone carries no computer: detection runs on the ground station, the Lenovo ThinkPad P16 Gen 2 ([ground station](Groundstation.md)), on its NVIDIA GPU. The two models may compare differently there.

## What is not measured

- **Accuracy (precision, recall, mAP).** Counting boxes cannot tell a correct extra box from a wrong one, nor count objects that both models missed. That needs about 100–150 frames from `compare_01` labelled with the COCO class names ([guide step 7.2–7.4](Computer_Vision_Ratel2.md#step-7-milestone-3-your-own-objects)), then, for each model:

  ```bash
  yolo detect val model=yolo11n.pt data=dataset/data.yaml
  yolo detect val model=yolov8n.pt data=dataset/data.yaml
  ```

- **Speed on the official ground station**, the ThinkPad P16 Gen 2 with `onnxruntime-gpu` ([guide step 8.2](Computer_Vision_Ratel2.md#step-8-deploy-and-measure)).
- **A custom-trained model.** Both are the pretrained COCO models. A model trained on Ratel 2 frames ([guide step 7](Computer_Vision_Ratel2.md#step-7-milestone-3-your-own-objects)) will change these numbers far more than the choice between the two.

## Decision

`yolo11n` stays the default in `perception.launch.py` for now: it is 7 to 25 % slower on the laptop and detects noticeably more of the objects in the room. The choice is confirmed or reversed after the labelled accuracy test and the speed test on the ThinkPad P16 GPU; switching back is only `model_path:=/home/dev/ros2_ws/models/yolov8n.onnx`.

# Tags

#guides

# Sprint

[Sprint 4](sprints/sprint_4.md)