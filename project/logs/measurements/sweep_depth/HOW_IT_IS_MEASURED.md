# How the sweep depth data is gathered

How the CSV files in this folder are produced: which command starts it, which scripts
and nodes take part, how a row is computed, and what the method assumes. To learn
what the columns mean, see [README.md](README.md).

---

## 1. In one command

From the repo root, on the host:

```bash
make sim-circuit                                # with the Gazebo window
make sim-circuit ARGS="headless:=true"          # no windows, faster
```

The drone takes off by itself in room_world, flies twice round a 2.5 × 1.3 m
rectangle, lands, and everything stops. The CSV files appear here, in
`project/logs/measurements/sweep_depth/`.

No radio, no keyboard, no real drone. Everything runs inside the dev container
(`seame-dev`).

---

## 2. The chain, from command to CSV

```
make sim-circuit                                       Makefile
  └─ project/scripts/sim_circuit.sh                    stops old sims, opens a terminal tab
       └─ ros2 launch drone_bringup circuit_sweep.launch.py      (in the container)
            │
            ├─ sim.launch.py  (world = room_world.sdf, no radio)
            │    ├─ Gazebo           the world, the drone, the two cameras
            │    ├─ parameter_bridge Gazebo topics → ROS topics
            │    ├─ flow_model       simulated optical flow sensor
            │    ├─ estimator        fc/odom: the drone's own idea of where it is
            │    ├─ fc_bridge        flies the simulated drone
            │    └─ mission nodes    takeoff / goto / land action servers, safety
            │
            ├─ sweep_view            THE PLANE SWEEP          → obstacle/depth
            ├─ depth_check           THE COMPARISON           → the CSV files
            └─ circuit_flight        THE ROUTE; when it ends, everything stops
```

| Piece | File |
|---|---|
| Make target | [Makefile](../../../../Makefile) (`sim-circuit`) |
| Start script | [project/scripts/sim_circuit.sh](../../../scripts/sim_circuit.sh) |
| Launch file | [drone_bringup/launch/circuit_sweep.launch.py](../../../ros2/src/drone_bringup/launch/circuit_sweep.launch.py) |
| World and cameras | [drone_bringup/worlds/room_world.sdf](../../../ros2/src/drone_bringup/worlds/room_world.sdf) |
| Gazebo → ROS topics | [drone_bringup/config/gz_bridge.yaml](../../../ros2/src/drone_bringup/config/gz_bridge.yaml) |
| The route | [drone_mission/drone_mission/circuit_flight.py](../../../ros2/src/drone_mission/drone_mission/circuit_flight.py) |
| The plane sweep (math) | [drone_colision/drone_colision/sweep.py](../../../ros2/src/drone_colision/drone_colision/sweep.py) |
| The plane sweep (ROS node) | [drone_colision/drone_colision/sweep_view.py](../../../ros2/src/drone_colision/drone_colision/sweep_view.py) |
| The sweep's settings | [drone_colision/config/sweep.yaml](../../../ros2/src/drone_colision/config/sweep.yaml) |
| The comparison (ROS node) | [drone_colision/drone_colision/depth_check.py](../../../ros2/src/drone_colision/drone_colision/depth_check.py) |
| The comparison (math) | [drone_colision/drone_colision/depth_error.py](../../../ros2/src/drone_colision/drone_colision/depth_error.py) |

---

## 3. Each piece

### `sim_circuit.sh`: the start
Runs `stop_sim.sh` first (a sim still running would clash), allows windows from the
container (`xhost`), then runs the launch file in the container in a new terminal
tab. Anything in `ARGS="…"` is passed to the launch file.

### `circuit_sweep.launch.py`: what runs
Starts the whole simulation (`sim.launch.py`) with:
- `world:=room_world.sdf`
- `source:=mission`: the drone is flown by the mission action servers
- `radio:=false`: no radio needed; the mission arms the drone itself

Then it adds the three nodes of this measurement: `sweep_view`, `depth_check` and
`circuit_flight`. `circuit_flight` has `on_exit=Shutdown`: **when the route ends, the
whole launch stops**, and that is what makes `depth_check` write its summary.

Launch arguments (pass with `ARGS="name:=value"`):

| Argument | Default | What it does |
|---|---|---|
| `world` | `room_world.sdf` | the world to fly in; the route must fit in it |
| `headless` | `false` | `true`: no Gazebo window |
| `camera` | `follow` | the Gazebo window's view: `free`, `follow` or `fpv` |
| `show` | `auto` | `sweep_view`'s own window; `auto` = only if there is a screen |
| `out_dir` | `~/project/logs/measurements/sweep_depth` | where the CSVs go (path inside the container) |

### The world and its two cameras (`room_world.sdf`)
Two sensors are fixed to the drone **at the same spot, pointing the same way**:
13 cm forward, 1.5 cm up, tilted 20° up (`<pose>0.13 0 0.015 0 -0.35 0</pose>`), with
the same 120° field of view (`2.09` rad) and the same 640 × 480 size. Pixel (x, y)
is the same spot in both.

| Sensor | Gives | Rate | ROS topic | Used by |
|---|---|---|---|---|
| `fpv_camera` | a colour picture, like the real FPV camera | 30/s | `/camera/image` | `sweep_view` |
| `fpv_depth` | the **true distance** per pixel, metres along the camera axis | 10/s | `/sim/camera_depth` | `depth_check` only |

`fpv_depth` is the answer key. The real drone has no such sensor, so it is only for
measuring and must never feed anything that flies. Beyond 50 m it gives `+inf`
(nothing there); closer than 2 cm, `-inf`.

> The depth camera ignores Gazebo's visibility masks, so it sees the drone's own body
> if the camera is placed inside the mesh. That is why both cameras are at 13 cm (the
> mesh's lens) and not at the 7 cm measured on the real drone.
> `drone_bringup/test/test_worlds.py` checks that both sensors and `sweep.yaml` agree.

### Odometry: where the sweep thinks the drone is
The sweep needs to know how the camera moved between pictures. It reads `fc/odom`,
which in the sim comes from the **estimator**. The estimator works from simulated
optical flow (`flow_model`), the range finder and the attitude, the same way as on
the real drone. **It is not Gazebo's perfect position**, so the sweep's errors
include odometry errors, as they would in flight.

### `circuit_flight`: the route
Sends goals to the mission action servers one after the other:

```
Takeoff to 1.2 m
2 laps of: forward 2.5 m → turn right 90° → forward 1.3 m → turn right 90°
        → forward 2.5 m → turn right 90° → forward 1.3 m → turn right 90°
Land (always, even if a step failed)
```

The sizes are parameters (`length`, `width`, `laps`). The defaults keep the route on
carpet in the corner by the spawn point (x −3.57 to −1.07, y 2.32 to 3.62).
**The route must not cross a table.** The flow sensor reads nothing over the white
tables, so the estimate stops there while the drone flies on, overshoots, and in
the walled room hits a wall. That is what happened to the first flight in the new
room (9 Dec, the old 5 × 3 m route): it flew 8.3 m instead of 5 m and landed against
the +x wall. `drone_bringup/test/test_room_routes.py` checks the route against the
tables in `room_world_surfaces.yaml`.

The sweep only works while the drone moves forward (it needs two views from
different places), so only the four straight sides produce depth data. Takeoff and
the turns give rows with no sweep.

### `sweep_view`: the plane sweep
For each picture on `/camera/image`:
1. Waits until `fc/odom` has reached the picture's time, then takes the drone's pose
   at that moment.
2. Turns the picture grey and runs `PlaneSweep.update()` (sweep.py). The picture is
   shrunk to 320 × 240 and compared with older pictures taken at least 15 and 35 cm
   away (`baselines`, at most 1.2 s old); for each pixel it tries 40 distances (0.35 to 8 m) and keeps the one where
   the pictures match best, or `NaN` if no distance clearly fits.
3. Publishes the result on `obstacle/state` and `obstacle/front_range` (what the
   drone would act on) and, **only while someone listens**, the full depth map on
   `obstacle/depth` (320 × 240, 32-bit float, metres or `NaN`). When no sweep ran
   (turning, too low, not moving) it publishes an all-`NaN` map, so those moments
   still get a row.

The depth map keeps the **camera picture's timestamp**. That is what lets
`depth_check` find its partner.

`sweep_view` only works on the **newest** picture (queue of 1). While it is busy
(about 70 ms per picture on the laptop), new pictures replace the waiting one, so
most of the 30 pictures per second are skipped.

Settings come from `sweep.yaml`: every field of `Config` and `Camera` in sweep.py is
a ROS parameter of the same name.

### `depth_check`: the comparison
Subscribes to `obstacle/depth` (the sweep) and `/sim/camera_depth` (the truth) and
does three things:

1. **Pairs them by time.** Each map waits in a list until the other side has one with
   the same stamp (within `max_dt` = 0.01 s). Maps that find no partner within 2 s are
   dropped.
2. **Compares each pair** with `compare()` in depth_error.py (section 5) and writes
   one row to `<name>_<date>.csv`. The file is flushed after every row, so a crash
   keeps what was measured.
3. **Adds every pair to a running total.** When the launch stops, it writes the total
   to `<name>_<date>_summary.csv` and prints it in the log:
   ```
   201 frames: RMSE 0.672 m (near 0.345, mid 0.555, far 1.892), median error 0.102, coverage 0.303. Rows: …
   ```

`name` is `circuit_` plus the world's name, e.g. `circuit_room_world`. `date` is the
wall-clock time when `depth_check` started (`YYYYmmdd-HHMMSS`), so each flight gets
new files and old ones are never overwritten.

| Parameter | Default (in this launch) | What it does |
|---|---|---|
| `out_dir` | from the launch argument | folder for the CSVs |
| `name` | `circuit_<world>` | start of the file names |
| `max_dt` | 0.01 s | how close two stamps must be to count as the same picture |
| `nearest`, `farthest` | 0.35, 8.0 m (from sweep.py) | the range used for `coverage` |

---

## 4. Timing: why there are about 2 rows per second

Three rates meet:

| | Rate |
|---|---|
| Camera pictures (`fpv_camera`) | 30 / s |
| True depth maps (`fpv_depth`) | 10 / s: every third camera picture has a twin |
| Pictures the sweep finishes | about 14 / s at most (about 70 ms each), fewer when the PC is busy with Gazebo |

A row needs a sweep map **and** a true map with the same stamp. The sweep picks the
newest picture whenever it's free, which is a twin only part of the time. So only a
fraction of the true maps find a partner: in the example flight
(`circuit_room_world_20261209-160347`), 201 rows in about 108 s of sim time, 1.9 per
second.

Everything uses **sim time** (`use_sim_time`): stamps come from Gazebo's clock, so
the pairing is exact even if the sim runs slower than real time.

---

## 5. How one row is computed (`compare()` in depth_error.py)

Input: the sweep's map (320 × 240, metres or `NaN`) and the true map (640 × 480,
metres or ±inf).

1. **Make the sizes match.** The true map is averaged in 2 × 2 blocks → 320 × 240. A
   block containing any `inf` stays non-finite, so "nothing there" survives.
2. **Sort the pixels:**
   - `known`: the true distance is finite and > 0 (something is there)
   - `answered`: the sweep's value is not `NaN`
   - `in_range`: known, and the true distance is within 0.35 to 8 m
3. **Count:**
   - `answered` (column) = answered pixels ÷ 76,800
   - `coverage` = (answered and in_range) ÷ in_range
   - `compared_px` = answered and known
   - `no_truth_px` = answered and not known
4. **Errors, over the compared pixels only:** `error = sweep − true`, then
   - `rmse_m` = √mean(error²), `mae_m` = mean(|error|), `bias_m` = mean(error)
   - `rel_median` = median of |error| ÷ true, from a histogram in 0.1% steps
   - the same squared errors split by true distance into near (< 1.5 m), mid
     (1.5–4 m) and far (> 4 m)
5. **Keep sums, not averages** (sums of error², of |error|, counts, the histogram).
   That's how the summary can pool every pixel of every frame correctly instead of
   averaging the rows.

---

## 6. After a run

The flight writes two new files here:

```
circuit_room_world_<YYYYmmdd-HHMMSS>.csv            one row per picture
circuit_room_world_<YYYYmmdd-HHMMSS>_summary.csv    one row, the whole flight
```

Check that the run is usable:
- the log line at the end shows about 200 frames (the 9 Dec flight: 201)
- `compared_px` in the summary is in the millions (9 Dec: 3.5 million; 0 = the sweep
  never ran)
- the CSV has **8 stretches** of rows with `answered > 0`, one per side (2 laps × 4).
  Fewer means the flight stopped early: look for `FAILED` in the log
- no row has `coverage = nan` while flying. That means nothing within 0.35–8 m was in
  view: the camera was against a wall
- there is a `_summary.csv`. If it's missing, the launch was killed instead of
  stopped (`kill -9`, closed container) and only the per-picture file exists.

If something hangs, `make sim-stop` stops every sim process in the container.

---

## 7. What the method assumes

- **The pictures are perfect.** Gazebo renders a clean, noise-free picture with an
  ideal lens. The real FPV camera (analog, uncalibrated, fisheye) will do worse.
- **The camera's position is the sim's.** 13 cm forward in the sim, 7 cm on the real
  drone (section 3).
- **The room changed on 9 Dec 2026.** Until then room_world had no walls: above the
  furniture there was nothing within 50 m, which inflated `no_truth_px`. The new
  room is 10 × 10 m with walls, smaller, and its furniture moved, so CSVs from
  before 9 Dec can't be compared with later ones.
- **Odometry comes from the estimator**, fed by a simulated flow sensor whose noise
  is set in `drone_bringup/config/sim.yaml` (`flow_noise`, still a placeholder until
  bench data). Its `seed: -1` gives different noise every run, so two flights of the
  same code don't give identical numbers.
- **The pairing depends on stamps.** The sweep's map keeps the camera picture's
  stamp, and both sensors are stamped by the same Gazebo clock, so a pair is really
  the same moment.
- **Edges are averaged.** The 2 × 2 averaging of the true map gives in-between
  distances at object edges, which adds a little error there.
- **One flight is one sample.** Run it several times to see how much the numbers
  vary.
