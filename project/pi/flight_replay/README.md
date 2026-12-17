# Flight replay

The **Replay flight** button on a Blackbox log's page (http://10.20.87.11:8080/log/<id>): it opens the live dashboard's layout in Lichtblick, replaying the ROS bag of that flight. It shows only when a bag flight is matched to the log; the log page asks `http://<pi>:8081/api/replay?log=<id>`. The service has no page of its own (`/` sends you to the dashboard).

- **Flights:** a bag covers a whole session; INAV writes one Blackbox log per arm. The bag is cut into its armed stretches (`/fc/status` armed) and each is matched to its Blackbox log by the spacing between arms on the FC's uptime clock, then fine-tuned on motor 1 (`matcher.py`, written for the dashboard on Dec 15).
- **Replay** opens Lichtblick 2 s before the arm. Lichtblick reads the bag from this service in parts (HTTP ranges), so nothing is downloaded first.
- **Re-matching:** new bags are matched within 30 s, and every bag again whenever a Blackbox log is added, so a log uploaded after its bag still gets matched. Results are cached in `flights.json`.

It only **reads** the dashboard (`flight_analysis/`): its database, read-only, and the files it stores. It never writes there, so the two can be updated separately.

| File | |
| --- | --- |
| `replay.py` | The web service (port 8081, `PORT=` to change): `/api/replay`, Lichtblick, bag files, background matching |
| `matcher.py` | Flight matching: a copy of the dashboard's `app/flights.py` with the two helpers it took from `app/bags.py` |
| `start.sh` | Starts it unless it already runs; the crontab calls it at boot and every 5 min |
| `deploy.sh` | Install or update from a laptop: builds Lichtblick's `www/` (pinned version, repo layout), copies, restarts |

On the Pi it lives in `~/lichtblick-replay/` and runs with the dashboard's Python (`~/blackbox-dashboard/venv`, which has `rosbags` and `numpy`): if that venv moves, update `start.sh`. Log: `~/lichtblick-replay/replay.log`.
