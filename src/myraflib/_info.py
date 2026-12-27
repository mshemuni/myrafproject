"""What an image is, for ``Fits.info``: from its header, and if asked for from its pixels.

IRAF's ``ccdlist`` prints as much in one line. The width of the stars is measured as IRAF's ``psfmeasure`` does with
``size="FWHM"``, from the mean radial profile of each star. There a person marks the stars. Here they are the clean
sources that ``align`` uses, and the median is taken, which a few saturated stars or galaxies do not change much.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import numpy.typing as npt
from astropy import units as u
from astropy.io import fits
from astropy.nddata import CCDData
from astropy.table import Column, MaskedColumn, QTable
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales

from myraflib import _calibration, _detection, _photometry, _sky, _storage

# The keywords for each column, the first that has a value. EGAIN is electrons per ADU, while many cameras write a
# setting without a unit as GAIN.
KEYWORDS = {
    "kind": ("IMAGETYP", "OBSTYPE"),
    "object": ("OBJECT",),
    "filter": ("FILTER", "FILTERS"),
    "exposure": ("EXPTIME", "EXPOSURE"),
    "gain": ("EGAIN", "GAIN"),
    "date": ("DATE-OBS",),
}
NUMBERS = ("exposure", "gain")
CORRECTIONS = {"zero": _calibration.ZERO_KEY, "dark": _calibration.DARK_KEY, "flat": _calibration.FLAT_KEY}

MOST_STARS = 50  # so many are measured, the brightest
FAINTEST = 10.0  # the brightest pixel of a star is so many times the noise above the sky
SHARPEST = 5.0  # a pixel that is more than so many times as bright as those around it is not a star
SKY_GAP, SKY_WIDTH = 5.0, 5.0  # of the ring around a star, in pixels, as in psfmeasure
RADIUS = 3.0  # the profile goes to so many widths, as in psfmeasure
ROUNDS = 3  # the radius follows the width that was found


def table(facts: _storage.Facts, label: str, in_file: int) -> QTable:
    """Return the row that needs no pixels."""
    found = {name: _value(facts.header, keys, name in NUMBERS) for name, keys in KEYWORDS.items()}
    combined = _storage.header_number(facts.header, "NCOMBINE", np.nan)
    ra, dec, scale, field = _place(facts.wcs, facts.shape)
    height, width = facts.shape
    row = QTable({
        "image": [label],
        "size": [f"{width}x{height}"],
        "type": [facts.dtype],
        "unit": [str(facts.unit)],
        **{name: _column(value, np.float64 if name in NUMBERS else np.str_) for name, (_, value) in found.items()},
        "keywords": [" ".join(key for key, _ in found.values() if key)],
        "ra": _column(ra, np.float64, u.deg),
        "dec": _column(dec, np.float64, u.deg),
        "scale": _column(scale, np.float64, u.arcsec),
        "field": _column(field, np.str_),
        "corrected": [" ".join(name for name, key in CORRECTIONS.items() if key in facts.header)],
        "combined": _column(None if np.isnan(combined) else int(combined), np.int64),
        "planes": [" ".join(name for name in ("mask", "uncertainty") if getattr(facts, name))],
        "in_file": [in_file],
    })
    return row


def add_stars(row: QTable, ccd: CCDData) -> None:
    """Add what the pixels say to a row of :func:`table`: the sky, the stars, and the saturated pixels."""
    pixels = np.asarray(ccd.data, dtype=np.float64)
    if ccd.mask is not None:
        pixels = np.where(np.asarray(ccd.mask, dtype=bool), np.nan, pixels)
    sources, levels = _detection.clean_sources_and_sky(ccd)
    stars = _stars(sources, pixels - levels.sky, levels.noise)
    widths = [width for x, y, size in stars[:MOST_STARS] if np.isfinite(width := star_width(pixels, x, y, size))]
    level = _detection.saturation_level(ccd)
    row["sky"] = [levels.median_sky]
    row["noise"] = [levels.median_noise]
    row["fwhm"] = _column(float(np.median(widths)) if widths else None, np.float64)
    row["stars"] = [len(stars)]
    row["saturated"] = _column(None if level is None else int(np.count_nonzero(pixels >= level)), np.int64)


def star_width(pixels: npt.NDArray[np.float64], x: float, y: float, size: float) -> float:
    """Return the width (FWHM) of the star at ``(x, y)`` as ``psfmeasure`` finds it, or NaN.

    ``size`` is the radius to begin with, in pixels.
    """
    x, y, _ = _photometry.centre(pixels, None, x, y, "centroid", 5.0)
    radius, width = float(size), np.nan
    for _ in range(ROUNDS):
        sky = _photometry.fit_sky(pixels, None, x, y, radius + SKY_GAP, SKY_WIDTH, "mode").value
        width = _photometry.fwhm_radial(pixels, x, y, sky, radius)
        if not np.isfinite(width):
            break
        radius = max(RADIUS * width, RADIUS)
    return width


def _stars(sources: QTable, above: npt.NDArray[np.float64],
           noise: npt.NDArray[np.float64]) -> list[tuple[float, float, float]]:
    """Return ``(x, y, size)`` of the ``sources`` that are stars, without hot pixels and faint bumps.

    ``above`` is the image without its sky.
    """
    stars = []
    for source in sources:
        left, right, low, high = (int(source[f"bbox_{name}"]) for name in ("xmin", "xmax", "ymin", "ymax"))
        cut = above[low:high + 1, left:right + 1]
        place = divmod(int(np.nanargmax(cut)), cut.shape[1])
        row, column = place[0] + low, place[1] + left  # not on the edge: clean sources do not touch it
        peak = above[row, column]
        around = (above[row - 1, column] + above[row + 1, column] + above[row, column - 1] + above[row, column + 1]) / 4
        if FAINTEST * noise[row, column] < peak < SHARPEST * around:
            stars.append((float(source["x_centroid"]), float(source["y_centroid"]),
                          float(max(right - left, high - low) + 1)))
    return stars


def _value(header: fits.Header, keys: tuple[str, ...], number: bool) -> tuple[str, Any]:
    """Return the first of ``keys`` that has a value, and the value; ``("", None)`` without one."""
    for key in keys:
        value = header.get(key)
        text = "" if value is None or isinstance(value, fits.card.Undefined) else str(value).strip()
        if not number and text:
            return key, text
        if number and text:
            try:
                return key, float(text)
            except ValueError:
                continue
    return "", None


def _place(wcs: WCS | None, shape: tuple[int, ...]) -> tuple[float | None, float | None, float | None, str | None]:
    """Return the centre in degrees (ICRS), the size of a pixel in arcseconds, and that of the image as text."""
    if wcs is None:
        return None, None, None, None
    height, width = shape
    centre = _sky.ra_dec(wcs, (width - 1) / 2, (height - 1) / 2)
    if centre is None:
        return None, None, None, None
    across, up = proj_plane_pixel_scales(wcs.celestial) * 60  # arcminutes
    return (float(centre.ra.deg), float(centre.dec.deg), float(np.sqrt(across * up) * 60),
            f"{across * width:.4g}x{up * height:.4g} arcmin")


def _column(value: Any, dtype: Any, unit: u.UnitBase | None = None) -> Column:
    """Return a column of one ``value``, masked only when it is ``None``: a masked quantity is harder to work with."""
    if value is not None:
        return Column([value], dtype=dtype, unit=unit)
    return MaskedColumn(["" if dtype is np.str_ else 0], mask=[True], dtype=dtype, unit=unit)
