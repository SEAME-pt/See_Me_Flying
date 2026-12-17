#!/bin/bash
# Install or update the replay service on the Pi, from a laptop on the lab network.
#
#   bash project/pi/flight_replay/deploy.sh [user@host]     (default seemeflying@10.20.87.11)
#
# Builds www/ (Lichtblick, the version compose.yaml pins, without its source
# maps, with monitoring/lichtblick/default-layout.json written into the page),
# copies it with the code to ~/lichtblick-replay/, restarts the service, and
# makes sure the crontab starts it at boot. Needs Docker on the laptop.
set -euo pipefail
PI="${1:-seemeflying@10.20.87.11}"
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
IMAGE=$(grep -oE 'ghcr.io/lichtblick-suite/lichtblick[^ ]+' "$ROOT/compose.yaml")
BUILD=$(mktemp -d)
trap 'rm -rf "$BUILD"' EXIT

echo "==> Lichtblick from $IMAGE"
mkdir "$BUILD/www"
docker run --rm --entrypoint sh -v "$BUILD/www:/out" "$IMAGE" \
    -c "cd /src && tar cf - --exclude='*.map' . | tar xf - -C /out && chown -R $(id -u):$(id -g) /out"
python3 - "$BUILD/www/index.html" "$ROOT/monitoring/lichtblick/default-layout.json" <<'EOF'
import json, sys
page, layout = sys.argv[1], json.load(open(sys.argv[2]))
s = open(page).read()
placeholder = '/*LICHTBLICK_SUITE_DEFAULT_LAYOUT_PLACEHOLDER*/'
assert s.count(placeholder) == 1, 'Lichtblick changed its page: no layout placeholder'
open(page, 'w').write(s.replace(placeholder, json.dumps(layout)))
EOF
cp "$HERE/replay.py" "$HERE/matcher.py" "$HERE/start.sh" "$BUILD/"

echo "==> Copying to $PI:~/lichtblick-replay/"
ssh "$PI" 'mkdir -p ~/lichtblick-replay && rm -rf ~/lichtblick-replay/www'
tar czf - -C "$BUILD" www replay.py matcher.py start.sh | ssh "$PI" 'tar xzf - -C ~/lichtblick-replay'

echo "==> Restarting"
# The pattern starts at the python path, so it can't match this ssh command itself.
ssh "$PI" 'for p in $(pgrep -u "$USER" -f "^$HOME/blackbox-dashboard/venv/bin/python replay.py"); do kill $p; done
    sleep 1; ~/lichtblick-replay/start.sh
    (crontab -l 2>/dev/null | grep -v lichtblick-replay
     echo "@reboot $HOME/lichtblick-replay/start.sh"
     echo "*/5 * * * * $HOME/lichtblick-replay/start.sh") | crontab -'
sleep 3
HOST="${PI#*@}"
curl -sf -o /dev/null "http://$HOST:8081/replays" && echo "Up: http://$HOST:8081/replays" \
    || echo "Not answering yet: see ~/lichtblick-replay/replay.log on the Pi"
