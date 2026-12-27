"""Photometry and times compared with saved IRAF outputs (see ``golden/README.md``).

IRAF counts pixels from 1.
"""

from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.io import fits
from astropy.nddata import CCDData
from astropy.table import QTable, Table

from myraflib import Fits
from myraflib import _info
from myraflib import _photometry as P

GOLDEN = Path(__file__).parent / "golden" / "iraf"
APERTURES = (2.0, 3.5, 6.0)
ANNULUS, DANNULUS = 9.0, 6.0

# Stars of ``make.py``, by their number.
FAR, EDGE, HOLE, OFF, DIAGONAL = 7, (8, 9), 10, 11, 12
GOOD = [1, 2, 3, 4, 5, 6]

PIXELS = np.load(GOLDEN / "phot" / "input.npy")
POSITIONS = np.loadtxt(GOLDEN / "phot" / "positions.csv", delimiter=",", skiprows=1)


def _iraf(calgorithm: str, salgorithm: str) -> Table:
    """IRAF's rows for one pair of algorithms, NaN for INDEF, positions counted from 0."""
    table = Table.read(GOLDEN / "phot" / "phot.csv", format="ascii.csv")
    table = table[(table["calgorithm"] == calgorithm) & (table["salgorithm"] == salgorithm)]
    for name in ("msky", "stdev", "mag", "merr"):
        table[name] = [np.nan if value == "INDEF" else float(value) for value in table[name].astype(str)]
    table["xcenter"] -= 1
    table["ycenter"] -= 1
    return table


def _myraf(calgorithm: str, salgorithm: str) -> QTable:
    return Fits.from_data_header(PIXELS).photometry(
        POSITIONS, apertures=APERTURES, annulus=ANNULUS, dannulus=DANNULUS, zmag=25.0, itime=30.0, epadu=2.0,
        readnoise=5.0, calgorithm=calgorithm, cbox=5.0, salgorithm=salgorithm)


def _pick(table: Any, stars: list[int], name: str, aperture: float | None = None) -> np.ndarray:
    """The column ``name`` of ``stars``: one value a star, or those of one aperture."""
    radii = np.asarray(getattr(table["aperture"], "value", None) if "aperture" in table.colnames else table["rapert"])
    keep = np.isin(np.asarray(table["id"]), stars) & (radii == (aperture or APERTURES[0]))
    column = table[name][keep]
    return np.asarray(getattr(column, "value", column), dtype=np.float64)


# ----- centring -------------------------------------------------------------------------


def test_one_step_of_centring(monkeypatch: pytest.MonkeyPatch) -> None:
    """IRAF stops when a step is shorter than a pixel, so the first step of these stars is its answer."""
    monkeypatch.setattr(P, "CENTER_MAX_ITER", 1)
    iraf, stars = _iraf("centroid", "mode"), [*GOOD, *EDGE, HOLE, DIAGONAL]
    for star, x, y in zip(stars, _pick(iraf, stars, "xcenter"), _pick(iraf, stars, "ycenter")):
        found = P.centre(PIXELS.astype(np.float64), None, *POSITIONS[star - 1], "centroid", 5.0)
        assert found[2] == 0
        assert found[:2] == pytest.approx((x, y), abs=6e-4)  # IRAF prints three decimals


def test_centring() -> None:
    """On purpose: MYRaf goes on until the star does not move, which IRAF does not wait for."""
    iraf, myraf, stars = _iraf("centroid", "mode"), _myraf("centroid", "mode"), [*GOOD, *EDGE, HOLE]
    for ours, theirs in (("x_centroid", "xcenter"), ("y_centroid", "ycenter")):
        np.testing.assert_allclose(_pick(myraf, stars, ours), _pick(iraf, stars, theirs), atol=0.02)


def test_star_too_far_from_the_position() -> None:
    """On purpose: MYRaf measures at the position given (tracking needs it), IRAF at the centre it found."""
    iraf, myraf = _iraf("centroid", "mode"), _myraf("centroid", "mode")
    assert np.hypot(_pick(iraf, [FAR], "xcenter") - 74.6, _pick(iraf, [FAR], "ycenter") - 48.2) < 0.2  # the star
    assert (_pick(myraf, [FAR], "x_centroid"), _pick(myraf, [FAR], "y_centroid")) == tuple(POSITIONS[FAR - 1])
    assert set(myraf["flag"][myraf["id"] == FAR]) == {P.FLAG_CENTERING_FAILED}


def test_code_of_a_star_too_far() -> None:
    assert _pick(_myraf("centroid", "mode"), [FAR], "cier") == _pick(_iraf("centroid", "mode"), [FAR], "cier") == 107


def test_star_off_by_less_than_maxshift_in_x_and_in_y() -> None:
    """Both compare x and y with ``maxshift`` one by one; the distance of this star is above it."""
    iraf, myraf = _iraf("centroid", "mode"), _myraf("centroid", "mode")
    assert _pick(iraf, [DIAGONAL], "cier") == _pick(myraf, [DIAGONAL], "cier") == 0
    shifts = [_pick(myraf, [DIAGONAL], name)[0] - given
              for name, given in zip(("x_centroid", "y_centroid"), POSITIONS[DIAGONAL - 1])]
    assert max(np.abs(shifts)) < 1 < np.hypot(*shifts)


# ----- sky ------------------------------------------------------------------------------


@pytest.mark.parametrize("calgorithm", ["none", "centroid"])
@pytest.mark.parametrize("salgorithm", ["mode", "median", "mean", "centroid"])
def test_sky(calgorithm: str, salgorithm: str) -> None:
    """On purpose: other rules for the pixels left out, which move the sky by a few hundredths of its sigma.

    IRAF clips about the level itself, up to 50 times, with a first cut that is as wide on both sides; its median is the
    mean of the middle 5%. MYRaf clips about the plain median, up to 10 times. The centroid of the histogram changes
    more than the other levels when a few pixels are added or left out; the next test compares it for the same pixels.
    """
    limit = 0.1 if salgorithm == "centroid" else 0.05
    iraf, myraf, stars = _iraf(calgorithm, salgorithm), _myraf(calgorithm, salgorithm), [*GOOD, *EDGE, HOLE]
    sigma = _pick(iraf, stars, "stdev")
    assert np.all(np.abs(_pick(myraf, stars, "sky") - _pick(iraf, stars, "msky")) < limit * sigma)
    assert np.all(np.abs(_pick(myraf, stars, "sky_std") - sigma) < 0.03 * sigma)
    assert np.all(np.abs(_pick(myraf, stars, "nsky") - _pick(iraf, stars, "nsky")) <= 7)


def test_centroid_of_the_sky_histogram() -> None:
    """Without clipping (``smaxiter=0``) IRAF's level is that of its first histogram, which MYRaf makes the same way."""
    rows = [row for row in Table.read(GOLDEN / "phot" / "centroid_sky.csv", format="ascii.csv") if row["nsky"] > 0]
    assert len(rows) == 11
    ys, xs = np.indices(PIXELS.shape, dtype=np.float32) + 1
    for row in rows:
        # IRAF takes the pixels on the outer limit of the ring, as they are in single precision, counted from 1.
        x, y = np.float32(np.add(POSITIONS[row["id"] - 1], 1))
        square = (xs - x) ** 2 + (ys - y) ** 2
        values = PIXELS[(square > ANNULUS**2) & (square <= (ANNULUS + DANNULUS)**2)].astype(np.float64)
        assert P._histogram_centroid(values, float(values.std())) == pytest.approx(float(row["msky"]), abs=0.015)


# ----- fluxes and magnitudes ------------------------------------------------------------


@pytest.mark.parametrize("aperture, tolerance", [(2.0, 0.04), (3.5, 0.008), (6.0, 0.0025)])
def test_aperture_sums(aperture: float, tolerance: float) -> None:
    """On purpose: exact areas for the pixels on the edge; IRAF takes ``radius + 0.5 - distance``, within 0 to 1.

    In a small aperture the star's light changes much from pixel to pixel at the edge, so it matters more there.
    """
    iraf, myraf = _iraf("none", "mode"), _myraf("none", "mode")
    rows, cols = np.indices(PIXELS.shape)
    for x, y, wanted in zip(*(_pick(iraf, GOOD, name, aperture) for name in ("xcenter", "ycenter", "sum"))):
        weights = np.clip(aperture + 0.5 - np.hypot(cols - x, rows - y), 0, 1)
        assert np.sum(weights * PIXELS) == pytest.approx(wanted, rel=1e-5)  # so this is the whole difference
    total = _pick(myraf, GOOD, "flux", aperture) + _pick(myraf, GOOD, "area", aperture) * _pick(myraf, GOOD, "sky")
    np.testing.assert_allclose(total, _pick(iraf, GOOD, "sum", aperture), rtol=tolerance)
    np.testing.assert_allclose(_pick(myraf, GOOD, "area", aperture), np.pi * aperture**2)


def test_magnitudes_and_errors_from_the_same_sums() -> None:
    """With IRAF's own sum, area and sky, MYRaf's formulas give IRAF's flux, magnitude and error."""
    rows = [row for salgorithm in ("mode", "median", "mean", "centroid") for row in _iraf("none", salgorithm)
            if row["id"] in (*GOOD, FAR) and row["area"] > 0]
    assert len(rows) == 4 * 7 * 3
    for row in rows:
        found = P._measure(P.ApertureSum(row["sum"], row["area"], 0), P.Sky(row["msky"], row["stdev"], row["nsky"], 0),
                           row["rapert"], zmag=25.0, exposure=30.0, gain=2.0)
        assert found["flux"] == pytest.approx(row["flux"], rel=1e-5)
        assert found["mag"] == pytest.approx(row["mag"], abs=6e-4)  # printed with three decimals
        assert found["mag_err"] == pytest.approx(row["merr"], abs=6e-4)


# ----- error codes ----------------------------------------------------------------------


@pytest.mark.parametrize("calgorithm", ["none", "centroid"])
def test_codes(calgorithm: str) -> None:
    iraf, myraf, stars = _iraf(calgorithm, "mode"), _myraf(calgorithm, "mode"), [*GOOD, *EDGE, HOLE]
    assert not _pick(iraf, stars, "cier").any() and not _pick(myraf, stars, "cier").any()
    measured = [*GOOD, *EDGE, OFF]
    for aperture in APERTURES:
        np.testing.assert_array_equal(_pick(myraf, measured, "pier", aperture), _pick(iraf, measured, "pier", aperture))
    assert _pick(iraf, [*EDGE], "pier", 6.0).tolist() == [302, 302]


def test_codes_that_follow_the_documentation() -> None:
    """On purpose: IRAF's help and its program disagree here, and MYRaf does as the help says.

    A sky ring that is partly off the image is 202 in the help and 0 from the program; one without a pixel on the
    image is 201 in the help and 202 from the program. The program has a code for a flux below 0, 304, but gives 0; and
    without centring it does not check whether the star is on the image (101).
    """
    iraf, myraf = _iraf("none", "mode"), _myraf("none", "mode")
    assert _pick(iraf, [*EDGE], "sier").tolist() == [0, 0] and _pick(myraf, [*EDGE], "sier").tolist() == [202, 202]
    assert _pick(iraf, [OFF], "sier") == 202 and _pick(myraf, [OFF], "sier") == 201
    assert _pick(iraf, [OFF], "cier") == 0 and _pick(myraf, [OFF], "cier") == 101
    assert _pick(iraf, [HOLE], "pier") == 0 and _pick(myraf, [HOLE], "pier") == 304
    assert np.isnan(_pick(iraf, [HOLE], "mag")) and np.isnan(_pick(myraf, [HOLE], "mag"))


def test_aperture_over_the_edge_has_no_magnitude() -> None:
    """IRAF writes 0 for the sum and the flux, MYRaf NaN."""
    iraf, myraf = _iraf("none", "mode"), _myraf("none", "mode")
    for aperture in APERTURES:
        for name in ("mag", "merr"):
            assert np.isnan(_pick(iraf, [*EDGE], name, aperture)).tolist() == [aperture == 6.0] * 2
        for name in ("flux", "snr", "mag", "mag_err"):
            assert np.isnan(_pick(myraf, [*EDGE], name, aperture)).tolist() == [aperture == 6.0] * 2
    assert not _pick(iraf, [*EDGE], "area", 6.0).any() and not _pick(myraf, [*EDGE], "area", 6.0).any()


def test_bad_pixels() -> None:
    """Pixels above IRAF's ``datamax`` and the same ones masked: the apertures with one have no magnitude."""
    iraf = Table.read(GOLDEN / "phot" / "bad_pixels.csv", format="ascii.csv", fill_values=[("INDEF", "0")])
    pixels = PIXELS.copy()
    bad = np.zeros(pixels.shape, bool)
    for x, y in ((25, 19), (49, 20), (55, 53), (33, 46)):  # as in make.py
        pixels[y, x], bad[y, x] = 60000, True
    myraf = Fits(ccd=CCDData(pixels, unit="adu", mask=bad)).photometry(
        POSITIONS, apertures=APERTURES, annulus=ANNULUS, dannulus=DANNULUS, itime=1.0, epadu=2.0)
    stars = [*GOOD, FAR, *EDGE]
    assert len(iraf) == len(myraf) == 36
    found = {305: 0, 302: 0, 0: 0}
    for ours, theirs in zip(myraf, iraf):
        assert (ours["id"], ours["aperture"].value) == (theirs["id"], theirs["rapert"])
        if ours["id"] not in stars:  # the hole, and the star off the image: see the codes above
            continue
        assert ours["pier"] == theirs["pier"]
        assert np.isnan(ours["mag"]) == np.isnan(ours["mag_err"]) == np.ma.is_masked(theirs["mag"])
        assert np.isfinite(ours["flux"]) == (ours["pier"] != 302)
        found[int(ours["pier"])] += 1
    assert found == {305: 6, 302: 2, 0: 19}


# ----- times ----------------------------------------------------------------------------

IRAF_LIGHT_TIME = 0.005770 / 0.0057755183  # days for one astronomical unit: IRAF's rounded value over the true one
TIMES = list(Table.read(GOLDEN / "times" / "times.csv", format="ascii.csv",
                        converters={name: str for name in ("date_obs", "ra", "dec")}))


@pytest.mark.parametrize("row", TIMES, ids=[str(row["date_obs"])[:10] for row in TIMES])
def test_times(row: Any) -> None:
    """``setjd`` and ``setairmass``; IRAF has no BJD."""
    header = fits.Header({"DATE-OBS": str(row["date_obs"]), "EXPTIME": float(row["exptime"])})
    image = Fits.from_data_header(np.zeros((1, 1), np.float32), header)
    target, site = f"{row['ra']} {row['dec']}", (36.8213889, 30.3355542, 2496.0)
    found = image.timing(target, site)
    assert (found.jd - row["jd"]) * 86400 == pytest.approx(0, abs=0.005)  # IRAF's hours are in single precision
    # IRAF also leaves out the observer's place on the Earth (0.02 s) and has a simple orbit for the Earth.
    light = (found.hjd - found.jd) * IRAF_LIGHT_TIME - (row["hjd"] - row["jd"])
    assert light * 86400 == pytest.approx(0, abs=0.04)
    # The altitude: IRAF has mean sidereal time and precession only, no nutation, aberration or UT1.
    for kind in ("effective", "beginning", "middle", "end"):
        assert image.timing(target, site, airmass=kind).airmass == pytest.approx(row[kind], abs=3e-4), kind


# ----- widths ------------------------------------------------------------


def test_width_of_a_star_as_psfmeasure() -> None:
    pixels = np.load(GOLDEN / "widths" / "input.npy").astype(float)
    for star in Table.read(GOLDEN / "widths" / "widths.csv", format="ascii.csv"):
        found = _info.star_width(pixels, star["x"], star["y"], 10.0)
        assert abs(found - star["fwhm"]) < 0.5 and abs(found - star["width"]) < 0.35, star
        for size in (4.0, 15.0):  # the radius to begin with does not matter
            assert _info.star_width(pixels, star["x"], star["y"], size) == pytest.approx(found, abs=0.01)
