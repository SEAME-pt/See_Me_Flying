---
title: Sprint 3
---
# Sprint 3 — ROS Commands the Real Drone, Repo Restructure & Vision

- **Period:** 16 November – 29 November 2026
- **Duration:** 2 weeks

## 1. Sprint Focus

Close the loop with the real drone: ROS reads it and sends it stick commands through INAV (props off). At the same time, restructure the repo around one Makefile, start computer vision, and give the team live dashboards.

## 2. Work Completed

### 2.1 Real drone: ROS reads and commands INAV

- ROS-6 step D: the `inav` backend runs on the real drone and records a bag (Nov 16). This finished ROS-6 (#135).
- INAV-6, sticks over MSP (Nov 17):
  - A: `MSP_SET_RAW_RC` builder and `MSP_RC` decoder.
  - B: velocity setpoint to stick mapping.
  - C: `fc_bridge` sends setpoints as sticks over MSP.
  - D: bench run of ROS sticks through MSP RC OVERRIDE, unarmed.
  - E: docs for sending sticks to INAV.
- Armed bench run, props off: ROS drives the motors, and the run settles how the failsafe behaves with the override on (Nov 17). The FC changes are in [`fc_config_2026-11-17`](../../project/logs/measurements/inav_rc_override/fc_config_2026-11-17/README.md).
- Motor outputs published to ROS. Motor music: the motors play an RTTTL melody through ROS, props off (Nov 17–19).
- The MTF-02P range limits now apply on the real drone too, as in the sim (Nov 25).
- `fc_bridge` holds the throttle at idle unless INAV is in NAV ALTHOLD (Nov 29).

### 2.2 Link and sensors

- [ESP and ELRS interference tests](../ELRS_ESP_Interferance.md) (Nov 17–18). A second client on the drone's ESP caused link dropouts.
- MTF-02P wiring blueprint (Nov 17). The bench script reports the MTF-02P's readings (Nov 24).
- Old telemetry tests replaced by the unified MSP tests (Nov 23).

### 2.3 Repo, tooling and documentation

- Issue template added (Nov 16).
- Repo restructured: the whole project runs from the root `Makefile`, the old layout was removed and compose, CI and `.gitignore` point at `project/` (Nov 16–18). The feature branches were merged into the new `main` on Nov 19.
- Prometheus and Grafana dashboard that reads the FC's data (Nov 18).
- Read-only Foxglove dashboard (`foxglove_bridge` + Lichtblick): drone view, switches, battery and motors, the same in the sim and on the drone (Nov 27–29).
- Documentation refactored, Obsidian links redone, and a documentation map added (Nov 19–27).

### 2.4 Simulator

- FPV camera mode in Gazebo (Nov 16). Room mesh corrected so the tables sit on the floor (Nov 17).
- Our drone's mesh on the X3 (Nov 23), with spinning propellers (Nov 25).
- Gazebo sensor tests added to the nightly run (#241, Nov 24). The sensor test crosses a table and flies in the room's carpet lane (Nov 26).
- `room_world` became the default world (Nov 26).
- First collision-prevention sim, with a depth model in test mode (Nov 21–24).
- `path_viz`: planned, estimated and true paths drawn live in RViz and Gazebo (#242, Nov 27).

### 2.5 Computer vision

- Packages for computer vision added to the Docker image, and the first tests (Nov 18–25).
- `drone_perception` package (Nov 26).
- Face recognition (YuNet + SFace) and the YOLO detector moved into `project/vision` (Nov 25). Details: [Computer vision on the Ratel 2](../Computer_Vision_Ratel2.md) and [faces and people in C++](../../project/vision/README.md).

## 3. Sprint Outcome

By the end of the sprint ROS could read the real drone and drive its motors through MSP RC OVERRIDE on the bench, props off. The repo runs from one Makefile and has two live dashboards. Before ROS flies the real drone, it still needed a working altitude hold and a measured hover throttle. That work carried over into [Sprint 4](sprint_4.md).

# Tags

#sprints
