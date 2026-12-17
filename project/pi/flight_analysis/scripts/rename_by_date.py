#!/usr/bin/env python3
"""Give Blackbox CSVs a dated name, using each file's modification time.

    python3 rename_by_date.py              # dry run in the current folder: shows what would change
    python3 rename_by_date.py --apply      # actually rename
    python3 rename_by_date.py /path --apply

Only files WITHOUT a date in their name are touched. Files from the same session keep their
.01/.02/... number and share the earliest timestamp of the group, e.g.
    testnew.01.csv, testnew.02.csv  ->  blackbox_log_2026-12-11_144512.01.csv, ...02.csv
"""
import re
import sys
from datetime import datetime
from pathlib import Path

DATED = re.compile(r"\d{4}-\d{2}-\d{2}[_ T]\d{6}")
SEQ = re.compile(r"^(?P<base>.*?)(?:\.(?P<seq>\d+))?\.csv$", re.I)

args = [a for a in sys.argv[1:] if not a.startswith("--")]
apply = "--apply" in sys.argv
folder = Path(args[0] if args else ".")

groups: dict[str, list[tuple[Path, str | None]]] = {}
for f in sorted(folder.glob("*.csv")):
    if DATED.search(f.name):
        continue
    m = SEQ.match(f.name)
    groups.setdefault(m["base"], []).append((f, m["seq"]))

if not groups:
    sys.exit("Nothing to rename: every CSV already has a date in its name.")
for base, files in groups.items():
    t = datetime.fromtimestamp(min(f.stat().st_mtime for f, _ in files)).strftime("%Y-%m-%d_%H%M%S")
    for f, seq in files:
        new = folder / f"blackbox_log_{t}.{seq or '01'}.csv"
        n = 2
        while new.exists():
            new = folder / f"blackbox_log_{t}.{seq or '01'}_{n}.csv"; n += 1
        print(f"{f.name:40s} -> {new.name}")
        if apply:
            f.rename(new)
print("\nRenamed." if apply else "\nDry run only. Add --apply to rename.")
