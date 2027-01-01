"""``FitsArray.light_curve`` and ``myraf lightcurve``: a star compared with others, on many images (issue #224)."""

import logging
import shlex
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.table import QTable, Table
from astropy.time import Time
from astropy.wcs import WCS

from myrafcli import main
from myraflib import _light_curve
from myraflib._light_curve import read_stars
from myraflib.choices import light_curve_columns, light_curve_stars
from myraflib.errors import ArgumentError, HeaderKeyError
from myraflib.fits import Fits
from myraflib.fitsarray import FitsArray
from myraflib.tables import read_table, write_table

SHAPE = (140, 160)
STARS = [(75.0, 30.0), (80.0, 82.0), (30.0, 35.0), (118.0, 40.0), (36.0, 90.0), (125.0, 85.0), (110.0, 112.0),
         (55.0, 116.0)]
LIGHT = np.array([6e4, 2e5, 9e4, 7e4, 4e4, 5e4, 1.2e5, 3e4])  # ADU, of each star
STAR, ONE, TWO, CHECK = STARS[0], STARS[1], STARS[6], STARS[2]
SEEN = (1.0, 0.9, 0.7, 0.85, 1.0)  # of the light of the star that varies
CLOUDS = (1.0, 0.8, 0.5, 0.9, 1.0)
SHIFTS = ((0, 0), (3, -2), (5, -4), (-2, 3), (4, 4))
SITE = (36.82, 30.34, 2500.0)
OPTIONS: dict[str, Any] = {"apertures": 6, "epadu": "GAIN", "location": SITE}


def expose(number: int, wcs: bool = True, **header: Any) -> Fits:
    """Return an image of the night: the stars moved, behind clouds, and the first one as bright as it is then."""
    light = LIGHT * CLOUDS[number]
    light[0] *= SEEN[number]
    y, x = np.indices(SHAPE)
    data = np.full(SHAPE, 200.0)
    for (at_x, at_y), all_ in zip(np.add(STARS, SHIFTS[number]), light, strict=True):
        data += all_ / (2 * np.pi * 1.7 ** 2) * np.exp(-((x - at_x) ** 2 + (y - at_y) ** 2) / (2 * 1.7 ** 2))
    cards = fits.Header({"DATE-OBS": f"2026-07-15T21:{10 * number:02}:00", "EXPTIME": 120.0, "GAIN": 2.0,
                         "FILTER": "V"})
    if wcs:
        place = WCS(naxis=2)
        place.wcs.ctype, place.wcs.crval, place.wcs.cdelt = ["RA---TAN", "DEC--TAN"], [305, 4.63], [-3e-4, 3e-4]
        place.wcs.crpix = np.add([76, 76], SHIFTS[number])
        cards.update(place.to_header())
    cards.update({key.replace("_", "-"): value for key, value in header.items()})
    return Fits.from_data_header(np.random.default_rng(number).poisson(data * 2).astype(np.float32) / 2, cards)


@pytest.fixture(scope="module")
def night() -> FitsArray:
    return FitsArray([expose(number) for number in range(5)])


@pytest.fixture(scope="module")
def blind() -> FitsArray:
    """The same images without a WCS, with the place of the telescope in the header."""
    return FitsArray([expose(number, wcs=False, RA=305.01, DEC=4.62) for number in range(5)])


def sky(*points: tuple[float, float]) -> SkyCoord:
    """Return where pixels of the first image are on the sky."""
    return SkyCoord(WCS(expose(0).pure_header()).pixel_to_world(*np.transpose(points)))


def same(one: QTable, other: QTable, tolerance: float = 1e-7) -> None:
    """Compare all numbers, to the ``tolerance``; that of a time is in days, as it is a part of 2 461 237 otherwise."""
    assert one.colnames == other.colnames and len(one) == len(other)
    for name in one.colnames:
        if other[name].dtype.kind == "f":
            rtol, atol = (0, 1e-8) if name == "bjd" else (tolerance, tolerance)
            np.testing.assert_allclose(u.Quantity(one[name]).value, u.Quantity(other[name]).value, rtol, atol,
                                       err_msg=name)


# ----- what it measures -------------------------------------------------------------------------------


def test_the_star_varies_and_the_clouds_are_gone(night: FitsArray) -> None:
    curve = night.light_curve(STAR, [ONE, TWO], check=CHECK, **OPTIONS)
    assert tuple(curve.colnames) == light_curve_columns(2, check=True) and len(curve) == 5
    truth = -2.5 * np.log10(LIGHT[0] * np.array(SEEN) / (LIGHT[1] + LIGHT[6]))
    np.testing.assert_allclose(curve["dmag"].value, truth, atol=0.012)
    np.testing.assert_allclose(curve["dmag_check"].value, -2.5 * np.log10(9e4 / 3.2e5), atol=0.01)
    assert np.ptp(curve["mag_comparison1"].value) > 0.7  # the clouds are in the magnitudes as they are
    assert list(curve["image"]) == night.labels() and set(curve["flag"]) == {""}
    assert set(curve.meta["tracking"].values()) == {"match"}
    assert curve.meta["stars"] == {"star": [75, 30], "comparison1": [80, 82], "comparison2": [110, 112],
                                   "check": [30, 35]}


def test_each_star_has_what_the_photometry_gives_it(night: FitsArray) -> None:
    """The flux and the magnitude of every star are in the table, too, and each of them has its error."""
    curve = night.light_curve(STAR, [ONE, TWO], check=CHECK, zmag=23, annulus=9, dannulus=7, **OPTIONS)
    measured = night.photometry([STAR, ONE, TWO, CHECK], apertures=6, epadu="GAIN", itime="EXPTIME", zmag=23,
                                annulus=9, dannulus=7, track=True)
    for number, star in enumerate(light_curve_stars(2, check=True), start=1):
        rows = measured[measured["id"] == number]
        for name in ("flux", "flux_error", "mag", "mag_err"):
            assert curve[f"{name}_{star}"].unit == rows[name].unit is not None
            np.testing.assert_array_equal(curve[f"{name}_{star}"].value, rows[name].value)
            assert np.all(curve[f"{name}_{star}"].value > 0)


@pytest.mark.parametrize("comparison", [[ONE], [ONE, TWO, STARS[3]]], ids=["one", "three"])
def test_the_light_of_the_comparison_stars_is_added(night: FitsArray, comparison: list[tuple[float, float]]) -> None:
    curve = night.light_curve(STAR, comparison, check=CHECK, **OPTIONS)
    numbers = range(1, len(comparison) + 1)
    others = sum(curve[f"flux_comparison{number}"].value for number in numbers)
    variance = sum(curve[f"flux_error_comparison{number}"].value ** 2 for number in numbers)
    for name, end in (("star", ""), ("check", "_check")):
        flux, error = curve[f"flux_{name}"].value, curve[f"flux_error_{name}"].value
        np.testing.assert_allclose(curve[f"dmag{end}"].value, 2.5 * np.log10(others / flux))
        np.testing.assert_allclose(curve[f"dmag_err{end}"].value,
                                   1.0857 * np.sqrt((error / flux) ** 2 + variance / others ** 2))
        assert curve[f"dmag{end}"].unit == curve[f"dmag_err{end}"].unit == u.mag
    if len(comparison) == 1:  # that is the difference of two magnitudes
        np.testing.assert_allclose(curve["dmag"].value, (curve["mag_star"] - curve["mag_comparison1"]).value)
        np.testing.assert_allclose(curve["dmag_err"].value,
                                   np.hypot(curve["mag_err_star"], curve["mag_err_comparison1"]).value)


def test_several_apertures_have_a_row_each(night: FitsArray) -> None:
    both = night.light_curve(STAR, ONE, **OPTIONS | {"apertures": [4, 6, 4]})
    assert both["aperture"].value.tolist() == [4, 6] * 5 and both["aperture"].unit == u.pix
    assert list(both["image"]) == [label for label in night.labels() for _ in range(2)]
    for radius in (4, 6):
        same(both[both["aperture"] == radius * u.pix], night.light_curve(STAR, ONE, **OPTIONS | {"apertures": radius}))


def test_without_a_check_star(night: FitsArray) -> None:
    curve = night.light_curve(STAR, ONE, **OPTIONS)
    assert tuple(curve.colnames) == light_curve_columns() and not [name for name in curve.colnames if "check" in name]


# ----- when ---------------------------------------------------------------------------------------------


def times(images: FitsArray, **options: Any) -> tuple[list[float], list[float]]:
    found = images.timing(location=SITE, **options)
    return [each.bjd for each in found], [each.airmass for each in found]


def test_the_times_are_those_of_the_star_itself(night: FitsArray) -> None:
    curve = night.light_curve(STAR, ONE, **OPTIONS)
    bjd, airmass = times(night, target=sky(STAR)[0])
    np.testing.assert_allclose(curve["bjd"], bjd, rtol=0, atol=2e-9)
    np.testing.assert_allclose(curve["airmass"], airmass, rtol=1e-9)
    centre = times(night, target="305 4.63")[0]
    assert 1e-8 < np.abs(curve["bjd"] - centre).max() < 1e-5  # not those of the middle of the image
    np.testing.assert_allclose(np.diff(curve["bjd"]) * 1440, 10, atol=0.001)


def test_the_target_can_be_given_or_is_in_the_header(night: FitsArray, blind: FitsArray) -> None:
    given = night.light_curve(STAR, ONE, target="20:20:00 +04:38:00", **OPTIONS)
    np.testing.assert_allclose(given["bjd"], times(night, target="20:20:00 +04:38:00")[0], rtol=0, atol=1e-12)
    np.testing.assert_allclose(blind.light_curve(STAR, ONE, **OPTIONS)["bjd"], times(blind)[0], rtol=0, atol=1e-12)
    nowhere = FitsArray([expose(number, wcs=False) for number in range(2)])
    with pytest.raises(HeaderKeyError, match="RA/DEC or OBJECT") as error:
        nowhere.light_curve(STAR, ONE, **OPTIONS)
    assert error.value.advice is not None and error.value.advice.option == "target"


def test_the_place_of_the_observatory(night: FitsArray) -> None:
    with pytest.raises(HeaderKeyError, match="OBSGEO/SITELAT") as error:
        night.light_curve(STAR, ONE, apertures=6)
    assert error.value.advice is not None and error.value.advice.option == "location"
    there = FitsArray([expose(number, SITELAT=36.82, SITELONG=-30.34, SITEELEV=2500.0) for number in range(2)])
    west = there.light_curve(STAR, ONE, apertures=6, epadu="GAIN", west_longitude=True)
    same(west, there.light_curve(STAR, ONE, **OPTIONS))
    assert abs(west["airmass"][0] - there.light_curve(STAR, ONE, apertures=6)["airmass"][0]) > 0.1


def test_the_exposure_is_that_of_the_times_and_of_the_magnitudes(caplog: pytest.LogCaptureFixture) -> None:
    images = FitsArray([expose(number, EXPOSURE=60.0) for number in range(2)])
    usual, short, seconds = (images.light_curve(STAR, ONE, itime=itime, **OPTIONS)
                             for itime in ("EXPTIME", "EXPOSURE", 60))
    same(short, seconds)
    np.testing.assert_allclose((usual["bjd"] - short["bjd"]) * 86400, 30, atol=1e-3)
    np.testing.assert_allclose((usual["mag_star"] - short["mag_star"]).value, 2.5 * np.log10(2), atol=1e-6)
    np.testing.assert_allclose(usual["dmag"].value, short["dmag"].value, atol=1e-9)
    for image in images:
        image.hedit("EXPTIME", delete=True)
    with caplog.at_level(logging.WARNING), pytest.raises(HeaderKeyError, match="EXPTIME"):
        images.light_curve(STAR, ONE, **OPTIONS)
    assert not caplog.records  # not first a warning that the times are those of the start


# ----- which stars ---------------------------------------------------------------------------------------


def test_stars_on_the_sky_are_placed_by_the_wcs(night: FitsArray) -> None:
    star, one, check = sky(STAR, ONE, CHECK)
    curve = night.light_curve(star, one, check, **OPTIONS)
    assert "tracking" not in curve.meta and set(curve["flag"]) == {""}
    pixels = night.light_curve(STAR, ONE, CHECK, **OPTIONS)
    np.testing.assert_allclose(curve["dmag"].value, pixels["dmag"].value, atol=1e-3)
    np.testing.assert_allclose(curve["bjd"], pixels["bjd"], rtol=0, atol=2e-9)
    assert curve.meta["stars"]["star"] == star.to_string("decimal", precision=6)
    followed = night.light_curve(star, one, check, track=True, **OPTIONS)
    assert set(followed.meta["tracking"].values()) == {"match"}


def test_pixels_without_tracking_stay_where_they_are(blind: FitsArray) -> None:
    still = FitsArray([blind[0], blind[0]]).light_curve(STAR, ONE, track=False, **OPTIONS)
    assert "tracking" not in still.meta and np.ptp(still["dmag"].value) == 0
    moved = FitsArray([blind[0], blind[2]]).light_curve(STAR, ONE, track=False, calgorithm="none", **OPTIONS)
    assert abs(moved["flux_star"][1] / moved["flux_star"][0]).value < 0.3  # the image moved by 5 pixels


def test_the_pixels_are_those_of_the_reference(night: FitsArray) -> None:
    first = night.light_curve(STAR, ONE, **OPTIONS)
    there = [tuple(np.add(star, SHIFTS[3])) for star in (STAR, ONE)]
    for reference in (3, night[3]):
        curve = night.light_curve(*there, reference=reference, **OPTIONS)
        np.testing.assert_allclose(curve["dmag"].value, first["dmag"].value, atol=1e-3)
        np.testing.assert_allclose(curve["bjd"], first["bjd"], rtol=0, atol=2e-9)
    with pytest.raises(IndexError, match="reference=5"):
        night.light_curve(STAR, ONE, reference=5, **OPTIONS)


TABLE = QTable({"id": [1, 2, 3], "x_centroid": [75.0, 80.0, 110.0] * u.pix, "y_centroid": [30.0, 82.0, 112.0] * u.pix})
TEXT = ("305.0003 4.6161", "304.9988 4.6318", "304.9898 4.6408")


@pytest.mark.parametrize("star, comparison", [
    ((75, 30), [(80, 82), (110, 112)]), ([75.0, 30.0], np.array([[80, 82], [110, 112]])),
    (np.array([75, 30]), [[80, 82], [110, 112]]), ([(75, 30)], ([80, 82], [110, 112])),
    (TABLE[0], TABLE[1:]), (TABLE[:1], [(80, 82), (110, 112)]),
    (TEXT[0], list(TEXT[1:])), ([TEXT[0]], TEXT[1:]), (SkyCoord(TEXT[0], unit="deg"), np.array(TEXT[1:])),
    ("20:20:00.072 +04:36:57.96", SkyCoord(TEXT[1:], unit="deg")),
])
def test_the_ways_to_give_stars(star: Any, comparison: Any) -> None:
    stars = read_stars(star, comparison)
    assert stars.names == ("star", "comparison1", "comparison2")
    if stars.on_sky:
        assert isinstance(stars.places, SkyCoord)
        np.testing.assert_allclose(stars.places.ra.deg, [305.0003, 304.9988, 304.9898], atol=1e-6)
        np.testing.assert_allclose(stars.places.dec.deg, [4.6161, 4.6318, 4.6408], atol=1e-6)
    else:
        np.testing.assert_array_equal(stars.places, [(75, 30), (80, 82), (110, 112)])


def test_one_comparison_star_needs_no_list() -> None:
    for comparison in ((80, 82), [(80, 82)], TABLE[1], TABLE[1:2]):
        assert read_stars((75, 30), comparison).names == ("star", "comparison1")
    assert read_stars(TEXT[0], TEXT[1], TEXT[2]).names == ("star", "comparison1", "check")


GONE = QTable({"x": [75.0, np.nan], "y": [30.0, 82.0]})


@pytest.mark.parametrize("stars, message", [
    (([(75, 30), (80, 82)], (110, 112)), "star: give one star, not 2"),
    (((75, 30), []), "comparison: give one star or more, not 0"),
    (((75, 30), (80, 82), [(30, 35), (110, 112)]), "check: give one star, not 2"),
    (((75, 30), (75, 30)), "star and comparison1 are the same star"),
    (((75, 30), (80, 82), (80.05, 82.05)), "comparison1 and check are the same star"),
    ((TEXT[0], [TEXT[1], TEXT[1]]), "comparison1 and comparison2 are the same star"),
    (((75, 30), TEXT[1]), "all the stars in pixels, or all of them on the sky"),
    ((GONE[1], (80, 82)), "star: a row of the table has no position"),
    (((75, 30), GONE), "comparison: a row of the table has no position"),
    (((75, np.nan), (80, 82)), "star: a position is not a number"),
    (((75, 30), "nowhere"), "comparison: "),
    ((TABLE["id"][0], (80, 82)), "star: "),
    ((Table({"flux": [1.0]}), (80, 82)), "star: "),
])
def test_stars_that_make_no_light_curve(stars: Sequence[Any], message: str) -> None:
    with pytest.raises(ArgumentError) as error:
        read_stars(*stars)
    assert message in str(error.value)


# ----- images on which something is missing ---------------------------------------------------------------


def test_a_star_that_leaves_the_image(caplog: pytest.LogCaptureFixture) -> None:
    """The row stays, with the time and what the other stars have, and says which star is missing."""
    images = FitsArray([expose(number, wcs=False, RA=305.0, DEC=4.63).crop(0, 0, 160, 121) for number in range(5)])
    with caplog.at_level(logging.WARNING):
        curve = images.light_curve(STAR, [ONE, TWO], CHECK, **OPTIONS)
    gone = "comparison2: cut by the edge"  # on the last two images it is less than 6 pixels from the edge
    assert list(curve["flag"]) == ["", "", "", gone, gone]
    assert [record.getMessage() for record in caplog.records] == [f"2 of 5 rows have no dmag: 2 x '{gone}'"]
    for name in ("dmag", "dmag_err", "dmag_check", "dmag_err_check", "mag_comparison2", "mag_err_comparison2"):
        assert np.isfinite(curve[name].value).tolist() == [True, True, True, False, False], name
    for name in ("bjd", "airmass", "mag_star", "mag_err_star", "mag_comparison1", "flux_error_check"):
        assert np.isfinite(curve[name]).all(), name


def table_of(rows: Sequence[tuple[Any, ...]]) -> QTable:
    """Return the photometry of two images, two stars and a radius, from ``order, id, flux, mag, pier, flag``."""
    order, number, flux, mag, pier, flag = zip(*rows, strict=True)
    return QTable({"order": order, "id": np.ma.masked_equal(number, 0), "flux": flux * u.adu,
                   "flux_error": np.full(len(rows), 2.0) * u.adu, "mag": mag * u.mag,
                   "mag_err": np.full(len(rows), 0.1) * u.mag, "pier": pier, "flag": flag, "KEY_hea": order})


NAN = np.nan
GOOD = [(1, 1, 100.0, 20.0, 0, ""), (1, 2, 200.0, 19.0, 0, "")]


@pytest.mark.parametrize("second, flag, has", [
    ([(2, 1, 50.0, 21.0, 0, ""), (2, 2, 200.0, 19.0, 0, "")], "", True),
    ([(2, 1, 5.0, 23.0, 0, "low SNR"), (2, 2, 200.0, 19.0, 0, "")], "star: low SNR", True),
    ([(2, 1, 5.0, 23.0, 0, "low SNR"), (2, 2, 2.0, 24.0, 0, "low SNR")], "all stars: low SNR", True),
    ([(2, 1, 50.0, 21.0, 0, ""), (2, 2, NAN, NAN, 301, "off image")], "comparison1: off image", False),
    ([(2, 1, -5.0, NAN, 304, ""), (2, 2, 200.0, 19.0, 0, "")], "star: no flux", False),
    ([(2, 1, -5.0, NAN, 304, "low SNR"), (2, 2, NAN, NAN, 305, "")],
     "star: low SNR; star: no flux; comparison1: bad pixel", False),
    ([(2, 0, 50.0, 21.0, 0, "frame not matched"), (2, 0, 200.0, 19.0, 0, "frame not matched")],
     "frame not matched", False),
    ([], "no star found", False),
])
def test_what_the_flag_says(second: list[tuple[Any, ...]], flag: str, has: bool,
                            caplog: pytest.LogCaptureFixture) -> None:
    stars, labels = read_stars((1, 1), (9, 9)), ["a.fits", "b.fits"]
    when = expose(0).timing(target="305 4.63", location=SITE)
    with caplog.at_level(logging.WARNING):
        curve = _light_curve.curve(table_of(GOOD + second), [when, when], labels, stars, [3.0], ["KEY"])
    assert list(curve["flag"]) == ["", flag] and curve["dmag"][0].value == pytest.approx(2.5 * np.log10(2))
    assert np.isfinite(curve["dmag"][1]) == np.isfinite(curve["dmag_err"][1]) == has
    assert curve["bjd"][1] == when.bjd and curve["airmass"][1] == when.airmass
    assert [record.getMessage() for record in caplog.records] == (
        [] if has else [f"1 of 2 rows have no dmag: 1 x '{flag}'"])
    assert np.ma.getmaskarray(curve["KEY_hea"]).tolist() == [False, not second]
    if flag == "frame not matched":  # what was measured there are not these stars
        assert np.isnan(curve["flux_star"][1]) and np.isnan(curve["mag_comparison1"][1])


def test_several_stars_in_a_flag(caplog: pytest.LogCaptureFixture) -> None:
    """The light of a comparison star that is missing is not replaced by that of the others."""
    def rows(order: int, *stars: tuple[float, float, int, str]) -> list[tuple[Any, ...]]:
        return [(order, number, *star) for number, star in enumerate(stars, start=1)]

    good, faint, gone = (100.0, 20.0, 0, ""), (5.0, 23.0, 0, "low SNR"), (-5.0, NAN, 304, "")
    measured = table_of([*rows(1, good, good, good, good), *rows(2, good, faint, faint, good),
                         *rows(3, good, good, gone, good), *rows(4, faint, faint, faint, faint)])
    stars, when = read_stars((1, 1), [(9, 9), (20, 20)], (30, 30)), expose(0).timing(target="305 4.63", location=SITE)
    curve = _light_curve.curve(measured, [when] * 4, list("abcd"), stars, [3.0])
    assert list(curve["flag"]) == ["", "comparison1, comparison2: low SNR", "comparison2: no flux",
                                   "all stars: low SNR"]
    for end in ("", "_check"):
        np.testing.assert_allclose(curve[f"dmag{end}"].value, [2.5 * np.log10(2), 2.5 * np.log10(0.1), NAN,
                                                               2.5 * np.log10(2)])
        assert np.isfinite(curve[f"dmag_err{end}"]).tolist() == [True, True, False, True]
    assert curve["flux_comparison2"][2].value == -5  # as it was measured


def test_an_image_without_any_star_keeps_its_row(blind: FitsArray, caplog: pytest.LogCaptureFixture,
                                                 tmp_path: Path) -> None:
    noise = np.random.default_rng(1).normal(200, 10, SHAPE).astype(np.float32)
    empty = Fits.from_data_header(noise, blind[1].pure_header())
    images = FitsArray([blind[0], empty, blind[2]])
    with caplog.at_level(logging.WARNING):
        curve = images.light_curve(STAR, ONE, headers=["FILTER"], **OPTIONS)
    assert len(curve) == 3 and np.isfinite(curve["dmag"].value).tolist() == [True, False, True]
    assert curve["flag"][1] in ("no star found", "frame not matched") and np.isfinite(curve["bjd"]).all()
    assert "1 of 3 rows have no dmag: 1 x " in caplog.text
    for ending in ("ecsv", "csv", "fits", "vot"):  # a table with gaps can be written and read again
        write_table(curve, tmp_path / f"curve.{ending}")
        again = read_table(tmp_path / f"curve.{ending}")
        assert len(again) == 3 and np.isnan(np.ma.filled(np.asarray(again["dmag"], dtype=float), np.nan)[1])


def test_a_night_without_any_difference_is_an_error(night: FitsArray) -> None:
    with pytest.raises(ArgumentError, match="no image has a difference in magnitude: 5 x 'comparison1: off image'"):
        night.light_curve(*sky(STAR, (400.0, 400.0)), **OPTIONS)


# ----- what it does not do ----------------------------------------------------------------------------------


def test_the_files_stay_as_they_are(night: FitsArray, tmp_path: Path) -> None:
    saved = night.save(tmp_path / "night", save_as="single")
    before = {path: path.read_bytes() for path in (tmp_path / "night").iterdir()}
    images = FitsArray.from_paths([path for path in saved.files()], workers=2)
    curve = images.light_curve(STAR, [ONE, TWO], CHECK, headers=["FILTER"], **OPTIONS)
    same(curve, night.light_curve(STAR, [ONE, TWO], CHECK, headers=["FILTER"], **OPTIONS))  # in two processes, or one
    assert {path: path.read_bytes() for path in (tmp_path / "night").iterdir()} == before
    assert list(curve["FILTER_hea"]) == ["V"] * 5 and curve.colnames[-1] == "FILTER_hea"


# ----- the command -------------------------------------------------------------------------------------------


@pytest.fixture
def folder(night: FitsArray, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The images as files ``night-0.fits``…, and tables of the stars."""
    monkeypatch.chdir(tmp_path)
    for number, image in enumerate(night):
        image.save(tmp_path / f"night-{number}.fits")
    xs, ys = np.transpose(STARS)
    places = sky(*STARS)
    Table({"id": range(1, 9), "x": xs, "y": ys}).write("stars.csv")
    Table({"id": range(1, 9), "x": xs + 1, "y": ys + 1}).write("iraf.csv")
    Table({"label": range(11, 19), "ra": places.ra.deg, "dec": places.dec.deg}).write("sky.csv")
    Table({"x": xs, "y": ys}).write("rows.csv")
    return tmp_path


WHERE = ["--site", "36.82", "30.34", "2500", "-a", "6", "--epadu", "GAIN"]


def run(capsys: pytest.CaptureFixture[str], *words: str) -> tuple[int, str, str]:
    capsys.readouterr()
    try:
        code = main(["lightcurve", "night-*.fits", *words])
    except SystemExit as end:
        code = int(end.code or 0)
    return code, *capsys.readouterr()


TWO_TEXTS = [" ".join(text.split()) for text in sky(STAR, ONE, TWO, CHECK).to_string("decimal", precision=7)]


@pytest.mark.parametrize("words", [
    ["--pixels", "--star", "75 30", "--comparison", "80 82", "110 112", "--check", "30 35"],
    ["--pixels", "--star", "75,30", "--comparison", "80,82", "--comparison", "110, 112", "--check", "30,35"],
    ["--pixels", "--one-based", "--star", "76 31", "--comparison", "81 83", "111 113", "--check", "31 36"],
    ["-p", "stars.csv", "--star", "1", "--comparison", "2", "7", "--check", "3"],
    ["-p", "iraf.csv", "--one-based", "--star", "1", "--comparison", "2", "7", "--check", "3"],
    ["-p", "sky.csv", "--star", "11", "--comparison", "12", "17", "--check", "13", "--track"],
    ["-p", "rows.csv", "--star", "1", "--comparison", "2", "7", "--check", "3"],
    ["--star", TWO_TEXTS[0], "--comparison", *TWO_TEXTS[1:3], "--check", TWO_TEXTS[3], "--track"],
], ids=["pixels", "commas", "from 1", "ids", "ids, from 1", "labels on the sky", "rows", "sky"])
def test_the_command_gives_what_the_method_gives(words: list[str], folder: Path, night: FitsArray,
                                                 capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err = run(capsys, *words, *WHERE, "--save", "curve.ecsv", "-f", "csv")
    assert code == 0, err
    same(QTable.read("curve.ecsv"), night.light_curve(STAR, [ONE, TWO], CHECK, **OPTIONS), tolerance=1e-5)


def test_the_options_of_the_command(folder: Path, night: FitsArray, capsys: pytest.CaptureFixture[str]) -> None:
    words = shlex.split("--pixels --star '75 30' --comparison '80 82' -a 4 6 --annulus 9 --dannulus 7 --zmag 23 "
                        "--itime 60 --epadu GAIN --readnoise 3 --calgorithm none --cbox 7 --salgorithm median "
                        "--headers filter --no-track --reference 1 --target '305 4.7' --location home "
                        "--west-longitude --save curve.ecsv -q")
    code, _, err = run(capsys, *words)
    assert code == 1 and "home" in err  # no such observatory
    assert main(shlex.split("observatory add home --lat 36.82 --lon 30.34 --height 2500")) == 0
    code, _, err = run(capsys, *words)
    assert code == 0, err
    expected = night.light_curve(
        STAR, ONE, apertures=[4, 6], annulus=9, dannulus=7, zmag=23, itime=60, epadu="GAIN", readnoise=3,
        calgorithm="none", cbox=7, salgorithm="median", headers=["FILTER"], track=False, reference=1, target="305 4.7",
        location=SITE)
    curve = QTable.read("curve.ecsv")
    assert curve.meta["readnoise"] == 3 and curve.meta["calgorithm"] == "none" and "tracking" not in curve.meta
    assert len(curve) == 10
    np.testing.assert_allclose(curve["mag_star"].value, expected["mag_star"].value, rtol=1e-9)
    np.testing.assert_allclose(curve["bjd"], expected["bjd"], rtol=0, atol=1e-9)


def test_what_the_command_prints(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    words = ["-p", "stars.csv", "--star", "1", "--comparison", "2", "7", *WHERE, "-f", "compact"]
    code, out, _ = run(capsys, *words)
    assert code == 0 and "image,bjd,airmass,dmag,dmag_err\n" in out  # the flag is the same for all: said above
    assert 'flag=""' in out and len([line for line in out.splitlines() if not line.startswith("#")]) == 6
    code, out, _ = run(capsys, *words, "--check", "3", "--columns", "bjd", "dmag_check", "mag_err_check")
    assert code == 0 and "bjd,dmag_check,mag_err_check\n" in out
    code, _, err = run(capsys, *words, "--columns", "bjd", "dmag_check")
    assert code == 2 and "dmag_check" in err  # it is said before the work


@pytest.mark.parametrize("words, message", [
    (["--star", "75", "--comparison", "80 82", "--pixels"], "'75': give each star as 'X Y' with --pixels"),
    (["--star", "75 30", "--comparison", "80 82 3", "--pixels"], "'80 82 3': give each star as 'X Y'"),
    (["--star", "1", "--comparison", "2", "-p", "stars.csv", "--pixels"], "the stars are given by their id"),
    (["--star", TEXT[0], "--comparison", TEXT[1], "--one-based"], "--one-based needs --pixels or --positions"),
    (["--star", "1", "--comparison", "20", "-p", "stars.csv"], "stars.csv: it has no star with the id 20"),
    (["--star", "1", "--comparison", "9", "-p", "rows.csv"], "rows.csv: it has no star with the row 9"),
    (["--star", "1", "--comparison", "2", "-p", "twice.csv"], "the id 1 is there 2 times, at different places"),
    (["--star", "3", "--comparison", "2", "-p", "twice.csv"], "twice.csv: the star with the id 3 has no position"),
    (["--star", "1"], "--comparison"),
])
def test_words_that_the_command_does_not_take(words: list[str], message: str, folder: Path,
                                              capsys: pytest.CaptureFixture[str]) -> None:
    Path("twice.csv").write_text("id,x,y\n1,75,30\n2,80,82\n1,78,28\n3,,\n")
    code, out, err = run(capsys, *words, *WHERE)
    assert code == 2 and not out and message in err


def test_a_star_measured_on_many_images_has_one_place(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A table of ``phot`` has each star several times; on the sky it is always at the same place."""
    places = sky(STAR, ONE)
    Table({"id": [1, 2, 1, 2], "ra": np.tile(places.ra.deg, 2), "dec": np.tile(places.dec.deg, 2)}).write("phot.csv")
    code, out, err = run(capsys, "-p", "phot.csv", "--star", "1", "--comparison", "2", *WHERE, "-f", "csv")
    assert code == 0 and len(out.splitlines()) >= 6, err


def test_the_time_is_the_middle_of_the_exposure(night: FitsArray) -> None:
    """BJD against astropy, without the code of MYRaf."""
    from astropy.coordinates import EarthLocation

    here = EarthLocation.from_geodetic(SITE[1], SITE[0], SITE[2])
    middle = Time("2026-07-15T21:01:00", scale="utc", location=here)
    there = sky(STAR)[0]
    bjd = (middle.tdb + middle.light_travel_time(there)).jd
    assert night.light_curve(STAR, ONE, **OPTIONS)["bjd"][0] == pytest.approx(bjd, abs=1e-8)
