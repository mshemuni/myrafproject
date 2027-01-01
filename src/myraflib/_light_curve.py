"""A light curve: one star against comparison stars, on many images.

``FitsArray.light_curve`` measures the stars with ``photometry`` and the times with ``timing``. This module reads
which stars they are, and makes one table of both, with a row for each image and aperture. The light of the
comparison stars is added, as in AstroImageJ (Collins et al. 2017, AJ 153, 77)::

    dmag     = -2.5 log10(f / sum(fi))
    dmag_err = 1.0857 sqrt((e / f)**2 + sum(ei**2) / sum(fi)**2)

with the flux ``f`` of the star and its error ``e``, and ``fi`` and ``ei`` of the comparison stars. With one of them
that is the difference of two magnitudes, and its error.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.table import Column, MaskedColumn, QTable, Row

from myraflib import _astrometry, _log, _sky
from myraflib._photometry import FLAG_NOT_MATCHED, FLAG_OFF_IMAGE, MAG_ERROR
from myraflib._timing import Timing
from myraflib.choices import LIGHT_CURVE_VALUES, light_curve_columns, light_curve_stars
from myraflib.errors import ArgumentError
from myraflib.utils import Fixer

logger = _log.logger(__name__)

# Why a star has no magnitude, by the ``pier`` of the photometry, where its ``flag`` does not say it.
REASONS = {301: "no good pixel", 302: "cut by the edge", 303: "no sky", 304: "no flux", 305: "bad pixel"}
NOT_FOUND = "no star found"  # on an image that the tracking left out
SAME_PIXEL, SAME_PLACE = 0.1, 0.1 * u.arcsec  # positions that are closer are those of one star

FloatArray = npt.NDArray[np.float64]


# ----- which stars ------------------------------------------------------------------


@dataclass(frozen=True)
class Stars:
    """The stars of a light curve, the star itself first: their names in the columns, and where they are."""

    names: tuple[str, ...]
    places: FloatArray | SkyCoord  # rows of (x, y), from 0

    @property
    def on_sky(self) -> bool:
        return isinstance(self.places, SkyCoord)

    def target(self, header: fits.Header) -> SkyCoord | None:
        """Return where the star itself is on the sky; for pixels, those of the image with this ``header``."""
        if isinstance(self.places, SkyCoord):
            return self.places[0]
        wcs = _sky.celestial_wcs(header)
        there = None if wcs is None else _sky.ra_dec(wcs, *self.places[0])
        return None if there is None else SkyCoord(there)

    def said(self) -> dict[str, Any]:
        """Return the place of each star for the ``meta`` of the table: ``[x, y]``, or RA and Dec in degrees."""
        places = (self.places.to_string("decimal", precision=6) if isinstance(self.places, SkyCoord)
                  else self.places.tolist())
        return dict(zip(self.names, places, strict=True))


def read_stars(star: Any, comparison: Any, check: Any = None) -> Stars:
    """Return the stars that were given, each in one of the forms of a position; refuse what makes no light curve."""
    given = {"star": _places("star", star), "comparison": _places("comparison", comparison)}
    if check is not None:
        given["check"] = _places("check", check)
    for name, places in given.items():
        if len(places) != 1 and (name != "comparison" or not len(places)):
            raise ArgumentError(f"{name}: give one star{' or more' if name == 'comparison' else ''}, "
                                f"not {len(places)}")
    names, parts = light_curve_stars(len(given["comparison"]), check is not None), list(given.values())
    if len({isinstance(part, SkyCoord) for part in parts}) > 1:
        raise ArgumentError("give all the stars in pixels, or all of them on the sky")
    if isinstance(parts[0], SkyCoord):
        ra, dec = (np.concatenate([getattr(part, axis).deg for part in parts]) for axis in ("ra", "dec"))
        stars = Stars(names, SkyCoord(ra, dec, unit=u.deg, frame="icrs"))
    else:
        stars = Stars(names, np.concatenate(parts))
    _check_different(stars)
    return stars


def _places(name: str, given: Any) -> FloatArray | SkyCoord:
    """Return the positions ``given`` for the argument ``name`` as rows of (x, y), or on the sky."""
    try:
        if getattr(given, "colnames", None):
            places = _astrometry.table_positions(given)
            if len(places) < (1 if isinstance(given, Row) else len(given)):
                raise ArgumentError("a row of the table has no position")
        elif _is_sky(given):
            places = _astrometry.parse_coords(given)
        else:
            places = np.column_stack(Fixer.positions(given)) if np.size(given) else np.empty((0, 2))
            if not np.isfinite(places).all():
                raise ArgumentError("a position is not a number")
    except (KeyError, TypeError, ValueError) as exc:
        raise ArgumentError(f"{name}: {exc.args[0] if exc.args else exc}") from exc
    return places


def _is_sky(given: Any) -> bool:
    """Return whether positions are given as ``SkyCoord`` or text, one or many."""
    if isinstance(given, (list, tuple, np.ndarray, Column)) and len(given):
        given = given[0]
    return isinstance(given, (str, SkyCoord))


def _check_different(stars: Stars) -> None:
    """Refuse two stars at one place: a star compared with itself never changes."""
    places = stars.places
    for index in range(1, len(stars.names)):
        if isinstance(places, SkyCoord):
            same = np.flatnonzero(places[:index].separation(places[index]) < SAME_PLACE)
        else:
            same = np.flatnonzero(np.hypot(*(places[:index] - places[index]).T) < SAME_PIXEL)
        if len(same):
            raise ArgumentError(f"{stars.names[same[0]]} and {stars.names[index]} are the same star")


# ----- the table ----------------------------------------------------------------------


def curve(measured: QTable, times: Sequence[Timing], labels: Sequence[str], stars: Stars,
          apertures: Sequence[float], headers: Sequence[str] = ()) -> QTable:
    """Return the light curve of ``stars`` from their photometry ``measured`` on the images ``labels`` at ``times``.

    ``measured`` has a row for each star and aperture of each image, in this order, and none of an
    image on which no star was found. Such an image has a row here, too, with its time and a flag.
    """
    count, radii = len(stars.names), len(apertures)
    rows = np.full((len(labels), count, radii), -1)  # of each star in each aperture on each image, in ``measured``
    found = np.unique(np.asarray(measured["order"])) - 1
    rows[found] = np.arange(len(measured)).reshape(-1, count, radii)
    known = rows >= 0
    known[known] = ~np.ma.getmaskarray(measured["id"])  # without an id, it is not this star that was measured

    def values(name: str) -> FloatArray:
        column = np.full(rows.shape, np.nan)
        column[known] = Fixer.floats(measured[name])[rows[known]]
        return column

    flux, error, mag, mag_err = (values(name) for name in LIGHT_CURVE_VALUES)
    check = stars.names[-1] == "check"
    others = slice(1, count - check)
    total, total_error = flux[:, others].sum(axis=1), np.sqrt((error[:, others] ** 2).sum(axis=1))
    complete = np.isfinite(mag[:, others]).all(axis=1)

    def difference(index: int) -> tuple[u.Quantity, u.Quantity]:
        """Return the difference in magnitude of a star and the comparison stars, and its error."""
        good = complete & np.isfinite(mag[:, index])
        dmag, dmag_err = np.full((2, *good.shape), np.nan)
        dmag[good] = -2.5 * np.log10(flux[:, index][good] / total[good])
        dmag_err[good] = MAG_ERROR * np.hypot(error[:, index][good] / flux[:, index][good],
                                              total_error[good] / total[good])
        return dmag.ravel() * u.mag, dmag_err.ravel() * u.mag

    columns: dict[str, Any] = {
        "image": np.repeat(labels, radii), "aperture": np.tile(apertures, len(labels)) * u.pix,
        "bjd": np.repeat([time.bjd for time in times], radii),
        "airmass": np.repeat([time.airmass for time in times], radii),
        "flag": _flags(measured, rows, np.isfinite(mag), stars.names),
    }
    columns["dmag"], columns["dmag_err"] = difference(0)
    if check:
        columns["dmag_check"], columns["dmag_err_check"] = difference(-1)
    for name, of_all, unit in zip(LIGHT_CURVE_VALUES, (flux, error, mag, mag_err),
                                  (measured["flux"].unit, measured["flux"].unit, u.mag, u.mag), strict=True):
        columns.update({f"{name}_{star}": of_all[:, index].ravel() * unit for index, star in enumerate(stars.names)})
    _say_missing(columns["dmag"], columns["flag"])
    table = QTable({name: columns[name] for name in light_curve_columns(count - 1 - check, check)})
    for key in dict.fromkeys(headers):
        table[f"{key}_hea"] = _with_gaps(measured[f"{key}_hea"], rows[:, 0].ravel())
    table.meta = {**{name: value for name, value in measured.meta.items() if name not in ("wide", "fwhm_gauss")},
                  "stars": stars.said()}
    return table


def _flags(measured: QTable, rows: npt.NDArray[np.int_], good: npt.NDArray[np.bool_],
           names: Sequence[str]) -> list[str]:
    """Return what is wrong on each image in each aperture, and for which stars: ``comparison1: off image``.

    ``good`` says which stars have a magnitude. Those without one have the reason, too. A flag stays short: many
    images have the same, and a program that reads the table pays for each character.
    """
    flag, pier = np.asarray(measured["flag"]).tolist(), np.asarray(measured["pier"]).tolist()
    said = []
    for of_stars, has_mag in zip(np.moveaxis(rows, 1, 2).reshape(-1, len(names)).tolist(),
                                 np.moveaxis(good, 1, 2).reshape(-1, len(names)).tolist(), strict=True):
        reasons: dict[str, list[str]] = {}
        for name, row, there in zip(names, of_stars, has_mag, strict=True):
            own = [NOT_FOUND] if row < 0 else [flag[row]] if flag[row] else []
            if row >= 0 and not there and flag[row] not in (FLAG_OFF_IMAGE, FLAG_NOT_MATCHED) and pier[row]:
                own.append(REASONS[pier[row]])
            for reason in own:
                reasons.setdefault(reason, []).append(name)
        whole = next((reason for reason in (NOT_FOUND, FLAG_NOT_MATCHED) if reason in reasons), "")
        said.append(whole or "; ".join(f"{'all stars' if len(those) == len(names) else ', '.join(those)}: {reason}"
                                       for reason, those in reasons.items()))
    return said


def _say_missing(dmag: u.Quantity, flags: Sequence[str]) -> None:
    """Warn when images have no difference in magnitude, and why; raise an error when none has one."""
    missing = [flag for flag, gone in zip(flags, np.isnan(dmag.value), strict=True) if gone]
    if not missing:
        return
    kinds = Counter(missing).most_common()
    why = ", ".join([f"{number} x '{flag}'" for flag, number in kinds[:3]] + ["..."] * (len(kinds) > 3))
    if len(missing) == len(flags):
        raise ArgumentError(f"no image has a difference in magnitude: {why}")
    logger.warning("%d of %d rows have no dmag: %s", len(missing), len(flags), why)


def _with_gaps(column: Any, rows: npt.NDArray[np.int_]) -> Any:
    """Return these ``rows`` of a table's ``column``, empty where the number of the row is -1."""
    gone = rows < 0
    chosen = column[np.where(gone, 0, rows)]
    return MaskedColumn(chosen, mask=np.ma.getmaskarray(chosen) | gone) if gone.any() else chosen
