---
title: Sprint 3
---
# Sprint 3 — Repo Restructure, Sim Automation & Computer Vision

- **Period:** 16 November – 27 November 2026
- **Duration:** 2 weeks

## 1. Sprint Focus

Restructure the repo and its documentation so everything runs from one place. Fit the MTF-02P. Show ROS driving the real motors end to end. Automate the simulator's tests. Start the groundwork for computer vision.

## 2. Work Completed

### 2.1 Repo, tooling and documentation

- Repo and documentation restructured (#221, #232): everything runs from the root `Makefile`, duplicated files and scripts were removed, and the folders are easier to follow (Nov 16–19).
- Issue template added (Nov 16).
- Drone health dashboard with Prometheus and Grafana, tested first on the sim (#249, Nov 18).

### 2.2 Hardware and sensors

- Motor 1 was destroyed when it was switched on while not screwed to the plate. The replacement was installed and tested against the other three (#252, Nov 19).
- MTF-02P blueprint: the pros, cons and how the team would use it, to justify buying it (#236, Nov 17).
- MTF-02P soldered and fitted, with its tests adapted and documented (#262, Nov 26).
- Unified tests: one script checks every sensor value, its health and MSP timing, with readable CLI and CSV output (#259, Nov 26).

### 2.3 ROS drives the real motors

- Motor Music (#248): the motors play a melody, props off, driven only through the ROS stack: `fc/setpoint_velocity` → `fc_bridge` → MSP RC override → INAV → ESCs. Each note is a throttle setpoint (Nov 18–19). This was the demo for INAV-6's bench test.

### 2.4 Simulator

- Test scripts, environment and automation (#238, closed Nov 27):
  - Odometry tests: `odom_check` compares the estimator with ground truth over a 4 m pass and two slow creeps (#239, Nov 20).
  - Flow quality depends on the floor under the drone, with textured and plain areas compared (#240, Nov 26).
  - Automated test scenarios: one command starts the sim, flies the scenarios, checks them against documented limits and gives pass or fail for each (#241, Nov 24). It also runs every night.
  - Stretch goal: planned, estimated and true path lines (#242, Nov 27).
  - Stretch goal: wind in the sim was dropped (#243).
- Sim camera views: FPV, follow and free (#237, Nov 17).
- Obstacle detection in the sim (#226): with the simulated rangefinder and camera, the drone checks whether it can fly forward and warns if not (#227), then stops when it can't (#228). Closed Nov 27.

### 2.5 Computer vision (#233)

- How computer vision could be used on the drone was investigated and documented (#234): [Computer vision on the Ratel 2](../Computer_Vision_Ratel2.md).
- A C++ analyzer that reads the camera and recognises what is in front of it (#235): face recognition (YuNet + SFace) and YOLO detection in [`project/vision`](../../project/vision/README.md).

## 3. Sprint Outcome

The repo runs from one Makefile, and the MTF-02P is fitted and tested. ROS drove the real motors end to end, props off. The simulator's tests run with one command and every night. Computer vision has its groundwork in C++.

Still open:
- The vision program's latency work (#223) and its ROS integration (#224).
- The rangefinder blueprint document (#229).

Wind in the sim was dropped as a stretch goal.

# Tags

#sprints
