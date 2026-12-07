#!/bin/bash
# ---------------------------------------------------------------------------- #
#   Gazebo: fly circuit_flight in the room, measuring the sweep's depth map    #
# ---------------------------------------------------------------------------- #
# No radio and no keyboard: the drone takes off by itself, flies the route and
# lands; depth_check writes the RMSE per frame to project/logs/measurements/sweep_depth/.
# Extra launch arguments: make sim-circuit ARGS="show:=false"

set -e

SCRIPTS="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(cd "$SCRIPTS/../.." && pwd)"   # compose.yaml lives here
source "$SCRIPTS/open_tabs.sh"

if command -v xhost >/dev/null 2>&1; then
    xhost +local:docker >/dev/null 2>&1 || true
fi

CMD_CIRCUIT="cd '$REPO_DIR' && docker compose exec -e DISPLAY=\$DISPLAY dev bash -c 'cd ~/ros2_ws && source /opt/ros/jazzy/setup.bash && source install/setup.bash && ros2 launch drone_bringup circuit_sweep.launch.py $*'"

# Closes older sim processes, avoiding duplicates
bash "$SCRIPTS/stop_sim.sh"

open_tabs "Gazebo Circuit Sweep" "$CMD_CIRCUIT"
