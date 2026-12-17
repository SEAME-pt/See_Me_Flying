#!/usr/bin/env bash
# Upload Blackbox logs to the dashboard from a laptop: raw .TXT/.BBL (decoded on the Pi) or decoded .csv.
#   ./upload.sh 10.20.87.11 LOG00001.TXT
#   ./upload.sh 10.20.87.11 file1.csv [file2.csv ...]
#   NOTES="auto althold test" TAGS="althold" ./upload.sh 10.20.87.11 *.csv
# Files without a date in their name get their modification time as the test date.
set -euo pipefail
HOST="$1"; shift
[ $# -gt 0 ] || { echo "usage: $0 <pi-host> file.TXT|file.csv [...]"; exit 1; }
for f in "$@"; do
  t="$(date -r "$f" +%Y-%m-%dT%H:%M:%S)"
  curl -sS --fail -F "files=@$f" -F "file_times=[\"$t\"]" -F "uploaded_by=${USER:-laptop}" \
    -F "notes=${NOTES:-}" -F "tags=${TAGS:-}" "http://${HOST}:${PORT:-8080}/api/upload"
  echo
done
