"""Calibration: zero, dark and flat correction, cosmic-ray cleaning and combining.

Corrections follow IRAF ``ccdproc``: each writes IRAF's keyword (``ZEROCOR``,
``DARKCOR``, ``FLATCOR``) and refuses to run twice unless ``force=True``, so
images calibrated by IRAF are recognised too. Darks are scaled by exposure:
``DARKTIME`` when both images have it, else ``EXPTIME``. Flats are divided by
their mean first. Results are float32 with the science image's header and WCS.

Combining follows IRAF ``imcombine`` and its ``zerocombine``/``darkcombine``/
``flatcombine`` presets.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

import ccdproc
import numpy as np
from astropy import units as u
from astropy.io import fits
from astropy.nddata import CCDData

from myraflib import _imcombine
from myraflib.errors import HeaderKeyError
from myraflib.utils import Checker

logger = logging.getLogger(__name__)

ZERO_KEY, DARK_KEY, FLAT_KEY = "ZEROCOR", "DARKCOR", "FLATCOR"
EXPOSURE_KEYS = ("DARKTIME", "EXPTIME")

COMBINE_METHODS = ("average", "median", "sum")
REJECTIONS = ("none", "minmax", "avsigclip", "sigclip")
SCALINGS = ("none", "mode", "median", "mean", "exposure")

# IRAF defaults (imcombine and its presets); checked against IRAF's parameter files in phase 0.
PRESETS: dict[str, dict[str, Any]] = {
    "plain": {"method": "average", "reject": "none", "scale": "none"},
    "zero": {"method": "average", "reject": "minmax", "nlow": 0, "nhigh": 1, "scale": "none"},
    "dark": {"method": "average", "reject": "minmax", "nlow": 0, "nhigh": 1, "scale": "exposure"},
    "flat": {"method": "average", "reject": "avsigclip", "nlow": 1, "nhigh": 1, "nkeep": 1, "scale": "mode",
             "blank": 1.0},
}


# ----- corrections ---------------------------------------------------------------


def _finish(result: CCDData, science: CCDData, key: str, note: str) -> CCDData:
    """Return ``result`` as float32 with the science image's header and WCS, and IRAF's keyword set."""
    header = fits.Header(science.meta) if science.meta else fits.Header()
    header[key] = note
    uncertainty = result.uncertainty
    if uncertainty is not None:
        uncertainty = type(uncertainty)(np.asarray(uncertainty.array, dtype=np.float32))
    return CCDData(
        np.asarray(result.data, dtype=np.float32), unit=result.unit, meta=header,
        wcs=science.wcs.deepcopy() if science.wcs is not None else None,
        mask=result.mask, uncertainty=uncertainty,
    )


def _as_float(ccd: CCDData) -> CCDData:
    """Return a float64 copy, so ccdproc never works in integers."""
    return CCDData(np.asarray(ccd.data, dtype=np.float64), unit=ccd.unit, meta=ccd.meta, wcs=ccd.wcs,
                   mask=ccd.mask, uncertainty=ccd.uncertainty)


def zero_correction(ccd: CCDData, zero: CCDData, zero_name: str, force: bool = False) -> CCDData:
    """Return ``ccd - zero``."""
    Checker.not_corrected(ccd.meta, ZERO_KEY, "zero", force)
    Checker.shape(ccd.shape, zero.shape, "zero")
    result = ccdproc.subtract_bias(_as_float(ccd), _as_float(zero))
    return _finish(result, ccd, ZERO_KEY, f"Zero level correction image is {zero_name}")


def exposure_of(ccd: CCDData, key: str) -> float:
    """Return the exposure time in header keyword ``key``."""
    try:
        return float(ccd.meta[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise HeaderKeyError(f"header keyword {key!r} is missing or not a number") from exc


def dark_scale(ccd: CCDData, dark: CCDData, exposure: str | None) -> float:
    """Return the factor the dark is multiplied by before subtracting.

    ``exposure="auto"``: ``DARKTIME`` if both images have it, else ``EXPTIME``
    if both have it, else 1 (logged). A keyword name uses that keyword;
    ``None`` means no scaling.
    """
    if exposure is None:
        return 1.0
    if exposure == "auto":
        for key in EXPOSURE_KEYS:
            if ccd.meta and dark.meta and key in ccd.meta and key in dark.meta:
                return exposure_of(ccd, key) / exposure_of(dark, key)
        logger.warning("no DARKTIME or EXPTIME in both images; the dark is not scaled")
        return 1.0
    return exposure_of(ccd, exposure) / exposure_of(dark, exposure)


def dark_correction(ccd: CCDData, dark: CCDData, dark_name: str, exposure: str | None = "auto",
                    force: bool = False) -> CCDData:
    """Return ``ccd - dark × scale`` (see :func:`dark_scale`)."""
    Checker.not_corrected(ccd.meta, DARK_KEY, "dark", force)
    Checker.shape(ccd.shape, dark.shape, "dark")
    scale = dark_scale(ccd, dark, exposure)
    result = ccdproc.subtract_dark(_as_float(ccd), _as_float(dark), dark_exposure=1 * u.s,
                                   data_exposure=scale * u.s, scale=True)
    note = f"Dark current image is {dark_name}" + (f" scaled by {scale:g}" if scale != 1 else "")
    return _finish(result, ccd, DARK_KEY, note)


def flat_correction(ccd: CCDData, flat: CCDData, flat_name: str, force: bool = False) -> CCDData:
    """Return ``ccd / (flat / mean(flat))``."""
    Checker.not_corrected(ccd.meta, FLAT_KEY, "flat", force)
    Checker.shape(ccd.shape, flat.shape, "flat")
    result = ccdproc.flat_correct(_as_float(ccd), _as_float(flat))
    return _finish(result, ccd, FLAT_KEY, f"Flat field image is {flat_name}")


# ----- cosmic rays ---------------------------------------------------------------


def cosmic_clean(ccd: CCDData, **params: Any) -> CCDData:
    """Return ``ccd`` cleaned with L.A.Cosmic (astroscrappy, through ccdproc).

    ``params`` go to ``ccdproc.cosmicray_lacosmic`` unchanged. The cosmic-ray
    pixels are added to the mask.
    """
    result = ccdproc.cosmicray_lacosmic(_as_float(ccd), **params)
    header = fits.Header(ccd.meta) if ccd.meta else fits.Header()
    return CCDData(
        np.asarray(result.data, dtype=np.float32), unit=result.unit, meta=header,
        wcs=ccd.wcs.deepcopy() if ccd.wcs is not None else None,
        mask=result.mask, uncertainty=result.uncertainty,
    )


# ----- combining -----------------------------------------------------------------


def scale_factors(ccds: Sequence[CCDData], scale: str, exposure: str = "EXPTIME") -> np.ndarray:
    """Return IRAF's scale factors: each image's level divided by the mean level.

    Levels are the ``exposure`` keyword (at least 0.001 s, as IRAF), or
    IRAF's ``mode``, ``median`` or ``mean`` of a sample of the unmasked pixels.
    Images are divided by their factor, so the result has the mean level. A
    level <= 0 turns scaling off with a warning, as in IRAF.
    """
    if scale == "none":
        return np.ones(len(ccds), dtype=np.float32)
    if scale == "exposure":
        levels = [max(0.001, exposure_of(ccd, exposure)) for ccd in ccds]
    else:
        integer = _imcombine.is_short([ccd.data for ccd in ccds])
        levels = [float(_imcombine.statistic(ccd.data, scale, ccd.mask, integer)) for ccd in ccds]
    if not np.all(np.isfinite(levels)):
        raise ValueError(f"cannot scale by {scale}: an image has an undefined level")
    return _imcombine.normalise(levels)[0]


def _output_header(ccds: Sequence[CCDData], scales: np.ndarray) -> fits.Header:
    """The first image's header with IRAF's ``NCOMBINE``, ``EXPTIME`` and ``DARKTIME`` (mean exposures)."""
    first = ccds[0]
    header = fits.Header(first.meta) if first.meta else fits.Header()
    header["NCOMBINE"] = len(ccds)
    exposures = [ccd.meta.get("EXPTIME") if ccd.meta else None for ccd in ccds]
    if all(isinstance(value, (int, float)) for value in exposures):
        header["EXPTIME"] = float(_imcombine.mean_exposure([float(v) for v in exposures if v is not None], scales))
        darks = [ccd.meta.get("DARKTIME", value) for ccd, value in zip(ccds, exposures)]
        if any("DARKTIME" in ccd.meta for ccd in ccds) and all(isinstance(v, (int, float)) for v in darks):
            header["DARKTIME"] = float(_imcombine.mean_exposure(darks, scales))
    return header


def combine(
    ccds: Sequence[CCDData],
    method: str = "average",
    reject: str = "none",
    scale: str = "none",
    nlow: int = 1,
    nhigh: int = 1,
    nkeep: int = 1,
    lsigma: float = 3.0,
    hsigma: float = 3.0,
    blank: float = 0.0,
    exposure: str = "EXPTIME",
) -> CCDData:
    """Return the images in ``ccds`` combined pixel by pixel, as IRAF ``combine``.

    - ``method``: ``average``, ``median`` or ``sum``.
    - ``reject``: ``none``; ``minmax`` drops the ``nlow`` lowest and ``nhigh``
      highest values of each pixel; ``avsigclip`` is IRAF's averaged sigma
      clipping about the median (``mclip=yes``), keeping at least ``nkeep``
      values; ``sigclip`` is ccdproc's sigma clipping about the median (not
      IRAF's).
    - ``scale``: ``none``, ``mode``, ``median``, ``mean`` or ``exposure``
      (the ``exposure`` keyword); see :func:`scale_factors`.

    Masked pixels are left out; pixels with no values get ``blank`` and are
    masked. The result is float32 with the first image's header and WCS;
    ``EXPTIME`` and ``DARKTIME`` become the mean exposures, as IRAF writes them.
    """
    Checker.choice("method", method, COMBINE_METHODS)
    Checker.choice("reject", reject, REJECTIONS)
    Checker.choice("scale", scale, SCALINGS)
    if not ccds:
        raise ValueError("nothing to combine")
    first = ccds[0]
    for index, ccd in enumerate(ccds[1:], start=2):
        Checker.shape(first.shape, ccd.shape, f"image {index}")
    if reject == "minmax" and nlow + nhigh >= len(ccds):
        raise ValueError(f"minmax rejection of {nlow}+{nhigh} values leaves nothing from {len(ccds)} images")

    if nkeep < 0:  # IRAF: a negative nkeep is the number that may be rejected
        nkeep = max(0, len(ccds) + nkeep)
    scales = scale_factors(ccds, scale, exposure)
    if reject == "sigclip":
        combiner = ccdproc.Combiner([_as_float(ccd) for ccd in ccds], dtype=np.float64)
        if scale != "none":
            combiner.scaling = 1.0 / scales.astype(np.float64)
        combiner.sigma_clipping(low_thresh=lsigma, high_thresh=hsigma, func="median", dev_func="std")
        result = {"average": combiner.average_combine, "median": combiner.median_combine,
                  "sum": combiner.sum_combine}[method]()
        data = np.asarray(result.data, dtype=np.float32)
        mask = result.mask if result.mask is not None and np.any(result.mask) else None
    else:
        _, doscale, doscale1 = _imcombine.normalise(scales)
        masks = None
        if any(ccd.mask is not None for ccd in ccds):
            masks = np.stack([np.zeros(first.shape, bool) if ccd.mask is None else np.asarray(ccd.mask, bool)
                              for ccd in ccds])
        data, counts = _imcombine.combine(
            np.stack([np.asarray(ccd.data) for ccd in ccds]), masks, method, reject, scales, doscale, doscale1,
            nlow=nlow, nhigh=nhigh, nkeep=nkeep, lsigma=lsigma, hsigma=hsigma, blank=blank,
            integer=_imcombine.is_short([ccd.data for ccd in ccds]))
        mask = counts == 0 if np.any(counts == 0) else None
    return CCDData(
        data, unit=first.unit, meta=_output_header(ccds, scales),
        wcs=first.wcs.deepcopy() if first.wcs is not None else None, mask=mask,
    )
