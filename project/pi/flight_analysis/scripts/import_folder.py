#!/usr/bin/env python3
"""Import every decoded Blackbox CSV in a folder (and its sub-folders) into the dashboard.

Usage:  venv/bin/python scripts/import_folder.py /path/to/csvs [--notes "..."] [--tags "..."]
The original files are left untouched; duplicates are skipped. If the dashboard is running,
refresh the page afterwards (bulk imports don't push live updates).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.main import ingest_path  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("folder")
ap.add_argument("--notes", default="")
ap.add_argument("--tags", default="")
a = ap.parse_args()

files = sorted(Path(a.folder).rglob("*.csv"))
if not files:
    sys.exit(f"No .csv files in {a.folder}")
counts = {}
for f in files:
    r = ingest_path(str(f), a.notes, a.tags)
    counts[r["status"]] = counts.get(r["status"], 0) + 1
    print(f"{r['status']:>9}  {f.name}" + (f"  ({r['error']})" if r.get("error") else ""))
print("\n" + ", ".join(f"{v} {k}" for k, v in counts.items()))
