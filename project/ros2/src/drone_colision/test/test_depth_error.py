"""depth_error: the sweep's depth map against the true one."""
import math

from drone_colision.depth_error import compare, shrink, Sums
import numpy as np
import pytest


def test_shrink_averages_blocks_and_keeps_out_of_range_out():
    true = np.array([[1.0, 3.0, 2.0, 2.0],
                     [1.0, 3.0, 2.0, np.inf]])
    small = shrink(true, (1, 2))
    assert small[0, 0] == 2.0 and not np.isfinite(small[0, 1])


def test_shrink_refuses_sizes_that_do_not_line_up():
    with pytest.raises(ValueError):
        shrink(np.ones((480, 640)), (240, 300))


def test_errors_only_where_the_sweep_answered():
    true = np.full((4, 4), 2.0)
    est = np.full((2, 2), np.nan)
    est[0, 0], est[0, 1], est[1, 0] = 2.2, 1.9, 2.0      # errors +0.2, -0.1 and 0
    row = compare(est, true, 0.35, 8.0).row()
    assert row['compared_px'] == 3
    assert row['rmse_m'] == pytest.approx(math.sqrt((0.04 + 0.01) / 3))
    assert row['mae_m'] == pytest.approx(0.1)
    assert row['bias_m'] == pytest.approx(0.1 / 3)
    assert row['answered'] == 0.75 and row['coverage'] == 0.75
    assert row['mid_px'] == 3 and row['near_px'] == 0 and math.isnan(row['rmse_near_m'])
    assert row['rel_median'] == pytest.approx(0.05, abs=0.001)     # of 0.1, 0.05 and 0


def test_coverage_counts_only_pixels_the_sweep_could_answer():
    true = np.array([[1.0, 20.0, np.inf, 0.1]]).repeat(2, 0).repeat(2, 1)
    est = np.array([[1.0, np.nan, np.nan, np.nan]])
    row = compare(est, true, 0.35, 8.0).row()
    assert row['coverage'] == 1.0                        # only the 1 m pixel was in range
    assert row['answered'] == 0.25 and row['no_truth_px'] == 0


def test_answers_where_nothing_is_there_are_counted_not_scored():
    true = np.array([[2.0, np.inf]]).repeat(2, 0).repeat(2, 1)
    row = compare(np.array([[2.0, 5.0]]), true, 0.35, 8.0).row()
    assert row['no_truth_px'] == 1 and row['compared_px'] == 1 and row['rmse_m'] == 0.0


def test_no_answer_at_all_is_zero_coverage_and_no_error():
    row = compare(np.full((2, 2), np.nan), np.full((4, 4), 2.0), 0.35, 8.0).row()
    assert row['coverage'] == 0.0 and row['compared_px'] == 0 and math.isnan(row['rmse_m'])


def test_flight_totals_weigh_every_pixel_the_same():
    true = np.full((4, 4), 2.0)
    one = np.full((2, 2), np.nan)
    one[0, 0] = 3.0                                      # one pixel, 1 m off
    four = np.full((2, 2), 2.0)                          # four pixels, exact
    total = Sums()
    total += compare(one, true, 0.35, 8.0)
    total += compare(four, true, 0.35, 8.0)
    row = total.row()
    assert row['frames'] == 2 and row['compared_px'] == 5
    assert row['rmse_m'] == pytest.approx(math.sqrt(1 / 5))
    assert row['coverage'] == pytest.approx(5 / 8)
