---
title: Sprint 2
---
# Sprint 2 — Sensors, Real Telemetry & Test Logs

- **Period:** 2 November – 15 November 2026
- **Duration:** 2 weeks

## 1. Sprint Focus

Get the Sprint 1 work onto `main`, give the simulator the sensors the real drone will have, start reading the real drone into ROS through the `inav` backend, and record every test run and measurement in the repo.

## 2. Work Completed

### 2.1 Team and process

- Sprint 2 plan and planning deck written on Nov 2.
- Sprint 1 merged onto `main` through `staging` and `test` (ALL-5, Nov 2–5), with the team's ROS domain set to `6`.
- New `logs/` folder for test runs and measurements, with a tester and a commit hook that records each run (Nov 4). Run folders are named `<date>_<commit>` (Nov 9).
- One page listing every test the team runs (ALL-7, #162).
- Documentation reorganised so it reads well in Obsidian (Nov 3–10).

### 2.2 Simulator sensors

- `OpticalFlow` message in `drone_interfaces`, mirroring INAV's `MSP2_INAV_OPTICAL_FLOW` in ROS units (Nov 5).
- The MicoAir MTF-02P rangefinder modelled in the sim (Nov 5).
- `flow_model`: synthetic optical flow from ground truth, with flow-rate noise and rounding like a real sensor (Nov 6).
- `flow_check` and the [simulated sensors](../SIM_Sensors.md) page (ROS-10.2, Nov 9).
- `estimator` v1: `fc/odom` from flow, range and attitude, launched by default (Nov 13).
- Our room in Gazebo, built from an STL of the room (ROS-9, #157, Nov 9–13).
- The scripted demo flies only with `demo:=true`; starting a sim closes old duplicate processes.

### 2.3 Telemetry and INAV

- The ESP12 moved from MicroPython to esp-link (Nov 6). Tests and explanations are on [Wi-Fi latency](../Telemetry_test.md).
- MSP inventory (INAV-4): candidate list (#124), MSP primer (#151), MSP captures (#125, radio-on captures still missing) and telemetry rates (#126).
- Wi-Fi round trips recorded in `logs/measurements/wifi_rtt` (Nov 9–12).
- [ESP12 setup](../../project/telemetry/README.md) and [ground station](../Groundstation.md) documented (Nov 10).

### 2.4 Real drone into ROS (ROS-6, #135)

- Step A: MSP v2 framing and INAV decoders for `fc_bridge` (Nov 10).
- Step B: TCP link to INAV through esp-link (Nov 13).
- Step C: the `inav` backend publishes the real drone's state (Nov 13).

### 2.5 CI and tests

- Telemetry tests check the decoders and that the limits in `sim.yaml` stay consistent (Nov 9–10).
- New tests for the stack, the Gazebo flight, launch files and worlds, and decoder bugs (Nov 12).
- 
## 3. Sprint Outcome

During this sprint daily meetings were established, which made the group work in a much more organised and concise way. The simulator now has optical flow, a rangefinder and an estimator in our own room, and the real drone's state reaches ROS over Wi-Fi. Step D of ROS-6 (the backend on the real drone) and sending setpoints to INAV (INAV-6) carried over into [Sprint 3](sprint_3.md).

# Tags

#sprints
