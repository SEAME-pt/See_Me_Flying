---
title: Sprint 4
---
# Sprint 4 — Toward the First Flight

- **Period:** 30 November – 13 December 2026
- **Duration:** 2 weeks

## 1. Sprint Focus

Prepare the real drone for a first flight with ROS sticks (throttle, altitude hold, hover throttle, rangefinder on the bench). Make the sim closer to the real drone (Wi-Fi delay, table heights, the room with walls, the Brook frame), and get vision to follow a person.

## 2. Work Completed

### 2.1 Real drone

- `fc_bridge` sends throttle 1000 when there are no setpoints, and the NAV ALTHOLD gate is more tolerant (Dec 3).
- `make thrust-ramp`: raw throttle up in steps, props on and tethered, to find the hover throttle. The ground level is taken from the last 2 s, and the ramp pauses on late replies instead of stopping (Dec 3–4).
- `fc_bridge` logs what it sends when INAV's replies are late (Dec 4).
- Wi-Fi round trip on the D1 Mini, bench (Dec 4): 1000 of 1000 requests answered, median 10.5 ms, p99 45.5 ms, worst 665 ms.
- MTF-02P at rest: 8 runs at different heights and surfaces (Dec 4). The sim's range noise (0.5 cm) now comes from these bench runs, and `make bench-mtf` is in the Makefile (Dec 9).
- `make drone`: one command for the real drone, with FPV video, Grafana, Lichtblick and a bag (Dec 10).

### 2.2 Simulator

- Wi-Fi link model: with `link:=true` the sim uses the real link's rate and delay. All its values are in one `link_model` block, and it has tests (Dec 2–4).
- The planned path line chains properly, whatever the drone's position (Dec 2).
- The simulated rangefinder sees table-top heights, and the drone slowly climbs over tables, with limits and tests (Dec 4).
- New room model with walls; the surface file and the tests match it (Dec 7–9).
- The drone's motors and velocity controller moved from the worlds into `models/x3` (Dec 10).
- Brook frame in the sim: `drone:=x3` or `drone:=brook` (Dec 10–11).

### 2.3 Computer vision

- Perception defaults to `yolo11n`, compared with `yolov8n` on the Ratel 2 feed (Dec 8): [YOLO11n vs YOLOv8n](../YOLO_Model_Comparison.md).
- Follow a recognised person with YOLO, a region of interest and occlusion handling (Dec 9).

## 3. Sprint Outcome

The real drone has a measured Wi-Fi link and a bench-tested MTF-02P. The tools to find the hover throttle are ready. The sim now models the Wi-Fi delay, the tables, the walls and the Brook frame. After the sprint (Dec 15–16) the repo was cleaned up and every document was tied to a sprint.

## 4. Demos for retro

When it came to present the results of this sprint our team opted to a model where we would speak and along our speech we showed videos/documents/screenshots that showed our work live, creating a more dynamic and much more visual presentation.

#### [Spreadsheet with blackbox results](https://docs.google.com/spreadsheets/d/1T0itCyE5jgELOr84aPc6JqvbrWOqcLO28hRgaRPTDJo/edit?usp=sharing)

#### Dashboard demo
![Dashboard demo](S4dashboard_demo.mp4)

#### Computer vision demo
![Yolo Demo](docs/extras/S4yolo_demo.mp4)

#### Flight demo
![Flight demo](docs/extras/S4_fligh_demo.mp4)

# Tags

#sprints
