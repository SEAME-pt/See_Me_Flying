---
title: Sprint 4
---
# Sprint 4 — Toward the First Flight

- **Period:** 30 November – 11 December 2026
- **Duration:** 2 weeks

## 1. Sprint Focus

Prepare the real drone to take off, hover, hold its position and land, with a failsafe and a record of every flight. Make the simulator behave like the real flight tests. Turn computer vision into something the drone can act on.

## 2. Work Completed

### 2.1 Real drone

- Failsafe researched and documented: what a failsafe is and which rules give the drone a safe way to stop a mission (#279, Dec 11).
- Every real flight recorded (#286, Dec 11):
  - blackbox logs and outside videos;
  - live video on the Foxglove dashboard;
  - `make drone` brings up the real drone with FPV video and records a bag of the session (Dec 10).
- Read-only Foxglove/Lichtblick dashboard with camera feed and telemetry (#299, Dec 2).
- Thrust ramp script to find the hover throttle, props on and tethered (#303, Dec 3–4). `fc_bridge` now sends idle throttle without setpoints and gates throttle on NAV ALTHOLD.
- Take-off, hover, position hold and landing (#276–#278, #281, #282) were worked on, but are still open.

### 2.2 Simulator behaves like the real flight tests (#285, closed Dec 11)

- Rangefinder and flow noise taken from real readings: the MTF-02P was held still at known heights over several surfaces, 8 runs (Dec 4). The sim's range noise is now 0.5 cm (Dec 9), and `make bench-mtf` repeats the test.
- Measured Wi-Fi delay in the sim: with `link:=true`, the link model applies the real link's rate and delay (Dec 2–4). The D1 Mini's round trip on the bench (Dec 4): 1000 of 1000 answered, median 10.5 ms, p99 45.5 ms, worst 665 ms.
- The sim drone's weight and speed limits brought close to the real drone's.
- The sensor test still passes with the updated limits.
- Not done yet: comparing the sim's estimator with INAV's own estimate on a recorded real flight.

Other sim work:

- Room 3D models remade with correct measurements and walls (#280, Dec 7–10).
- The simulated rangefinder sees table-top heights, and the drone climbs slowly over tables (Dec 4).
- The Brook frame in the sim: `drone:=x3` or `drone:=brook` (Dec 10–11).
- The planned path line chains properly, and `make sim-paths` runs the demo routine (Dec 2).

### 2.3 Computer vision

- Better face and object recognition: the system recognises basic objects and the team members' faces (#288). It also follows a recognised person, with YOLO, a region of interest and occlusion handling (Dec 9).
- Object detection in `drone_perception` (#291): `yolo11n` became the default and was compared with `yolov8n` on the Ratel 2 feed ([YOLO11n vs YOLOv8n](../YOLO_Model_Comparison.md)).
- The drone turns to face a recognised object, using the mission's yaw controller (#292).
- All three closed on Dec 11.

## 3. Sprint Outcome

The real drone has a failsafe plan, a dashboard, and a record of every flight. Its Wi-Fi link is measured and its MTF-02P is bench-tested. The sim now uses those measured values, the remade room and the Brook frame. Vision recognises objects and faces, and the drone can turn toward a target.

Take-off, hover, position hold and landing are still open and move into Milestone 2. So do:
- the real-flight-versus-sim comparison (#283, #287, #289);
- collision detection on the real drone (#284);
- plane-sweep depth (#301, #302).

After the sprint (Dec 15–16) the repo was cleaned up and every document was tied to a sprint.

## 4. Demos for retro

When it came to present the results of this sprint our team opted to a model where we would speak and along our speech we showed videos/documents/screenshots that showed our work live, creating a more dynamic and much more visual presentation.

#### [Spreadsheet with blackbox results](https://docs.google.com/spreadsheets/d/1T0itCyE5jgELOr84aPc6JqvbrWOqcLO28hRgaRPTDJo/edit?usp=sharing)

#### Dashboard demo

<video src="docs/extras/S4dashboard_demo.mp4" controls width="100%"></video>

#### Computer vision demo

<video src="docs/extras/S4yolo_demo.mp4" controls width="100%"></video>

#### Flight demo

<video src="docs/extras/S4_fligh_demo.mp4" controls width="100%"></video>

# Tags

#sprints
