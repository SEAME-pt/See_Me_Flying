#!/bin/bash
# ---------------------------------------------------------------------------- #
#   Thrust ramp: PROPS ON, tethered. Finds the throttle that lifts the drone    #
# ---------------------------------------------------------------------------- #
# thrust_ramp.py raises the raw throttle stick (1100, +25 every 2 s, up to
# 1500) through MSP RC OVERRIDE until the rangefinder sees the drone 3 cm off
# the ground, holds that until 10 cm, then cuts to 1000. The lift-off throttle
# is the hover throttle for INAV: set nav_mc_hover_thr to it.
#
# Before: NAV ALTHOLD OFF the SA switch (Modes tab): with ALTHOLD the stick is
# a climb rate, not thrust. Put it back after. One fc_bridge only: this script
# starts its own and stops any other first.
#
# Usage, from the repo root, dev container running (make up):
#   make thrust-ramp [ARGS="--start 1150 --step 20 --max 1450"] [INSTALL=...]
# Everything into project/logs/measurements/thrust_ramp/<date>_<commit>/.
#
# Kill switch: the radio's arm switch. If thrust_ramp.py stops, fc_bridge
# sends throttle 1000; if fc_bridge stops, INAV goes back to the radio
# (throttle low) after about 1 s.

HERE="$(cd "$(dirname "$0")" && pwd)"
BENCH_NAME=thrust_ramp
BENCH_NOTE="thrust ramp, PROPS ON, tethered, ALTHOLD off SA, fc_bridge raw throttle, args: ${*:-defaults}"
source "$HERE/bench_common.sh"
LOOK_ARMED_OK=armed-ok

docker compose cp "$HERE/thrust_ramp.py" "dev:$TMP/thrust_ramp.py" > /dev/null 2>&1

bench_stop() {
    # The ramp first: without it the bridge sends 1000. Then the bridge: its
    # frames stop and INAV goes back to the radio.
    mark "ramp stop"
    in_dev "pkill -INT -f '[t]hrust_ramp.py --tmp $TMP'; sleep 1" || true
    stop_bridge
    stop_bag
    bench_save
    echo "⚠️  If the drone is still armed: DISARM on the radio."
}
trap 'bench_stop; exit 130' INT

echo
echo "Setup: PROPS ON, drone TETHERED (about 30 cm of slack, to something heavy),"
echo "nothing over it, everyone 3 m back. One person on the radio: arm switch only."
echo "NAV ALTHOLD taken off SA in INAV's Modes tab. Radio on, SA OFF, disarmed,"
echo "throttle low. INAV Configurator closed, USB unplugged."
ask "Join the laptop to the drone's Wi-Fi (192.168.4.1)"

start_bag
mark "ramp start (idle until go)"
in_dev_bg "exec python3 $TMP/thrust_ramp.py --tmp $TMP $* >> $TMP/ramp.log 2>&1"
sleep 3   # the ramp is publishing 1000 before the bridge starts
start_bridge true raw_throttle
sleep 4
wait_link "connected (expect armed False)"

echo
read -r -p "👉 Tethered, nothing over it, everyone 3 m back? Type 'clear': " reply
if [ "$reply" != "clear" ]; then
    echo "Not confirmed: stopping."
    bench_stop
    exit 1
fi
mark "clear confirmed"

ask "SA OFF, throttle low: ARM on the radio. Hand on the arm switch from now on"
sleep 1
look "armed (expect armed True, motors at idle)"
ask "Flip SA ON. ROS holds 1000: the motors should stay at idle"
sleep 2
look "SA on (expect throttle 1000, override_active True)"
if in_dev "python3 -c \"
import rclpy, sys
from drone_interfaces.msg import FcStatus
rclpy.init(); n = rclpy.create_node('ramp_check'); got = []
n.create_subscription(FcStatus, '/fc/status', got.append, 10)
import time; end = time.monotonic() + 3
while not got and time.monotonic() < end: rclpy.spin_once(n, timeout_sec=0.1)
sys.exit(1 if got and got[-1].althold_active else 0)\""; then
    :
else
    echo "STOP: NAV ALTHOLD is on. Take it off SA in the Modes tab and run again."
    bench_stop
    exit 1
fi

ask "Keep the drone still on the ground. Enter starts the ramp (up to about 35 s)"
mark "go"
in_dev "touch $TMP/go"
echo "   ramping..."
for _ in $(seq 1 120); do
    in_dev "test -f $TMP/done" && break
    sleep 0.5
done
mark "done"
look "after (expect throttle 1000)"

ask "Flip SA OFF"
ask "DISARM on the radio"
sleep 1
look "end (expect armed False)"
bench_stop

echo
if [ -f "$RUN/result.json" ]; then
    python3 - "$RUN/result.json" <<'EOF'
import json, sys
r = json.load(open(sys.argv[1]))
if r['liftoff_throttle']:
    print(f"Lift-off at throttle {r['liftoff_throttle']} ({r['liftoff_range_m']} m, "
          f"{r['liftoff_t_s']} s into the ramp). Stopped: {r['stopped']}.")
    print(f"In the INAV CLI: set nav_mc_hover_thr = {r['liftoff_throttle']}  then  save")
    print("(near the ground it needs a little less than in the air: ground effect)")
else:
    print(f"No lift-off. Stopped: {r['stopped']}.")
EOF
fi
echo "Then put NAV ALTHOLD back on SA (Modes tab, 1700-2100)."
