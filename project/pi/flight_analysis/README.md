# See_Me_Flying · Blackbox dashboard

A small web app that runs on the Raspberry Pi. It stores every decoded INAV Blackbox log in one place
and shows the team graphs of the results.

- **Overview** (`/`): charts that compare every log over time (vibration, INAV height error vs the
  rangefinder, bench drift, accelerometer Z, wobble, max height, failsafe timing). Click a bar to open that log.
- **All logs** (`/logs`): every log, grouped by day and **ordered oldest to newest**. You can search, filter by type and flip the order.
- **Latest** (`/latest`): the most recently uploaded log. It switches to the next upload by itself.
- **Log page** (`/log/<id>`): summary numbers, flight-mode changes, synced charts (height, vertical
  speed, throttle and motors, sticks, attitude, vibration, accelerometer, battery) with ALTHOLD, override
  and FAILSAFE shaded, editable notes, tags, type and date, a raw data table (paged, with selectable columns) and a CSV download.
- **Upload** (`/upload`): drag and drop one or more decoded `.csv` files.

Every open page updates **live** when someone uploads, edits or deletes a log (Server-Sent Events). The
green "live" dot in the header shows the connection.

## Pipeline

```
test flight → pull the Blackbox log on a laptop (MSC / configurator) → decode to .csv
            → upload (web page or curl) → the Pi stores it and processes it → every dashboard updates
```


## Uploading raw logs (built-in decoder)

You can drop the raw Blackbox log straight off the flight controller (`.TXT` / `.BBL`, copied in MSC mode).
The Pi runs INAV's `blackbox_decode`, adds **every flight inside the file** as its own entry
(`<name>.01.csv`, `<name>.02.csv`, …), and keeps the original so you can download it again from the log page
(button: *Download raw log*, which opens in Blackbox Explorer).

- `install.sh` builds the decoder into `tools/blackbox-tools/obj/blackbox_decode` (it needs `build-essential` and `git`, which it installs).
  If the build fails, the dashboard still runs and accepts `.csv`; the upload page shows a warning.
- Use a different decoder binary with `BBX_DECODER=/path/to/blackbox_decode` in the service file.
- `GET /api/status` reports whether the decoder was found.
- Files mangled by a text conversion (full of `\uFFFD` characters) are rejected with a message saying so.
  Copy them again off the FC in MSC mode.
- Uploading the same raw file twice gives "already uploaded" for each flight, never duplicates.
- Deleting every flight that came from one raw file also deletes the stored raw file.

## Install on the Pi

Copy this folder to the Pi (e.g. `~/blackbox-dashboard`), then:

```bash
cd ~/blackbox-dashboard
./install.sh              # or: PORT=8090 ./install.sh
```

This creates a Python virtual environment, installs the requirements and sets up a **systemd service**
that starts at boot and restarts if it crashes. Then open `http://<pi-ip>:8080` from any laptop on the same network.

Useful commands:

```bash
sudo systemctl status blackbox-dashboard      # is it running?
sudo journalctl -u blackbox-dashboard -f      # live server log
sudo systemctl restart blackbox-dashboard     # after updating the code
```

## Uploading from a laptop terminal

```bash
./scripts/upload.sh <pi-ip> blackbox_log_2026-12-14_140158.*.csv
NOTES="auto ALTHOLD test" TAGS="althold" ./scripts/upload.sh <pi-ip> *.csv
# or plain curl:
for f in *.csv; do curl -s -F "files=@$f" -F "file_times=[\"$(date -r "$f" +%Y-%m-%dT%H:%M:%S)\"]" -F "uploaded_by=$USER" http://<pi-ip>:8080/api/upload; echo; done
```

## Importing logs you already have

```bash
venv/bin/python scripts/import_folder.py /path/to/old/csvs --notes "imported"
```

Duplicates (the same file content) are skipped, so running it twice is safe.

## How dates and ordering work

INAV doesn't store the real flight time, so the test date is chosen in this order:

1. A date typed in the upload form (or set later on the log page)
2. The date in the file name: `blackbox_log_YYYY-MM-DD_HHMMSS.NN.csv` (`.NN` = order within the session)
3. The file's own modification time (sent automatically by the upload page, `scripts/upload.sh` and `import_folder.py`)

If a log was uploaded earlier without any date, uploading the same file again with a timestamp fills the date in
(the result says `date_fixed`).

To give renamed files a proper name on the laptop, based on their timestamps:

```bash
python3 scripts/rename_by_date.py            # dry run: shows what would change
python3 scripts/rename_by_date.py --apply    # rename
```

Files from one session (`testnew.01.csv`, `testnew.02.csv`) keep their numbers and share one timestamp.

## Where things are stored

`data/` (or `$BBX_DATA_DIR`):

- `data/logs/YYYY-MM-DD/<id>_<name>.csv`: the original CSVs, exactly as uploaded
- `data/cache/<id>.json`: the pre-computed chart data
- `data/dashboard.sqlite`: the list of logs, notes, tags and metrics

To back everything up, copy the `data/` folder.

## What the numbers mean

| Metric | How it's computed |
|---|---|
| Type | **Flight** = above 25 cm with motors above idle · **Hand** = lifted but motors near idle · **Bench** = never airborne, ≥ 10 s · **Short** = short arm/disarm. Editable on the log page. |
| Vibration (air) | Median `accVib` while the rangefinder reads above 25 cm |
| Height error | Median abs(`navPos[2]` − `surfaceRaw`) while the rangefinder reads 15–500 cm. "During ALTHOLD" is the same, but only from 0.5 s after ALTHOLD switched on. |
| Fake climb after 25 s | Bench logs only: `navPos[2]` 25 s after arming (should be 0) |
| Accel Z armed | Mean `accSmooth[2]` / 2048 after the first 2 s |
| Wobble | Standard deviation of `gyroADC[0/1]` while airborne, plus the strongest frequency |
| Failsafe → end | Seconds from FAILSAFE starting to the end of the log (= disarm) |

## Notes

- Raw `.TXT`/`.BBL` logs and decoded `.csv` files are accepted (up to 200 MB each). Decode raw `.TXT`/`.BBL` files on the laptop first.
- There is no login. Anyone on the network can upload, edit or delete, so keep it on the team/lab network.
- Chart.js is bundled in `app/static/vendor`, so the dashboard works without internet access.

## Config tab (diff all history)

`/config` keeps every INAV `diff all` the team uploads. Paste the CLI output or pick the saved `.txt`.
- Each version records who uploaded it, a note, and "on the drone since" (defaults to the upload time).
- **Changes** compares a version with the one before it, or any other, setting by setting (`set …`, `logic N`, `aux N`, features, per-profile settings).
- **Full config** has search, plus Download/Copy, for restoring a version through the CLI (paste, then `save`).
- Uploading a config identical to the current one saves nothing.
- Each log page links to the config that was on the drone at that flight's time.
- API: `GET /api/configs`, `GET /api/configs/{id|latest}?against=<id>`, `POST /api/configs` (form: `text` or `file`, `uploaded_by`, `note`, `taken_at`), `GET /api/configs/at?t=<iso>`.

## ROS 2 bags

Upload `.mcap` bags (the file inside the bag folder; `metadata.yaml` isn't needed) on the Upload page, next to Blackbox logs.
They are read with the pure-Python `rosbags` library, so the Pi needs no ROS. Message definitions come from the bag itself,
so custom message types work. Bags up to 4 GB are accepted.

- **ROS bags** tab: every bag, its length, topic count and linked Blackbox log.
- **Bag page**: topics with types, message counts and rates. Pick any numeric fields to plot (plots are remembered per browser).
  Arrays longer than 16 values (images, point clouds, covariances) are skipped.
- **Compare with a Blackbox log**: a bag is linked automatically to the Blackbox log closest in time (within 15 min).
  Choose a Blackbox column and a bag field that measure the same thing; **Auto-align** finds the time offset by
  cross-correlation (`scale` converts units, e.g. 100 for m → cm). **Save link** stores the offset for everyone.
- Each log page links to the bags recorded during it.
- API: `GET /api/bags`, `GET /api/bags/{id}`, `GET /api/bags/{id}/topic?name=/topic`,
  `GET /api/bags/{id}/align?log=&col=&topic=&field=&scale=`, `PATCH`/`DELETE /api/bags/{id}`, `GET /api/logs/{id}/column?name=`.

## ALTHOLD health panel

Each log page with ALTHOLD in it shows an **ALTHOLD health** card (computed from the CSV the first time the page
opens, then cached; works for logs uploaded before this feature too). Checked from 0.5 s after ALTHOLD engages:

- **Engaged in the air**: rangefinder height when ALTHOLD came on (under 25 cm = ground cushion).
- **Height estimate follows the rangefinder**: median |navPos[2] − surfaceRaw|.
- **Speed estimate unbiased**: navVel[2] minus the vertical speed derived from the rangefinder. A bias of a few cm/s
  makes ALTHOLD settle away from its target.
- **SURFACE following**: navFlags bit 3 (set while SURFACE follows the rangefinder), plus altitude-trusted (bit 0).
- **Vibration**: accVib in the air and the accelerometer's extra g.
- **Height held**: median, range and spread against the target; flags holds stuck under 8 cm.

Two charts: rangefinder vs estimate vs target, and real vs estimated vertical speed. Thresholds are in `app/health.py`;
bump `HEALTH_VERSION` in `app/main.py` after changing them so cached results are recomputed.

## Log types (how a log is classified)

| Type | Rule |
|---|---|
| Flight | Props on and motors driving (average > 1180) for at least 0.4 s. Includes hovers in the ground cushion (2-10 cm), shown as "low, ~N cm". |
| Hand test | Rangefinder above 25 cm for 0.3 s without a props-on flight (carried, held, props-off tests). |
| Bench | Props-off motor runs on the table, or a long arm (10 s+) that never left the floor. |
| Short arm | Brief arm where nothing happened. |

"Props on" is detected from vibration: with the motors driving, accVib is about 2,000+ with props and 600-900 without.
When the rules change, `ANALYSIS_VERSION` in `app/ingest.py` is bumped and stored logs are re-checked once at startup.
A type set by hand on the log page is never overwritten.
