"""Timing: header times, time shifts, target and place, JD/HJD/BJD and airmass (no network)."""

import logging
from typing import Any
from unittest import mock

import numpy as np
import pytest
from astropy import units as u
from astropy.coordinates import AltAz, EarthLocation, SkyCoord
from astropy.coordinates.name_resolve import NameResolveError
from astropy.io import fits
from astropy.time import Time

from myraflib import _timing as T
from myraflib.errors import CoordinateError, HeaderKeyError
from myraflib.fits import Fits


def copy(image: Fits) -> Fits:
    """Return an in-memory copy, so an in-place operation leaves ``image`` as it was."""
    return Fits(ccd=image.ccd())


LA_PALMA = EarthLocation.from_geodetic(-17.88 * u.deg, 28.76 * u.deg, 2396 * u.m)
ORION = SkyCoord("05:41:00 -02:27:00", unit=(u.hourangle, u.deg))
NIGHT = Time("2020-01-01T22:00:00", scale="utc")


# ----- times ------------------------------------------------------------------------


def test_mid_time_rules(caplog: pytest.LogCaptureFixture) -> None:
    assert T.mid_time(fits.Header({"DATE-AVG": "2020-01-01T00:00:10", "DATE-OBS": "2019-01-01"}), 100).isot \
        == "2020-01-01T00:00:10.000"
    assert T.mid_time(fits.Header({"DATE-OBS": "2020-01-01T00:00:00"}), 20).isot == "2020-01-01T00:00:10.000"
    assert T.mid_time(fits.Header({"DATE-OBS": "2020-01-01", "TIME-OBS": "01:00:00"}), 0).isot \
        == "2020-01-01T01:00:00.000"
    assert T.mid_time(fits.Header({"DATE-OBS": "2020-01-01", "UT": "02:00:00"}), None).isot \
        == "2020-01-01T02:00:00.000"
    assert T.mid_time(fits.Header({"DATE-OBS": "2020-01-01T00:00:00", "TIMESYS": "TT"}), 0).scale == "tt"
    assert T.mid_time(fits.Header({"DATE-OBS": "2020-01-01T00:00:00", "TIMESYS": "XYZ"}), 0).scale == "utc"
    assert T.mid_time(fits.Header({"OBJECT": "x"}), 1) is None
    assert T.mid_time(None, 1) is None
    with caplog.at_level(logging.WARNING, logger="myraflib._timing"):
        assert T.mid_time(fits.Header({"DATE-OBS": "yesterday"}), 1) is None
    assert "cannot be read" in caplog.text


def test_header_time() -> None:
    header = fits.Header({"DATE-OBS": "2020-01-01", "TIME-OBS": "01:00:00", "MJD": "2020-05-05T05:05:05",
                          "TIMESYS": "TAI", "BAD": "noon"})
    assert T.header_time(header).isot == "2020-01-01T01:00:00.000" and T.header_time(header).scale == "tai"
    assert T.header_time(header, "MJD").isot == "2020-05-05T05:05:05.000"
    with pytest.raises(HeaderKeyError, match="no 'NOPE'"):
        T.header_time(header, "NOPE")
    with pytest.raises(HeaderKeyError, match="not a time"):
        T.header_time(header, "BAD")


def test_observation_time(caplog: pytest.LogCaptureFixture) -> None:
    header = fits.Header({"DATE-OBS": "2020-01-01T00:00:00", "EXPTIME": 60, "DATE-END": "2020-01-01T00:01:00"})
    assert T.observation_time(header).isot == "2020-01-01T00:00:30.000"
    assert T.observation_time(header, exposure=20).isot == "2020-01-01T00:00:10.000"
    assert T.observation_time(header, exposure=None).isot == "2020-01-01T00:00:00.000"
    assert T.observation_time(header, time="DATE-END").isot == "2020-01-01T00:01:00.000"
    with caplog.at_level(logging.WARNING, logger="myraflib._timing"):
        assert T.observation_time(header, exposure="ITIME").isot == "2020-01-01T00:00:00.000"
    assert "using the start time" in caplog.text
    with pytest.raises(HeaderKeyError, match="DATE-OBS"):
        T.observation_time(fits.Header({"OBJECT": "x"}))


@pytest.mark.parametrize(
    ("start", "amount", "unit", "expected"),
    [
        ("2020-01-01T00:00:00", 90, None, "2020-01-01T00:01:30.000"),
        ("2020-01-01T00:00:00", 90 * u.s, None, "2020-01-01T00:01:30.000"),
        ("2020-01-01T00:00:00", -2 * u.h, None, "2019-12-31T22:00:00.000"),
        ("2020-01-01T00:00:00", 1, "week", "2020-01-08T00:00:00.000"),
        ("2020-01-01T00:00:00", -1.5, "minute", "2019-12-31T23:58:30.000"),
        ("2020-01-01T00:00:00", 3, "hour", "2020-01-01T03:00:00.000"),
        ("2020-01-01T00:00:00", 0.5, "day", "2020-01-01T12:00:00.000"),
        ("2020-01-31T10:00:00", 1, "month", "2020-02-29T10:00:00.000"),
        ("2020-03-31T10:00:00", -13, "month", "2019-02-28T10:00:00.000"),
        ("2020-02-29T10:00:00", 1, "year", "2021-02-28T10:00:00.000"),
    ],
)
def test_shift_time(start: str, amount: Any, unit: str | None, expected: str) -> None:
    moved = T.shift_time(Time(start, scale="tt"), amount, unit)
    assert moved.isot == expected and moved.scale == "tt"


def test_shift_time_errors() -> None:
    with pytest.raises(ValueError, match="whole number"):
        T.shift_time(NIGHT, 1.5, "month")
    with pytest.raises(ValueError):
        T.shift_time(NIGHT, 1, "fortnights-ish")
    with pytest.raises(u.UnitsError):
        T.shift_time(NIGHT, 1, "parsec")
    with pytest.raises(u.UnitsError):
        T.shift_time(NIGHT, 1 * u.m)
    with pytest.raises(ValueError, match="not both"):
        T.shift_time(NIGHT, 1 * u.h, "hour")


# ----- target and place -------------------------------------------------------------


def test_resolve_target_from_header_and_arguments() -> None:
    assert T.resolve_target(ORION).separation(ORION).arcsec < 1e-6
    sample = Fits.sample().pure_header()  # OBJCTRA/OBJCTDEC, sexagesimal
    assert T.resolve_target(None, sample).separation(SkyCoord("05:41:06 -02:27:30", unit=(u.hourangle, u.deg))) \
        .arcsec < 1e-6
    degrees = fits.Header({"RA": 85.25, "DEC": -2.45})
    assert T.resolve_target(None, degrees).ra.deg == pytest.approx(85.25)
    assert T.resolve_target("05:41:00 -02:27:00").separation(ORION).arcsec < 1e-6
    coords_in_key = fits.Header({"TARGPOS": "85.25 -2.45"})
    assert T.resolve_target("TARGPOS", coords_in_key).dec.deg == pytest.approx(-2.45)


def test_resolve_target_by_name() -> None:
    with mock.patch.object(SkyCoord, "from_name", return_value=ORION) as lookup:
        assert T.resolve_target(None, fits.Header({"OBJECT": "B 33"})).separation(ORION).arcsec < 1e-6
        T.resolve_target("Horsehead Nebula")
    assert [call.args[0] for call in lookup.call_args_list] == ["B 33", "Horsehead Nebula"]
    with mock.patch.object(SkyCoord, "from_name", side_effect=RuntimeError("offline")):
        with pytest.raises(CoordinateError, match="'Nowhere'.*offline"):
            T.resolve_target("Nowhere")
    with pytest.raises(HeaderKeyError, match=r"no RA/DEC or OBJECT keywords.*; give the target \(target=\.\.\.\)"):
        T.resolve_target(None, fits.Header())


def test_the_error_about_a_name_is_one_short_line() -> None:
    """Sesame's answer lists every address that was asked, and what each said: 700 characters, and no help."""
    answer = ("All Sesame queries failed. Unable to retrieve coordinates. See errors per URL below: \n"
              "https://a.org/cgi-bin/nph-sesame/SNV?nova: timed out\nhttp://b.org/SNV?nova: Moved Permanently")
    with mock.patch.object(SkyCoord, "from_name", side_effect=NameResolveError(answer)):
        with pytest.raises(CoordinateError) as error:
            T.resolve_target("nova")
    assert str(error.value) == ("cannot find the target 'nova': All Sesame queries failed; "
                                "give its RA and Dec (target=...)")


def test_a_name_is_looked_up_once() -> None:
    """A batch asks for the same name for every file: Sesame is asked once; a failure is not kept."""
    with mock.patch.object(SkyCoord, "from_name", side_effect=[RuntimeError("offline"), ORION]) as lookup:
        with pytest.raises(CoordinateError):
            T.resolve_target("Barnard 33 once")
        assert all(T.resolve_target("Barnard 33 once") is not None for _ in range(3))
    assert lookup.call_count == 2


@pytest.mark.parametrize(
    "header",
    [
        {"OBSGEO-X": LA_PALMA.x.to_value(u.m), "OBSGEO-Y": LA_PALMA.y.to_value(u.m),
         "OBSGEO-Z": LA_PALMA.z.to_value(u.m)},
        {"OBSGEO-B": 28.76, "OBSGEO-L": -17.88, "OBSGEO-H": 2396},
        {"SITELAT": "28:45:36", "SITELONG": "-17:52:48", "SITEELEV": 2396},
        {"LAT-OBS": 28.76, "LONG-OBS": 342.12, "ALT-OBS": 2396},
    ],
)
def test_location_from_header(header: dict[str, Any]) -> None:
    place = T.location_from_header(fits.Header(header))
    assert place is not None
    assert place.lat.deg == pytest.approx(28.76, abs=1e-6) and place.lon.deg == pytest.approx(-17.88, abs=1e-6)
    assert place.height.to_value(u.m) == pytest.approx(2396, abs=1e-3)


@pytest.mark.parametrize(
    "header",
    [
        {"SITELAT": -31.277, "SITELONG": 210.934},  # sample.fits (DSS): Siding Spring, west-positive
        {"SITELAT": -31.277, "SITELONG": "-149:03:57.6"},
        {"LAT-OBS": -31.277, "LONG-OBS": 210.934},
    ],
)
def test_location_from_header_west_longitude(header: dict[str, Any]) -> None:
    place = T.location_from_header(fits.Header(header), west_longitude=True)
    assert place is not None and place.lon.deg == pytest.approx(149.066, abs=1e-6)
    default = T.location_from_header(fits.Header(header))
    assert default is not None and default.lon.deg == pytest.approx(-149.066, abs=1e-6)


def test_west_longitude_leaves_obsgeo_alone() -> None:
    header = fits.Header({"OBSGEO-B": 28.76, "OBSGEO-L": -17.88, "SITELAT": 0.0, "SITELONG": 17.88})
    place = T.location_from_header(header, west_longitude=True)  # OBSGEO-L comes first: FITS says east
    assert place is not None and place.lon.deg == pytest.approx(-17.88)
    assert T.resolve_location(None, fits.Header({"SITELAT": 28.76, "SITELONG": 17.88}),
                              west_longitude=True).lon.deg == pytest.approx(-17.88)
    assert T.resolve_location((28.76, -17.88, 2396), west_longitude=True).lon.deg == pytest.approx(-17.88)


def test_resolve_location() -> None:
    assert T.resolve_location(LA_PALMA) is LA_PALMA
    assert T.resolve_location((28.76, -17.88, 2396)).lon.deg == pytest.approx(-17.88)
    with pytest.raises(ValueError, match="latitude, longitude, height"):
        T.resolve_location((1, 2))
    assert T.location_from_header(fits.Header()) is None
    with pytest.raises(HeaderKeyError, match=r"no OBSGEO/SITELAT/.*; give the observatory \(location=\.\.\.\)"):
        T.resolve_location(None, fits.Header())
    with mock.patch.object(EarthLocation, "of_site", return_value=LA_PALMA) as site:
        assert T.resolve_location("OBSERVAT", fits.Header({"OBSERVAT": "lapalma"})) is LA_PALMA
        T.resolve_location("Roque de los Muchachos")
    assert [call.args[0] for call in site.call_args_list] == ["lapalma", "Roque de los Muchachos"]
    with mock.patch.object(EarthLocation, "of_site", side_effect=KeyError("no such site")):
        with pytest.raises(ValueError, match="unknown observatory 'Atlantis'"):
            T.resolve_location("Atlantis")


# ----- JD, HJD, BJD, airmass --------------------------------------------------------


def test_timing_matches_astropy() -> None:
    result = T.timing(NIGHT, ORION, LA_PALMA)
    assert result.jd == pytest.approx(NIGHT.jd, abs=1e-9)
    heliocentric = NIGHT.light_travel_time(ORION, kind="heliocentric", location=LA_PALMA)
    barycentric = NIGHT.light_travel_time(ORION, kind="barycentric", location=LA_PALMA)
    assert (result.hjd - NIGHT.jd) * 86400 == pytest.approx(heliocentric.to_value(u.s), abs=1e-3)
    assert result.bjd == pytest.approx((NIGHT.tdb + barycentric).jd, abs=1e-9)
    assert abs(result.hjd - result.jd) < 500 / 86400  # light needs at most ~500 s across 1 au
    assert 69 < (result.bjd - result.hjd) * 86400 < 69 + 10  # TDB - UTC is about 69 s in 2020
    altaz = ORION.transform_to(AltAz(obstime=NIGHT, location=LA_PALMA))
    assert result.altitude == pytest.approx(altaz.alt.deg)
    # No exposure: every airmass type is IRAF's formula at that moment; scale=None gives sec z.
    assert result.airmass == pytest.approx(T.airmass_of(altaz.alt.deg))
    assert T.timing(NIGHT, ORION, LA_PALMA, scale=None).airmass == pytest.approx(float(altaz.secz))


def test_airmass_of_iraf_formula() -> None:
    assert T.airmass_of(90.0) == pytest.approx(1.0)
    assert T.airmass_of(30.0) == pytest.approx(1.9960, abs=1e-4)  # z = 60 degrees: 0.2% below sec z
    assert T.airmass_of(10.0) == pytest.approx(5.6405, abs=1e-4)
    assert T.airmass_of(30.0, None) == pytest.approx(2.0)
    assert T.airmass_of(30.0, 1e9) == pytest.approx(2.0, rel=1e-6)  # a flat atmosphere is sec z
    assert np.allclose(T.airmass_of(np.array([90.0, 30.0]), None), [1, 2])


def test_effective_airmass_weights_one_four_one() -> None:
    hour = 3600.0
    begin, middle, end = (T.timing(NIGHT + shift * u.min, ORION, LA_PALMA).airmass for shift in (-30, 0, 30))
    kinds = {kind: T.timing(NIGHT, ORION, LA_PALMA, exposure=hour, airmass=kind).airmass
             for kind in T.AIRMASS_TYPES}
    assert kinds["beginning"] == pytest.approx(begin) and kinds["end"] == pytest.approx(end)
    assert kinds["middle"] == pytest.approx(middle)
    assert kinds["effective"] == pytest.approx((begin + 4 * middle + end) / 6)
    later = NIGHT + 2 * u.hour
    centred = T.timing(NIGHT, ORION, LA_PALMA, exposure=hour, airmass="middle", middle=later)
    assert centred.airmass == pytest.approx(T.timing(later, ORION, LA_PALMA).airmass)
    assert centred.jd == pytest.approx(NIGHT.jd, abs=1e-9)  # the times stay at the moment
    with pytest.raises(ValueError, match="airmass="):
        T.timing(NIGHT, ORION, LA_PALMA, airmass="mean")
    with pytest.raises(ValueError, match="scale="):
        T.timing(NIGHT, ORION, LA_PALMA, scale=0)


def test_airmass_comment() -> None:
    assert T.airmass_comment() == "airmass, IRAF effective (MYRaf)" == T.COMMENTS["airmass"]
    assert T.airmass_comment("middle", None) == "airmass, sec z middle (MYRaf)"
    assert T.airmass_comment("end", 800) == "airmass, IRAF scale 800 end (MYRaf)"


def test_timing_other_scales_and_below_horizon(caplog: pytest.LogCaptureFixture) -> None:
    in_tt = Time(NIGHT.tt.isot, scale="tt")
    assert T.timing(in_tt, ORION, LA_PALMA).jd == pytest.approx(NIGHT.jd, abs=1e-9)
    noon = Time("2020-01-01T12:00:00", scale="utc")
    with caplog.at_level(logging.WARNING, logger="myraflib._timing"):
        result = T.timing(noon, ORION, LA_PALMA)
    assert result.altitude < 0 and np.isnan(result.airmass) and "below the horizon" in caplog.text
    rising = ORION.transform_to(AltAz(obstime=NIGHT, location=LA_PALMA))  # above the horizon at NIGHT
    assert rising.alt.deg > 0
    assert np.isnan(T.timing(NIGHT, ORION, LA_PALMA, exposure=86400.0).airmass)  # its ends lie in daytime


# ----- Fits -------------------------------------------------------------------------


def _observed() -> Fits:
    header = fits.Header({"DATE-OBS": "2020-01-01T21:59:30", "EXPTIME": 60.0, "RA": 85.25, "DEC": -2.45,
                          "OBSGEO-B": 28.76, "OBSGEO-L": -17.88, "OBSGEO-H": 2396})
    return Fits.from_data_header(np.zeros((8, 8), dtype=np.float32), header)


def test_fits_shift_time() -> None:
    image = _observed()
    shifted = copy(image).shift_time(-2, "hour")
    assert shifted.pure_header()["MY-DATE"] == "2020-01-01T19:59:30.000"
    assert shifted.pure_header()["DATE-OBS"] == "2020-01-01T21:59:30"
    assert shifted.history()[0].startswith("shift_time(amount=-2, unit='hour', key='DATE-OBS', output_key='MY-DATE')")
    replaced = copy(image).shift_time(1 * u.day, output_key="DATE-OBS")
    assert replaced.pure_header()["DATE-OBS"] == "2020-01-02T21:59:30.000"
    assert "MY-DATE" not in image.pure_header()


def test_fits_timing_and_set_timing() -> None:
    image = _observed()
    expected = T.timing(NIGHT, ORION, LA_PALMA, exposure=60.0)  # mid-exposure is 22:00:00
    values = image.timing()
    assert values.jd == pytest.approx(expected.jd, abs=1e-9) and values.airmass == pytest.approx(expected.airmass)
    written = copy(image).set_timing().pure_header()
    assert written["MY-JD"] == pytest.approx(expected.jd, abs=1e-9)
    assert written["MY-HJD"] == pytest.approx(expected.hjd, abs=1e-9)  # v3 swapped HJD and BJD
    assert written["MY-BJD"] == pytest.approx(expected.bjd, abs=1e-9)
    assert written["MY-ARMSS"] == pytest.approx(expected.airmass)
    assert written.comments["MY-BJD"].startswith("BJD (TDB)")
    assert written.comments["MY-ARMSS"] == "airmass, IRAF effective (MYRaf)"
    secant = copy(image).set_timing(airmass="middle", scale=None)
    assert secant.pure_header()["MY-ARMSS"] == pytest.approx(
        T.timing(NIGHT, ORION, LA_PALMA, scale=None).airmass)
    assert secant.pure_header().comments["MY-ARMSS"] == "airmass, sec z middle (MYRaf)"
    assert "airmass='middle', scale=None" in secant.history()[0]
    assert copy(image).set_timing().history()[0].startswith("set_timing(target=None, location=None, time='mid'")
    west = _observed()
    header = west.pure_header()
    for key in ("OBSGEO-B", "OBSGEO-L", "OBSGEO-H"):
        del header[key]
    header.update({"SITELAT": 28.76, "SITELONG": 17.88, "SITEELEV": 2396})
    west = Fits.from_data_header(west.data(), header)
    assert west.timing(west_longitude=True).airmass == pytest.approx(expected.airmass)
    assert west.timing().airmass != pytest.approx(expected.airmass)  # read east: a place 35 degrees away
    assert "west_longitude=True" in copy(west).set_timing(west_longitude=True).history()[0]
    start = image.timing(target=ORION, location=LA_PALMA, time="DATE-OBS")
    assert (values.jd - start.jd) * 86400 == pytest.approx(30, abs=1e-3)
    assert start.airmass == pytest.approx(values.airmass)  # the airmass stays about mid-exposure
    no_date = Fits.from_data_header(image.data(), fits.Header({"MY-T": "2020-01-01T22:00:00", "EXPTIME": 60.0}))
    assert no_date.timing(target=ORION, location=LA_PALMA, time="MY-T").airmass == pytest.approx(
        values.airmass)  # no DATE-OBS: the exposure is centred on the given time


@pytest.mark.parametrize(("cards", "said"), [
    ({"DATE-OBS": "unknown"}, "no readable DATE-AVG or DATE-OBS"), ({"RA": "unknown"}, "cannot read the coordinates"),
    ({"OBSGEO-L": "east"}, "place of the observatory cannot be read"), ({"OBSGEO-B": 128.76}, "128.76"),
    ({"OBSGEO-X": "a", "OBSGEO-Y": 1.0, "OBSGEO-Z": 2.0}, "place of the observatory cannot be read")])
def test_a_header_that_cannot_be_used_is_named(cards: dict[str, Any], said: str) -> None:
    header = _observed().pure_header()
    header.update(cards)
    image = Fits.from_data_header(np.zeros((8, 8)), header)
    with pytest.raises((HeaderKeyError, CoordinateError)) as raised:
        image.timing()
    assert raised.value.args[0].startswith(f"{image.label}: ") and said in raised.value.args[0]
    if "DATE-OBS" in cards:
        with pytest.raises(HeaderKeyError, match=f"{image.label}: DATE-OBS = 'unknown' is not a time"):
            image.shift_time(1, "hour")
    with pytest.raises(ValueError, match="^airmass="):  # a wrong option is not about the image
        _observed().timing(airmass="end of it")


def test_set_timing_iraf_keys(caplog: pytest.LogCaptureFixture) -> None:
    image = _observed()
    header = image.pure_header()
    header["AIRMASS"] = (1.234, "from the telescope")
    image = Fits.from_data_header(image.data(), header)
    mine = copy(image).set_timing().pure_header()
    assert mine["AIRMASS"] == 1.234 and "JD" not in mine and "MY-ARMSS" in mine  # the default leaves them alone
    with caplog.at_level(logging.INFO, logger="myraflib.fits"):
        iraf = copy(image).set_timing(iraf_keys=True)
    written = iraf.pure_header()
    expected = image.timing()
    assert written["JD"] == pytest.approx(expected.jd, abs=1e-9)
    assert written["HJD"] == pytest.approx(expected.hjd, abs=1e-9)
    assert written["MY-BJD"] == pytest.approx(expected.bjd, abs=1e-9)  # IRAF has no BJD keyword
    assert written["AIRMASS"] == pytest.approx(expected.airmass)
    assert written.comments["AIRMASS"] == "airmass, IRAF effective (MYRaf)"
    assert not any(key in written for key in ("MY-JD", "MY-HJD", "MY-ARMSS"))
    assert "replacing AIRMASS = 1.234" in caplog.text and "replacing JD" not in caplog.text
    assert "iraf_keys=True" in iraf.history()[0]


def test_set_timing_skips_an_undefined_airmass(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="myraflib.fits"):
        written = _observed().set_timing(exposure=86400.0).pure_header()  # the exposure's ends lie in daytime
    assert "MY-JD" in written and "MY-ARMSS" not in written  # FITS cannot hold NaN
    assert [record.getMessage() for record in caplog.records] == ["the target is below the horizon: it has no airmass"]
