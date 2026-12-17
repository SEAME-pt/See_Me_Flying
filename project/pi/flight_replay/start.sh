#!/bin/bash
# Start the replay service (port 8081) unless it runs already. crontab: @reboot and every 5 min.
cd "$(dirname "$0")"
pgrep -u "$USER" -f "^$HOME/blackbox-dashboard/venv/bin/python replay.py" >/dev/null && exit 0
nohup "$HOME/blackbox-dashboard/venv/bin/python" replay.py >> replay.log 2>&1 < /dev/null &
