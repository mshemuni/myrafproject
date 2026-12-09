"""IRAF's 2-D image interpolants (``math/iminterp``), ported for ``match_iraf=True``.

:func:`fit` prepares a block of pixels for one interpolant, as IRAF's
``msisinit`` + ``msifit`` do (boundary projection for the polynomials, natural
B-spline coefficients for ``spline3``, look-up tables for ``lsinc``), and
:func:`evaluate` returns the interpolated values at given positions, as
``msivector`` does (``ii_bieval.x``).

Positions follow IRAF: 1-based, ``x`` the column and ``y`` the row of the
block given to :func:`fit`. ``drizzle`` takes the four corners of each output
pixel instead of one position. All arithmetic is float32 (IRAF ``real``),
operation by operation in IRAF's order, so results can agree with IRAF's to
the last bit. Not yet checked against IRAF output (phase 0); the drivers that
call these the way ``imshift`` and ``geotran`` do come separately.

Vectorised over positions, in chunks to keep memory bounded; loops remain only
over the few kernel terms, where IRAF's summation order must be kept.

----------------------------------------------------------------------------
Ported from IRAF (math/iminterp: msifit.x, msisinit.x, ii_bieval.x,
ii_spline2d.x, ii_sinctable.x; https://github.com/iraf-community/iraf).

Copyright(c) 1986 Association of Universities for Research in Astronomy Inc.

Permission to use, copy, modify, and distribute this software and its
documentation is hereby granted without fee, provided that the above copyright
notice appear in all copies and that both that copyright notice and this
permission notice appear in supporting documentation, and that references to
the Association of Universities for Research in Astronomy Inc. (AURA),
the National Optical Astronomy Observatories (NOAO), or the Image Reduction
and Analysis Facility (IRAF) not be used in advertising or publicity
pertaining to distribution of the software without specific, written prior
permission from NOAO.  NOAO makes no representations about the suitability
of this software for any purpose.  It is provided "as is" without express or
implied warranty.

NOAO DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE, INCLUDING ALL
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS, IN NO EVENT SHALL NOAO
BE LIABLE FOR ANY SPECIAL, INDIRECT OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN ACTION
OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN
CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
----------------------------------------------------------------------------
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from myraflib.utils import INTERPOLANTS, Checker

Array = npt.NDArray[np.float32]
Index = npt.NDArray[np.int64]

F32 = np.float32

# im2interpdef.h
NSINC = 15  # sinc half-width: the default kernel is 2 * NSINC + 1 = 31 pixels
NINCR = 20  # lsinc look-up table resolution
DX = DY = F32(0.001)  # sinc: closer than this to a pixel centre returns the pixel
PIXFRAC = 1.0  # drizzle pixel fraction
MIN_PIXFRAC = 0.001
BADVAL = 0.0  # drizzle value where no input pixel overlaps

_HALFPI = F32(1.5707963267948966)  # IRAF's HALFPI is a single-precision constant
_A2, _A4 = F32(-0.49670), F32(0.03705)  # sinc taper coefficients
_ONE, _TWO, _THREE, _HALF = F32(1.0), F32(2.0), F32(3.0), F32(0.5)
_SIXTH, _ONE_120TH = F32(1.0) / F32(6.0), F32(1.0) / F32(120.0)
_CHUNK = 65536  # positions evaluated at once

# Per interpolant: offset of the first data point in the coefficient array (rows and
# columns), extra coefficient rows/columns, and the fewest data points per axis.
_FIRST = {"nearest": 0, "linear": 0, "drizzle": 0, "poly3": 1, "poly5": 2, "spline3": 1, "sinc": 0, "lsinc": 0}
_EXTRA = {"nearest": 0, "linear": 1, "drizzle": 1, "poly3": 3, "poly5": 5, "spline3": 3, "sinc": 0, "lsinc": 0}
_MIN_POINTS = {"nearest": 1, "linear": 2, "drizzle": 2, "poly3": 4, "poly5": 6, "spline3": 4, "sinc": 1, "lsinc": 1}


@dataclass(frozen=True)
class Surface:
    """A block of pixels fitted for one interpolant (IRAF's ``msi`` descriptor).

    ``coeff`` is IRAF's coefficient array (data plus boundary projection, or
    B-spline coefficients); the first data point is ``coeff[first, first]``.
    ``nsinc`` is the sinc half-width, ``xtable``/``ytable`` the lsinc look-up
    tables (one row per tabulated offset), ``pixfrac`` the drizzle fractions.
    """

    interpolant: str
    coeff: Array
    first: int
    nsinc: int = 0
    xtable: Array | None = None
    ytable: Array | None = None
    pixfrac: tuple[float, float] = (PIXFRAC, PIXFRAC)
    badval: float = BADVAL

    @property
    def first_point(self) -> int:
        """IRAF's ``MSI_FSTPNT``: flat offset of the first data point."""
        return self.first * self.coeff.shape[1] + self.first

    @property
    def data_shape(self) -> tuple[int, int]:
        rows, cols = self.coeff.shape
        extra = _EXTRA[self.interpolant]
        return rows - extra, cols - extra


# ----- helpers -----------------------------------------------------------------------


def _nint(values: Array) -> Index:
    """IRAF/Fortran ``nint``: round half away from zero (exact for float32 input)."""
    wide = values.astype(np.float64)
    return (np.sign(wide) * np.floor(np.abs(wide) + 0.5)).astype(np.int64)


def _int(values: Array) -> Index:
    """IRAF/Fortran ``int``: truncate toward zero."""
    return np.trunc(values).astype(np.int64)


def _take(surface: Surface, flat_index: Index) -> Array:
    """Return ``coeff`` at 0-based flat indices (IRAF addresses the array as 1-D)."""
    flat = surface.coeff.reshape(-1)
    if flat_index.size and (flat_index.min() < 0 or flat_index.max() >= flat.size):
        raise ValueError("interpolation position outside the fitted block (the block needs a wider margin)")
    return flat[flat_index]


def _f32(values: npt.ArrayLike) -> Array:
    return np.asarray(values, dtype=np.float32)


# ----- fitting (msisinit + msifit) ------------------------------------------------------


def fit(data: npt.ArrayLike, interpolant: str, nsinc: int = 2 * NSINC + 1, nincr: int = NINCR,
        shift: tuple[float, float] | None = None, pixfrac: tuple[float, float] = (PIXFRAC, PIXFRAC),
        badval: float = BADVAL) -> Surface:
    """Return the block ``data`` (rows x columns) fitted for ``interpolant``.

    ``nsinc`` is the full sinc width (odd). For ``lsinc``, ``shift=(dx, dy)``
    makes a one-entry look-up table for that fixed offset (as ``imshift``
    does); otherwise the table has ``nincr + 1`` offsets per axis. ``pixfrac``
    is the drizzle pixel fraction in x and y (clipped to 0.001..1).
    """
    Checker.choice("interpolant", interpolant, INTERPOLANTS)
    block = _f32(data)
    if block.ndim != 2:
        raise ValueError("data must be a 2-D block")
    nypix, nxpix = block.shape
    least = _MIN_POINTS[interpolant]
    if nxpix < least or nypix < least:
        raise ValueError(f"{interpolant} needs at least {least} x {least} data points, got {nxpix} x {nypix}")
    first, extra = _FIRST[interpolant], _EXTRA[interpolant]
    coeff = np.zeros((nypix + extra, nxpix + extra), dtype=np.float32)
    coeff[first:first + nypix, first:first + nxpix] = block
    half = (nsinc - 1) // 2
    if interpolant in ("linear", "drizzle"):
        _project_linear(coeff, nxpix, nypix)
    elif interpolant == "poly3":
        _project_poly3(coeff, nxpix, nypix)
    elif interpolant == "poly5":
        _project_poly5(coeff, nxpix, nypix)
    elif interpolant == "spline3":
        coeff = _spline2d(coeff, nxpix, nypix)
    if interpolant == "lsinc":
        if nincr <= 1 and shift is None:
            raise ValueError("lsinc with a one-entry table (nincr=1) needs shift=(dx, dy)")
        xincr = yincr = nincr
        xshift = yshift = None
        if nincr > 1:
            xincr = yincr = nincr + 1
        elif shift is not None:
            xshift, yshift = shift
        xtable = _sinctable(2 * half + 1, xincr, xshift)
        ytable = _sinctable(2 * half + 1, yincr, yshift)
        return Surface(interpolant, coeff, first, half, xtable, ytable, badval=badval)
    if interpolant == "drizzle":
        fractions = (max(MIN_PIXFRAC, min(pixfrac[0], 1.0)), max(MIN_PIXFRAC, min(pixfrac[1], 1.0)))
        return Surface(interpolant, coeff, first, pixfrac=fractions, badval=badval)
    return Surface(interpolant, coeff, first, half if interpolant == "sinc" else 0, badval=badval)


def _extend(row_a: Array, row_b: Array) -> Array:
    """IRAF ``awsur(a, b, c, n, 2., -1.)``: ``2 a - b``."""
    return _TWO * row_a + F32(-1.0) * row_b


def _project_linear(coeff: Array, nxpix: int, nypix: int) -> None:
    coeff[:nypix, nxpix] = _TWO * coeff[:nypix, nxpix - 1] - coeff[:nypix, nxpix - 2]
    coeff[nypix] = _extend(coeff[nypix - 1], coeff[nypix - 2])


def _project_poly3(coeff: Array, nxpix: int, nypix: int) -> None:
    rows = slice(1, nypix + 1)
    last = nxpix  # last data column
    coeff[rows, 0] = _TWO * coeff[rows, 1] - coeff[rows, 2]
    coeff[rows, last + 1] = _TWO * coeff[rows, last] - coeff[rows, last - 1]
    coeff[rows, last + 2] = _TWO * coeff[rows, last] - coeff[rows, last - 2]
    coeff[0] = _extend(coeff[1], coeff[2])
    end = nypix  # last data row
    coeff[end + 1] = _extend(coeff[end], coeff[end - 1])
    coeff[end + 2] = _extend(coeff[end], coeff[end - 2])


def _project_poly5(coeff: Array, nxpix: int, nypix: int) -> None:
    rows = slice(2, nypix + 2)
    last = nxpix + 1  # last data column
    coeff[rows, 0] = _TWO * coeff[rows, 2] - coeff[rows, 4]
    coeff[rows, 1] = _TWO * coeff[rows, 2] - coeff[rows, 3]
    coeff[rows, last + 1] = _TWO * coeff[rows, last] - coeff[rows, last - 1]
    coeff[rows, last + 2] = _TWO * coeff[rows, last] - coeff[rows, last - 2]
    coeff[rows, last + 3] = _TWO * coeff[rows, last] - coeff[rows, last - 3]
    coeff[0] = _extend(coeff[2], coeff[4])
    coeff[1] = _extend(coeff[2], coeff[3])
    end = nypix + 1  # last data row
    coeff[end + 3] = _extend(coeff[end], coeff[end - 3])
    coeff[end + 2] = _extend(coeff[end], coeff[end - 2])
    coeff[end + 1] = _extend(coeff[end], coeff[end - 1])


def _spline1d(values: Array, npix: int) -> None:
    """IRAF ``ii_spline2d`` for every column of ``values`` (rows = points), in place.

    Natural B-spline coefficients: ``values[0]`` and ``values[npix + 1]`` hold
    the (zero) end points on input.
    """
    diag = np.zeros(npix + 2, dtype=np.float32)  # 1-based: diag[i] is IRAF's Memr[diag+i-1]
    diag[1], diag[2] = F32(-2.0), F32(0.0)
    for i in range(3, npix + 2):
        diag[i] = _ONE / (F32(4.0) - diag[i - 1])
    c = values  # c[i - 1] is IRAF's coeff[j, i]
    c[0] = c[0] / F32(6.0)
    c[1] = (c[1] - c[0]) / F32(6.0)
    for i in range(3, npix + 2):
        c[i - 1] = diag[i] * (c[i - 1] - c[i - 2])
    c[npix + 1] = (((diag[npix] + _TWO) * c[npix] - c[npix - 1]) + c[npix + 1] / F32(6.0)) / (
        _ONE + diag[npix + 1] * (diag[npix] + _TWO))
    for i in range(npix + 1, 2, -1):
        c[i - 1] = c[i - 1] - diag[i] * c[i]
    c[0] = (c[0] + _TWO * c[1]) - c[2]


def _spline2d(coeff: Array, nxpix: int, nypix: int) -> Array:
    """Return the bicubic B-spline coefficients of the data in ``coeff`` (rows, then columns)."""
    rows, cols = coeff.shape
    temp = np.zeros((cols, rows), dtype=np.float32)  # IRAF's transposed work array
    temp[: nxpix + 2] = coeff[:, : nxpix + 2].T
    _spline1d(temp[: nxpix + 2], nxpix)
    out = np.zeros((rows, cols), dtype=np.float32)
    out[: nypix + 2] = temp[:, : nypix + 2].T
    _spline1d(out[: nypix + 2], nypix)
    return out


def _taper_poly(dx2: Array) -> Array:
    """``(1 + a2 dx2 + a4 dx2 dx2) ** 2``, as IRAF evaluates it."""
    poly = (_ONE + _A2 * dx2) + (_A4 * dx2) * dx2
    return poly * poly


def _sinc_const(nsinc: int) -> np.float32:
    ratio = _HALFPI / F32(nsinc)
    return F32(ratio * ratio)


def _sinctable(nconv: int, nincr: int, shift: float | None) -> Array:
    """IRAF ``ii_sinctable``: normalised tapered-sinc weights, one row per tabulated offset."""
    nsinc = (nconv - 1) // 2
    sconst = _sinc_const(nsinc)
    fsign = _ONE if nsinc % 2 == 0 else F32(-1.0)
    if shift is not None:
        offsets = [F32(shift)]
    else:
        offsets = [F32(-0.5) + F32(i) / F32(nincr - 1) for i in range(nincr)]
    table = np.zeros((len(offsets), nconv), dtype=np.float32)
    for row, dx in enumerate(offsets):
        x = (F32(-nsinc) - dx) if shift is not None else (F32(-nsinc) + dx)
        sign, total = fsign, F32(0.0)
        for j in range(1, nconv + 1):
            if shift is not None:
                is_one, is_zero = x == 0, dx == 0
            else:
                edge = F32(0.5) / F32(nincr - 1)
                is_one = bool(-edge <= x < edge)
                is_zero = bool(-edge <= dx < edge)
            if is_one:
                f = _ONE
            elif is_zero:
                f = F32(0.0)
            else:
                dx2 = sconst * F32((j - nsinc - 1) ** 2)
                f = F32((sign / x) * _taper_poly(_f32(dx2))[()])
            table[row, j - 1] = f
            total = F32(total + f)
            x = F32(x + _ONE)
            sign = -sign
        table[row] = table[row] / total
    return table


# ----- evaluation (msivector) ---------------------------------------------------------------


def evaluate(surface: Surface, x: npt.ArrayLike, y: npt.ArrayLike) -> Array:
    """Return the interpolated values at 1-based positions ``(x, y)`` of the fitted block.

    For ``drizzle``, ``x`` and ``y`` have shape ``(n, 4)``: the corners of
    each output pixel, in order around it.
    """
    xs, ys = _f32(x), _f32(y)
    if surface.interpolant == "drizzle":
        if xs.ndim != 2 or xs.shape[1:] != (4,) or ys.shape != xs.shape:
            raise ValueError("drizzle needs the four corners of each pixel: x and y of shape (n, 4)")
    elif xs.shape != ys.shape:
        raise ValueError("x and y must have the same shape")
    shape = xs.shape[:1] if surface.interpolant == "drizzle" else xs.shape
    flat_x = xs.reshape(-1, 4) if surface.interpolant == "drizzle" else xs.reshape(-1)
    flat_y = ys.reshape(-1, 4) if surface.interpolant == "drizzle" else ys.reshape(-1)
    function = _EVALUATORS[surface.interpolant]
    out = np.empty(len(flat_x), dtype=np.float32)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        for start in range(0, len(flat_x), _CHUNK):
            part = slice(start, start + _CHUNK)
            out[part] = function(surface, flat_x[part], flat_y[part])
    return out.reshape(shape)


def _base_index(surface: Surface, nx: Index, ny: Index) -> Index:
    """0-based flat index of IRAF's ``first_point + (ny - 1) * len_coeff + nx``."""
    return surface.first_point + (ny - 1) * surface.coeff.shape[1] + nx - 1


def _nearest(surface: Surface, x: Array, y: Array) -> Array:
    nx, ny = _int(x + _HALF), _int(y + _HALF)
    return _take(surface, _base_index(surface, nx, ny))


def _linear(surface: Surface, x: Array, y: Array) -> Array:
    nx, ny = _int(x), _int(y)
    sx = x - nx.astype(np.float32)
    tx = _ONE - sx
    sy = y - ny.astype(np.float32)
    ty = _ONE - sy
    index = _base_index(surface, nx, ny)
    width = surface.coeff.shape[1]
    return (((tx * ty) * _take(surface, index) + (sx * ty) * _take(surface, index + 1))
            + (sy * tx) * _take(surface, index + width)) + (sx * sy) * _take(surface, index + width + 1)


def _second_differences(surface: Surface, index: Index) -> tuple[Array, Array, Array, Array]:
    """``c[i]``, ``c[i+1]`` and IRAF's ``cd20``, ``cd21`` for the row starting at ``index``."""
    c_m1, c_0 = _take(surface, index - 1), _take(surface, index)
    c_1, c_2 = _take(surface, index + 1), _take(surface, index + 2)
    cd20 = _SIXTH * ((c_1 - _TWO * c_0) + c_m1)
    cd21 = _SIXTH * ((c_2 - _TWO * c_1) + c_0)
    return c_0, c_1, cd20, cd21


def _poly3(surface: Surface, x: Array, y: Array) -> Array:
    nx, ny = _int(x), _int(y)
    sx = x - nx.astype(np.float32)
    tx = _ONE - sx
    sx2m1, tx2m1 = sx * sx - _ONE, tx * tx - _ONE
    sy = y - ny.astype(np.float32)
    ty = _ONE - sy
    width = surface.coeff.shape[1]
    first_row = _base_index(surface, nx, ny - 1)
    ztemp = []
    for j in range(4):
        c_0, c_1, cd20, cd21 = _second_differences(surface, first_row + j * width)
        ztemp.append(sx * (c_1 + sx2m1 * cd21) + tx * (c_0 + tx2m1 * cd20))
    cd20y = _SIXTH * ((ztemp[2] - _TWO * ztemp[1]) + ztemp[0])
    cd21y = _SIXTH * ((ztemp[3] - _TWO * ztemp[2]) + ztemp[1])
    return sy * (ztemp[2] + (sy * sy - _ONE) * cd21y) + ty * (ztemp[1] + (ty * ty - _ONE) * cd20y)


def _fourth(a: Array, b: Array, c: Array, d: Array, e: Array) -> Array:
    """``1/120 (a - 4 b + 6 c - 4 d + e)`` in IRAF's order."""
    return _ONE_120TH * ((((a - F32(4.0) * b) + F32(6.0) * c) - F32(4.0) * d) + e)


def _poly5(surface: Surface, x: Array, y: Array) -> Array:
    nx, ny = _int(x), _int(y)
    sx = x - nx.astype(np.float32)
    sx2 = sx * sx
    sx2m1, sx2m4 = sx2 - _ONE, sx2 - F32(4.0)
    tx = _ONE - sx
    tx2 = tx * tx
    tx2m1, tx2m4 = tx2 - _ONE, tx2 - F32(4.0)
    sy = y - ny.astype(np.float32)
    sy2 = sy * sy
    ty = _ONE - sy
    ty2 = ty * ty
    width = surface.coeff.shape[1]
    first_row = _base_index(surface, nx, ny - 2)
    ztemp = []
    for j in range(6):
        index = first_row + j * width
        c_m2, c_3 = _take(surface, index - 2), _take(surface, index + 3)
        c_0, c_1, cd20, cd21 = _second_differences(surface, index)
        c_m1, c_2 = _take(surface, index - 1), _take(surface, index + 2)
        cd40 = _fourth(c_m2, c_m1, c_0, c_1, c_2)
        cd41 = _fourth(c_m1, c_0, c_1, c_2, c_3)
        ztemp.append(sx * (c_1 + sx2m1 * (cd21 + sx2m4 * cd41)) + tx * (c_0 + tx2m1 * (cd20 + tx2m4 * cd40)))
    cd20y = _SIXTH * ((ztemp[3] - _TWO * ztemp[2]) + ztemp[1])
    cd21y = _SIXTH * ((ztemp[4] - _TWO * ztemp[3]) + ztemp[2])
    cd40y = _fourth(ztemp[0], ztemp[1], ztemp[2], ztemp[3], ztemp[4])
    cd41y = _fourth(ztemp[1], ztemp[2], ztemp[3], ztemp[4], ztemp[5])
    return (sy * (ztemp[3] + (sy2 - _ONE) * (cd21y + (sy2 - F32(4.0)) * cd41y))
            + ty * (ztemp[2] + (ty2 - _ONE) * (cd20y + (ty2 - F32(4.0)) * cd40y)))


def _bspline_weights(s: Array, t: Array) -> list[Array]:
    return [
        (t * t) * t,
        _ONE + t * (_THREE + t * (_THREE - _THREE * t)),
        _ONE + s * (_THREE + s * (_THREE - _THREE * s)),
        (s * s) * s,
    ]


def _spline3(surface: Surface, x: Array, y: Array) -> Array:
    nx, ny = _int(x), _int(y)
    sx = x - nx.astype(np.float32)
    sy = y - ny.astype(np.float32)
    bx = _bspline_weights(sx, _ONE - sx)
    by = _bspline_weights(sy, _ONE - sy)
    width = surface.coeff.shape[1]
    first_row = _base_index(surface, nx, ny - 1)
    accum = np.zeros(len(x), dtype=np.float32)
    for j in range(4):
        index = first_row + j * width
        total = (((_take(surface, index - 1) * bx[0] + _take(surface, index) * bx[1])
                  + _take(surface, index + 1) * bx[2]) + _take(surface, index + 2) * bx[3])
        accum = accum + total * by[j]
    return accum


def _sinc_window(surface: Surface, nx: Index, ny: Index) -> tuple[list[Index], list[Index]]:
    """Row and column numbers of the kernel, clamped to the block as IRAF's three loops do."""
    rows, cols = surface.data_shape
    nsinc = surface.nsinc
    col_numbers = [np.clip(nx - nsinc + k, 1, cols) for k in range(2 * nsinc + 1)]
    row_numbers = [np.clip(ny - nsinc + j, 1, rows) for j in range(2 * nsinc + 1)]
    return col_numbers, row_numbers


def _sinc_sum(surface: Surface, nx: Index, ny: Index, col_weights: list[Array],
              row_weights: list[Array] | None) -> Array:
    """``sum_j w_j sum_k w_k coeff[j, k]`` in IRAF's order (no row factor if ``row_weights`` is None)."""
    col_numbers, row_numbers = _sinc_window(surface, nx, ny)
    width = surface.coeff.shape[1]
    zfit = np.zeros(len(nx), dtype=np.float32)
    for j, row in enumerate(row_numbers):
        start = surface.first_point + (row - 1) * width - 1
        total = np.zeros(len(nx), dtype=np.float32)
        for k, col in enumerate(col_numbers):
            weight = col_weights[k] if row_weights is not None else col_weights[j * len(col_numbers) + k]
            total = total + weight * _take(surface, start + col)
        zfit = zfit + (row_weights[j] * total if row_weights is not None else total)
    return zfit


def _inside(surface: Surface, nx: Index, ny: Index) -> npt.NDArray[np.bool_]:
    rows, cols = surface.data_shape
    return (nx >= 1) & (nx <= cols) & (ny >= 1) & (ny <= rows)


def _sinc(surface: Surface, x: Array, y: Array) -> Array:
    nsinc = surface.nsinc
    nconv = 2 * nsinc + 1
    sconst = _sinc_const(nsinc)
    sign = _ONE if nsinc % 2 == 0 else F32(-1.0)
    taper = np.zeros(nconv, dtype=np.float32)
    for j in range(-nsinc, nsinc + 1):
        dx2 = (sconst * F32(j)) * F32(j)
        taper[j + nsinc] = sign * _taper_poly(_f32(dx2))[()]
        sign = -sign
    nx, ny = _nint(x), _nint(y)
    inside = _inside(surface, nx, ny)
    nx, ny = np.where(inside, nx, 1), np.where(inside, ny, 1)
    dx = x - nx.astype(np.float32)
    dy = y - ny.astype(np.float32)
    dxn = F32(1 + nsinc) + dx
    dyn = F32(1 + nsinc) + dy
    col_weights, row_weights = [], []
    sumx = np.zeros(len(x), dtype=np.float32)
    sumy = np.zeros(len(x), dtype=np.float32)
    for j in range(1, nconv + 1):
        ax, ay = dxn - F32(j), dyn - F32(j)
        px = np.where(ax == 0, _ONE, np.where(dx == 0, F32(0.0), taper[j - 1] / ax)).astype(np.float32)
        py = np.where(ay == 0, _ONE, np.where(dy == 0, F32(0.0), taper[j - 1] / ay)).astype(np.float32)
        col_weights.append(px)
        row_weights.append(py)
        sumx = sumx + px
        sumy = sumy + py
    zfit = (_sinc_sum(surface, nx, ny, col_weights, row_weights) / sumx) / sumy
    exact = (np.abs(dx) < DX) & (np.abs(dy) < DY)
    zfit = np.where(exact, _take(surface, _base_index(surface, nx, ny)), zfit)
    return np.where(inside, zfit, F32(0.0)).astype(np.float32)


def _lsinc(surface: Surface, x: Array, y: Array) -> Array:
    assert surface.xtable is not None and surface.ytable is not None
    # IRAF's ii_bilsinc also sets the pixel value for positions within DX/DY of a
    # pixel centre, but then overwrites it with the table sum; so does this port.
    xc, yc = _nint(x), _nint(y)
    inside = _inside(surface, xc, yc)
    xc, yc = np.where(inside, xc, 1), np.where(inside, yc, 1)
    dx = np.where(inside, x - xc.astype(np.float32), F32(0.0)).astype(np.float32)  # outside: any valid entry
    dy = np.where(inside, y - yc.astype(np.float32), F32(0.0)).astype(np.float32)
    nxincr, nyincr = len(surface.xtable), len(surface.ytable)
    lutx = np.zeros(len(x), np.int64) if nxincr == 1 else _nint((-dx + _HALF) * F32(nxincr - 1))
    luty = np.zeros(len(x), np.int64) if nyincr == 1 else _nint((-dy + _HALF) * F32(nyincr - 1))
    # IRAF's 2-D table holds fx[k] * fy[j]; multiplying here gives the same float32 values.
    fx, fy = surface.xtable[lutx], surface.ytable[luty]
    nconv = fx.shape[1]
    weights = [fx[:, k] * fy[:, j] for j in range(nconv) for k in range(nconv)]
    zfit = _sinc_sum(surface, xc, yc, weights, None)
    return np.where(inside, zfit, F32(0.0)).astype(np.float32)


def _drizzle(surface: Surface, x: Array, y: Array) -> Array:
    xfrac, yfrac = F32(surface.pixfrac[0]), F32(surface.pixfrac[1])
    zero = F32(0.0)
    dxfrac = max(zero, min(_ONE, _ONE - xfrac))
    hxfrac = max(zero, min(_HALF, dxfrac / _TWO))
    dhxfrac = max(_HALF, min(_ONE, _ONE - hxfrac))
    dyfrac = max(zero, min(_ONE, _ONE - yfrac))
    hyfrac = max(zero, min(_HALF, dyfrac / _TWO))
    dhyfrac = max(_HALF, min(_ONE, _ONE - hyfrac))
    nearax, nearbx = _nint(x.min(axis=1)), _nint(x.max(axis=1))
    nearay, nearby = _nint(y.min(axis=1)), _nint(y.max(axis=1))
    width = surface.coeff.shape[1]
    accum = np.zeros(len(x), dtype=np.float32)
    waccum = np.zeros(len(x), dtype=np.float32)
    for dj in range(int((nearby - nearay).max(initial=0)) + 1):
        jj = nearay + dj
        py = (y - jj[:, None].astype(np.float32)) + _HALF
        for di in range(int((nearbx - nearax).max(initial=0)) + 1):
            ii = nearax + di
            valid = (jj <= nearby) & (ii <= nearbx)
            px = (x - ii[:, None].astype(np.float32)) + _HALF
            ovlap = np.zeros(len(x), dtype=np.float32)
            for kk in range(4):
                term, skip = _drizzle_edge(px[:, kk], px[:, (kk + 1) % 4], py[:, kk], py[:, (kk + 1) % 4],
                                           hxfrac, dhxfrac, yfrac, dyfrac, hyfrac, dhyfrac)
                ovlap = np.where(skip, ovlap, ovlap + term).astype(np.float32)
            index = np.where(valid, surface.first_point + (jj - 1) * width + ii - 1, surface.first_point)
            accum = np.where(valid, accum + _take(surface, index) * ovlap, accum).astype(np.float32)
            waccum = np.where(valid, waccum + ovlap, waccum).astype(np.float32)
    return np.where(waccum == 0, F32(surface.badval), accum / waccum).astype(np.float32)


def _drizzle_edge(x1: Array, x2: Array, y1: Array, y2: Array, hxfrac: np.float32, dhxfrac: np.float32,
                  yfrac: np.float32, dyfrac: np.float32, hyfrac: np.float32,
                  dhyfrac: np.float32) -> tuple[Array, npt.NDArray[np.bool_]]:
    """One edge of IRAF's ``ii_bidriz`` overlap sum: its signed area term, and where IRAF skips it."""
    dx = x2 - x1
    skip = dx == 0
    xmin = np.where(x1 < x2, x1, x2)
    xmax = np.where(x1 < x2, x2, x1)
    skip |= (xmin >= dhxfrac) | (xmax <= hxfrac)
    xmin = np.maximum(xmin, hxfrac)
    xmax = np.minimum(xmax, dhxfrac)
    negdx = dx < 0
    m = (y2 - y1) / dx
    c = y1 - m * x1
    ymin = m * xmin + c
    ymax = m * xmax + c
    skip |= (ymin <= hyfrac) & (ymax <= hyfrac)
    low_min, low_max = ymin < hyfrac, ymax < hyfrac
    xmin = np.where(low_min, (hyfrac - c) / m, xmin)
    ymin = np.where(low_min, hyfrac, ymin)
    xmax = np.where(low_max, (hyfrac - c) / m, xmax)
    ymax = np.where(low_max, hyfrac, ymax)
    top = (ymin >= dhyfrac) & (ymax >= dhyfrac)
    middle = ~top & (ymin <= dhyfrac) & (ymax <= dhyfrac)
    top_term = np.where(negdx, (xmin - xmax) * yfrac, (xmax - xmin) * yfrac)
    middle_term = np.where(negdx, (_HALF * (xmin - xmax)) * ((ymax + ymin) - dyfrac),
                           (_HALF * (xmax - xmin)) * ((ymax + ymin) - dyfrac))
    xtop = (dhyfrac - c) / m
    rising = ((_HALF * (xtop - xmin)) * ((ymin + _ONE) - _THREE * hyfrac)) + (xmax - xtop) * yfrac
    falling = ((_HALF * (xmax - xtop)) * ((ymax + _ONE) - _THREE * hyfrac)) + (xtop - xmin) * yfrac
    mixed = np.where(ymin < dhyfrac, rising, falling)
    mixed_term = np.where(negdx, -mixed, mixed)
    term = np.where(top, top_term, np.where(middle, middle_term, mixed_term)).astype(np.float32)
    return term, skip


_EVALUATORS = {
    "nearest": _nearest, "linear": _linear, "poly3": _poly3, "poly5": _poly5, "spline3": _spline3,
    "sinc": _sinc, "lsinc": _lsinc, "drizzle": _drizzle,
}
