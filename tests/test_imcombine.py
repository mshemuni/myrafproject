"""IRAF combine port: the vectorised code against literal (loop by loop) ports of IRAF's routines."""

from __future__ import annotations

import logging

import numpy as np
import numpy.typing as npt
import pytest

from myraflib import _imcombine

F32 = np.float32


# ----- literal ports, as IRAF writes them -------------------------------------------------


def _ref_mode(a: npt.NDArray[np.float32], integer: bool = False) -> np.float32:
    """``ic_mode``, loop for loop (1-based indices)."""
    n = len(a)
    if n < 10:
        return F32(a[n // 2 - 1])
    i = int(F32(1) + F32(n) * F32(0.2) / F32(2))
    j = int(F32(1) + F32(n) * F32(1.8) / F32(2))
    z1, z2 = F32(a[i - 1]), F32(a[j - 1])
    if _imcombine._fp_equal(z1, z2):
        return z1
    zstep, zbin = F32(0.01) * (z2 - z1), F32(0.1) * (z2 - z1)
    if integer:
        zstep, zbin = max(F32(1), zstep), max(F32(1), zbin)
    z1 = z1 - zstep
    k, nmax, mode = i, 0, z1
    while True:
        z1 = z1 + zstep
        z2 = z1 + zbin
        while i < j and a[i - 1] < z1:
            i += 1
        while k < j and a[k - 1] < z2:
            k += 1
        if k - i > nmax:
            nmax, mode = k - i, F32(a[(i + k) // 2 - 1])
        if k >= j:
            return mode


def _ref_minmax(values: list[float], nlow: int, nhigh: int, nimages: int) -> list[float]:
    """``ic_mm`` for one pixel: the kept values, in the order IRAF leaves them."""
    d = [F32(v) for v in values]
    n1 = len(d)
    flow = F32(nlow) / F32(nimages) if nlow >= 1 else F32(nlow)
    fhigh = F32(nhigh) / F32(nimages) if nhigh >= 1 else F32(nhigh)
    lo, hi = int(flow * F32(n1) + F32(0.001)), int(fhigh * F32(n1) + F32(0.001))
    pairs = min(lo, hi)
    lo, hi = lo - pairs, hi - pairs
    for _ in range(pairs):
        d1 = d[0]
        dmax = dmin = d1
        jmax = jmin = 1
        d2 = d1
        for jj in range(2, n1 + 1):
            d2 = d1
            d1 = d[jj - 1]
            if d1 > dmax:
                dmax, jmax = d1, jj
            elif d1 < dmin:
                dmin, jmin = d1, jj
        j = n1 - 1
        if jmax < j:
            d[jmax - 1] = d2 if jmin != j else d1
        if jmin < j:
            d[jmin - 1] = d1 if jmax != n1 else d2
        n1 -= 2
    for count, better in ((lo, lambda x, y: x < y), (hi, lambda x, y: x > y)):
        for _ in range(count):
            d1 = d[0]
            best, jbest = d1, 1
            for jj in range(2, n1 + 1):
                d1 = d[jj - 1]
                if better(d1, best):
                    best, jbest = d1, jj
            if jbest < n1:
                d[jbest - 1] = d1
            n1 -= 1
    return d[:n1]


def _as_they_are(count: int) -> _imcombine.Levels:
    """Return the levels of images that nothing brings to another one."""
    return _imcombine.normalise(np.ones(count))


def _ref_avsigclip(cube: npt.NDArray[np.float32], levels: _imcombine.Levels, nkeep: int, lsigma: float,
                   hsigma: float, blank: float) -> npt.NDArray[np.float32]:
    """``ic_mavsigclip`` + ``ic_average`` line by line: pass 1 written out, pass 2 by ``avsigclip_line``."""
    nimages, height, width = cube.shape
    out = np.zeros((height, width), np.float32)
    for row in range(height):
        values = cube[:, row, :]
        ids = np.argsort(values, axis=0, kind="stable")
        d = np.take_along_axis(values, ids, axis=0)
        n = np.full(width, nimages, np.int64)
        s, n2 = F32(0), 0
        for col in range(width):
            middle = nimages // 2
            med = F32(d[middle, col]) if nimages % 2 else F32((d[middle - 1, col] + d[middle, col]) / F32(2))
            for j in range(nimages):
                image = ids[j, col]
                level = (med + levels.zeros[image]) / levels.scales[image] if levels.in_sigma else med
                s = F32(s + (d[j, col] - med) ** 2 / max(F32(1), F32(level)))
            n2 += nimages
        nl, n1 = np.ones(width, np.int64), n.copy()
        if n2 > 1:
            s = F32(np.sqrt(s / F32(n2 - 1)))
            nl, n1, _ = _imcombine.avsigclip_line(d, ids, n, levels, float(s), nkeep, lsigma, hsigma, blank)
        for col in range(width):
            kept = list(d[:, col])
            if n1[col] > 0 and nl[col] > 1:
                j = max(nl[col], n1[col] + 1)
                for place in range(1, min(n1[col], nl[col] - 1) + 1):
                    kept[place - 1] = kept[j - 1]
                    j += 1
            total = F32(0)
            for value in kept[:n1[col]]:
                total = F32(total + value)
            out[row, col] = total / F32(n1[col]) if n1[col] else F32(blank)
    return out


# ----- statistics and scaling ------------------------------------------------------------


def test_sample_steps_until_under_ten_thousand() -> None:
    assert len(_imcombine.sample(np.ones((50, 60)))) == 3000
    assert len(_imcombine.sample(np.ones((200, 200)))) == 67 * 67  # step 2 gives exactly 10,000
    assert len(_imcombine.sample(np.ones((2000, 2000)))) == 200 * 200  # steps stop at 10
    data = np.arange(12.0).reshape(3, 4)
    mask = data > 5
    assert _imcombine.sample(data, mask).tolist() == [0, 1, 2, 3, 4, 5]
    nothing = _imcombine.sample(data, np.ones_like(mask))
    for kind in ("mode", "median", "mean"):
        with pytest.raises(ValueError, match="no unmasked pixels"):
            _imcombine.statistic(nothing, kind)


def test_mean_is_summed_in_the_order_of_the_image() -> None:
    """In single precision the order matters; IRAF sorts only for the median and the mode (issue #164)."""
    data = np.random.default_rng(4).normal(1000, 300, (60, 70)).astype(np.float32)
    data[0, 0] = 1e7
    values = _imcombine.sample(data)
    assert np.array_equal(values, data.ravel())
    total = F32(0)
    for value in data.ravel():
        total = F32(total + value)
    assert _imcombine.statistic(values, "mean") == total / F32(data.size)
    assert _imcombine.statistic(values, "mean") != _imcombine.statistic(np.sort(values), "mean")
    for kind in ("median", "mode"):
        assert _imcombine.statistic(values, kind) == _imcombine.statistic(np.sort(values), kind)


def test_mode_matches_literal_port() -> None:
    rng = np.random.default_rng(1)
    for size in (5, 12, 100, 3000):
        for values in (rng.normal(100, 10, size), rng.poisson(30, size), rng.exponential(5, size)):
            a = np.sort(values.astype(np.float32))
            assert _imcombine.mode(a) == _ref_mode(a)
            assert _imcombine.mode(a, integer=True) == _ref_mode(a, integer=True)


def test_mode_simple_cases() -> None:
    assert _imcombine.mode(np.array([1, 2, 3, 4], np.float32)) == 2  # fewer than 10: a[n/2]
    assert _imcombine.mode(np.full(20, 7, np.float32)) == 7  # no range
    peaked = np.sort(np.concatenate([np.full(50, 10.0), np.linspace(0, 100, 50)]).astype(np.float32))
    assert _imcombine.mode(peaked) == 10


def test_statistic() -> None:
    data = np.arange(1, 13, dtype=np.uint16).reshape(3, 4)
    assert _imcombine.statistic(_imcombine.sample(data), "median") == 6  # the lower middle value
    assert _imcombine.statistic(_imcombine.sample(data), "mean") == F32(6.5)
    assert _imcombine.statistic(_imcombine.sample(data), "mode") == _ref_mode(np.arange(1, 13, dtype=np.float32))
    with pytest.raises(ValueError):
        _imcombine.statistic(_imcombine.sample(data), "average")


def test_normalise(caplog: pytest.LogCaptureFixture) -> None:
    scales, zeros, _, used, in_sigma = _imcombine.normalise([10, 20, 30])
    assert np.allclose(scales, [0.5, 1, 1.5]) and not zeros.any() and used and in_sigma
    used, in_sigma = _imcombine.normalise([100, 105])[3:]
    assert used and not in_sigma  # within 10% of 1
    assert _imcombine.normalise([5, 5])[3:] == (False, False)
    with caplog.at_level(logging.WARNING):
        scales, _, _, used, _ = _imcombine.normalise([0, 10])
    assert np.all(scales == 1) and not used and "ignoring scaling" in caplog.text


def test_normalise_with_a_constant() -> None:
    scales, zeros, middle, used, in_sigma = _imcombine.normalise(np.ones(3), [174, 186, 198])
    assert scales.tolist() == [1, 1, 1] and zeros.tolist() == [-12, 0, 12] and middle == 186  # all get the mean
    assert used and not in_sigma  # as in IRAF, which looks at the offsets only when there are scales
    scales, zeros, _, _, in_sigma = _imcombine.normalise([95, 105], [100, 200])
    assert np.allclose(scales, [0.95, 1.05]) and np.allclose(zeros, [-42.606, 42.606], atol=1e-3)
    assert in_sigma  # the scales are within 10%, but not the offsets
    assert not _imcombine.normalise([95, 105], [190, 205]).in_sigma
    _, zeros, middle, used, _ = _imcombine.normalise(np.ones(7), np.full(7, 0.1))
    assert not zeros.any() and not used  # equal levels, of which the mean in float32 is another number
    assert middle == np.float32(0.1)


def test_an_image_without_a_level_changes_nothing_for_the_others() -> None:
    _, zeros, middle, used, _ = _imcombine.normalise(np.ones(3), [174, np.nan, 198])
    assert zeros.tolist() == [-12, 0, 12] and middle == 186 and used
    _, zeros, middle, used, _ = _imcombine.normalise(np.ones(2), [np.nan, np.nan])
    assert zeros.tolist() == [0, 0] and middle == 0 and not used


def test_mean_exposure() -> None:
    scales = _imcombine.normalise([1.0, 2.0, 3.0])[0]
    assert _imcombine.mean_exposure([1.0, 2.0, 3.0], scales) == pytest.approx(2.0)
    assert _imcombine.mean_exposure([10.0, 20.0], np.ones(2, np.float32)) == 15.0


def test_is_short() -> None:
    assert _imcombine.is_short([np.zeros(2, np.int16), np.zeros(2, np.int16)])
    assert not _imcombine.is_short([np.zeros(2, np.int16), np.zeros(2, np.uint16)])
    assert not _imcombine.is_short([np.zeros(2, np.float32)])


# ----- rejection ------------------------------------------------------------------------


@pytest.mark.parametrize(("nlow", "nhigh"), [(0, 1), (1, 1), (2, 1), (1, 3), (0, 0)])
def test_minmax_matches_literal_port(nlow: int, nhigh: int) -> None:
    rng = np.random.default_rng(2)
    stack = rng.integers(0, 6, (7, 40)).astype(np.float32)  # ties on purpose
    n = np.full(40, 7, np.int64)
    d, kept = _imcombine.minmax(stack, n, nlow, nhigh, 7)
    for col in range(40):
        expected = _ref_minmax(list(stack[:, col]), nlow, nhigh, 7)
        assert kept[col] == len(expected)
        assert d[:kept[col], col].tolist() == expected


def test_minmax_with_fewer_values() -> None:
    stack = np.array([[1, 5], [9, 7], [3, 0], [0, 0]], np.float32)
    d, kept = _imcombine.minmax(stack, np.array([3, 2]), 0, 1, 4)  # fractions of the values present
    assert kept.tolist() == [3, 2]  # 0.25 * 3 and 0.25 * 2 round down to nothing


@pytest.mark.parametrize("shifted", [False, True])
@pytest.mark.parametrize(("scaled", "nkeep"), [(False, 1), (True, 1), (False, 4), (True, 3)])
def test_avsigclip_matches_literal_port(scaled: bool, nkeep: int, shifted: bool) -> None:
    rng = np.random.default_rng(3)
    cube = rng.normal(1000, 30, (7, 6, 9)).astype(np.float32)
    cube[rng.integers(0, 7, 20), rng.integers(0, 6, 20), rng.integers(0, 9, 20)] += 5000
    cube[2, 1] -= 900
    levels = _imcombine.normalise(np.linspace(0.7, 1.3, 7) if scaled else np.ones(7),
                                  [500, 900, 300, 700, 800, 400, 600] if shifted else None)
    scales, zeros = levels.scales[:, None, None], levels.zeros[:, None, None]
    lsigma = hsigma = 1.5  # clip often, so nkeep matters
    raw = (cube + zeros) * scales
    data, counts = _imcombine.combine(raw, None, "average", "avsigclip", levels, nkeep=nkeep, lsigma=lsigma,
                                      hsigma=hsigma)
    expected = _ref_avsigclip((raw / scales - zeros).astype(np.float32), levels, nkeep, lsigma, hsigma, 0.0)
    assert np.array_equal(data, expected)
    assert counts.min() >= min(nkeep, 7) and counts.max() <= 7


def test_avsigclip_restore_changes_the_line_sigma() -> None:
    # nkeep forces values back; IRAF then reuses its sigma for the rest of the line.
    # Pixel 1 loses a value at each end (nl > 1, nh < n), so the restore reads both residuals.
    cube = np.array([[-800, 10, 10], [10, 10, 10], [10, 10, 10], [11, 10, 13], [900, 400, 10]], np.float32)
    cube = cube[:, None, :]
    data, counts = _imcombine.combine(cube, None, "average", "avsigclip", _as_they_are(5), nkeep=4, lsigma=1.0,
                                      hsigma=1.0)
    assert np.array_equal(data, _ref_avsigclip(cube, _as_they_are(5), 4, 1.0, 1.0, 0.0))
    assert counts[0, 0] >= 4


def test_avsigclip_drops_an_outlier() -> None:
    cube = np.full((5, 2, 3), 100.0, np.float32) + np.arange(5, dtype=np.float32)[:, None, None]
    cube[4, 0, 0] = 10000.0
    data, counts = _imcombine.combine(cube, None, "average", "avsigclip", _as_they_are(5))
    assert counts[0, 0] == 4 and data[0, 0] == F32(101.5)
    median, _ = _imcombine.combine(cube, None, "median", "avsigclip", _as_they_are(5))
    assert median[0, 0] == F32(101.5)


def test_avsigclip_ends_when_it_leaves_out_more_low_values_than_it_keeps(monkeypatch: pytest.MonkeyPatch) -> None:
    """As at the edge of a star on aligned images. It took such values back and left them out again, for ever (#245)."""
    cube = np.random.default_rng(1).normal(100, 1, (9, 1, 300)).astype(np.float32)
    cube[:, 0, 150] = [100, 900, 501, 100, 100, 500, 900, 502, 100]
    expected, rounds = _imcombine._expected, iter(range(1 + 9))  # each round leaves out one value or more
    monkeypatch.setattr(_imcombine, "_expected", lambda *given: (next(rounds), expected(*given))[1])
    data, counts = _imcombine.combine(cube, None, "average", "avsigclip", _as_they_are(9))
    assert counts[0, 150] == 3 and data[0, 150] == F32(501)


def test_avsigclip_skipped_for_too_few_images() -> None:
    cube = np.array([[[1.0]], [[1000.0]]], np.float32)
    data, counts = _imcombine.combine(cube, None, "average", "avsigclip", _as_they_are(2))
    assert counts[0, 0] == 2 and data[0, 0] == F32(500.5)


def test_kept_order() -> None:
    order = _imcombine.kept_order(np.array([1, 3, 2]), np.array([3, 2, 4]), 6)
    assert order[:3, 0].tolist() == [0, 1, 2]  # nothing clipped low
    assert order[:2, 1].tolist() == [2, 3]  # values 3..4 moved to the front
    assert order[:4, 2].tolist() == [4, 1, 2, 3]  # place 1 takes value 5; 2..4 stay


# ----- combining -------------------------------------------------------------------------


def test_combine_methods_masks_and_blank() -> None:
    cube = np.array([[[1, 2]], [[3, 4]], [[8, 6]]], np.float32)
    masks = np.zeros(cube.shape, bool)
    masks[2, 0, 0] = True
    masks[:, 0, 1] = True
    average, counts = _imcombine.combine(cube, masks, "average", "none", _as_they_are(3), blank=-1.0)
    assert average.tolist() == [[2.0, -1.0]] and counts.tolist() == [[2, 0]]
    median, _ = _imcombine.combine(cube, masks, "median", "none", _as_they_are(3), blank=-1.0)
    assert median.tolist() == [[2.0, -1.0]]
    total, _ = _imcombine.combine(cube, None, "sum", "none", _as_they_are(3))
    assert total.tolist() == [[12.0, 12.0]]


def test_combine_scales_and_truncates_integers() -> None:
    cube = np.array([[[10]], [[21]]], np.float32)
    scales = np.array([1.0, 2.0], np.float32)
    levels = _imcombine.Levels(scales, np.zeros(2, np.float32), np.float32(0), True, True)
    real, _ = _imcombine.combine(cube, None, "average", "none", levels)
    assert real[0, 0] == F32(10.25)  # (10 + 10.5) / 2
    short, _ = _imcombine.combine(cube, None, "average", "none", levels, integer=True)
    assert short[0, 0] == F32(10.0)  # 21 / 2 stored as int16: 10
    both = levels._replace(zeros=np.array([-0.75, 0.75], np.float32))
    assert _imcombine.combine(cube, None, "average", "none", both)[0][0, 0] == F32(10.25)  # (10.75 + 9.75) / 2
    assert _imcombine.combine(cube, None, "average", "none", both, integer=True)[0][0, 0] == F32(9.5)  # 10 and 9


def test_combine_minmax() -> None:
    cube = np.array([[[10]], [[20]], [[30]], [[1000]]], np.float32)
    data, counts = _imcombine.combine(cube, None, "average", "minmax", _as_they_are(4), nlow=1, nhigh=1)
    assert data[0, 0] == 25 and counts[0, 0] == 2
