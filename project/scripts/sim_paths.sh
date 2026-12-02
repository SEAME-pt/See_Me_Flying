#!/bin/bash
# ---------------------------------------------------------------------------- #
#        Gazebo: the demo flight with the planned, estimated and true paths    #
# ---------------------------------------------------------------------------- #
# Takeoff, a 1 m square, land, with path_viz drawing the three lines in the
# Gazebo window. Kept to this computer, so no teammate's sim mixes in.
# Extra launch arguments: make sim-paths ARGS="camera:=follow"

set -e

SCRIPTS="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(cd "$SCRIPTS/../.." && pwd)"   # compose.yaml lives here
source "$SCRIPTS/open_tabs.sh"

if command -v xhost >/dev/null 2>&1; then
    xhost +local:docker >/dev/null 2>&1 || true
fi

ISOLATE="-e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST -e GZ_PARTITION=paths_$(hostname)"
CMD_PATHS="cd '$REPO_DIR' && docker compose exec -e DISPLAY=\$DISPLAY $ISOLATE dev bash -c 'cd ~/ros2_ws && source /opt/ros/jazzy/setup.bash && source install/setup.bash && ros2 launch drone_bringup sim.launch.py radio:=false demo:=true paths:=true $*'"

# Closes older sim processes, avoiding duplicates
bash "$SCRIPTS/stop_sim.sh"

open_tabs "Gazebo Path Lines" "$CMD_PATHS"