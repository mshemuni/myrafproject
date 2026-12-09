"""Geometry: crop, bin, shift and rotate, with the WCS carried along exactly.

Pixel positions are 0-based ``(x, y)`` = (column, row). Every operation is an
affine map of pixel coordinates, ``p' = M p + t``. The image is resampled by
looking up, for each output pixel, the input position ``M⁻¹ (p' - t)``; the
WCS is updated with the same map (see :func:`transform_wcs`), so a sky
position keeps its RA/Dec through any transform.

When every looked-up position is a whole pixel (crop, integer shift, 90°
rotation) pixels are copied exactly and keep their type; otherwise they are
interpolated and the result is float32.
"""

from __future__ import annotations

import logging

import numpy as np
import numpy.typing as npt
from astropy.nddata import CCDData, StdDevUncertainty
from astropy.wcs import WCS, Sip
from scipy import ndimage
from scipy.signal import convolve2d

from myraflib.errors import MYRafError
from myraflib.utils import Checker

logger = logging.getLogger(__name__)

INTERPOLANTS = ("nearest", "linear", "poly3", "poly5", "spline3", "sinc", "lsinc", "drizzle")
BOUNDARIES = ("nearest", "constant", "reflect", "wrap")
BIN_METHODS = ("average", "sum")

# Fast path: scipy spline order for each interpolant it can do.
_SPLINE_ORDER = {"nearest": 0, "linear": 1, "spline3": 3}
# Boundary names (IRAF) -> scipy modes. IRAF's "reflect" mirrors about the edge pixel.
_SCIPY_MODE = {"nearest": "nearest", "constant": "grid-constant", "reflect": "mirror", "wrap": "grid-wrap"}
# Positions closer than this to a whole pixel count as whole (exact copy).
_WHOLE_PIXEL = 1e-9

Matrix = npt.NDArray[np.float64]


# ----- WCS -------------------------------------------------------------------


def _compose(coefficients: Matrix, linear: Matrix) -> Matrix:
    """Return the coefficients of ``P(L · u')`` for a 2-D polynomial ``P`` (``c[p, q]`` of ``u^p v^q``)."""
    size = coefficients.shape[0]
    u_form = np.zeros((2, 2))
    u_form[1, 0], u_form[0, 1] = linear[0, 0], linear[0, 1]
    v_form = np.zeros((2, 2))
    v_form[1, 0], v_form[0, 1] = linear[1, 0], linear[1, 1]
    u_powers, v_powers = [np.ones((1, 1))], [np.ones((1, 1))]
    for _ in range(1, size):
        u_powers.append(convolve2d(u_powers[-1], u_form))
        v_powers.append(convolve2d(v_powers[-1], v_form))
    out = np.zeros((size, size))
    for p, q in zip(*np.nonzero(coefficients), strict=True):
        term = convolve2d(u_powers[p], v_powers[q])
        out[: term.shape[0], : term.shape[1]] += coefficients[p, q] * term
    return out


def _transform_distortion(a: Matrix, b: Matrix, matrix: Matrix, inverse: Matrix) -> tuple[Matrix, Matrix]:
    """Return ``(A', B')`` with ``f'(u') = M · f(M⁻¹ u')`` for the distortion ``f = (A, B)``."""
    a_in, b_in = _compose(a, inverse), _compose(b, inverse)
    return matrix[0, 0] * a_in + matrix[0, 1] * b_in, matrix[1, 0] * a_in + matrix[1, 1] * b_in


def transform_wcs(wcs: WCS, matrix: Matrix, offset: npt.ArrayLike, shape: tuple[int, int]) -> WCS:
    """Return the WCS of an image whose pixels moved by ``p' = M p + t``.

    The linear part becomes ``CD' = CD · M⁻¹`` and ``CRPIX`` moves with the map.
    SIP terms are recomputed exactly: ``f'(u') = M · f(M⁻¹ u')`` for both the
    forward (``A``, ``B``) and inverse (``AP``, ``BP``) polynomials. TPV-style
    distortion (``PV`` keywords) acts after ``CD`` and needs no change.
    """
    if wcs.cpdis1 is not None or wcs.cpdis2 is not None or wcs.det2im1 is not None or wcs.det2im2 is not None:
        raise MYRafError("lookup-table distortions (CPDIS/D2IM) cannot be carried through a transform yet")
    inverse = np.linalg.inv(matrix)
    shift = np.asarray(offset, dtype=np.float64)
    new = wcs.deepcopy()
    crpix = matrix @ (np.asarray(wcs.wcs.crpix, dtype=np.float64) - 1) + shift + 1
    new.wcs.crpix = crpix
    if wcs.wcs.has_cd():
        new.wcs.cd = wcs.wcs.cd @ inverse
    else:
        new.wcs.pc = wcs.wcs.get_pc() @ inverse
    if wcs.sip is not None:
        sip = wcs.sip
        a, b = _transform_distortion(sip.a, sip.b, matrix, inverse)
        ap = bp = None
        if sip.ap is not None and sip.bp is not None:
            ap, bp = _transform_distortion(sip.ap, sip.bp, matrix, inverse)
        new.sip = Sip(a, b, ap, bp, crpix)
    new.pixel_shape = (shape[1], shape[0])
    new.wcs.set()
    return new


# ----- resampling --------------------------------------------------------------


def _check_resampling(interpolant: str, boundary: str, match_iraf: bool) -> None:
    Checker.choice("interpolant", interpolant, INTERPOLANTS)
    Checker.choice("boundary", boundary, BOUNDARIES)
    if match_iraf:
        raise NotImplementedError("match_iraf=True needs the IRAF interpolants (_interp.py), not written yet")
    if interpolant not in _SPLINE_ORDER:
        raise ValueError(
            f"interpolant={interpolant!r} has no fast equivalent; use one of "
            f"{', '.join(map(repr, _SPLINE_ORDER))}, or match_iraf=True"
        )


def _boundary_index(index: npt.NDArray[np.int64], size: int, boundary: str) -> npt.NDArray[np.int64]:
    """Map whole-pixel indices outside ``0..size-1`` back inside, as the boundary mode says."""
    if boundary == "wrap":
        return np.mod(index, size)
    if boundary == "reflect":
        if size == 1:
            return np.zeros_like(index)
        period = 2 * (size - 1)
        folded = np.mod(index, period)
        return np.where(folded < size, folded, period - folded)
    return np.clip(index, 0, size - 1)  # nearest; constant pixels are filled afterwards


def _gather(
    array: npt.NDArray[np.generic], rows: npt.NDArray[np.int64], cols: npt.NDArray[np.int64],
    boundary: str, constant: float,
) -> npt.NDArray[np.generic]:
    """Copy pixels at whole positions, applying the boundary mode."""
    height, width = array.shape
    out = array[_boundary_index(rows, height, boundary), _boundary_index(cols, width, boundary)]
    if boundary == "constant":
        outside = (rows < 0) | (rows >= height) | (cols < 0) | (cols >= width)
        if np.any(outside):
            if not np.can_cast(np.min_scalar_type(constant), out.dtype, "same_kind") or (
                np.issubdtype(out.dtype, np.integer) and not float(constant).is_integer()
            ):
                out = out.astype(np.float32)
            out[outside] = constant
    return out


def _resample(ccd: CCDData, matrix: Matrix, offset: npt.ArrayLike, shape: tuple[int, int],
              interpolant: str, boundary: str, constant: float) -> CCDData:
    """Return ``ccd`` moved by ``p' = M p + t`` onto an output grid of ``shape``."""
    inverse = np.linalg.inv(matrix)
    shift = np.asarray(offset, dtype=np.float64)
    out_rows, out_cols = np.indices(shape, dtype=np.float64)
    out_xy = np.stack([out_cols.ravel(), out_rows.ravel()]) - shift[:, None]
    in_x, in_y = inverse @ out_xy
    in_x, in_y = in_x.reshape(shape), in_y.reshape(shape)
    near_x, near_y = np.rint(in_x), np.rint(in_y)
    whole = np.all(np.abs(in_x - near_x) < _WHOLE_PIXEL) and np.all(np.abs(in_y - near_y) < _WHOLE_PIXEL)
    rows, cols = near_y.astype(np.int64), near_x.astype(np.int64)

    if whole:
        data = _gather(np.asarray(ccd.data), rows, cols, boundary, constant)
        std = None
        if ccd.uncertainty is not None:
            std = _gather(_std_array(ccd), rows, cols, boundary, 0.0).astype(np.float32)
    else:
        order = _SPLINE_ORDER[interpolant]
        mode = _SCIPY_MODE[boundary]
        coordinates = np.stack([in_y, in_x])
        data = ndimage.map_coordinates(np.asarray(ccd.data, dtype=np.float64), coordinates, order=order,
                                       mode=mode, cval=constant).astype(np.float32)
        std = None
        if ccd.uncertainty is not None:
            std = ndimage.map_coordinates(_std_array(ccd).astype(np.float64), coordinates, order=order,
                                          mode=mode, cval=0.0).astype(np.float32)
    mask = None
    if ccd.mask is not None:
        mask = np.asarray(_gather(np.asarray(ccd.mask, bool), rows, cols, boundary, False), dtype=bool)
    wcs = transform_wcs(ccd.wcs, matrix, shift, shape) if ccd.wcs is not None else None
    return _new_ccd(ccd, data, wcs, mask, std)


def _std_array(ccd: CCDData) -> npt.NDArray[np.float32]:
    unc = ccd.uncertainty
    if not isinstance(unc, StdDevUncertainty):
        unc = unc.represent_as(StdDevUncertainty)
    return np.asarray(unc.array, dtype=np.float32)


def _new_ccd(ccd: CCDData, data: npt.NDArray[np.generic], wcs: WCS | None,
             mask: npt.NDArray[np.bool_] | None, std: npt.NDArray[np.float32] | None) -> CCDData:
    return CCDData(
        data, unit=ccd.unit, meta=ccd.meta.copy() if ccd.meta else None, wcs=wcs, mask=mask,
        uncertainty=StdDevUncertainty(std) if std is not None else None,
    )


# ----- operations --------------------------------------------------------------


def crop(ccd: CCDData, x: int, y: int, width: int, height: int) -> CCDData:
    """Return the ``width`` x ``height`` part of ``ccd`` whose first pixel is ``(x, y)``."""
    full_height, full_width = ccd.shape
    if width < 1 or height < 1:
        raise ValueError("width and height must be at least 1")
    if x < 0 or y < 0 or x + width > full_width or y + height > full_height:
        raise ValueError(f"crop ({x}, {y}, {width}, {height}) is outside the image ({full_width} x {full_height})")
    rows, cols = slice(y, y + height), slice(x, x + width)
    data = np.asarray(ccd.data)[rows, cols].copy()
    mask = np.asarray(ccd.mask)[rows, cols].copy() if ccd.mask is not None else None
    std = _std_array(ccd)[rows, cols].copy() if ccd.uncertainty is not None else None
    wcs = transform_wcs(ccd.wcs, np.eye(2), (-x, -y), data.shape) if ccd.wcs is not None else None
    return _new_ccd(ccd, data, wcs, mask, std)


def bin_image(ccd: CCDData, factor_x: int, factor_y: int, method: str = "average") -> CCDData:
    """Return ``ccd`` binned by ``factor_x`` x ``factor_y`` pixels (like IRAF ``blkavg``).

    Edge blocks that are not full use the pixels they have. Masked pixels are
    still included; a block is masked if any of its pixels is.
    """
    Checker.choice("method", method, BIN_METHODS)
    if factor_x < 1 or factor_y < 1:
        raise ValueError("bin factors must be at least 1")
    height, width = ccd.shape
    out_shape = (-(-height // factor_y), -(-width // factor_x))
    row_index = np.arange(height) // factor_y
    col_index = np.arange(width) // factor_x
    labels = (row_index[:, None] * out_shape[1] + col_index[None, :]).ravel()
    count = np.bincount(labels, minlength=out_shape[0] * out_shape[1])

    def block_sum(values: npt.NDArray[np.generic]) -> npt.NDArray[np.float64]:
        return np.bincount(labels, weights=np.asarray(values, np.float64).ravel(), minlength=count.size)

    total = block_sum(np.asarray(ccd.data))
    data = (total / count if method == "average" else total).reshape(out_shape).astype(np.float32)
    std = None
    if ccd.uncertainty is not None:
        root = np.sqrt(block_sum(_std_array(ccd).astype(np.float64) ** 2))
        std = (root / count if method == "average" else root).reshape(out_shape).astype(np.float32)
    mask = None
    if ccd.mask is not None:
        mask = (block_sum(np.asarray(ccd.mask, bool)) > 0).reshape(out_shape)
    matrix = np.diag([1 / factor_x, 1 / factor_y])
    offset = (-(factor_x - 1) / (2 * factor_x), -(factor_y - 1) / (2 * factor_y))
    wcs = transform_wcs(ccd.wcs, matrix, offset, out_shape) if ccd.wcs is not None else None
    return _new_ccd(ccd, data, wcs, mask, std)


def shift(ccd: CCDData, x_shift: float, y_shift: float, interpolant: str = "linear",
          boundary: str = "nearest", constant: float = 0.0, match_iraf: bool = False) -> CCDData:
    """Return ``ccd`` moved by ``(x_shift, y_shift)`` pixels; the size stays the same."""
    _check_resampling(interpolant, boundary, match_iraf)
    return _resample(ccd, np.eye(2), (x_shift, y_shift), ccd.shape, interpolant, boundary, constant)


def rotation_matrix(angle: float) -> Matrix:
    """Return the matrix that turns pixel positions ``angle`` degrees counter-clockwise (y up)."""
    turns = angle / 90
    if float(turns).is_integer():  # exact for multiples of 90°
        cos, sin = [(1, 0), (0, 1), (-1, 0), (0, -1)][int(turns) % 4]
    else:
        radians = np.deg2rad(angle)
        cos, sin = np.cos(radians), np.sin(radians)
    return np.array([[cos, -sin], [sin, cos]], dtype=np.float64)


def rotate(ccd: CCDData, angle: float, interpolant: str = "linear", boundary: str = "nearest",
           constant: float = 0.0, match_iraf: bool = False) -> CCDData:
    """Return ``ccd`` turned ``angle`` degrees counter-clockwise about its centre (like IRAF ``rotate``).

    The output has the same size as the input.
    """
    _check_resampling(interpolant, boundary, match_iraf)
    matrix = rotation_matrix(angle)
    height, width = ccd.shape
    centre = np.array([(width - 1) / 2, (height - 1) / 2])
    offset = centre - matrix @ centre
    return _resample(ccd, matrix, offset, ccd.shape, interpolant, boundary, constant)
