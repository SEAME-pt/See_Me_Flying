# Using the Makefile

Run everything from the repo root. `make` lists all commands.

## Start

```bash
make up      # start the container (first time: builds the image)
make ws      # build the ROS code
```

After pulling a change to `project/Dockerfile`, run `make build` once.

## Simulation

```bash
make sim-keyboard   # Gazebo + keyboard (the drone starts armed)
make sim-joy        # Gazebo + RadioMaster Pocket over USB
make sim-stop       # stop the sim
```

Both ask for the camera before starting:

```
1) FPV (the drone's front camera)
2) Follow mode (behind the drone)
3) Normal camera (free)
```

With the RadioMaster (`sim-joy`):

1. Plug it in by USB and choose **USB Joystick (HID)** on the radio.
2. Arm: switch **SA** off, throttle stick in the **middle**, SA on.
3. Fly: flip the **takeover** switch (other shoulder) on.
4. SA off disarms at once, even in the air.

## Wall mission through the ground station

The drone takes off, flies at a wall and hovers in front of it (plane sweep on the camera). `make sim-wall` runs it all on one laptop. Split, the laptop plays the drone and the ground station flies it, as with the real drone:

```bash
make sim-wall-drone       # laptop: Gazebo, the simulated sensors, fc_bridge
make sim-wall-station     # ground station (the Pi, over SSH): mission, sweep_view, forward_flight
```

- Start the laptop first. Both machines on the same network, both containers on `ROS_DOMAIN_ID` 6 (the default). Nobody else on domain 6 meanwhile.
- The camera crosses the network as JPEG (about 3 MB/s instead of 28 MB/s raw). On the station, don't open `/camera/image` (rqt, `ros2 topic echo`): it pulls the raw images across. Use `/station/camera/image`.
- sweep_view opens its window only where there is a screen; over SSH it runs without one.
- The Pi is slower: start with `make sim-wall-station ARGS="speed:=0.2"`.
- Nothing arrives on the station (`ros2 topic list` shows only its own topics)? The network may block multicast: check with `ros2 multicast receive` on one machine and `ros2 multicast send` on the other.

## Monitoring

```bash
make monitor        # Grafana dashboard on http://localhost:3000
make monitor-stop   # stop it (its data is kept)
```

The dashboard shows data while a sim or the drone stack runs.

## Foxglove dashboard (Lichtblick)

Live video, armed and link state, the radio switches, battery and a 3D drone with a bar per motor. Read-only, no account.

```bash
make dashboard       # Lichtblick on http://localhost:8080 (the link it prints connects it)
make sim-dashboard ARGS="radio:=false demo:=true"   # Gazebo with the dashboard: a scripted flight
                                                    # (own ROS domain 60: teammates' sims cannot mix in)
```

`make down` also stops Lichtblick.

With a sim or the drone, add `foxglove:=true` to the launch, e.g. `ros2 launch drone_bringup sim.launch.py foxglove:=true` (Gazebo) or `... backend:=inav foxglove:=true` (drone). Both show the same panels: in the sim, `fc_telemetry` makes up what INAV would send (motors from the rotors, a modelled battery, the radio's channels). Video is `/dashboard/fpv/compressed` in both: Gazebo's FPV camera, or the receiver once `perception.launch.py` runs. From a phone, use the laptop's IP instead of `localhost`, on a private network only: there is no login.

## Tests

```bash
make test       # all tests (~2 min)
make sim-test   # full Gazebo flight (~2 min)
```

Results go to `project/logs/`.

## Real drone (laptop on the drone's Wi-Fi)

**Props off** for the bench runs. They are interactive: they tell you what to do with the radio.

```bash
make wifi-rtt NOTE="bench, AP mode"      # Wi-Fi round trip to the FC
make bench-rc                            # ROS sticks through MSP RC OVERRIDE, unarmed
make bench-armed                         # armed, ROS drives the motors
make motor-music MODE=calibrate          # the motors play a song
make motor-music MODE=play SONG=path/song.rtttl
```

**Props on, tethered**, NAV ALTHOLD taken off the SA switch first (Modes tab):

```bash
make thrust-ramp                         # raw throttle up in steps until it lifts off: the hover throttle
```

Results go to `project/logs/measurements/`.

## Other

```bash
make shell           # terminal inside the container
make logs            # follow the container's output
make down            # stop the container (and monitoring)
make build           # rebuild the image after changing project/Dockerfile
make ws-clean        # delete the build, then run make ws
make clean-volumes   # also delete the Gazebo model cache and monitoring data
```

## Problems

- **"seame-dev is already in use"**: another copy of the repo has its container running. Run `docker rm -f seame-dev`.
- **"Gazebo is already running"**: `make sim-stop`
- **"Package not found"**: `make ws`
- **"make-env.sh: Permission denied"**: `chmod +x project/scripts/make-env.sh`
- **Joystick not found** (`ls /dev/input/js*` shows nothing): try another USB cable or port. `journalctl -kf | grep -i usb` must not show `error -71`.
- **Drone ignores the RadioMaster**: it isn't armed. Centre the throttle, then flip SA off and on.
- **Grafana shows NO DATA**: start a sim first.
- **Gazebo dies with "Authorization required" and "OpenGL 3.3 is not supported"**: the container may not draw on your screen. Run `xhost +local:docker` on the host (the `make sim-*` targets do this for you).
- **Checking the real-drone path without the drone** (MSP decoding, arming blockers, INAV's override state): `fake_fc.py` plays INAV, arming every 20 s. In two `make shell` terminals, both with `export ROS_DOMAIN_ID=60`: `python3 ~/project/telemetry/msp_dashboard/tools/fake_fc.py --port 5760`, then `ros2 launch drone_bringup sim.launch.py backend:=inav msp:=127.0.0.1:5760 foxglove:=true`, and `make dashboard`.
- **Lichtblick shows an old layout**: Layouts tab, delete the saved one, reload. Or import `monitoring/lichtblick/default-layout.json`.
- **`rqt_graph` or `ros2 topic list` shows nothing during `make sim-dashboard`**: that sim runs on domain 60. In the terminal first: `export ROS_DOMAIN_ID=60 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`.
- **Lichtblick says 2 FC_BRIDGES**: another stack (a teammate's sim) is on your `ROS_DOMAIN_ID` on the same network, and the two mix their topics. Use another domain, e.g. `export ROS_DOMAIN_ID=60` in every terminal.



## ros2 run drone_sim depth_view --ros-args -p use_sim_time:=true