"""
How far the sweep's depth map is from the true one (Gazebo's depth camera).

Both are distances along the camera axis per pixel, in m. In the sweep's map nan
means "no answer": such pixels are left out of the error and counted in coverage
instead, so a sweep that answers little is not taken for one that answers well.

Plain NumPy, no ROS, so it can be tested on its own.
"""
from dataclasses import dataclass, field, fields
import math
from typing import Dict, Tuple

import numpy as np

# True distance bands (m) the error is also given for: an error at 6 m weighs 36
# times more in the RMSE than the same relative error at 1 m.
BANDS: Dict[str, Tuple[float, float]] = {
    'near': (0.0, 1.5), 'mid': (1.5, 4.0), 'far': (4.0, math.inf)}
REL_STEP, REL_BINS = 0.001, 2000   # |error| / true counted to 0.1 %, up to 200 %; more is 200 %


@dataclass
class Sums:
    """Running sums over pixels: add frames together, then read the metrics."""

    frames: int = 0
    pixels: int = 0              # all pixels of the frames
    answered: int = 0            # pixels the sweep gave a distance for
    in_range: int = 0            # pixels truly between nearest and farthest
    answered_in_range: int = 0
    compared: int = 0            # answered and with a true distance
    no_truth: int = 0            # answered where nothing is there (depth camera: inf)
    sq: float = 0.0              # sum of error squared
    abs_err: float = 0.0         # sum of |error|
    err: float = 0.0             # sum of error (sweep - true)
    band_n: Dict[str, int] = field(default_factory=lambda: dict.fromkeys(BANDS, 0))
    band_sq: Dict[str, float] = field(default_factory=lambda: dict.fromkeys(BANDS, 0.0))
    rel: np.ndarray = field(default_factory=lambda: np.zeros(REL_BINS + 1, np.int64),
                            repr=False)    # how many pixels had each |error| / true

    def __iadd__(self, other: 'Sums') -> 'Sums':
        for f in fields(self):
            mine, theirs = getattr(self, f.name), getattr(other, f.name)
            if isinstance(mine, dict):
                for k in mine:
                    mine[k] += theirs[k]
            else:
                setattr(self, f.name, mine + theirs)
        return self

    def row(self) -> Dict[str, float]:
        """Return the metrics; nan where there was nothing to measure."""
        def ratio(a: float, b: float) -> float:
            return a / b if b else math.nan
        out = {
            'frames': self.frames,
            'answered': ratio(self.answered, self.pixels),
            'coverage': ratio(self.answered_in_range, self.in_range),
            'compared_px': self.compared,
            'no_truth_px': self.no_truth,
            'rmse_m': math.sqrt(ratio(self.sq, self.compared)),
            'mae_m': ratio(self.abs_err, self.compared),
            'bias_m': ratio(self.err, self.compared),
            'rel_median': self._rel_median(),
        }
        for name in BANDS:
            out[f'rmse_{name}_m'] = math.sqrt(ratio(self.band_sq[name], self.band_n[name]))
            out[f'{name}_px'] = self.band_n[name]
        return out

    def _rel_median(self) -> float:
        if not self.compared:
            return math.nan
        i = int(np.searchsorted(np.cumsum(self.rel), self.compared / 2))
        return (i + 0.5) * REL_STEP


def shrink(true: np.ndarray, shape: Tuple[int, int]) -> np.ndarray:
    """
    Return the true depth at the sweep's size: the mean of each block of pixels.

    A block with anything out of the depth camera's range (inf) stays non-finite,
    so it is left out.
    """
    h, w = shape
    th, tw = true.shape
    if th % h or tw % w:
        raise ValueError(f'true depth {tw}x{th} is not a multiple of {w}x{h}')
    with np.errstate(invalid='ignore'):   # inf and -inf in one block: nan, left out too
        return true.reshape(h, th // h, w, tw // w).mean(axis=(1, 3))


def compare(est: np.ndarray, true: np.ndarray, nearest: float, farthest: float) -> Sums:
    """Return the sums of one frame: est is the sweep's map, true Gazebo's, both in m."""
    true = shrink(true.astype(np.float64), (est.shape[0], est.shape[1]))
    known = np.isfinite(true) & (true > 0)
    answered = np.isfinite(est)
    in_range = known & (true >= nearest) & (true <= farthest)
    both = answered & known
    t = true[both]
    e = est[both].astype(np.float64) - t
    s = Sums(frames=1, pixels=est.size, answered=int(answered.sum()),
             in_range=int(in_range.sum()), answered_in_range=int((answered & in_range).sum()),
             compared=int(both.sum()), no_truth=int((answered & ~known).sum()),
             sq=float((e * e).sum()), abs_err=float(np.abs(e).sum()),
             err=float(e.sum()))
    bins = np.minimum((np.abs(e) / t / REL_STEP).astype(np.int64), REL_BINS)
    s.rel = np.bincount(bins, minlength=REL_BINS + 1)
    for name, (lo, hi) in BANDS.items():
        inside = (t >= lo) & (t < hi)
        s.band_n[name] = int(inside.sum())
        s.band_sq[name] = float((e[inside] ** 2).sum())
    return s
