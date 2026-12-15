---
title: Sim Airframes and INAV
---
# Sim drone: airframes and INAV

Dec 15, 2026 · David Roque (#285)

How the sim flies our drone, the Brook (a Pilotix Brook 2.5" cinewhoop), through a model of its INAV, and what that showed about the real drone. For the sensors (flow, rangefinder, estimator), see [Simulated sensors](SIM_Sensors.md); for every node and launch argument, the [ROS 2 stack](../project/ros2/README.md).

## In short

Until #285 the sim flew Gazebo's X3: a 1.5 kg drone that does exactly what it is told, at once. Our drone is different twice over. It weighs 290 g, and ROS never flies it directly: ROS sends sticks to INAV, and INAV decides how to fly them. So the sim now has two parts it did not have:

- **The Brook airframe:** our drone's size, weight and thrust, in place of the X3.
- **INAV in the loop:** a model of INAV 9.1.0, built from its source code and fed the drone's real `diff all`, sits between ROS and Gazebo. The sim drone brakes, glides, climbs and ignores small commands the way INAV makes the real one do.

The X3 is still there and still the default, so nothing that used it changes. It also stays useful as an ideal drone: when a test fails on the Brook, the same test on the X3 tells whether the cause is in ROS or in INAV and the airframe.

## Choosing the drone and INAV's settings

| Command | Flies |
| --- | --- |
| `ros2 launch drone_bringup sim.launch.py` | The X3, as before |
| `ros2 launch drone_bringup sim.launch.py drone:=brook` | The Brook through INAV, with the drone's diff plus `INAV_for_ROS_flight.txt` (`inav:=ros`, the default) |
| `ros2 launch drone_bringup sim.launch.py drone:=brook inav:=today` | The Brook through INAV with the drone's diff alone, as it is set up now |
| `make sim-test DRONE=brook`, `make sim-test-sensors DRONE=brook` | The headless flight and sensor tests on the Brook (`DRONE=x3` is the default) |
| `make sim-paths ARGS="drone:=brook inav:=today"` | The demo flight with path lines; any launch argument goes in `ARGS` |

`inav:=` only matters with `drone:=brook`. The real drone (`backend:=inav`) ignores both. Note that the default, `inav:=ros`, is the drone as it would be with the proposal applied, which it isn't yet: `inav:=today` is the drone as it is.

**What `inav:=today` flies.** The drone's 11 Dec settings have NAV ALTHOLD and SURFACE on the same switch, no POSHOLD, and EZ Tune's rates. So a roll or pitch stick is a tilt, not a speed; the throttle is a height above the ground (0 to 1 m, centred = 0.44 m), not a climb rate; and full yaw is 600 °/s. In `inav_response`:

| ROS asks for | INAV flies |
| --- | --- |
| 0.1 m/s forward | 0.43 m/s and still speeding up after 2 s; once the stick centres, it coasts on 1.2 m in 3 s |
| 0.3 m/s forward | 2.8 m/s after 2 s |
| 0.5 rad/s yaw | 2.1 rad/s |
| Full climb (0.3 m/s) | Stops at 1.0 m |
| Hold (centred throttle) | Sinks towards 0.44 m |

Predicted for the mission (not yet run in Gazebo): its takeoff stalls under 1.2 m and gives up after 20 s. Its landing then hangs at about 0.2 m, where the mission decides it has landed, disarms, and the drone drops.

## How a command reaches Gazebo

```mermaid
flowchart LR
    fc["fc_bridge (sim backend)"] -->|Twist| link["link_model<br/>(Wi-Fi delay, 10 Hz)"]
    link -->|/sim/inav/command| inav["inav_model<br/>(drone:=brook only)"]
    inav -->|/X3/gazebo/command/twist| gz["Gazebo velocity controller"]
    gz -->|/X3/odom| inav
    flow["flow_model"] -->|sim/surface_height| inav
    fc -->|fc/status| inav
```

With the X3, `link_model` (or `fc_bridge`, with `link:=false`) sends the Twist straight to Gazebo. With the Brook, `sim.launch.py` sends it to `inav_model` instead (`drone_sim/inav_model_node.py`, logic in `inav_sim.py` and `inav_model.py`). Each step, it:

1. **Turns the Twist into sticks**, exactly as `fc_bridge`'s `inav` backend does: `1500 + 500 × speed / full speed`, with the same full speeds (`max_speed_xy` 0.5 m/s, `max_speed_z` 0.3 m/s, `max_yaw_rate` 1.0 rad/s; `test_config.py` checks they match).
2. **Copies what `fc_bridge` tells INAV besides the setpoint.** With no fresh setpoint (`fc_bridge`'s timeout), the sticks centre and the throttle drops to 1000. In NAV ALTHOLD that is a descent at the climb rate, so the drone brakes and comes down to the floor on its own, like the real one. Disarmed, INAV does nothing; arming restarts it from where the drone is.
3. **Flies the sticks with the INAV model** at 100 Hz: the modes from the diff (ALTHOLD, POSHOLD, SURFACE), stick deadbands and expo, CRUISE speeds, the velocity controller, braking to a stop point, heading hold.
4. **Makes Gazebo follow that flight.** Gazebo's velocity controller is asked for INAV's velocity, plus a push for INAV's acceleration and the drone's drag, plus a pull back onto INAV's position. Checked without Gazebo, the drone stays within 3 cm of the model, and the Gazebo flight test then matched that check's predictions (the stop after a killed mission: 2.45 s and 0.46 m, predicted 2.46 s and 0.46 m). If something blocks the drone (a wall) and they end up more than 0.5 m apart, INAV is moved to where the drone really is.

`inav_model`'s settings: the general ones in `config/sim.yaml`, the Brook's own in `airframes/brook/inav_model.yaml` (`test_worlds.py` checks those against the Brook's `model.sdf`).

## The Brook airframe

`drone_bringup/airframes/brook/x3/model.sdf`. It keeps the X3's name and part names, so every world, topic and node works unchanged; `drone:=brook` puts `airframes/brook` first on Gazebo's model path. Values marked PLACEHOLDER in the file are estimates until the drone is weighed and measured.

| What | Value | Source |
| --- | --- | --- |
| Mass | 0.290 kg | PLACEHOLDER: estimate (body 278 g, rotors and props 12 g) |
| Size | 17 × 16 × 6.4 cm | PLACEHOLDER: a drone mesh scaled to 2.5" props |
| Thrust | 2.85 N per motor at full, 4 × the weight | PLACEHOLDER: 2.5" whoops are about 3 to 6 × |
| Rotor drag | 0.4 /s at hover | Estimate: a ducted whoop's typical value (the X3 has 0.14) |
| Velocity gain | 1.45 (5 /s with its mass) | So Gazebo follows INAV closely |
| Roll and pitch gains | 20 rad/s, damping 0.7 | Stiff like a flight controller's angle loop. Softer gains let the rotor drag tip the drone forward, and it flew faster than INAV asked |

## INAV's settings: where they live

The sim flies copies of the drone's settings, in `drone_bringup/airframes/brook/` (a ROS package can only install its own files):

| File | What |
| --- | --- |
| `INAV_diff_2026-12-11.txt` | The drone's `diff all` of 11 Dec, as it is set up |
| `INAV_for_ROS_flight.txt` | What our stack needs on top of it: a proposal, **not on the drone yet** (see below) |

The originals are in `project/hardware/flight-controller/`, and `test_worlds.py` fails if a copy differs from the original of the same name.

**When the drone's INAV changes:** save a new dated `diff all` in `project/hardware/flight-controller/`, copy it into `airframes/brook/`, and name it in `drone_settings` in `airframes/brook/inav_model.yaml`. The sim then flies the new settings. A sim with last week's settings predicts last week's drone.

## Trying INAV settings without Gazebo

`inav_response` runs the INAV model alone, in a second, and prints what the drone does:

```bash
# in the container
D=~/project/hardware/flight-controller
ros2 run drone_sim inav_response goto --diff $D/INAV_diff_2026-12-11.txt
ros2 run drone_sim inav_response goto --diff $D/INAV_diff_2026-12-11.txt --diff $D/INAV_for_ROS_flight.txt
ros2 run drone_sim inav_response step --axis z --speed 0.05 --diff ... --set thr_mid=44
```

`goto` flies the mission's 1 m Goto, and `step --axis x|z|yaw` holds one stick. `--diff` is repeatable and applied in order, and `--set name=value` overrides one setting. The first line printed lists the modes and stick settings it found.

## What the sim found for the real drone

1. **With today's settings ROS cannot fly the drone.** SURFACE is on the ALTHOLD switch, so the throttle stick is a height (0 to 1 m), not a climb rate: the mission's takeoff stalls under 1.2 m. Without POSHOLD, a stick is a tilt, not a speed: the mission's 1 m Goto flies off at nearly 2 m/s (`inav_response goto`, first line above).
2. **Centred throttle reads low.** With `min_check` 1100, `fc_bridge`'s 1500 reads as 1488 in INAV, below ALTHOLD's hold point (1540). Climbs under 0.06 m/s do nothing, any descent counts, and the drone hovers 4 to 6 cm low. `thr_mid 44` moves the hold point to 1484 and changes nothing else (the throttle curve is straight with `thr_expo` 0).
3. **A Goto ends about 0.2 m past its target.** The mission counts a Goto as done 10 cm before the target while still moving, and INAV then brakes to a point 1.2 s of speed further on (`nav_mc_pos_deceleration_time`). A fix belongs in `drone_mission`: done only once the drone is also nearly still.
4. **Slow commands come out slower.** INAV's stick deadbands swallow the first 1 to 2 cm/s: 3 cm/s from ROS flies at about 1.3. Only very slow moves are affected; lowering `pos_hold_deadband` in INAV is the fix if it ever matters.

`INAV_for_ROS_flight.txt` covers 1 and 2: NAV POSHOLD on the ALTHOLD switch in place of SURFACE, CRUISE sticks with full stick at 0.5 m/s, `MID_STICK`, EZ Tune off, no expo, full yaw at 60 °/s, and `thr_mid 44`. Each line says why. It is for whoever sets up the drone's INAV to agree and apply.

## How the Brook flies differently from the X3

Same tests, same room (14 Dec runs in `project/logs/`):

| | X3 | Brook |
| --- | --- | --- |
| Hover after takeoff | 1.19 to 1.20 m, after overshooting to 1.26 | 1.186 m, no overshoot (INAV's capped climb rate) |
| Fastest, 2 m/s asked (cap 0.5) | 0.459 m/s | 0.548 m/s (INAV overshoots a full stick by about 7 %) |
| Mission killed mid-Goto | Stops in 1.09 s, 0.23 m, hovers | Stops in 2.45 s, 0.46 m, then comes down to the floor |
| Sideways to the carpet lane | Stops on it | Glides 0.24 m past |

Where the Brook's tests differ from the X3's, it is in `test_sim_flight.py` and `test_sim_sensors.py` under `if INAV`, each with the reason: the timeout test expects the descent, the speed margin is 15 %, the lane margin 0.3 m, and the creeps ask INAV for a speed it really flies.

To compare where a drone really was with what its estimate said, through any sim flight bag:

```bash
# in the container
cd ~/project && python3 scripts/ros2_tools/bag_track.py logs/sim_sensors/<run folder>/flight_bag 0 40 0.5
```

## Limits

- **INAV's estimate is perfect in the model.** It knows its true height and position. The real drone's barometer read about 8 m off on 11 Dec and INAV believed it; the sim cannot show failures like that yet.
- **No failsafe in the model.** It copies `fc_bridge`'s timeout (throttle 1000), not INAV's failsafe on radio loss, nor what INAV does when the MSP link stops.
- **The Brook's numbers are estimates** (PLACEHOLDER) until the drone is weighed, measured and its thrust tested.
- **Nothing is checked against a real flight yet.** The model follows INAV's source, but has never been compared with a blackbox log.

These are next sprint's work: replaying blackbox logs through the model, INAV's height estimate, the failsafe, measured values, and keeping the settings in step with the drone.

## Files

| File | What |
| --- | --- |
| `drone_sim/drone_sim/inav_model.py` | The INAV 9.1.0 model, and `Settings.from_diff()` |
| `drone_sim/drone_sim/inav_sim.py` | Between `fc_bridge` and Gazebo: sticks, timeout, arming, following |
| `drone_sim/drone_sim/inav_model_node.py` | The ROS node (`inav_model`) |
| `drone_sim/drone_sim/inav_response.py` | `ros2 run drone_sim inav_response` |
| `drone_bringup/airframes/brook/` | The Brook's model, its `inav_model.yaml` and its INAV files |
| `project/hardware/flight-controller/INAV_*.txt` | The drone's diff and the proposal |
| `project/scripts/ros2_tools/bag_track.py` | True against estimated position from a flight bag |

# Tags

#simulator
#firmware
