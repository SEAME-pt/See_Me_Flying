#!/usr/bin/env python3
"""
Print a bag_extract.py CSV between two times (seconds from the first row): arm state,
ALTHOLD, throttle stick, motors, range, attitude, current, and channels 5..12.

    python3 project/scripts/flight_analysis/bag_timeline.py <bag>.csv 55 64
"""
import csv, sys

rows = list(csv.DictReader(open(sys.argv[1])))
t0 = float(rows[0]['t'])
a, b = float(sys.argv[2]), float(sys.argv[3])
cols = ['armed', 'althold', 'age', 'thr', 'm0', 'm1', 'm2', 'm3', 'range', 'z', 'roll', 'pitch', 'v', 'a']
print('      t  ' + ' '.join(c[:6].rjust(6) for c in cols) + '  ch5..ch12')
for r in rows:
    t = float(r['t']) - t0
    if a <= t <= b:
        print(f'{t:7.2f} ' + ' '.join(r[c].rjust(6) for c in cols) + '  ' + r['aux'])
