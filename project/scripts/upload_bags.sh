#!/bin/bash
# ---------------------------------------------------------------------------- #
#   Upload make drone's bags to the Blackbox dashboard on the Raspberry Pi      #
# ---------------------------------------------------------------------------- #
# The dashboard matches every arm in a bag to the Blackbox log INAV wrote for
# it, and replays the bag in Lichtblick. It only needs the .mcap.
#
# Usage, from the repo root:
#   make upload-bags [BAGS="project/logs/measurements/flights/<folder> ..."]
#   bash project/scripts/upload_bags.sh [--wait] [--since "<date time>"] [bag folder ...]
# No folders: every bag in project/logs/measurements/flights/ not sent yet.
# --since: only the bags started after that time (make drone uses it for the
# session's own bag).
# --wait: while the Pi can't be reached (the laptop is still on the drone's
# Wi-Fi), try again every 30 s, for up to 2 hours.
#
# A folder gets .uploaded (the dashboard's reply) once the Pi has it, so each
# bag goes up once. DASHBOARD_URL sets another dashboard.

URL="${DASHBOARD_URL:-http://10.20.87.11:8080}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
FLIGHTS="$ROOT/project/logs/measurements/flights"

WAIT=0
SINCE=
while [ $# -gt 0 ]; do
    case "$1" in
        --wait) WAIT=1; shift ;;
        --since) SINCE="$2"; shift 2 ;;
        *) break ;;
    esac
done
if [ $# -gt 0 ]; then
    BAGS=("$@")
elif [ -n "$SINCE" ]; then
    mapfile -t BAGS < <(find "$FLIGHTS" -mindepth 1 -maxdepth 1 -type d -newermt "$SINCE" | sort)
else
    BAGS=("$FLIGHTS"/*/)
fi
[ ${#BAGS[@]} -gt 0 ] || { echo "No bag to upload."; exit 0; }

reachable() { curl -s -m 5 -o /dev/null "$URL/api/status"; }

if ! reachable; then
    if [ $WAIT = 0 ]; then
        echo "Dashboard not reachable at $URL (on the drone's Wi-Fi?). Try again on the lab network: make upload-bags"
        exit 1
    fi
    echo "$(date '+%F %T') dashboard not reachable at $URL, retrying every 30 s for 2 h"
    for _ in $(seq 240); do sleep 30; reachable && break; done
    reachable || { echo "$(date '+%F %T') gave up: run make upload-bags on the lab network"; exit 1; }
fi

failed=0
for dir in "${BAGS[@]}"; do
    dir="${dir%/}"
    [ -f "$dir/.uploaded" ] && continue
    mcap=$(ls "$dir"/*.mcap 2>/dev/null | head -1)
    [ -n "$mcap" ] || continue
    # ros2 bag writes metadata.yaml when it closes the bag: before that the .mcap is unfinished
    for _ in $(seq 60); do [ -f "$dir/metadata.yaml" ] && break; sleep 2; done
    echo "$(date '+%F %T') uploading $(basename "$dir") ($(du -h "$mcap" | cut -f1))"
    reply=$(curl -s --fail-with-body -F "files=@$mcap" -F "uploaded_by=${USER:-}" \
        -F "notes=make drone, $(basename "$dir")" "$URL/api/upload")
    if echo "$reply" | grep -q -E '"status":"(added|duplicate)"'; then
        echo "$reply" > "$dir/.uploaded"
        echo "  $reply"
    else
        echo "  failed: ${reply:-no reply}"
        failed=1
    fi
done
exit $failed
