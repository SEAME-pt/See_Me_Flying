#!/bin/bash
# ---------------------------------------------------------------------------- #
#        Gazebo with a person walking in the room, both on the keyboard        #
# ---------------------------------------------------------------------------- #

set -e

# Three tabs: Gazebo (sim.launch.py person:=true), the drone's keyboard (as in
# sim_keyboard.sh: /cmd/manual) and the person's keyboard (/person/cmd_vel).
# The person's keys move a hidden guide; the actor walks after it. person_walker
# (started by the launch) can walk it instead: /person/goal or /person/mission
# (see project/ros2/README.md, Simulated person); send "stop" before the keys.

SCRIPTS="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(cd "$SCRIPTS/../.." && pwd)"   # compose.yaml lives here
source "$SCRIPTS/open_tabs.sh"

PS3="Select the camera (1-3): "
select cam in "FPV (the drone's front camera)" "Follow mode (behind the drone)" "Normal camera (free)"; do
    case $REPLY in
        1) CAMERA=fpv; break ;;
        2) CAMERA=follow; break ;;
        3) CAMERA=free; break ;;
        *) echo "Invalid option: $REPLY. Choose a number between 1 and 3." ;;
    esac
done

if command -v xhost >/dev/null 2>&1; then
    xhost +local:docker >/dev/null 2>&1 || true
fi

IN_WS="cd '$REPO_DIR' && docker compose exec"
ROS="cd ~/ros2_ws && source /opt/ros/jazzy/setup.bash && source install/setup.bash"
CMD_GAZEBO="$IN_WS -e DISPLAY=\$DISPLAY dev bash -c '$ROS && ros2 launch drone_bringup sim.launch.py source:=none radio:=false camera:=$CAMERA person:=true'"
CMD_DRONE="$IN_WS dev bash -c '$ROS && ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p stamped:=true -p frame_id:=base_link -p use_sim_time:=true -r cmd_vel:=/cmd/manual'"
# Plain Twist (the bridge's type), walking pace: i forward, j/l turn, k stop
CMD_PERSON="$IN_WS dev bash -c '$ROS && echo \"PERSON: i forward, j/l turn, k stop, q/z faster/slower\" && ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.8 -p turn:=1.0 -r cmd_vel:=/person/cmd_vel -r __node:=person_keyboard'"

bash "$SCRIPTS/stop_sim.sh"
open_tabs "Gazebo Sim" "$CMD_GAZEBO" \
          "Drone Keyboard" "$CMD_DRONE" \
          "Person Keyboard" "$CMD_PERSON"
