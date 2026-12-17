---
title: Sprint 2
---
# Sprint 2 — Sensors, Real Telemetry & Test Logs

- **Period:** 2 November – 13 November 2026
- **Duration:** 2 weeks

## 1. Sprint Focus

**ROS reads the real drone over Wi-Fi, and we know how good the link is.** Around that goal: get the Sprint 1 work onto `main`, decide on a rangefinder, give the simulator the sensors the real drone will have, and keep every test and measurement in the repo.

## 2. Work Completed

### 2.1 Team and process

- Daily meetings were established.
- Sprint 1 merged onto `main` (ALL-5): `staging` → `test` → `main`, with the radio, battery, calibration and ESC docs merged in. The docs patch fixed the Sprint 0 note and the firmware facts. `safety_manager` got its own issue with its 9 arbiter tests. The old lint failures and the fc_bridge recovery test were fixed, and merged branches were deleted (Nov 3–4).
- Shared measurement sheet (ALL-2): done as the `logs/` folder, with `measurements/` and `tests/` (Nov 4–5).
- Tests documented (ALL-7): one page listing every test the team runs, test runs saved as `logs/tests/<date>_<commit>`, and the Sprint 1 bench tests written up (Nov 9–10).
- One documentation layout (ALL-8, Nov 5). The PR template already asked whether docs were updated.

### 2.2 Rangefinder decision (ALL-6, ALL-9, INAV-5)

- The MicoAir MTF-02P was chosen, to be ordered (Nov 9–10).
- The ThoneFlow-3901U will not be used, so the INAV-5 questions about it were closed as obsolete.

### 2.3 Wi-Fi link and ESP12

- ESP12 bridge hardened (STK-7): a 30-minute soak test, reconnects, UART settings, and TCP compared with UDP. The ESP12 moved from MicroPython to esp-link, and TCP was kept (Nov 6–10). Details: [Wi-Fi latency](../Telemetry_test.md).
- Wi-Fi link measured (STK-5, Nov 12), MSP round trip, 500 samples:

| Place | Median | p95 | Max | Drops |
| --- | --- | --- | --- | --- |
| Bench | 40.1 ms | 794 ms | 1594 ms | 1.0 % |
| Cage | 100.3 ms | 760 ms | 1073 ms | 0 % |

- Raspberry Pi 5 set up as a ground station everyone can SSH into (HW9, Nov 3–11). See [Ground station](../Groundstation.md).

### 2.4 INAV and MSP

- MSP inventory (INAV-4): candidate messages, raw captures for the decoder tests, rates per message, and an MSP primer (Nov 10).
- Repeatable sensor tests (INAV-8): a scripted check with a pass/fail limit for each sensor, added to the pre-flight list (closed Nov 17).
- How ROS can command INAV (INAV-6): MSP RC override was researched, with its limits and a props-off bench test plan. It was closed on Nov 18 once the plan ran (see Motor Music in [Sprint 3](sprint_3.md)).
- One MSP tool (INAV-7): a library, a CLI (`get`, `set`, `watch`, `record`, `replay`) and a recording format shared with the ROS decoder tests (closed Nov 23).
- `fc_bridge` contract v1 frozen and reviewed (ROS-5, closed Nov 17).

### 2.5 Real drone into ROS (ROS-6)

- `fc_bridge backend:=inav` reads the real drone over MSP through esp-link and publishes its state. It is listen-only: it only sends read requests and refuses `fc/arm`.
- Done in four steps:
  - A: MSP v2 framing and INAV decoders (Nov 10).
  - B: TCP link with reconnect (Nov 13).
  - C: the six `fc/*` topics (Nov 13).
  - D: the bench run (Nov 16).
- Bench run, props off: attitude, odometry and flow at 10 Hz, battery at 2 Hz, status at 1 Hz. After a power cut the link came back in 4.5 s on its own. A 43 s bag recorded over Wi-Fi plays back with `ros2 bag play`.
- Not checked on hardware yet: `armed`, `fc/range` (needs the MTF-02P) and battery voltage against a multimeter.

### 2.6 Simulator

- Virtual sensors (ROS-10, Nov 9–13):
  - `OpticalFlow` message and `flow_model`, synthetic optical flow with noise and INAV's rounding.
  - `fc/range` tuned to the MTF-02P.
  - Ground truth bridged for the tests only.
  - `stop_sim.sh`, so no duplicate sims are left running.
- The simulated sensors are compared with ground truth in [simulated sensors](../SIM_Sensors.md) (ROS-10.2).
- Sim odometry comes from the simulated sensors through the estimator, and `fc_bridge` no longer publishes ground truth by default (ROS-10.3, Nov 13).
- Our drone and our room in Gazebo (ROS-9): the room world is selectable with `world:=` (Nov 12). The drone's numbers, model and comparison with the X3 were closed Nov 20–23.
- The scripted demo flies only with `demo:=true`.

### 2.7 CI and tests

- CI goes beyond lint and syntax (STK-4, Nov 9–13): tests for the telemetry decoders, the flight limits in `sim.yaml`, the stack, the Gazebo flight, the launch files and the worlds.

### 2.8 Hardware

- A damaged motor lead (HW-8) blocked the planned hover-time session (HW-7). The replacement motor would not arrive this sprint, so both were closed without a flight. A right-angle USB-C cable now keeps clear of the motor wires.

## 3. Sprint Outcome

During this sprint daily meetings were established, which made the group work in a much more organised and concise way. The sprint goal was met: the real drone's state reaches ROS over Wi-Fi, and the link's latency is measured. The simulator now has optical flow, a rangefinder and an estimator in our own room.

The hover session didn't happen, because the replacement motor hadn't arrived. ROS-6's bench run, INAV-6, INAV-7 and INAV-8 and the contract review were finished in the first days of [Sprint 3](sprint_3.md). The measured noise and link delay in the sim (ROS-8) closed on Nov 27.

# Tags

#sprints
