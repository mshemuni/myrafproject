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
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import ccdproc
import numpy as np
from astropy import units as u
from astropy.io import fits
from astropy.nddata import CCDData, InverseVariance, NDUncertainty, VarianceUncertainty

from myraflib import _header, _imcombine
from myraflib.errors import HeaderKeyError
from myraflib.utils import Checker

logger = logging.getLogger(__name__)

ZERO_KEY, DARK_KEY, FLAT_KEY = "ZEROCOR", "DARKCOR", "FLATCOR"
EXPOSURE_KEYS = ("DARKTIME", "EXPTIME")

Outline = tuple[Mapping[str, Any], tuple[int, ...], u.UnitBase]  # an image's header, shape and unit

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
    header = _header.copied(science.meta)
    header[key] = note
    return CCDData(
        np.asarray(result.data, dtype=np.float32), unit=result.unit, meta=header,
        wcs=science.wcs.deepcopy() if science.wcs is not None else None,
        mask=result.mask, uncertainty=_scaled(result.uncertainty, 1.0),
    )


def _as_float(ccd: CCDData) -> CCDData:
    """Return a float64 copy, so ccdproc never works in integers."""
    return CCDData(np.asarray(ccd.data, dtype=np.float64), unit=ccd.unit, meta=ccd.meta, wcs=ccd.wcs,
                   mask=ccd.mask, uncertainty=ccd.uncertainty)


def zero_correction(ccd: CCDData, zero: CCDData, zero_name: str, force: bool = False) -> CCDData:
    """Return ``ccd - zero``."""
    Checker.not_corrected(ccd.meta, ZERO_KEY, "zero", force)
    Checker.shape(ccd.shape, zero.shape, "zero")
    Checker.unit(ccd.unit, zero.unit, "zero", convert=True)
    result = ccdproc.subtract_bias(_as_float(ccd), _as_float(zero))
    return _finish(result, ccd, ZERO_KEY, f"Zero level correction image is {zero_name}")


def exposure_of(header: Mapping[str, Any], key: str) -> float:
    """Return the exposure time in header keyword ``key``."""
    try:
        return float(header[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise HeaderKeyError(f"header keyword {key!r} is missing or not a number") from exc


def _scale_key(header: Mapping[str, Any], dark: Mapping[str, Any], exposure: str | None) -> str | None:
    """Return the keyword the dark is scaled by, or ``None`` when it is not."""
    if exposure != "auto":
        return exposure
    return next((key for key in EXPOSURE_KEYS if key in header and key in dark), None)


def dark_scale(header: Mapping[str, Any], dark: Mapping[str, Any], exposure: str | None) -> float:
    """Return the factor the dark is multiplied by before subtracting.

    ``exposure="auto"``: ``DARKTIME`` if both images have it, else ``EXPTIME``
    if both have it, else 1 (logged). A keyword name uses that keyword;
    ``None`` means no scaling. ``header`` and ``dark`` are the headers.
    """
    key = _scale_key(header, dark, exposure)
    if key is None:
        if exposure is not None:
            logger.warning("no DARKTIME or EXPTIME in both images; the dark is not scaled")
        return 1.0
    of_dark = exposure_of(dark, key)
    if not of_dark:
        raise HeaderKeyError(f"the dark's {key} is 0, so it cannot be scaled")
    return exposure_of(header, key) / of_dark


def check_masters(image: Outline, masters: Mapping[str, Outline], exposure: str | None, force: bool) -> None:
    """Raise what correcting ``image`` would raise, without the pixels.

    ``masters`` has the masters given, by name: ``zero``, ``dark`` and ``flat``.
    """
    header, shape, unit = image
    for what, (_, master_shape, master_unit) in masters.items():
        Checker.not_corrected(header, {"zero": ZERO_KEY, "dark": DARK_KEY, "flat": FLAT_KEY}[what], what, force)
        Checker.shape(shape, master_shape, what)
        if what != "flat":  # it is divided by its mean, so it has no unit
            Checker.unit(unit, master_unit, what, convert=True)
    if "dark" in masters and _scale_key(header, masters["dark"][0], exposure) is not None:
        dark_scale(header, masters["dark"][0], exposure)


def dark_correction(ccd: CCDData, dark: CCDData, dark_name: str, exposure: str | None = "auto",
                    force: bool = False) -> CCDData:
    """Return ``ccd - dark × scale`` (see :func:`dark_scale`)."""
    Checker.not_corrected(ccd.meta, DARK_KEY, "dark", force)
    Checker.shape(ccd.shape, dark.shape, "dark")
    Checker.unit(ccd.unit, dark.unit, "dark", convert=True)
    scale = dark_scale(ccd.meta, dark.meta, exposure)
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
    pixels are added to the mask. A gain that is not above 0 and a PSF with an
    even side are refused: the pixels would be lost, or moved by half a pixel.
    With ``gain_apply`` the pixels and the uncertainty are multiplied by the
    gain and are in electrons; without it both stay as they are.
    """
    if not params.get("gain", 1.0) > 0:
        raise ValueError(f"gain={params['gain']} must be above 0")
    psfk = params.get("psfk")
    if params.get("fsmode") == "convolve":
        sides = (params.get("psfsize", 7),) if psfk is None else np.shape(psfk)
        if len(sides) != (1 if psfk is None else 2) or any(side % 2 == 0 for side in sides):
            raise ValueError(f"the PSF must be an image with odd sides, not {' x '.join(map(str, sides))}")
    result = ccdproc.cosmicray_lacosmic(_as_float(ccd), **params)
    # The unit and the uncertainty are ours: ccdproc multiplies the unit by the gain's in every case, and
    # leaves the uncertainty as it was.
    applied = params.get("gain_apply", True)
    unit = ccd.unit * u.electron / u.adu if applied and not ccd.unit.is_equivalent(u.electron) else ccd.unit
    return CCDData(
        np.asarray(result.data, dtype=np.float32), unit=unit, meta=_header.copied(ccd.meta),
        wcs=ccd.wcs.deepcopy() if ccd.wcs is not None else None,
        mask=result.mask, uncertainty=_scaled(ccd.uncertainty, params.get("gain", 1.0) if applied else 1.0),
    )


def _scaled(uncertainty: NDUncertainty | None, factor: float) -> NDUncertainty | None:
    """Return the uncertainty, of the same type, of pixels that are multiplied by ``factor``; float32."""
    if uncertainty is None:
        return None
    power = {VarianceUncertainty: 2, InverseVariance: -2}.get(type(uncertainty), 1)
    return type(uncertainty)(np.asarray(uncertainty.array * factor**power, dtype=np.float32))


def read_kernel(path: str | Path) -> np.ndarray:
    """Return the PSF kernel in ``path``: a ``.npy`` file, or a text file of numbers, one row a line."""
    file = Path(path).expanduser()
    try:
        return np.asarray(np.load(file) if file.suffix.lower() == ".npy" else np.loadtxt(file), dtype=np.float32)
    except (OSError, ValueError, EOFError) as exc:
        raise ValueError(f"cannot read a PSF from {file}: {exc}") from exc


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
        levels = [max(0.001, exposure_of(ccd.meta, exposure)) for ccd in ccds]
    else:
        integer = _imcombine.is_short([ccd.data for ccd in ccds])
        levels = [float(_imcombine.statistic(ccd.data, scale, ccd.mask, integer)) for ccd in ccds]
    if not np.all(np.isfinite(levels)):
        raise ValueError(f"cannot scale by {scale}: an image has an undefined level")
    return _imcombine.normalise(levels)[0]


def _output_header(ccds: Sequence[CCDData], scales: np.ndarray) -> fits.Header:
    """The first image's header with IRAF's ``NCOMBINE``, ``EXPTIME`` and ``DARKTIME`` (mean exposures)."""
    first = ccds[0]
    header = _header.copied(first.meta)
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
    labels: Sequence[str] | None = None,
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
    - ``labels``: what to call the images in an error; else ``image 1``, ``image 2``, ...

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
    for label, ccd in zip(labels or [f"image {index + 1}" for index in range(len(ccds))], ccds, strict=True):
        Checker.shape(first.shape, ccd.shape, label)
        Checker.unit(first.unit, ccd.unit, label)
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
