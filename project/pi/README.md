# What runs on the Raspberry Pi

The team's Pi (`seemeflying@10.20.87.11`, on the lab network) hosts two web services for looking at flights after the fact. Neither runs ROS. This folder is a copy of their code, so it is versioned and can be reinstalled; the Pi is where they run.

| Folder | What | Where | Started by |
| --- | --- | --- | --- |
| [`flight_analysis/`](flight_analysis/) | The Blackbox dashboard (by mloureir): upload Blackbox logs and ROS bags, plots, flight health, INAV configs | http://10.20.87.11:8080 | systemd (`blackbox-dashboard.service`) |
| [`flight_replay/`](flight_replay/) | The **Replay flight** button on a log page: bags cut into flights, each matched to its Blackbox log, replayed in Lichtblick | port 8081 (no page of its own) | the `seemeflying` crontab |

`make drone` records a bag of every session and uploads it to the dashboard (`project/scripts/upload_bags.sh`); the replay service picks it up from there.

`flight_analysis/app/flights.py` (matching a bag's flights to Blackbox logs) is no longer called by the dashboard since its Dec 17 version, which links a bag to the nearest log in time only. `flight_replay/` does the per-flight matching with its own copy.

## Keeping this folder and the Pi in step

The code on the Pi was edited there directly before this folder existed. From now on:

- **Change it here, then deploy.** `flight_analysis`: copy the files to `~/blackbox-dashboard/` and restart (see its README). `flight_replay`: `bash project/pi/flight_replay/deploy.sh`.
- **Never copy `data/` or `venv/`** here: `data/` holds the uploaded logs and bags (GBs) and the database; `venv/` is made by `install.sh`.
- **Restarting the dashboard:** `systemctl restart` hangs on its open live streams. Use `kill -KILL $(systemctl show -p MainPID --value blackbox-dashboard)`; systemd starts it again.
- **Back up before deploying** over a running version: `tar czf ~/blackbox-dashboard-backup-$(date +%F).tgz -C ~ --exclude=blackbox-dashboard/data --exclude=blackbox-dashboard/venv blackbox-dashboard`.
