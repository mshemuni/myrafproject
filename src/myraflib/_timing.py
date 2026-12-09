"""Header time calculations (from the v3 GUI's header calculator).

- ``shift_time``: move a time by any astropy time unit, or by whole calendar months/years.
- ``observation_time``: the time of an image: mid-exposure (``DATE-AVG``, else
  ``DATE-OBS`` plus half the exposure) or the value of one header keyword.
- ``timing``: JD, HJD (UTC), BJD (TDB) and airmass for a target seen from a
  place at a time.
- ``resolve_target`` / ``resolve_location``: read the target and the place
  from arguments or from the header.

v3 wrote HJD under ``MY_BJD`` and BJD under ``MY_HJD``; here each value goes
under its own key (see :data:`KEYS`).
"""

from __future__ import annotations

import calendar
import logging
from dataclasses import dataclass
from typing import Any

import numpy as np
from astropy import units as u
from astropy.coordinates import AltAz, EarthLocation, SkyCoord
from astropy.io import fits
from astropy.time import Time

from myraflib import _astrometry
from myraflib.errors import CoordinateError, HeaderKeyError

logger = logging.getLogger(__name__)

CALENDAR_UNITS = ("month", "year")

KEYS = {
    "time": "MY-DATE",
    "jd": "MY_JD",
    "hjd": "MY_HJD",
    "bjd": "MY_BJD",
    "airmass": "MY_ARMSS",
}
COMMENTS = {
    "time": "shifted time (MYRaf)",
    "jd": "JD (UTC) (MYRaf)",
    "hjd": "HJD (UTC) (MYRaf)",
    "bjd": "BJD (TDB) (MYRaf)",
    "airmass": "airmass, sec z (MYRaf)",
}

# Header keywords holding the target's position, then its name.
TARGET_KEYS = (("OBJCTRA", "OBJCTDEC"), ("RA", "DEC"), ("RA_OBJ", "DEC_OBJ"), ("CAT-RA", "CAT-DEC"))
NAME_KEY = "OBJECT"


# ----- times ------------------------------------------------------------------------


def _scale(header: fits.Header) -> str:
    scale = str(header.get("TIMESYS", "utc")).strip().lower()
    return scale if scale in Time.SCALES else "utc"


def header_time(header: fits.Header, key: str = "DATE-OBS") -> Time:
    """Return the time in header keyword ``key``, scale from ``TIMESYS`` (else UTC).

    A date-only ``DATE-OBS`` takes its time of day from ``TIME-OBS`` or ``UT``.
    """
    if key not in header:
        raise HeaderKeyError(f"the header has no {key!r} keyword")
    text = str(header[key]).strip()
    if key == "DATE-OBS" and "T" not in text:
        clock = header.get("TIME-OBS", header.get("UT"))
        if clock:
            text = f"{text}T{str(clock).strip()}"
    try:
        return Time(text, scale=_scale(header))
    except ValueError as exc:
        raise HeaderKeyError(f"{key} = {header[key]!r} is not a time") from exc


def mid_time(header: fits.Header | None, exposure: float | None) -> Time | None:
    """Return the mid-exposure time, or ``None`` if the header has no readable date.

    ``DATE-AVG`` if present; else ``DATE-OBS`` (see :func:`header_time`) plus
    half the exposure.
    """
    if not header:
        return None
    try:
        if "DATE-AVG" in header:
            return header_time(header, "DATE-AVG")
        if "DATE-OBS" not in header:
            return None
        moment = header_time(header, "DATE-OBS")
    except HeaderKeyError:
        logger.warning("the header's observation date cannot be read")
        return None
    if exposure:
        moment = moment + exposure / 2 * u.s
    return moment


def observation_time(header: fits.Header, time: str = "mid", exposure: float | str | None = "EXPTIME") -> Time:
    """Return the time of the image: ``time="mid"`` for mid-exposure, else the header keyword ``time``.

    ``exposure`` (seconds, or a header keyword) is used only for ``"mid"``; a
    missing exposure keyword counts as zero.
    """
    if time != "mid":
        return header_time(header, time)
    seconds = None
    if isinstance(exposure, str):
        try:
            seconds = float(header[exposure])
        except (KeyError, ValueError, TypeError):
            logger.warning("no exposure in %r: using the start time", exposure)
    elif exposure is not None:
        seconds = float(exposure)
    moment = mid_time(header, seconds)
    if moment is None:
        raise HeaderKeyError("the header has no readable DATE-AVG or DATE-OBS")
    return moment


def shift_time(moment: Time, amount: float | u.Quantity, unit: str | None = None) -> Time:
    """Return ``moment`` moved by ``amount``.

    ``amount`` is a time ``Quantity`` (``30 * u.min``), or a number in ``unit``:
    any astropy time unit name (``"second"``, ``"minute"``, ``"hour"``, ``"day"``,
    ``"week"``...; seconds when ``None``), or ``"month"``/``"year"`` for whole
    calendar steps (astropy's ``yr`` is the Julian year of 365.25 days, and it
    has no month). A month step past the month's end lands on its last day.
    """
    if isinstance(amount, u.Quantity):
        if unit is not None:
            raise ValueError("give the unit in the Quantity or in unit, not both")
        return moment + amount.to(u.s)
    if unit not in CALENDAR_UNITS:
        return moment + (amount * u.Unit(unit or "second")).to(u.s)
    if amount != int(amount):
        raise ValueError(f"{unit}s must be a whole number, got {amount}")
    months = int(amount) * (12 if unit == "year" else 1)
    start = moment.to_datetime()
    index = start.month - 1 + months
    year, month = start.year + index // 12, index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return Time(start.replace(year=year, month=month, day=day), scale=moment.scale)


# ----- target and place -------------------------------------------------------------


def resolve_target(target: Any, header: fits.Header | None = None) -> SkyCoord:
    """Return the target's position.

    ``target``: a ``SkyCoord``; a header keyword holding a name or position;
    a position string (``"05:41:00 -02:27:00"``); or an object name, looked up
    online (Sesame). ``None`` reads the header: ``OBJCTRA``/``OBJCTDEC``,
    ``RA``/``DEC``, ``RA_OBJ``/``DEC_OBJ``, ``CAT-RA``/``CAT-DEC``, then ``OBJECT``.
    """
    header = header if header is not None else fits.Header()
    if isinstance(target, SkyCoord):
        return target.icrs
    if target is None:
        for ra_key, dec_key in TARGET_KEYS:
            if ra_key in header and dec_key in header:
                return _astrometry.parse_coords(ra=header[ra_key], dec=header[dec_key])[0]
        if NAME_KEY not in header:
            raise HeaderKeyError("no target given and the header has no RA/DEC or OBJECT keywords")
        target = NAME_KEY
    text = str(header[target]).strip() if target in header else str(target).strip()
    try:
        return _astrometry.parse_coords(text)[0]
    except CoordinateError:
        pass
    try:
        return SkyCoord.from_name(text).icrs
    except Exception as exc:  # astropy raises NameResolveError, or network errors
        raise CoordinateError(f"cannot find the target {text!r}: {exc}") from exc


def location_from_header(header: fits.Header, west_longitude: bool = False) -> EarthLocation | None:
    """Return the observatory's place from the header, or ``None``.

    Reads ``OBSGEO-X/Y/Z`` (metres), ``OBSGEO-B/L/H``, ``SITELAT``/``SITELONG``
    (+``SITEELEV``) or ``LAT-OBS``/``LONG-OBS`` (+``ALT-OBS``). Longitudes are
    east-positive; ``west_longitude=True`` reads ``SITELONG`` and ``LONG-OBS``
    as west-positive. ``SITELONG`` has no standard sign: DSS and IRAF-style
    headers write it west-positive, most capture software east-positive, and
    the value cannot tell which. ``OBSGEO-L`` is east-positive by the FITS
    standard and never flipped.
    """
    if all(key in header for key in ("OBSGEO-X", "OBSGEO-Y", "OBSGEO-Z")):
        return EarthLocation.from_geocentric(header["OBSGEO-X"], header["OBSGEO-Y"], header["OBSGEO-Z"], unit=u.m)
    for lat_key, lon_key, height_key in (("OBSGEO-B", "OBSGEO-L", "OBSGEO-H"), ("SITELAT", "SITELONG", "SITEELEV"),
                                         ("LAT-OBS", "LONG-OBS", "ALT-OBS")):
        if lat_key in header and lon_key in header:
            west = west_longitude and lon_key != "OBSGEO-L"
            return _location(header[lat_key], header[lon_key], header.get(height_key, 0.0), west)
    return None


def _location(lat: Any, lon: Any, height: Any, west: bool = False) -> EarthLocation:
    from astropy.coordinates import Angle, Latitude, Longitude

    east = -Angle(lon, unit=u.deg) if west else Angle(lon, unit=u.deg)
    return EarthLocation.from_geodetic(Longitude(east, wrap_angle=180 * u.deg),
                                       Latitude(lat, unit=u.deg), float(height) * u.m)


def resolve_location(location: Any, header: fits.Header | None = None, west_longitude: bool = False) -> EarthLocation:
    """Return the observatory's place.

    ``location``: an ``EarthLocation``; ``(lat, lon, height_m)`` in degrees;
    a header keyword holding an observatory name; or an observatory name: one
    of the user's (``config.add_observatory``) or any astropy site. ``None``
    reads the header (see :func:`location_from_header`; ``west_longitude``
    applies there only).
    """
    header = header if header is not None else fits.Header()
    if isinstance(location, EarthLocation):
        return location
    if location is None:
        found = location_from_header(header, west_longitude)
        if found is None:
            raise HeaderKeyError("no observatory given and the header has no OBSGEO/SITELAT/LAT-OBS keywords")
        return found
    if isinstance(location, (tuple, list)):
        if len(location) != 3:
            raise ValueError("location must be (latitude, longitude, height in metres)")
        return _location(*location)
    from myraflib.config import config

    name = str(header[location]).strip() if location in header else str(location).strip()
    return config.observatory(name)


# ----- JD, HJD, BJD, airmass --------------------------------------------------------


@dataclass(frozen=True)
class Timing:
    """Times and airmass of one observation."""

    jd: float
    hjd: float
    bjd: float
    airmass: float
    altitude: float


def timing(moment: Time, target: SkyCoord, location: EarthLocation) -> Timing:
    """Return JD (UTC), HJD (UTC), BJD (TDB) and airmass (sec z; NaN below the horizon)."""
    utc = Time(moment, location=location).utc
    hjd = utc + utc.light_travel_time(target, kind="heliocentric", location=location)
    bjd = utc.tdb + utc.light_travel_time(target, kind="barycentric", location=location)
    altaz = target.transform_to(AltAz(obstime=utc, location=location))
    altitude = float(altaz.alt.deg)
    airmass = float(altaz.secz) if altitude > 0 else np.nan
    if altitude <= 0:
        logger.warning("the target is below the horizon at %s: airmass is NaN", utc.isot)
    return Timing(jd=float(utc.jd), hjd=float(hjd.utc.jd), bjd=float(bjd.tdb.jd), airmass=airmass,
                  altitude=altitude)
