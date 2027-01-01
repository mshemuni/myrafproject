"""IRAF ``imcombine`` (as the ``ccdred`` ``combine`` task uses it), ported.

``zerocombine``, ``darkcombine`` and ``flatcombine`` are ``combine`` with
presets. This module reproduces what they compute, in IRAF's float32
arithmetic and order:

- Scaling statistics (``mode``, ``median``, ``mean``) come from a sample of
  fewer than 10,000 pixels: every j-th row and column, j = 1..10
  (``ic_stat``). ``mode`` is IRAF's sliding-bin estimator (``ic_mode``).
- Scale factors are divided by their mean (``ic_scale``); images are divided
  by their factor, so the result has the mean level. With ``zero`` a constant
  brings them to that level, after the scaling.
- ``minmax`` drops the lowest/highest values by swapping the last value into
  their place (``ic_mm``); ``avsigclip`` clips about the median with one
  Poisson-normalised sigma per image line, keeping at least ``nkeep`` values
  (``ic_mavsigclip``, ``mclip=yes``).
- The average sums the kept values in the order IRAF leaves them; pixels with
  no values get ``blank``.

Masked pixels (``CCDData.mask``) are left out, as IRAF's bad pixel masks.
Compared with IRAF 2.18.1 with every rejection, scaling, ``zero`` and method
(``tests/golden``): the same to the last bit.

Ported from IRAF (noao/imred/ccdred/src: icscale.x, icstat.gx, icmm.gx,
icaclip.gx, icgdata.gx, icaverage.gx, icmedian.gx;
https://github.com/iraf-community/iraf).

Copyright(c) 1986 Association of Universities for Research in Astronomy Inc.
(IRAF licence: redistribution and use permitted with this notice.)
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
import numpy.typing as npt

from myraflib import _log

logger = _log.logger(__name__)

F32 = np.float32
Array = npt.NDArray[np.float32]
Index = npt.NDArray[np.int64]

_NMAX = 10000  # ic_stat: sample fewer pixels than this
_NMIN = 10  # ic_mode: fewer points use the middle one
_ZLOW, _ZHIGH = F32(0.2), F32(1.8)  # 1 -+ ZRANGE (0.8) as IRAF's compiler has them: in float32, 1 - 0.8 is less
_ZSTEP, _ZBIN = F32(0.01), F32(0.1)
_MINCLIP = 3  # avsigclip needs at least this many images
_TOL = F32(0.001)  # equal residuals when restoring nkeep values
_SIGSCALE = F32(0.1)  # combine's sigscale: scales within 10% count as unscaled for avsigclip
_EPSILONR = F32(1.192e-7)  # hlib/mach.h
_ONE = F32(1.0)


# ----- statistics and scaling (icstat.gx, icscale.x) -----------------------------------------


def sample(data: npt.ArrayLike, mask: npt.ArrayLike | None = None) -> Array:
    """Return the float32 pixels IRAF ``ic_stat`` measures: every j-th row and column, under 10,000.

    They are in the order of the image, in which IRAF sums them for the mean, if it does not need the
    mode or the median too: it sorts them for these first. Pixels that are masked or not a number are not
    among them. Where all are there is none, and :func:`statistic` refuses that.
    """
    image = np.asarray(data)
    rows, cols = image.shape
    step = 1
    for step in range(1, 11):
        if max(1, (cols - 1) // step + 1) * max(1, (rows - 1) // step + 1) < _NMAX:
            break
    values = image[::step, ::step].astype(np.float32)
    good = np.isfinite(values)
    if mask is not None:
        good &= ~np.asarray(mask, dtype=bool)[::step, ::step]
    return values[good]


def _fp_equal(a: np.float32, b: np.float32) -> bool:
    """IRAF ``fp_equalr``: equal, or within 32 float32 epsilons after normalising to 1 <= |v| < 10."""
    if a == b:
        return True
    if a == 0 or b == 0:
        return False
    ea, eb = math.floor(math.log10(abs(float(a)))), math.floor(math.log10(abs(float(b))))
    if ea != eb:
        return False
    na, nb = F32(float(a) / 10.0 ** ea), F32(float(b) / 10.0 ** eb)
    return bool(_ONE + abs(na - nb) <= _ONE + _EPSILONR * F32(32.0))


def mode(values: Array, integer: bool = False) -> np.float32:
    """IRAF ``ic_mode`` of sorted float32 ``values``: the middle of the fullest sliding bin.

    The bin is 10% of the range of the middle 80% of the values, and moves in
    steps of 1% of that range; both are at least 1 for ``integer`` (int16) data.
    """
    a = values
    n = len(a)
    if n < _NMIN:
        return F32(a[max(0, n // 2 - 1)])  # a[n/2], 1-based
    i = int(_ONE + F32(n) * _ZLOW / F32(2.0))  # 1-based, truncated as SPP's int
    j = int(_ONE + F32(n) * _ZHIGH / F32(2.0))
    z1, z2 = F32(a[i - 1]), F32(a[j - 1])
    if _fp_equal(z1, z2):
        return z1
    zstep = _ZSTEP * (z2 - z1)
    zbin = _ZBIN * (z2 - z1)
    if integer:
        zstep, zbin = max(_ONE, zstep), max(_ONE, zbin)
    z1 = z1 - zstep
    k = i
    nmax = 0
    result = z1
    while True:
        moved = z1 + zstep
        if moved == z1:  # IRAF would loop for ever here (a range below float32 resolution)
            break
        z1 = moved
        z2 = z1 + zbin
        # Advance i while a[i] < z1, and k while a[k] < z2 (both stop at j); a is sorted.
        i = max(i, min(j, int(np.searchsorted(a, z1, side="left")) + 1))
        k = max(k, min(j, int(np.searchsorted(a, z2, side="left")) + 1))
        if k - i > nmax:
            nmax = k - i
            result = F32(a[(i + k) // 2 - 1])
        if k >= j:
            break
    return result


def is_short(images: list[npt.ArrayLike]) -> bool:
    """Whether IRAF combines ``images`` with its int16 code (``icombines``): only when all are signed 16-bit.

    Unsigned 16-bit FITS (``BZERO = 32768``) and every other type use the
    float32 code (``icombiner``).
    """
    return all(np.asarray(image).dtype == np.int16 for image in images)


def statistic(values: Array, kind: str, integer: bool = False) -> np.float32:
    """Return IRAF's ``mode``, ``median`` or ``mean`` of an image from its :func:`sample` (``integer``: int16 code)."""
    if len(values) == 0:
        raise ValueError("no unmasked pixels to measure")
    if kind == "mode":
        return mode(np.sort(values), integer=integer)
    if kind == "median":
        return F32(np.sort(values)[max(0, len(values) // 2 - 1)])  # Mem[data + n/2 - 1]
    if kind == "mean":
        return _mean(values)
    raise ValueError(f"unknown statistic {kind!r}")


class Levels(NamedTuple):
    """What brings images to one level, as IRAF does it: a pixel becomes ``value / scales - zeros`` of its image."""

    scales: Array
    zeros: Array
    middle: np.float32  # the level that they have then: the mean of all
    used: bool  # the pixels change (``doscale``)
    in_sigma: bool  # and so much that the sigmas of ``avsigclip`` do, too (``doscale1``)


def _mean(values: Array) -> np.float32:
    return F32(np.cumsum(values, dtype=np.float32)[-1] / F32(len(values)))  # asumr / n


def mean_level(levels: npt.ArrayLike) -> np.float32:
    """Return the mean of levels, without those that are NaN.

    That of equal ones is the same level, and not what float32 rounds to beside it.
    """
    values = np.asarray(levels, dtype=np.float32)
    values = values[~np.isnan(values)]
    return F32(0.0) if len(values) == 0 else F32(values[0]) if np.all(values == values[0]) else _mean(values)


def normalise(scales: npt.ArrayLike, zeros: npt.ArrayLike | None = None) -> Levels:
    """Return IRAF's factors for images with the levels ``scales``, and its offsets for the levels ``zeros``.

    Factors are divided by their mean. Any level <= 0 turns scaling off (as
    IRAF, with a warning). The offset is what the level of a scaled image is
    above the mean of all; an image without a level (NaN) gets none. Sigmas are
    scaled when a factor is more than 10% from 1, or else, where there are
    factors, an offset more than 10% of the mean.
    """
    factors = np.asarray(scales, dtype=np.float32)
    if np.any(factors <= 0):
        logger.warning("negative scale factors: ignoring scaling")
        factors = np.ones_like(factors)
    factors = (factors / _mean(factors)).astype(np.float32)
    offsets, middle = np.zeros_like(factors), F32(0.0)
    if zeros is not None:
        offsets = (np.asarray(zeros, dtype=np.float32) / factors).astype(np.float32)
        middle = mean_level(offsets)
        offsets = np.nan_to_num(offsets - middle, nan=0.0)
    scaled = bool(np.any(factors[1:] != factors[0]))
    in_sigma = scaled and bool(np.any(np.abs(factors - _ONE) > _SIGSCALE)
                               or middle > 0 and np.any(np.abs(offsets / middle) > _SIGSCALE))
    return Levels(factors, offsets, middle, scaled or bool(offsets.any()), in_sigma)


def mean_exposure(exposures: npt.ArrayLike, scales: Array) -> np.float32:
    """IRAF's output exposure: the sum of ``weight * exposure / scale`` with equal weights (``1/n``)."""
    weight = _ONE / F32(len(scales))
    total = F32(0.0)
    for value, scale in zip(np.asarray(exposures, dtype=np.float32), scales):
        total = F32(total + weight * value / scale)
    return total


# ----- data, rejection and combining (icgdata.gx, icmm.gx, icaclip.gx, icaverage.gx) -------


def _compact(stack: Array, valid: npt.NDArray[np.bool_]) -> tuple[Array, Index, Index]:
    """Move each pixel's valid values to the front, in image order (``ic_gdata``); return (data, ids, counts)."""
    order = np.argsort(~valid, axis=0, kind="stable")
    data = np.take_along_axis(stack, order, axis=0)
    return data, order.astype(np.int64), valid.sum(axis=0).astype(np.int64)


def _first_true(flags: npt.NDArray[np.bool_]) -> tuple[Index, npt.NDArray[np.bool_]]:
    """Return the first True row of each column, and whether there is one."""
    return np.argmax(flags, axis=0).astype(np.int64), flags.any(axis=0)


def minmax(data: Array, n: Index, nlow: int, nhigh: int, nimages: int) -> tuple[Array, Index]:
    """IRAF ``ic_mm``: drop the ``nlow`` lowest and ``nhigh`` highest values of each pixel.

    ``data`` holds each pixel's ``n`` values first (in image order). A dropped
    value is replaced by the last one (pairs: by the last two), so the kept
    values end up in IRAF's order. Returns the new data and counts.
    """
    d = data.copy()
    rows = np.arange(d.shape[0])[:, None]
    cols = np.arange(d.shape[1])
    flow = F32(nlow) / F32(nimages) if nlow >= 1 else F32(nlow)
    fhigh = F32(nhigh) / F32(nimages) if nhigh >= 1 else F32(nhigh)
    lows = (flow * n.astype(np.float32) + F32(0.001)).astype(np.int64)
    highs = (fhigh * n.astype(np.float32) + F32(0.001)).astype(np.int64)
    pairs = np.minimum(lows, highs)
    lows, highs = lows - pairs, highs - pairs
    n1 = n.copy()

    def extreme(kind: str) -> Index:
        inside = rows < n1[None, :]
        if kind == "max":
            return np.argmax(np.where(inside, d, -np.inf), axis=0).astype(np.int64)
        return np.argmin(np.where(inside, d, np.inf), axis=0).astype(np.int64)

    for step in range(int(pairs.max(initial=0))):
        act = step < pairs
        jmax, jmin = extreme("max") + 1, extreme("min") + 1  # 1-based
        last = d[np.clip(n1 - 1, 0, None), cols]  # d1 = d[n1]
        before = d[np.clip(n1 - 2, 0, None), cols]  # d2 = d[n1-1]
        j = n1 - 1
        new_max = np.where(jmin != j, before, last)
        new_min = np.where(jmax != n1, last, before)
        set_max = act & (jmax < j)
        set_min = act & (jmin < j)
        d[jmax - 1, cols] = np.where(set_max, new_max, d[jmax - 1, cols])
        d[jmin - 1, cols] = np.where(set_min, new_min, d[jmin - 1, cols])
        n1 = np.where(act, n1 - 2, n1)
    for count, kind in ((lows, "min"), (highs, "max")):
        for step in range(int(count.max(initial=0))):
            act = step < count
            jpos = extreme(kind) + 1
            last = d[np.clip(n1 - 1, 0, None), cols]
            change = act & (jpos < n1)
            d[jpos - 1, cols] = np.where(change, last, d[jpos - 1, cols])
            n1 = np.where(act, n1 - 1, n1)
    return d, n1


def _median_at(d: Array, start: Index, count: Index) -> Array:
    """The median of the sorted values ``d[start .. start+count-1]`` (1-based), for ``count`` > 0."""
    cols = np.arange(d.shape[1])
    n3 = start + count // 2
    high = d[np.clip(n3 - 1, 0, d.shape[0] - 1), cols]
    low = d[np.clip(n3 - 2, 0, d.shape[0] - 1), cols]
    return np.where(count % 2 == 0, (low + high) / F32(2.0), high).astype(np.float32)


def _expected(med: Array, ids: Index, levels: Levels) -> Array:
    """The variance that values of this median have by IRAF's reckoning: ``max(1, (med + zero) / scale)`` for each
    value, or ``max(1, med)`` for all of a pixel when the levels do not count (see :class:`Levels`)."""
    if levels.in_sigma:
        return np.maximum(_ONE, (med[None, :] + levels.zeros[ids]) / levels.scales[ids]).astype(np.float32)
    return np.maximum(_ONE, med)[None, :]


def line_sigmas(d: Array, ids: Index, n: Index, levels: Levels, width: int) -> Array:
    """IRAF ``ic_mavsigclip``'s first pass: one Poisson-normalised sigma per image line (0 when none).

    ``s = sqrt(sum((d - med)^2 / max(1, (med + zero) / scale)) / (n - 1))`` over the
    values of the line's pixels that have at least three, summed in IRAF's
    order (pixel by pixel, then value by value) in float32.
    """
    nvals, npix = d.shape
    rows = np.arange(nvals)[:, None]
    used = n >= 3
    med = _median_at(d, np.ones_like(n), np.maximum(n, 1))
    deviation = d - med[None, :]
    terms = np.where((rows < n[None, :]) & used[None, :], deviation * deviation / _expected(med, ids, levels),
                     F32(0.0)).astype(np.float32)
    lines = npix // width
    ordered = terms.T.reshape(lines, width * nvals)  # pixel-major, value-minor, per line
    sums = np.cumsum(ordered, axis=1, dtype=np.float32)[:, -1]
    counts = np.where(used, n, 0).reshape(lines, width).sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        sigma = np.sqrt(sums / (counts - 1).astype(np.float32)).astype(np.float32)
    return np.where(counts > 1, sigma, F32(0.0)).astype(np.float32)


def avsigclip(d: Array, ids: Index, n: Index, levels: Levels, sigma: Array, nkeep: int, lsigma: float,
              hsigma: float, blank: float) -> tuple[Index, Index, Array, Index]:
    """IRAF ``ic_mavsigclip``'s clipping, vectorised over pixels with each pixel's line ``sigma``.

    ``d`` is sorted per pixel (ascending, ``n`` values first). Returns the
    kept range ``(nl, n1)`` (1-based first position and count), the median,
    and the pixels that need IRAF's ``nkeep`` restoration (done by
    :func:`avsigclip_line`, which also changes the line's sigma).
    """
    nvals, npix = d.shape
    rows = np.arange(1, nvals + 1)[:, None]  # 1-based positions
    lo, hi = F32(lsigma), F32(hsigma)
    maxkeep = np.minimum(n, nkeep)
    floor = np.maximum(_MINCLIP, maxkeep + 1)
    nl = np.ones_like(n)
    n1 = n.copy()
    nh = n.copy()
    med = np.where(n >= 3, _median_at(d, nl, np.maximum(n, 1)), F32(blank))
    med = np.where(n == 1, d[0], med)
    med = np.where(n == 2, (d[0] + d[min(1, nvals - 1)]) / F32(2.0), med).astype(np.float32)
    active = (n >= np.maximum(3, maxkeep + 1)) & (sigma > 0)
    while active.any():
        n2 = n1.copy()
        run = active & (n1 >= floor) & (sigma > 0)
        spread = sigma[None, :] * np.sqrt(_expected(med, ids, levels))
        with np.errstate(divide="ignore", invalid="ignore"):  # a sigma of 0, as where all are minreplace: not in run
            r_low = ((med[None, :] - d) / spread).astype(np.float32)
            r_high = ((d - med[None, :]) / spread).astype(np.float32)
        window = (rows >= nl[None, :]) & (rows <= n2[None, :])
        first, found = _first_true(window & (r_low <= lo))
        new_nl = np.where(run, np.where(found, first + 1, np.maximum(nl, n2 + 1)), nl)  # nl never falls
        window = (rows >= new_nl[None, :]) & (rows <= nh[None, :])
        keep_high = window & (r_high <= hi)
        last = nvals - 1 - np.argmax(keep_high[::-1], axis=0)
        new_nh = np.where(run, np.where(keep_high.any(axis=0), last + 1, np.minimum(nh, new_nl - 1)), nh)
        n1 = np.where(run, n1 - (new_nl - nl) - (nh - new_nh), n1)
        nl, nh = new_nl, new_nh
        shrunk = n1 < n2
        med = np.where(shrunk, np.where(n1 > 0, _median_at(d, nl, np.maximum(n1, 1)), F32(blank)),
                       med).astype(np.float32)
        active = active & (n1 != n2) & (n1 >= floor)
    restore = np.flatnonzero((n >= np.maximum(3, maxkeep + 1)) & (n1 < maxkeep))
    return nl, n1, med, restore


def avsigclip_line(d: Array, ids: Index, n: Index, levels: Levels, sigma: float, nkeep: int, lsigma: float,
                   hsigma: float, blank: float) -> tuple[Index, Index, Array]:
    """IRAF ``ic_mavsigclip`` for one image line, literally (scalar loops).

    Used for lines where a pixel needs ``nkeep`` values restored: IRAF reuses
    its sigma variable there, so later pixels of the line see another sigma.
    """
    nvals, width = d.shape
    s = F32(sigma)
    lo, hi = F32(lsigma), F32(hsigma)
    nl_out = np.ones(width, dtype=np.int64)
    n1_out = n.copy()
    med_out = np.zeros(width, dtype=np.float32)
    resid = np.zeros(nvals + 2, dtype=np.float32)  # one buffer for the line, as IRAF's

    def col_median(col: int, start: int, count: int) -> np.float32:
        n3 = start + count // 2
        if count % 2 == 0:
            return F32((d[n3 - 2, col] + d[n3 - 1, col]) / F32(2.0))
        return F32(d[n3 - 1, col])

    def spread(col: int, pos: int, med: np.float32) -> np.float32:
        image = ids[pos - 1, col]
        level = (med + levels.zeros[image]) / levels.scales[image] if levels.in_sigma else med
        return F32(s * np.sqrt(max(_ONE, F32(level))))

    for col in range(width):
        count = int(n[col])
        if count == 0:
            med_out[col] = F32(blank)
        elif count == 1:
            med_out[col] = d[0, col]
        elif count == 2:
            med_out[col] = F32((d[0, col] + d[1, col]) / F32(2.0))
        else:
            med_out[col] = col_median(col, 1, count)
        maxkeep = min(count, nkeep)
        if count < max(3, maxkeep + 1):
            continue
        n1, nl, nh = count, 1, count
        med = med_out[col]
        while True:
            n2 = n1
            if n1 >= max(_MINCLIP, maxkeep + 1) and s > 0:
                while nl <= n2:
                    r = F32((med - d[nl - 1, col]) / spread(col, nl, med))
                    if r <= lo:
                        break
                    resid[nl] = r
                    n1 -= 1
                    nl += 1
                while nh >= nl:
                    r = F32((d[nh - 1, col] - med) / spread(col, nh, med))
                    if r <= hi:
                        break
                    resid[nh] = r
                    n1 -= 1
                    nh -= 1
                if n1 < n2:
                    med = col_median(col, nl, n1) if n1 > 0 else F32(blank)
            if n1 == n2 or n1 < max(_MINCLIP, maxkeep + 1):
                break
        while n1 < maxkeep:
            if nl == 1:
                nh += 1
            elif nh == count:
                nl -= 1
            else:
                r = resid[nl - 1]
                s = resid[nh + 1]  # IRAF reuses its sigma variable here
                if r < s:
                    nl -= 1
                    r = F32(r + _TOL)
                    if s <= r:
                        nh += 1
                    if nl > 1 and resid[nl - 1] <= r:
                        nl -= 1
                else:
                    nh += 1
                    s = F32(s + _TOL)
                    if r <= s:
                        nl -= 1
                    if nh < n2 and resid[nh + 1] <= s:
                        nh += 1
            n1 = nh - nl + 1
            if n1 < n2:
                med = col_median(col, nl, n1) if n1 > 0 else F32(blank)
        nl_out[col], n1_out[col], med_out[col] = nl, n1, med
    return nl_out, n1_out, med_out


def kept_order(nl: Index, n1: Index, nvals: int) -> Index:
    """Positions (0-based, shape (nvals, npix)) of the kept values in the order IRAF sums them.

    After clipping IRAF moves the kept values ``nl..nl+n1-1`` to the front:
    the first ``min(n1, nl-1)`` places take values from ``max(nl, n1+1)`` on.
    Places past ``n1`` point anywhere (they are not summed).
    """
    places = np.arange(1, nvals + 1)[:, None]
    moved = np.minimum(n1, nl - 1)[None, :]
    start = np.maximum(nl, n1 + 1)[None, :]
    order = np.where(places <= moved, start + places - 1, places)
    return np.clip(order - 1, 0, nvals - 1).astype(np.int64)


def sequential_sum(d: Array, order: Index, n: Index) -> Array:
    """Sum each pixel's first ``n`` values (taken in ``order``) one by one in float32, as IRAF's loops do."""
    values = np.take_along_axis(d, order, axis=0)
    rows = np.arange(d.shape[0])[:, None]
    values = np.where(rows < n[None, :], values, F32(0.0)).astype(np.float32)
    total = values[0].copy()
    for row in values[1:]:
        total = total + row  # adding 0 past n changes nothing
    return total


def median_of(d: Array, n: Index, blank: float) -> Array:
    """IRAF's median of each pixel's first ``n`` values: the middle one, or the mean of the two middle ones."""
    rows = np.arange(d.shape[0])[:, None]
    ordered = np.sort(np.where(rows < n[None, :], d, np.inf), axis=0)
    return np.where(n > 0, _median_at(ordered, np.ones_like(n), np.maximum(n, 1)), F32(blank)).astype(np.float32)


def combine(stack: npt.ArrayLike, masks: npt.ArrayLike | None, method: str, reject: str, levels: Levels,
            nlow: int = 1, nhigh: int = 1, nkeep: int = 1, lsigma: float = 3.0, hsigma: float = 3.0,
            blank: float = 0.0, integer: bool = False) -> tuple[Array, Index]:
    """Combine ``stack`` (images, rows, columns) as IRAF ``combine``; return the image and the values used per pixel.

    ``method`` is ``average``, ``median`` or ``sum`` (``sum`` is MYRaf's: the
    kept values added in IRAF's order); ``reject`` is ``none``, ``minmax`` or
    ``avsigclip``. ``masks`` marks values to leave out. ``levels`` brings the
    images to one level; ``integer`` (IRAF's int16 code) stores the values
    back as integers then, truncated toward zero.
    """
    cube = np.asarray(stack, dtype=np.float32)
    nimages, height, width = cube.shape
    if levels.used:
        cube = (cube / levels.scales[:, None, None] - levels.zeros[:, None, None]).astype(np.float32)
        if integer:
            cube = np.trunc(cube).astype(np.float32)
    flat = cube.reshape(nimages, height * width)
    valid = np.ones_like(flat, dtype=bool) if masks is None else ~np.asarray(masks, bool).reshape(flat.shape)
    d, ids, n = _compact(flat, valid)
    nl = np.ones_like(n)
    order: Index | None = None
    med: Array | None = None
    maxkeep_all = min(nimages, nkeep)
    if reject == "minmax":
        d, n = minmax(d, n, nlow, nhigh, nimages)
    elif reject == "avsigclip" and nimages >= max(_MINCLIP, maxkeep_all + 1) and n.any():
        rows = np.arange(nimages)[:, None]
        ranked = np.argsort(np.where(rows < n[None, :], d, np.inf), axis=0, kind="stable")
        d = np.take_along_axis(d, ranked, axis=0)
        ids = np.take_along_axis(ids, ranked, axis=0)
        sigma_line = line_sigmas(d, ids, n, levels, width)
        sigma = np.repeat(sigma_line, width)
        nl, n1, med, restore = avsigclip(d, ids, n, levels, sigma, nkeep, lsigma, hsigma, blank)
        for line in np.unique(restore // width):
            part = slice(line * width, (line + 1) * width)
            nl[part], n1[part], med[part] = avsigclip_line(d[:, part], ids[:, part], n[part], levels,
                                                           float(sigma_line[line]), nkeep, lsigma, hsigma, blank)
        clipped = sigma > 0
        n = np.where(clipped, n1, n)
        nl = np.where(clipped, nl, 1)
        order = kept_order(nl, n, nimages)
        if method == "median":
            out = np.where(clipped, med, median_of(d, n, blank)).astype(np.float32)
            return out.reshape(height, width), n.reshape(height, width)
    if method == "median":
        out = median_of(d, n, blank)
    else:
        if order is None:
            order = np.broadcast_to(np.arange(nimages)[:, None], d.shape).astype(np.int64)
        total = sequential_sum(d, order, n)
        if method == "sum":
            out = np.where(n > 0, total, F32(blank)).astype(np.float32)
        else:
            with np.errstate(invalid="ignore", divide="ignore"):
                out = np.where(n > 0, total / n.astype(np.float32), F32(blank)).astype(np.float32)
    return out.reshape(height, width), n.reshape(height, width)
