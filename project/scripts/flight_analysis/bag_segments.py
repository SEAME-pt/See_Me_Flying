#!/usr/bin/env python3
"""
Split bag_extract.py CSVs into stretches (gaps over 5 s, arm/disarm changes) and summarise
each: duration, sample rate, armed and ALTHOLD rows, throttle range, highest valid range.

    python3 project/scripts/flight_analysis/bag_segments.py <bag>.csv [...]
"""
import csv, datetime, sys

for f in sys.argv[1:]:
    rows = list(csv.DictReader(open(f)))
    print('=====', f.split('/')[-1], len(rows), 'rows')
    t0 = float(rows[0]['t'])

    def flush(seg):
        a, b = float(seg[0]['t']), float(seg[-1]['t'])
        arm = sum(r['armed'] == '1' for r in seg)
        ah = sum(r['althold'] == '1' for r in seg)
        thr = [int(r['thr']) for r in seg if r['thr']]
        rng = max((float(r['range']) for r in seg if r['range'] not in ('', 'none', '<2cm')), default='-')
        print(f"  t={a-t0:6.1f}-{b-t0:6.1f} {datetime.datetime.fromtimestamp(a):%H:%M:%S} "
              f"({b-a:6.1f}s, {len(seg)/max(b-a, 1e-3):4.1f} Hz)  armed {arm}  althold {ah}  "
              f"thr {min(thr) if thr else '-'}-{max(thr) if thr else '-'}  maxrange {rng}")

    seg = [rows[0]]
    for r in rows[1:]:
        if float(r['t']) - float(seg[-1]['t']) > 5 or r['armed'] != seg[-1]['armed']:
            flush(seg)
            seg = []
        seg.append(r)
    flush(seg)
