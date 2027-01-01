"""Calibration: zero, dark and flat correction, cosmic-ray cleaning and combining.

Corrections follow IRAF ``ccdproc``: each writes IRAF's keyword (``ZEROCOR``,
``DARKCOR``, ``FLATCOR``) and refuses to run twice unless ``force=True``, so
images calibrated by IRAF are recognised too. Darks are scaled by exposure:
``DARKTIME`` when both images have it, else ``EXPTIME``. Flats are divided by
their mean first. Results are float32 with the science image's header and WCS.

Combining follows IRAF ``imcombine`` and its ``zerocombine``/``darkcombine``/
``flatcombine`` presets, but scales flats by their median, not by IRAF's mode.
Flats are combined after their dead pixels were raised to a lowest value, IRAF's
``minreplace``, so that nothing is divided by 0.
"""

from __future__ import annotations

import math
import warnings
from collections.abc import Callable, Mapping, Sequence
from numbers import Real
from pathlib import Path
from typing import Any, NamedTuple

import ccdproc
import numpy as np
import numpy.typing as npt
from astropy import units as u
from astropy.io import fits
from astropy.nddata import CCDData, InverseVariance, NDUncertainty, VarianceUncertainty
from astropy.utils.exceptions import AstropyUserWarning
from scipy import ndimage

from myraflib import _detection, _header, _imcombine, _log, _profiles, _storage
from myraflib._ccd import ccd_like
from myraflib.choices import COMBINE_METHODS, REJECTIONS, SCALINGS, STATISTICS
from myraflib.errors import HeaderKeyError
from myraflib.utils import Checker

logger = _log.logger(__name__)

ZERO_KEY, DARK_KEY, FLAT_KEY = "ZEROCOR", "DARKCOR", "FLATCOR"
EXPOSURE_KEYS = ("DARKTIME", "EXPTIME")
MARGIN = 20  # pixels added on every side while cosmic rays are cleaned; more give the same result
LEAST_NOISE = 0.1  # of what gain and read noise say: an image with few values may seem to have no noise at all

Floats = npt.NDArray[np.float64]
Flags = npt.NDArray[np.bool_]
Outline = tuple[Mapping[str, Any], tuple[int, ...], u.UnitBase]  # an image's header, shape and unit

WORK = 2 ** 18  # values that combine works on at a time; more of them take more memory, and longer
NO_PIXELS = "all of its pixels are masked or not a number"  # as of an image that does not overlap the reference
NORMAL_LEVEL = 10  # times minreplace; a flat with a lower median is left as it is: normal pixels would be raised


# ----- corrections ---------------------------------------------------------------


def _finish(result: CCDData, science: CCDData, key: str, note: str) -> CCDData:
    """Return ``result`` as float32 with the science image's header and WCS, and IRAF's keyword set."""
    header = _header.copied(science.meta)
    header[key] = note
    return ccd_like(science, np.asarray(result.data, dtype=np.float32), unit=result.unit, meta=header,
                    mask=result.mask, uncertainty=_scaled(result.uncertainty, 1.0))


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


def _scale_key(header: Mapping[str, Any], dark: Mapping[str, Any], exposure: str | None) -> str | None:
    """Return the keyword the dark is scaled by, or ``None`` when it is not."""
    if exposure != "auto":
        return exposure
    return next((key for key in EXPOSURE_KEYS if key in header and key in dark), None)


def dark_scale(header: Mapping[str, Any], dark: Mapping[str, Any], exposure: str | None) -> float:
    """Return the factor the dark is multiplied by before subtracting.

    ``exposure="auto"``: ``DARKTIME`` if both images have it, else ``EXPTIME``
    if both have it, else 1. A keyword name uses that keyword; ``None`` means
    no scaling. ``header`` and ``dark`` are the headers.
    """
    key = _scale_key(header, dark, exposure)
    if key is None:
        return 1.0
    of_dark = _header.number(dark, key)
    if not of_dark:
        raise HeaderKeyError(f"the dark's {key} is 0, so it cannot be scaled")
    return _header.number(header, key) / of_dark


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
    if "dark" in masters:
        dark_scale(header, masters["dark"][0], exposure)


def dark_correction(ccd: CCDData, dark: CCDData, dark_name: str, exposure: str | None = "auto",
                    force: bool = False) -> CCDData:
    """Return ``ccd - dark × scale`` (see :func:`dark_scale`), with a warning when no keyword tells the scale."""
    Checker.not_corrected(ccd.meta, DARK_KEY, "dark", force)
    Checker.shape(ccd.shape, dark.shape, "dark")
    Checker.unit(ccd.unit, dark.unit, "dark", convert=True)
    scale = dark_scale(ccd.meta, dark.meta, exposure)
    if exposure is not None and _scale_key(ccd.meta, dark.meta, exposure) is None:
        logger.warning("no DARKTIME or EXPTIME in both images; the dark is not scaled")
    result = ccdproc.subtract_dark(_as_float(ccd), _as_float(dark), dark_exposure=1 * u.s,
                                   data_exposure=scale * u.s, scale=True)
    note = f"Dark current image is {dark_name}" + (f" scaled by {scale:g}" if scale != 1 else "")
    return _finish(result, ccd, DARK_KEY, note)


def flat_correction(ccd: CCDData, flat: CCDData, flat_name: str, force: bool = False) -> CCDData:
    """Return ``ccd / (flat / mean(flat))``.

    Pixels where the flat is 0 or below are divided too, as in IRAF; :func:`report_dead` tells of them.
    """
    Checker.not_corrected(ccd.meta, FLAT_KEY, "flat", force)
    Checker.shape(ccd.shape, flat.shape, "flat")
    with np.errstate(divide="ignore", invalid="ignore"):
        result = ccdproc.flat_correct(_as_float(ccd), _as_float(flat))
    return _finish(result, ccd, FLAT_KEY, f"Flat field image is {flat_name}")


def report_dead(flat: CCDData, flat_name: str) -> None:
    """Log a warning when unmasked pixels of a master flat are 0 or below."""
    dead = flat.data <= 0
    if flat.mask is not None:
        dead &= ~np.asarray(flat.mask, bool)
    count = np.count_nonzero(dead)
    if count:
        logger.warning("the flat %s is 0 or below in %d of %d pixels: images divided by it are infinite, undefined or "
                       "of the wrong sign there", flat_name, count, dead.size)


# ----- cosmic rays ---------------------------------------------------------------


def cosmic_clean(ccd: CCDData, stars: bool = True, **params: Any) -> tuple[CCDData, Flags, Flags]:
    """Return ``ccd`` cleaned with L.A.Cosmic (astroscrappy, through ccdproc), and which pixels were hit.

    The last image says which pixels belong to a star whose profile is known. With
    ``stars`` the light of those is taken off before L.A.Cosmic looks for rays, and
    their pixels that were hit are filled from the profile: see ``_profiles``.

    ``params`` go to ``ccdproc.cosmicray_lacosmic`` unchanged. The mask stays
    as it was: ccdproc adds the repaired pixels to it, but then photometry would
    leave them out, and the stars that were hit would be too faint. A gain that
    is not above 0 and a PSF with an even side are refused: the pixels would be
    lost, or moved by half a pixel.
    astroscrappy does not clean the outer 2 pixels, and takes sharp stars near
    them for cosmic rays, as its medians end there. So the outer pixels are
    repeated on every side first, as IRAF's filters do, and cut off afterwards.
    Only the pixels that it found are changed. ``cleantype="median"`` is done as
    ``"medmask"``: astroscrappy 1.3.0 counts wrong there, and writes about 0.
    Pixels without a value are masked for it, with the value of the nearest one
    that has one, or what it fills beside them would have no value either.
    With ``gain_apply`` the pixels and the uncertainty are multiplied by the
    gain and are in electrons; without it both stay as they are.
    """
    if not params.get("gain", 1.0) > 0:
        raise ValueError(f"gain={params['gain']} must be above 0")
    psfk, margin = params.get("psfk"), MARGIN
    if params.get("fsmode") == "convolve":
        sides = (params.get("psfsize", 7),) if psfk is None else np.shape(psfk)
        if len(sides) != (1 if psfk is None else 2) or any(side % 2 == 0 for side in sides):
            raise ValueError(f"the PSF must be an image with odd sides, not {' x '.join(map(str, sides))}")
        margin += max(sides) // 2
    if params.get("cleantype") == "median":
        params["cleantype"] = "medmask"
    data, mask = np.asarray(ccd.data, dtype=np.float64), None if ccd.mask is None else np.array(ccd.mask, dtype=bool)
    there = np.isfinite(data)
    usable = there if mask is None else there & ~mask
    larger = CCDData(np.pad(_with_values(data, there), margin, mode="edge"), unit=ccd.unit,
                     mask=None if usable.all() else np.pad(~usable, margin, mode="edge"))
    # The unit and the uncertainty are ours: ccdproc multiplies the unit by the gain's in every case, and
    # leaves the uncertainty as it was.
    applied = params.get("gain_apply", True)
    unit = ccd.unit * u.electron / u.adu if applied and not ccd.unit.is_equivalent(u.electron) else ccd.unit
    factor = params.get("gain", 1.0) if applied else 1.0

    def search(**more: Any) -> tuple[np.ndarray, Flags]:
        """Return the pixels as L.A.Cosmic fills them, in the unit of the result, and which were hit."""
        result = ccdproc.cosmicray_lacosmic(larger, **{**params, **more})
        inside = (slice(margin, -margin),) * data.ndim
        return result.data[inside], result.mask[inside] & usable

    near = np.zeros(data.shape, dtype=bool)
    exposure = _exposure(data, usable, search, factor, params) if stars and usable.any() else None
    known = None if exposure is None else _profiles.stars(exposure)
    if exposure is None or known is None:
        filled, hit = search()
    else:
        filled, hit = search(inbkg=np.pad(known.light, margin, mode="edge").astype(np.float32))
        limit = params.get("sigclip", 4.5)
        hit, near = _profiles.hits(exposure, known, hit, limit, limit * params.get("sigfrac", 0.3))
        filled = np.where(near, (known.sky + known.light) * factor, filled)
    return ccd_like(ccd, np.where(hit, filled, data * factor).astype(np.float32), unit=unit, mask=mask,
                    uncertainty=_scaled(ccd.uncertainty, factor)), hit, near


def _with_values(data: Floats, there: Flags) -> Floats:
    """Return ``data`` with the value of the nearest pixel that has one in those that have none."""
    if there.all() or not there.any():
        return data
    nearest = ndimage.distance_transform_edt(~there, return_distances=False, return_indices=True)
    return np.asarray(data[tuple(nearest)])


def _exposure(data: Floats, usable: Flags, search: Callable[..., tuple[np.ndarray, Flags]], factor: float,
              params: Mapping[str, Any]) -> _profiles.Exposure:
    """Return what is known of an image after one round of L.A.Cosmic.

    More rounds would take sharp stars beside a ray for a part of it. The sky is that of :mod:`_detection`, or one
    value for the whole image where photutils finds no sky, as too much is covered by stars.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # the second search warns again
        filled, hit = search(niter=1)
    clean = np.where(usable, np.where(hit, filled / factor, data), 0.0)
    try:
        background = _detection.background(CCDData(clean, unit=u.adu, mask=~usable))
        sky, noise = np.asarray(background.background), np.asarray(background.background_rms)
    except ValueError:
        middle = np.median(clean[usable])
        sky = np.full(data.shape, middle)
        noise = np.full(data.shape, 1.4826 * np.median(np.abs(clean[usable] - middle)))
    gain = params.get("gain", 1.0)
    least = np.sqrt(np.maximum(sky, 0) * gain + params.get("readnoise", 6.5) ** 2) / gain * LEAST_NOISE + 1e-30
    return _profiles.Exposure(data, clean, hit, usable, sky, np.maximum(noise, least), gain)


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


class Target(NamedTuple):
    """The level that the sky of images is brought to: what ``zero`` of ``fix_sky`` and ``combine`` stands for."""

    zero: Any  # as it was given, for the history
    kind: str  # what is measured of each image: its mean, median or mode
    level: float | None  # None: the mean of what is measured
    unit: u.UnitBase | None  # of the image that the level is taken from
    words: str  # how a note goes on after "brought to"


class Constant(NamedTuple):
    """What is added to one image to bring its sky to a :class:`Target`."""

    zero: Any
    added: float
    words: str


def level(values: np.ndarray, kind: str, integer: bool = False) -> float:
    """Return IRAF's ``mode``, ``median`` or ``mean`` of the pixels sampled from an image; NaN when there is none."""
    return float(_imcombine.statistic(values, kind, integer)) if len(values) else math.nan


def check_level(level: float, kind: str, name: str) -> None:
    """Raise an error if the image ``name`` has no ``level``, and needs one."""
    if math.isnan(level):
        raise ValueError(f"cannot measure the {kind} of {name}: {NO_PIXELS}")


def _say_which_stay(levels: Sequence[float], names: Sequence[str]) -> None:
    """Warn about images that have no level, which is no reason to stop: they have no sky that one could see."""
    for value, name in zip(levels, names, strict=True):
        if math.isnan(value):
            with _log.image(name):
                logger.warning("%s, so the sky stays as it is", NO_PIXELS)


def constants(measured: Sequence[tuple[float, u.UnitBase]], target: Target, names: Sequence[str]) -> list[Constant]:
    """Return what brings each of the images ``names`` to ``target``, whose levels and units were ``measured``."""
    for (_, unit), name in zip(measured, names, strict=True):
        Checker.unit(target.unit or measured[0][1], unit, name)
    found = np.array([value for value, _ in measured], np.float32)
    _say_which_stay(found.tolist(), names)
    wanted = _imcombine.mean_level(found) if target.level is None else np.float32(target.level)
    return [Constant(target.zero, float(str(added)), target.words) for added in np.nan_to_num(wanted - found, nan=0.0)]


def levels(ccds: Sequence[CCDData], scale: str, zero: str | None = None, exposure: str = "EXPTIME",
           samples: Sequence[np.ndarray] | None = None, labels: Sequence[str] | None = None,
           integer: bool = False) -> _imcombine.Levels:
    """Return what brings the images to one level, as IRAF does it.

    ``scale`` names the level that they are divided by, and ``zero`` the one that a constant brings to the mean of
    all: IRAF's ``mode``, ``median`` or ``mean`` of a sample of the unmasked pixels (``samples``, else taken from
    ``ccds``), or for ``scale`` the ``exposure`` keyword (at least 0.001 s, as IRAF). Both are relative to the mean,
    so the result has the mean level. A scale <= 0 turns scaling off with a warning, as in IRAF. ``labels`` are what
    to call the images in an error, and ``integer`` measures as IRAF does in signed 16-bit images.
    """
    names = labels or _numbered(ccds)
    if samples is None and {scale, zero} & set(STATISTICS):
        samples = [_imcombine.sample(ccd.data, ccd.mask) for ccd in ccds]
    if samples is not None and {scale, zero} & {"mode", "median"}:  # the mean is added up in this order then, too
        samples = [np.sort(values) for values in samples]

    def measured(kind: str) -> list[float]:
        return [level(values, kind, integer) for values in samples or []]

    if scale == "exposure":
        scales = [max(0.001, _header.number(ccd.meta, exposure)) for ccd in ccds]
    elif scale == "none":
        scales = [1.0] * len(ccds)
    else:
        scales = measured(scale)
        for value, name in zip(scales, names, strict=True):
            check_level(value, scale, name)
    if zero is None:
        return _imcombine.normalise(scales)
    zeros = measured(zero)
    _say_which_stay(zeros, names)
    return _imcombine.normalise(scales, zeros)


def _numbered(ccds: Sequence[CCDData]) -> list[str]:
    return [f"image {number}" for number in range(1, len(ccds) + 1)]


def lowest_values(ccds: Sequence[CCDData], samples: Sequence[np.ndarray], minreplace: float,
                  labels: Sequence[str]) -> list[float | None]:
    """Return what the lower pixels of each flat are raised to: ``minreplace``, or ``None`` to leave the flat as it is.

    IRAF's ``ccdproc`` raises them while it corrects a flat. One that was brought to a mean of 1 has nothing left
    to correct, so IRAF leaves it alone. Here such a flat is known by its median (see ``NORMAL_LEVEL``), and a
    warning says so. Whole numbers stay whole, as IRAF combines 16-bit images in its own way. ``samples`` are the
    pixels the median is taken from, of the whole images.
    """
    if math.isnan(minreplace):
        raise ValueError("minreplace must be a number")
    lowest: list[float | None] = []
    low = []
    for ccd, values, label in zip(ccds, samples, labels, strict=True):
        level = float(_imcombine.statistic(values, "median")) if len(values) else math.nan
        if level < NORMAL_LEVEL * minreplace:
            low.append((label, level))
            lowest.append(None)
        elif np.issubdtype(ccd.data.dtype, np.integer):
            limits = np.iinfo(ccd.data.dtype)
            lowest.append(int(np.clip(np.ceil(minreplace), limits.min, limits.max)))
        else:
            lowest.append(minreplace)
    if low:
        logger.warning("minreplace=%g is not used for %d of %d flats, as it would raise normal pixels too: their "
                       "median is below %g (%s: %.4g). Give a smaller one to raise their dead pixels",
                       minreplace, len(low), len(ccds), NORMAL_LEVEL * minreplace, *low[0])
    return lowest


def _raised(values: np.ndarray, lowest: float | None) -> np.ndarray:
    """Return ``values``, of the same type, with the lower ones raised to ``lowest``."""
    return values if lowest is None else np.maximum(values, values.dtype.type(lowest))


def _output_header(ccds: Sequence[CCDData], scales: np.ndarray) -> fits.Header:
    """The first image's header with IRAF's ``NCOMBINE``, ``EXPTIME`` and ``DARKTIME`` (mean exposures)."""
    first = ccds[0]
    header = _header.copied(first.meta)
    header["NCOMBINE"] = len(ccds)
    exposures = [ccd.meta.get("EXPTIME") if ccd.meta else None for ccd in ccds]
    if all(isinstance(value, Real) for value in exposures):
        header["EXPTIME"] = float(_imcombine.mean_exposure([float(v) for v in exposures if v is not None], scales))
        darks = [ccd.meta.get("DARKTIME", value) for ccd, value in zip(ccds, exposures)]
        if any("DARKTIME" in ccd.meta for ccd in ccds) and all(isinstance(value, Real) for value in darks):
            header["DARKTIME"] = float(_imcombine.mean_exposure(darks, scales))
    return header


def block_lines(images: int, width: int) -> int:
    """Return how many lines of so many images :func:`combine` works on at a time."""
    return max(1, WORK // (images * width))


def joined(parts: Sequence[CCDData]) -> CCDData:
    """Return the parts of a combined image, each with some of its lines, as one image."""
    first = parts[0]
    mask = np.concatenate([np.zeros(part.shape, bool) if part.mask is None else part.mask for part in parts])
    return CCDData(np.concatenate([part.data for part in parts]), unit=first.unit, meta=first.meta, wcs=first.wcs,
                   mask=mask if mask.any() else None)


def _imcombined(ccds: Sequence[CCDData], levels: _imcombine.Levels, **options: Any) -> tuple[np.ndarray, np.ndarray]:
    """Return the images combined as IRAF does (see ``_imcombine.combine``), and how many values each pixel had."""
    masks = None
    if any(ccd.mask is not None for ccd in ccds):
        masks = np.stack([np.zeros(ccd.shape, bool) if ccd.mask is None else np.asarray(ccd.mask, bool)
                          for ccd in ccds])
    return _imcombine.combine(np.stack([np.asarray(ccd.data, np.float32) for ccd in ccds]), masks, levels=levels,
                              **options)


def _sigclipped(ccds: Sequence[CCDData], levels: _imcombine.Levels, method: str, lsigma: float,
                hsigma: float) -> tuple[np.ndarray, np.ndarray]:
    """Return the images combined with ccdproc's clipping about the median, and how many values each pixel had.

    ccdproc clips images before it scales them, and counts masked pixels, too. So it gets the images on one level,
    with NaN where they are masked, which it leaves out.
    """
    ready = []
    for ccd, scale, zero in zip(ccds, levels.scales.tolist(), levels.zeros.tolist(), strict=True):
        data = np.asarray(ccd.data, np.float64) / scale - zero
        if ccd.mask is not None:
            data[np.asarray(ccd.mask, bool)] = np.nan
        ready.append(CCDData(data, unit=ccd.unit, mask=~np.isfinite(data)))
    combiner = ccdproc.Combiner(ready, dtype=np.float64)
    with warnings.catch_warnings():  # that NaN is left out, and what numpy says of pixels that have nothing else
        warnings.simplefilter("ignore", AstropyUserWarning)
        warnings.simplefilter("ignore", RuntimeWarning)
        combiner.sigma_clipping(low_thresh=lsigma, high_thresh=hsigma, func="median", dev_func="std")
        result = {"average": combiner.average_combine, "median": combiner.median_combine,
                  "sum": combiner.sum_combine}[method]()
    return result.data, len(ccds) - np.ma.getmaskarray(combiner.data_arr).sum(axis=0)


def combine(
    ccds: Sequence[CCDData],
    method: str = "average",
    reject: str = "none",
    scale: str = "none",
    zero: Target | None = None,
    nlow: int = 1,
    nhigh: int = 1,
    nkeep: int = 1,
    lsigma: float = 3.0,
    hsigma: float = 3.0,
    blank: float = 0.0,
    exposure: str = "EXPTIME",
    labels: Sequence[str] | None = None,
    samples: Sequence[np.ndarray] | None = None,
    lowest: Sequence[float | None] | None = None,
    check: Callable[[], object] = lambda: None,
    count: Callable[[np.ndarray, np.ndarray], object] = lambda used, there: None,
) -> CCDData:
    """Return the images in ``ccds`` combined pixel by pixel, as IRAF ``combine``.

    - ``method``: ``average``, ``median`` or ``sum``.
    - ``reject``: ``none``; ``minmax`` drops the ``nlow`` lowest and ``nhigh``
      highest values of each pixel; ``avsigclip`` is IRAF's averaged sigma
      clipping about the median (``mclip=yes``), keeping at least ``nkeep``
      values; ``sigclip`` is ccdproc's sigma clipping about the median (not
      IRAF's).
    - ``scale``: ``none``, ``mode``, ``median``, ``mean`` or ``exposure``
      (the ``exposure`` keyword), and ``zero``: ``none``, ``mode``, ``median`` or
      ``mean``; see :func:`levels`.
    - ``labels``: what to call the images in an error; else ``image 1``, ``image 2``, ...
    - ``samples``: needed for these levels when ``ccds`` are only some lines of the images; see :func:`levels`.
    - ``lowest``: for each image what its lower pixels are raised to first, before the scales are measured; see
      :func:`lowest_values`.
    - ``check``: called again and again during the work; it may raise an error to stop it.
    - ``count``: told how many values of each pixel were used, and how many images have one there that is not masked,
      for some lines after the others.

    Masked pixels are left out; pixels with no values get ``blank`` and are
    masked. The result is float32 with the first image's header and WCS;
    ``EXPTIME`` and ``DARKTIME`` become the mean exposures, as IRAF writes them.

    As in IRAF no line depends on another one, so the work is done some lines at a time.
    """
    Checker.choice("method", method, COMBINE_METHODS)
    Checker.choice("reject", reject, REJECTIONS)
    Checker.choice("scale", scale, SCALINGS)
    if not ccds:
        raise ValueError("nothing to combine")
    first, labels = ccds[0], labels or _numbered(ccds)
    for label, ccd in zip(labels, ccds, strict=True):
        Checker.shape(first.shape, ccd.shape, label)
        Checker.unit(first.unit, ccd.unit, label)
    if zero is not None and zero.unit is not None:
        Checker.unit(first.unit, zero.unit, str(zero.zero))
    if reject == "minmax" and nlow + nhigh >= len(ccds):
        raise ValueError(f"minmax rejection of {nlow}+{nhigh} values leaves nothing from {len(ccds)} images")

    if nkeep < 0:  # IRAF: a negative nkeep is the number that may be rejected
        nkeep = max(0, len(ccds) + nkeep)
    if lowest is None:
        lowest = [None] * len(ccds)
    elif scale in STATISTICS or zero is not None:
        samples = samples or [_imcombine.sample(ccd.data, ccd.mask) for ccd in ccds]
        samples = [_raised(values, low) for values, low in zip(samples, lowest, strict=True)]
    # Without zero as IRAF: it combines signed 16-bit images in whole numbers, and cuts what is behind the point.
    integer = zero is None and _imcombine.is_short([ccd.data for ccd in ccds])
    one_level = levels(ccds, scale, None if zero is None else zero.kind, exposure, samples, labels, integer)
    higher = np.float32(0 if zero is None or zero.level is None else zero.level - one_level.middle)
    height, width = first.shape
    data, empty = np.empty(first.shape, np.float32), np.empty(first.shape, bool)
    step = block_lines(len(ccds), width)
    for start in range(0, height, step):
        check()
        lines = slice(start, start + step)
        block = [_storage.lines_of(ccd, lines) for ccd in ccds]
        for part, low in zip(block, lowest, strict=True):
            part.data = _raised(part.data, low)
        if reject == "sigclip":
            data[lines], used = _sigclipped(block, one_level, method, lsigma, hsigma)
        else:
            data[lines], used = _imcombined(block, one_level, method=method, reject=reject, nlow=nlow, nhigh=nhigh,
                                            nkeep=nkeep, lsigma=lsigma, hsigma=hsigma, integer=integer)
        if higher:  # only now: avsigclip works out the noise from the level
            data[lines] += higher * (used if method == "sum" else 1)
        empty[lines] = used == 0
        there = np.full(used.shape, len(block))
        for part in block:
            if part.mask is not None:
                there -= np.asarray(part.mask, bool)
        count(used, there)
    data[empty] = blank
    return ccd_like(first, data, meta=_output_header(ccds, one_level.scales), mask=empty if empty.any() else None)
