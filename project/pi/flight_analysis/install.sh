#!/usr/bin/env bash
# Install the Blackbox dashboard on a Raspberry Pi (Raspberry Pi OS / Debian / Ubuntu).
# Run from inside this folder:   ./install.sh          (default port 8080)
#                                PORT=8090 ./install.sh
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
PORT="${PORT:-8080}"
USER_NAME="$(id -un)"

echo "==> Installing system packages (python3-venv, compiler for the Blackbox decoder)"
sudo apt-get update -qq
sudo apt-get install -y -qq python3-venv python3-pip build-essential git

echo "==> Creating virtual environment and installing Python packages"
python3 -m venv "$DIR/venv"
"$DIR/venv/bin/pip" install --upgrade pip -q
"$DIR/venv/bin/pip" install -r "$DIR/requirements.txt" -q
mkdir -p "$DIR/data"

echo "==> Building the Blackbox decoder (INAV blackbox-tools)"
if [ -x "$DIR/tools/blackbox-tools/obj/blackbox_decode" ]; then
  echo "    already built"
else
  mkdir -p "$DIR/tools"
  if [ ! -d "$DIR/tools/blackbox-tools" ]; then
    git clone --depth 1 https://github.com/iNavFlight/blackbox-tools.git "$DIR/tools/blackbox-tools" || true
  fi
  if [ -d "$DIR/tools/blackbox-tools" ] && make -C "$DIR/tools/blackbox-tools" obj/blackbox_decode -j"$(nproc)" >/tmp/bbx-decoder-build.log 2>&1; then
    echo "    built: $DIR/tools/blackbox-tools/obj/blackbox_decode"
  else
    echo "    WARNING: could not build the decoder (see /tmp/bbx-decoder-build.log)."
    echo "    The dashboard still works with .csv uploads; raw .TXT uploads will be rejected until it's built."
  fi
fi

echo "==> Installing systemd service (starts at boot, restarts if it crashes)"
sed -e "s|__USER__|$USER_NAME|g" -e "s|__DIR__|$DIR|g" -e "s|__PORT__|$PORT|g" \
  "$DIR/blackbox-dashboard.service" | sudo tee /etc/systemd/system/blackbox-dashboard.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable blackbox-dashboard
sudo systemctl restart blackbox-dashboard   # pick up new code on re-install
sleep 2
sleep 2
sudo systemctl --no-pager --lines=5 status blackbox-dashboard || true

IP="$(hostname -I | awk '{print $1}')"
echo
echo "Done. Open  http://$IP:$PORT  (or http://$(hostname).local:$PORT) from any laptop on the same network."
