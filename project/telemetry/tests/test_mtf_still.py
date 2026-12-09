"""mtf_still.py: the MTF-02P at rest. No drone needed."""
import csv
import json
import math
import sys

import msp_bench as b
import mtf_still as m
import pytest

from test_msp_bench import fake_fc  # noqa: F401  (the fixture)


def test_rangefinder_noise_bias_and_new_readings():
    codes = [100, 100, 101, 99, 100, 102, -1, 100]
    s = m.still_stats(codes, [], height_cm=98.0)
    assert s['rf_readings'] == 8 and s['rf_valid_pct'] == pytest.approx(87.5)
    assert s['rf_median_cm'] == 100
    assert s['rf_bias_cm'] == pytest.approx(2.0)
    assert s['rf_new_readings'] == 6           # the repeated 100 counts once
    assert s['rf_noise_cm'] == pytest.approx(0.881, abs=0.001)   # population std of the 7 distances


def test_no_distance_at_all():
    s = m.still_stats([-1, -1, 0], [])
    assert s['rf_valid_pct'] == 0 and 'rf_noise_cm' not in s


def test_flow_all_zero_only_bounds_the_noise():
    s = m.still_stats([], [(180, 0, 0)] * 50)
    assert s['flow_x_std_dps'] == 0 and s['flow_x_nonzero_pct'] == 0
    assert 'flow_noise_rad_s' not in s
    assert s['flow_noise_below_rad_s'] == pytest.approx(0.5 * math.pi / 180, abs=1e-4)


def test_flow_spread_in_rad_s():
    s = m.still_stats([], [(180, 1, 0), (180, -1, 0)] * 10)
    assert s['flow_x_std_dps'] == pytest.approx(1.0)
    assert s['flow_noise_rad_s'] == pytest.approx(math.pi / 180, abs=1e-4)


def test_uncertainty_shrinks_with_readings():
    assert m.rel_uncertainty(51) == pytest.approx(0.1)
    assert m.rel_uncertainty(201) == pytest.approx(0.05)


def test_needs_height_and_surface():
    with pytest.raises(SystemExit):
        m.parse_args(['--surface', 'carpet'])


def test_run_against_the_fake_fc_is_kept_and_summarised(fake_fc, tmp_path, monkeypatch, capsys):  # noqa: F811
    sys.path.insert(0, str(b.SCRIPTS_DIR))
    import logbook
    monkeypatch.setattr(logbook, 'LOGS', str(tmp_path))
    code = m.main(['--tcp', f'127.0.0.1:{fake_fc}', '--height-cm', '120', '--surface', 'carpet',
                   '--seconds', '4', '--connect-wait', '2', '--note', 'pytest, fake FC'])
    assert code == 0
    (run,) = (tmp_path / 'measurements' / 'mtf_still').glob('20*')
    assert {'meta.json', 'samples.csv', 'values.json'} <= {p.name for p in run.iterdir()}
    meta = json.loads((run / 'meta.json').read_text())
    assert meta['height_cm'] == 120 and meta['surface'] == 'carpet'
    values = json.loads((run / 'values.json').read_text())
    assert values['rf_readings'] > 5 and values['flow_readings'] > 5
    assert 'rf_bias_cm' in values                 # the fake FC: no distance for 3 s, then 85-145 cm
    history = tmp_path / 'measurements' / 'mtf_still' / 'history.csv'
    with open(history, newline='') as f:
        (row,) = list(csv.DictReader(f))
    assert row['surface'] == 'carpet' and row['note'] == 'pytest, fake FC'
    assert m.summary(str(history)) == 0
    assert 'carpet' in capsys.readouterr().out
    
