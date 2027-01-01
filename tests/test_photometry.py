"""Photometry (IRAF phot style) and the tracking prediction step."""

from collections.abc import Callable
from typing import Any

import numpy as np
import pytest
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.nddata import CCDData
from astropy.table import QTable
from astropy.time import Time
from astropy.wcs import WCS

from myraflib import _photometry as P
from myraflib.choices import APERTURE_COLUMNS, TABLE_COLUMNS, aperture_column, wide_columns
from myraflib.errors import HeaderKeyError, NotSolvedError, ShapeMismatchError
from myraflib.fits import Fits
from myraflib.fitsarray import FitsArray
from myraflib.tables import json_value, plain_table

SKY = 100.0
SIGMA = 1.5


def _star_image(x: float = 50.3, y: float = 40.7, flux: float = 1e5, sigma: float = SIGMA,
                shape: tuple[int, int] = (100, 120), noise: float = 0.0, sky: float = SKY) -> np.ndarray:
    rows, cols = np.indices(shape)
    star = flux / (2 * np.pi * sigma**2) * np.exp(-((cols - x) ** 2 + (rows - y) ** 2) / (2 * sigma**2))
    image = sky + star
    if noise:
        image = image + np.random.default_rng(0).normal(0, noise, shape)
    return image


def _ccd(data: np.ndarray, **keys: object) -> CCDData:
    return CCDData(data, unit="adu", meta=fits.Header(keys) if keys else fits.Header())


# ----- flux, sky, error and magnitude --------------------------------------------------


def test_flux_of_known_star() -> None:
    table = P.photometry(_ccd(_star_image()), 50.3, 40.7, apertures=[2.0, 8.0])
    small, big = table[0], table[1]
    assert big["sky"].value == pytest.approx(SKY, abs=1e-9)
    assert big["flux"].value == pytest.approx(1e5, rel=2e-3)
    # The image samples the Gaussian at pixel centres, so a small aperture differs
    # from the continuous integral by a few percent.
    expected_small = 1e5 * (1 - np.exp(-(2.0**2) / (2 * SIGMA**2)))
    assert small["flux"].value == pytest.approx(expected_small, rel=3e-2)
    assert big["area"].value == pytest.approx(np.pi * 64, rel=1e-6)
    assert (big["cier"], big["sier"], big["pier"]) == (0, 0, 0)
    assert big["flag"] == ""


def test_iraf_error_and_magnitude_formulas() -> None:
    ccd = _ccd(_star_image(noise=5.0), EXPTIME=20.0, GAIN=2.5)
    row = P.photometry(ccd, 50.3, 40.7, apertures=5.0, zmag=22.0, itime="EXPTIME", epadu="GAIN")[0]
    flux, area, std, nsky = row["flux"].value, row["area"].value, row["sky_std"].value, row["nsky"]
    error = np.sqrt(flux / 2.5 + area * std**2 + area**2 * std**2 / nsky)
    assert row["flux_error"].value == pytest.approx(error)
    assert row["mag"].value == pytest.approx(22.0 - 2.5 * np.log10(flux) + 2.5 * np.log10(20.0))
    assert row["mag_err"].value == pytest.approx(1.0857 * error / flux)
    assert row["snr"] == pytest.approx(flux / error)
    assert std == pytest.approx(5.0, rel=0.15)


def test_readnoise_is_recorded_but_not_in_the_error() -> None:
    ccd = _ccd(_star_image(noise=5.0))
    plain = P.photometry(ccd, 50.3, 40.7, apertures=5.0)
    noisy = P.photometry(ccd, 50.3, 40.7, apertures=5.0, readnoise=12.0)
    assert noisy["flux_error"][0] == plain["flux_error"][0]  # as IRAF phot for stars (apcopmags)
    assert noisy["mag_err"][0] == plain["mag_err"][0]
    assert noisy.meta["readnoise"] == 12.0 and plain.meta["readnoise"] == 0.0


def test_header_numbers() -> None:
    header = fits.Header({"EXPTIME": "30"})
    assert P.header_number(header, "EXPTIME", "itime") == 30.0
    assert P.header_number(header, 4, "itime") == 4.0
    with pytest.raises(HeaderKeyError):
        P.header_number(header, "NOPE", "itime")
    with pytest.raises(HeaderKeyError):
        P.photometry(_ccd(_star_image()), 50, 40, epadu="GAIN")


@pytest.mark.parametrize(
    ("algorithm", "expected"),
    [("mean", "mean"), ("median", "median"), ("mode", "mode"), ("centroid", "centroid")],
)
def test_sky_algorithms(algorithm: str, expected: str) -> None:
    rng = np.random.default_rng(5)
    sky_pixels = rng.gamma(4.0, 5.0, size=(100, 120)) + 50  # skewed: mean > median
    sky = P.fit_sky(sky_pixels, None, 60.0, 50.0, 10.0, 10.0, algorithm)
    annulus = P.CircularAnnulus((60.0, 50.0), 10.0, 20.0).to_mask(method="center")
    values = annulus.cutout(sky_pixels)[annulus.data > 0]
    kept = np.asarray(P.sigma_clip(values, sigma=3, maxiters=10, cenfunc="median", stdfunc="std").compressed())
    mean, median = kept.mean(), np.median(kept)
    reference = {
        "mean": mean,
        "median": median,
        "mode": mean if mean < median else 3 * median - 2 * mean,
        "centroid": P._histogram_centroid(kept, kept.std()),
    }[expected]
    assert sky.value == pytest.approx(reference)
    assert sky.count == kept.size and sky.code == 0
    assert sky.std == pytest.approx(kept.std())


def test_mode_uses_mean_when_mean_below_median() -> None:
    data = np.full((60, 60), 100.0)
    data[::2, :] = 90.0
    data[1::4, :] = 101.0  # mean < median
    sky = P.fit_sky(data, None, 30.0, 30.0, 5.0, 10.0, "mode")
    values = data[np.hypot(*np.indices(data.shape) - 30.0) >= 5]
    assert sky.value < np.median(values) + 1e-9


def test_histogram_centroid_edge_cases() -> None:
    assert P._histogram_centroid(np.array([5.0, 5.0]), 0.0) == 5.0
    assert P._histogram_centroid(np.array([1000.0]), 1.0) == 1000.0
    assert P._histogram_centroid(np.array([1.0, 1.0, 1.0, 9.0]), 3.5) == 1.0  # the median is the lowest value
    assert P._histogram_centroid(np.arange(61.0), 17.6) == pytest.approx(30.0)  # every bin has one: no peak


def test_centroid_sky_follows_the_peak() -> None:
    """The long tail of faint stars does not pull the level up, as the mean of the pixels would (issue #163)."""
    rng = np.random.default_rng(3)
    values = np.concatenate([rng.normal(100, 5, 4000), rng.uniform(100, 130, 1500)])
    level = P._histogram_centroid(values, float(values.std()))
    assert abs(level - 100) < 0.6 * abs(values.mean() - 100)


def test_sky_rejects_star_in_annulus() -> None:
    image = _star_image() + _star_image(x=50.3 + 14, y=40.7, sky=0.0, flux=5e4)  # a neighbour in the annulus
    row = P.photometry(_ccd(image), 50.3, 40.7, apertures=8.0)[0]
    assert row["sky"].value == pytest.approx(SKY, abs=0.5)
    assert row["flux"].value == pytest.approx(1e5, rel=5e-3)


# ----- centring -------------------------------------------------------------------------


def test_centroid_finds_the_star() -> None:
    table = P.photometry(_ccd(_star_image()), 50.8, 40.2, calgorithm="centroid")
    # IRAF's marginal centroid in a 5-pixel box is slightly biased; exact parity is checked in phase 0.
    assert table["x_centroid"][0].value == pytest.approx(50.3, abs=0.15)
    assert table["y_centroid"][0].value == pytest.approx(40.7, abs=0.15)
    assert table["x"][0].value == 50.8 and table["cier"][0] == 0


def test_centroid_codes() -> None:
    data = _star_image()
    assert P.centre(data, None, 50.3 + 3, 40.7, "centroid", 5.0)[2] == 107  # too far: kept where given
    assert P.centre(np.full((50, 50), 7.0), None, 20, 20, "centroid", 5.0)[2] == 103  # flat: nothing to centre on
    assert P.centre(_star_image(x=1.0), None, 0.6, 40.7, "centroid", 5.0)[2] == 102  # box cut by the edge
    assert P.centre(data, None, -5, 40, "centroid", 5.0) == (-5, 40, 101)
    mask = np.zeros(data.shape, bool)
    mask[35:46, 45:56] = True
    assert P.centre(data, mask, 50.3, 40.7, "centroid", 5.0)[2] == 103  # every box pixel masked


@pytest.mark.parametrize(("dx", "dy", "code"), [(0.8, 0.8, 0), (-0.8, 0.8, 0), (1.3, 0.0, 107), (0.0, -1.3, 107)])
def test_shift_is_compared_in_x_and_in_y(dx: float, dy: float, code: int) -> None:
    """A star may be off by up to ``maxshift`` in x and in y, as in IRAF (issue #162)."""
    x, y, found = P.centre(_star_image(x=50.0, y=40.0), None, 50.0 + dx, 40.0 + dy, "centroid", 5.0)
    assert found == code
    assert (x, y) == (pytest.approx((50.0, 40.0), abs=0.05) if code == 0 else (50.0 + dx, 40.0 + dy))


def test_centering_failure_is_flagged() -> None:
    row = P.photometry(_ccd(np.full((50, 50), 7.0)), 20, 20, calgorithm="centroid")[0]
    assert row["cier"] == 103 and row["flag"] == P.FLAG_CENTERING_FAILED


def test_marginal_with_masked_pixels() -> None:
    data = _star_image()
    mask = np.zeros(data.shape, bool)
    mask[40, 49] = True
    x, y, code = P.centre(data, mask, 50.0, 41.0, "centroid", 5.0)
    assert code == 0 and abs(x - 50.3) < 0.2 and abs(y - 40.7) < 0.2


# ----- IRAF codes and flags -------------------------------------------------------------


def test_off_image() -> None:
    row = P.photometry(_ccd(_star_image()), -50.0, 40.0)[0]
    assert (row["cier"], row["sier"], row["pier"]) == (101, 201, 301)
    assert np.isnan(row["flux"].value) and np.isnan(row["mag"].value)
    assert row["flag"] == P.FLAG_OFF_IMAGE


def test_edge_codes() -> None:
    row = P.photometry(_ccd(_star_image()), 1.0, 40.7, apertures=3.0)[0]
    assert row["sier"] == 202 and row["pier"] == 302


@pytest.mark.parametrize(("x", "y"), [(3.0, 40.0), (116.0, 40.0), (50.0, 3.0), (50.0, 96.0)])
def test_aperture_over_the_edge_is_not_measured(x: float, y: float) -> None:
    """As IRAF: the part of the star inside would give a magnitude that is too faint (issue #160)."""
    table = P.photometry(_ccd(_star_image(x=x, y=y)), x, y, apertures=[2.0, 3.5, 4.0])
    assert table["pier"].tolist() == [0, 0, 302]  # 3.5 pixels: up to the very edge, which is on the image
    assert np.isfinite(table["mag"].value).tolist() == [True, True, False]
    for name in ("flux", "flux_error", "snr", "mag", "mag_err"):
        assert np.isnan(table[name][2])
    assert table["area"][2].value == 0


def test_aperture_beyond_a_corner_is_off_the_image() -> None:
    result = P.aperture_sum(np.ones((20, 20)), None, -3.0, -3.0, 3.0)  # its square reaches the image, the circle not
    assert result.code == 301 and np.isnan(result.total)


def test_edge_comes_before_bad_pixels() -> None:
    mask = np.zeros((100, 120), bool)
    mask[40, 3] = True
    row = P.photometry(CCDData(_star_image(x=3.0), unit="adu", mask=mask), 3.0, 40.7, apertures=5.0)[0]
    assert row["pier"] == 302 and np.isnan(row["mag"].value)


def test_nan_pixel_is_a_bad_pixel() -> None:
    """It is left out like a masked one, and is not taken for the edge of the image (issue #160)."""
    data, mask = _star_image(), np.zeros((100, 120), bool)
    mask[40, 50] = True
    masked = P.photometry(CCDData(data.copy(), unit="adu", mask=mask), 50.3, 40.7)[0]
    data[40, 50] = np.nan
    row = P.photometry(_ccd(data), 50.3, 40.7)[0]
    assert row["pier"] == masked["pier"] == 305
    assert row["flux"] == masked["flux"] and row["area"] == masked["area"]
    assert np.isnan(row["mag"]) and np.isnan(masked["mag"])


def test_bad_data_code() -> None:
    mask = np.zeros((100, 120), bool)
    mask[40, 50] = True
    row = P.photometry(CCDData(_star_image(), unit="adu", mask=mask), 50.3, 40.7)[0]
    assert row["pier"] == 305


def test_bad_pixel_leaves_no_magnitude() -> None:
    """As IRAF: without the light of that pixel the star would be too faint (issue #169)."""
    mask = np.zeros((100, 120), bool)
    mask[40, 54] = True  # 3.8 pixels from the centre
    good = P.photometry(_ccd(_star_image()), 50.3, 40.7, apertures=[2.0, 6.0])
    table = P.photometry(CCDData(_star_image(), unit="adu", mask=mask), 50.3, 40.7, apertures=[2.0, 6.0])
    assert table["pier"].tolist() == [0, 305]
    assert table["mag"][0] == good["mag"][0] and table["mag_err"][0] == good["mag_err"][0]
    assert np.isnan(table["mag"][1]) and np.isnan(table["mag_err"][1])
    assert 0 < table["flux"][1] < good["flux"][1]  # that of the other pixels
    assert table["area"][1].value == pytest.approx(good["area"][1].value - 1)
    assert np.isfinite(table["snr"][1]) and np.isfinite(table["flux_error"][1])


def test_no_sky() -> None:
    mask = np.zeros((100, 120), bool)
    rows, cols = np.indices(mask.shape)
    mask[np.hypot(cols - 50.3, rows - 40.7) >= 9] = True
    row = P.photometry(CCDData(_star_image(), unit="adu", mask=mask), 50.3, 40.7)[0]
    assert row["sier"] == 201 and row["pier"] == 303
    assert np.isnan(row["mag"].value)


def test_too_few_sky_pixels() -> None:
    sky = P.fit_sky(np.ones((30, 30)), None, 15.3, 15.0, 0.5, 0.3, "mode")  # one pixel centre inside
    assert sky.code == 205 and sky.count == 1


def test_aperture_fully_masked() -> None:
    result = P.aperture_sum(np.ones((20, 20)), np.ones((20, 20), bool), 10.0, 10.0, 3.0)
    assert result.code == 301 and result.area == 0


def test_negative_flux_and_low_snr() -> None:
    data = np.full((60, 60), SKY)
    data[25:35, 25:35] = 80.0  # a hole: flux below the sky
    row = P.photometry(_ccd(data), 30.0, 30.0, apertures=3.0)[0]
    assert row["pier"] == 304 and np.isnan(row["mag"].value)
    faint = P.photometry(_ccd(_star_image(flux=40.0, noise=5.0)), 50.3, 40.7, apertures=3.0)[0]
    assert faint["flag"] == P.FLAG_LOW_SNR


def test_given_ids_and_flags_are_kept() -> None:
    table = P.photometry(_ccd(_star_image()), [50.3, 20.0], [40.7, 20.0], ids=[7, None],
                         flags=["", P.FLAG_NOT_MATCHED])
    assert table["id"][0] == 7 and table["id"].mask[1]
    assert table["flag"][1] == P.FLAG_NOT_MATCHED


# ----- FWHM -----------------------------------------------------------------------------


def test_fwhm_three_ways() -> None:
    sigma = 2.0
    truth = 2 * np.sqrt(2 * np.log(2)) * sigma
    image = _star_image(sigma=sigma)
    row = P.photometry(_ccd(image), 50.3, 40.7, apertures=8.0, fwhm_gauss=True)[0]
    assert float(row["fwhm_gauss"].unmasked.value) == pytest.approx(truth, rel=0.02)
    assert row["fwhm_moment"].value == pytest.approx(truth, rel=0.1)
    assert row["fwhm_radial"].value == pytest.approx(truth, rel=0.15)
    off = P.photometry(_ccd(image), 50.3, 40.7, apertures=8.0)
    assert off["fwhm_gauss"].mask[0]


def test_fwhm_without_signal() -> None:
    flat = np.full((40, 40), 5.0)
    assert np.isnan(P.fwhm_moment(flat, 20, 20, 5.0, 5.0))
    assert np.isnan(P.fwhm_radial(flat, 20, 20, 5.0, 5.0))
    assert np.isnan(P.fwhm_moment(flat, -100, 20, 5.0, 5.0))
    assert np.isnan(P.fwhm_radial(flat, -100, 20, 5.0, 5.0))
    assert np.isnan(P.fwhm_radial(flat, 20, 20, 5.0, 0.6))
    assert np.isnan(P.fwhm_radial(flat + np.hypot(*np.indices((40, 40)) - 20.0), 20, 20, 0.0, 5.0))
    assert np.isnan(P.fwhm_gaussian(np.zeros((40, 40)), 20, 20, 0.0, 7))
    assert np.isnan(P.fwhm_gaussian(flat, -100, 20, 5.0, 8))


# ----- time -----------------------------------------------------------------------------


def test_datetime_column() -> None:
    table = P.photometry(_ccd(_star_image(), **{"DATE-OBS": "2020-01-01T00:00:00", "EXPTIME": 60.0}),
                         50.3, 40.7, itime="EXPTIME")
    assert isinstance(table["datetime"], Time)
    assert table["datetime"][0].isot == "2020-01-01T00:00:30.000"
    empty = P.photometry(_ccd(_star_image()), 50.3, 40.7)
    assert empty["datetime"].mask[0]


# ----- the table ------------------------------------------------------------------------


def test_table_columns_units_and_meta(small_header: fits.Header) -> None:
    small_header["FILTER"] = "V"
    image = Fits.from_data_header(_star_image(x=5.2, y=4.8, shape=(10, 10)), small_header)
    table = image.photometry([5.2], [4.8], apertures=[1.5, 2.5], annulus=2.0, dannulus=2.0,
                             headers=["FILTER", "AIRMASS"])
    assert table.colnames == [*TABLE_COLUMNS["photometry"], "FILTER_hea", "AIRMASS_hea"]
    assert len(table) == 2
    assert table["image"][0] == image.label and table["order"][0] == 1 and table["method"][0] == "photutils"
    assert table["id"].tolist() == [1, 1]
    assert table["flux"].unit == u.adu and table["mag"].unit == u.mag and table["x"].unit == u.pix
    assert table["area"].unit == u.pix**2 and table["ra"].unit == u.deg
    ra, dec = WCS(small_header).pixel_to_world_values(table["x_centroid"][0].value, table["y_centroid"][0].value)
    assert table["ra"][0].value == pytest.approx(ra) and table["dec"][0].value == pytest.approx(dec)
    assert table["FILTER_hea"][0] == "V" and table["AIRMASS_hea"].mask[0]
    assert table.meta["annulus"] == 2.0 and table.meta["apertures"] == [1.5, 2.5]
    assert table.meta["myraf_version"]


def test_no_wcs_leaves_ra_dec_empty() -> None:
    table = P.photometry(_ccd(_star_image()), 50.3, 40.7)
    assert table["ra"].mask[0] and table["dec"].mask[0]


def test_ra_dec_are_icrs(sky_header: Callable[..., fits.Header]) -> None:
    def positions(*axes: str, **options: object) -> tuple[Fits, QTable]:
        image = Fits.from_data_header(_star_image(49.0, 49.0), sky_header(*axes, **options))
        return image, image.photometry([49.0, 1.0], [49.0, 1.0], calgorithm="none")

    image, table = positions("GLON-TAN", "GLAT-TAN")
    middle = SkyCoord(120, 10, unit="deg", frame="galactic").icrs
    corner = image.pixels_to_skys(1, 1)["sky"][0]
    assert not table["ra"].mask.any() and not table["dec"].mask.any()
    assert table["ra"].value.unmasked == pytest.approx([middle.ra.deg, corner.ra.deg])
    assert table["dec"].value.unmasked == pytest.approx([middle.dec.deg, corner.dec.deg])
    _, whole_sky = positions("RA---AIT", "DEC--AIT", step=4.0)
    assert whole_sky["ra"].mask.tolist() == whole_sky["dec"].mask.tolist() == [False, True]  # a corner has no sky
    _, solar = positions("HPLN-TAN", "HPLT-TAN")
    assert solar["ra"].mask.all() and solar["dec"].mask.all()


def test_no_stars() -> None:
    for options, names in (({}, TABLE_COLUMNS["photometry"]), ({"wide": True}, wide_columns([3, 5]))):
        table = P.photometry(_ccd(_star_image()), [], [], apertures=[3, 5], **options)
        assert len(table) == 0 and table.colnames == list(names)


def test_invalid_settings() -> None:
    ccd = _ccd(_star_image())
    for options in ({"calgorithm": "gauss"}, {"salgorithm": "ofilter"}, {"apertures": 0}, {"dannulus": 0},
                    {"annulus": 0}, {"cbox": 0}, {"itime": 0}, {"epadu": -1}):
        with pytest.raises(ValueError):
            P.photometry(ccd, 50, 40, **options)  # type: ignore[arg-type]
    with pytest.raises(ShapeMismatchError):
        P.photometry(ccd, [1, 2], [1])
    with pytest.raises(ShapeMismatchError):
        P.photometry(ccd, [1, 2], [1, 2], ids=[1])
    with pytest.raises(ShapeMismatchError):
        P.photometry(ccd, [1, 2], [1, 2], flags=[""])


@pytest.mark.parametrize("exposure, said", [
    (60, "EXPTIME is 60 "), ("2.5", "EXPTIME is 2.5 "), (1, ""), (0, ""), ("", ""), (None, "")])
def test_an_exposure_that_is_not_used_is_said(exposure: Any, said: str, caplog: pytest.LogCaptureFixture) -> None:
    ccd = _ccd(_star_image(), **({} if exposure is None else {"EXPTIME": exposure}))
    table = P.photometry(ccd, 50, 40)
    assert table.meta["itime"] == 1 and len(caplog.messages) == bool(said) and said in "".join(caplog.messages)
    caplog.clear()
    given = P.photometry(ccd, 50, 40, itime=1)  # on purpose
    assert caplog.messages == [] and given["mag"][0] == table["mag"][0]


def test_an_exposure_that_is_not_used_is_said_once_for_a_batch(caplog: pytest.LogCaptureFixture) -> None:
    images = FitsArray([Fits(ccd=_ccd(_star_image(), EXPTIME=seconds)) for seconds in (1, 30, 60)])
    for options in ({}, {"track": True}):
        images.photometry([[50, 40]], **options)
        assert len(caplog.messages) == 1 and "EXPTIME is 30 " in caplog.text and "2 of 3 images" in caplog.text
        caplog.clear()


@pytest.mark.parametrize("value", [float("nan"), float("inf"), np.float32("nan")])
@pytest.mark.parametrize("name", ["apertures", "annulus", "dannulus", "cbox", "zmag", "itime", "epadu", "readnoise"])
def test_every_number_must_be_finite(name: str, value: float) -> None:
    """NaN is neither above nor below zero: it went through, and every magnitude or error was NaN."""
    with pytest.raises(ValueError, match=f"{name}=.*(nan|inf).* must be a .*number"):
        P.photometry(_ccd(_star_image()), 50, 40, **{name: value})  # type: ignore[arg-type]


def test_a_wrong_number_in_the_header_names_its_keyword() -> None:
    with pytest.raises(ValueError, match=r"itime \(EXPTIME\)=0.0 must be a number above zero"):
        P.photometry(_ccd(_star_image(), EXPTIME=0), 50, 40, itime="EXPTIME")


def test_photometry_on_sample(sample: Fits) -> None:
    table = sample.photometry([318.6, 688.4], [322.4, 360.3], calgorithm="centroid", itime=1.0)
    assert np.all(np.isfinite(table["mag"].value))
    assert table["datetime"][0].isot.startswith("1990-12-22T13:49:00")
    assert not table["ra"].mask.any()
    assert sample.history() == []


# ----- one row for each star -----------------------------------------------------------

PLACES = [(50.3, 40.7), (80.0, 70.0), (115.0, 50.0), (200.0, 50.0)]  # bright, faint, near the edge, off the image


@pytest.fixture
def field(sky_header: Callable[..., fits.Header]) -> Fits:
    data = _star_image(noise=5)
    for (x, y), flux in zip(PLACES[1:3], (150, 20000), strict=True):
        data += _star_image(x, y, flux, sky=0)
    header = sky_header("RA---TAN", "DEC--TAN")
    header.update({"DATE-OBS": "2026-12-31T20:00:00", "EXPTIME": 30.0, "FILTER": "V"})
    return Fits.from_data_header(data, header)


def _cells(column: Any) -> tuple[type, Any, list[Any]]:
    """Return the kind of a column, its unit and its values; ``None`` for a missing one and for NaN."""
    plain = plain_table(QTable({"cells": column}))["cells"]
    return type(column), plain.unit, [json_value(value) for value in plain]


@pytest.mark.parametrize("radii", [[3, 5.5, 8], [4], [8, 3, 8]], ids=str)
def test_one_row_for_each_star_has_all_that_one_for_each_aperture_has(radii: list[float], field: Fits) -> None:
    long, wide = (field.photometry(PLACES, apertures=radii, itime="EXPTIME", calgorithm="centroid", fwhm_gauss=True,
                                   headers=["FILTER", "AIRMASS"], wide=wide) for wide in (False, True))
    assert len(long) == len(PLACES) * len(radii) and len(wide) == len(PLACES)
    assert wide.colnames == [*wide_columns(radii), "FILTER_hea", "AIRMASS_hea"]
    for name in wide.colnames:
        own, _, radius = name.rpartition("_")
        place = radii.index(float(radius)) if own in APERTURE_COLUMNS else 0
        expected = long[own if own in APERTURE_COLUMNS else name][place::len(radii)]
        assert _cells(wide[name]) == _cells(expected), name
    assert wide.meta == long.meta | {"wide": True}


def test_what_depends_on_the_aperture_is_there_for_each(field: Fits) -> None:
    table = field.photometry(PLACES, apertures=[3, 12], wide=True)
    off = P.FLAG_OFF_IMAGE
    assert table["flag_3"].tolist() == ["", "", "", off] and table["flag_12"].tolist() == ["", P.FLAG_LOW_SNR, "", off]
    assert table["pier_3"].tolist() == [0, 0, 0, 301] and table["pier_12"].tolist() == [0, 0, 302, 301]
    assert np.isfinite(table["mag_3"].value).tolist() == [True, True, True, False]
    assert np.isfinite(table["mag_12"].value).tolist() == [True, True, False, False]
    assert "aperture" not in table.colnames and table["cier"].tolist() == [0, 0, 0, 101]


@pytest.mark.parametrize("radius, text", [(3, "3"), (3.0, "3"), (5.5, "5.5"), (np.float64(2.25), "2.25"),
                                          (0.1 + 0.2, "0.3"), (10, "10"), (100.0, "100")])
def test_a_radius_in_a_name_is_as_one_writes_it(radius: float, text: str, field: Fits) -> None:
    assert aperture_column("mag_err", radius) == f"mag_err_{text}"
    assert f"mag_err_{text}" in field.photometry(PLACES[:1], apertures=radius, wide=True).colnames


# ----- tracking prediction -------------------------------------------------------------


def _rotate(points: np.ndarray, angle: float, shift: tuple[float, float]) -> np.ndarray:
    radians = np.deg2rad(angle)
    matrix = np.array([[np.cos(radians), -np.sin(radians)], [np.sin(radians), np.cos(radians)]])
    return points @ matrix.T + shift


def test_prediction_by_star_match() -> None:
    sources = np.random.default_rng(4).uniform(50, 450, (30, 2))
    frame_sources = _rotate(sources, 8, (12.0, -5.0))
    wanted = np.array([[100.0, 120.0], [400.0, 300.0]])
    prediction = P.predict_positions(wanted, sources, frame_sources, (500, 500))
    assert prediction.how == "match"
    assert np.allclose(np.column_stack([prediction.xs, prediction.ys]), _rotate(wanted, 8, (12.0, -5.0)))
    assert prediction.flags == ["", ""]


def test_prediction_by_wcs_then_none(small_header: fits.Header) -> None:
    reference_wcs = WCS(small_header)
    moved = small_header.copy()
    moved["CRPIX1"] += 3.0
    wanted = np.array([[4.0, 5.0], [8.0, 2.0]])
    few = np.array([[1.0, 1.0], [2.0, 5.0]])
    prediction = P.predict_positions(wanted, few, few, (10, 10), reference_wcs, WCS(moved))
    assert prediction.how == "wcs"
    assert np.allclose(prediction.xs, wanted[:, 0] + 3.0) and np.allclose(prediction.ys, wanted[:, 1])
    assert prediction.flags == ["", P.FLAG_OFF_IMAGE]

    unmatched = P.predict_positions(wanted, few, few, (10, 10))
    assert unmatched.how == "none"
    assert np.allclose(unmatched.xs, wanted[:, 0])
    assert unmatched.flags == [P.FLAG_NOT_MATCHED, P.FLAG_NOT_MATCHED]


def test_prediction_between_kinds_of_axes(sky_header: Callable[..., fits.Header]) -> None:
    wanted, few = np.array([[49.0, 49.0], [20.0, 70.0]]), np.array([[1.0, 1.0], [2.0, 5.0]])

    def carried(reference: fits.Header, frame: fits.Header) -> np.ndarray:
        prediction = P.predict_positions(wanted, few, few, (100, 100), WCS(reference), WCS(frame))
        assert prediction.how == "wcs"
        return np.column_stack([prediction.xs, prediction.ys])

    middle = SkyCoord(120, 10, unit="deg", frame="galactic").icrs
    galactic = sky_header("GLON-TAN", "GLAT-TAN")
    equatorial = sky_header("RA---TAN", "DEC--TAN", CRVAL1=middle.ra.deg, CRVAL2=middle.dec.deg)
    there = carried(galactic, equatorial)
    assert np.allclose(there[0], wanted[0], atol=1e-5)
    assert np.allclose(P.predict_positions(there, few, few, (100, 100), WCS(equatorial), WCS(galactic)).xs,
                       wanted[:, 0], atol=1e-5)
    solar = sky_header("HPLN-TAN", "HPLT-TAN")  # two of a kind need no RA and Dec
    assert np.allclose(carried(solar, sky_header("HPLN-TAN", "HPLT-TAN", CRPIX1=53.0)), wanted + [3.0, 0.0])


def test_fits_photometry_takes_tables(sample: Fits) -> None:
    sources = sample.extract(threshold=8)[:3]
    from_table = sample.photometry(sources)
    from_lists = sample.photometry(list(sources["x_centroid"]), list(sources["y_centroid"]))
    assert np.allclose(from_table["flux"].value, from_lists["flux"].value)
    assert len(sample.photometry([(100.0, 200.0), (300.0, 400.0)])) == 2


def test_fits_photometry_takes_sky_positions(sample: Fits) -> None:
    pixels = sample.photometry([(318.6, 322.4), (688.4, 360.3)])
    sky = sample.pixels_to_skys([318.6, 688.4], [322.4, 360.3])
    for given in (sky["sky"], sky, SkyCoord(list(sky["sky"]))):
        table = sample.photometry(given)
        assert np.allclose(table["x"].value, pixels["x"].value, atol=1e-6)
        assert np.allclose(table["flux"].value, pixels["flux"].value, rtol=1e-6)
    tagged = sky.copy()
    tagged["x"] = [1.0, 2.0] * u.pix  # pixel columns win over sky
    assert sample.photometry(tagged)["x"].value.tolist() == [1, 2]
    with pytest.raises(ValueError, match="without ys"):
        sample.photometry(sky["sky"], [1, 2])


def test_a_place_that_the_image_cannot_show_is_off_the_image(sample: Fits) -> None:
    """The other side of the sky has no pixel in the projection of an image: it was an error of numpy."""
    here = sample.pixels_to_skys([318.6], [322.4])["sky"][0]
    both = SkyCoord([here, SkyCoord(here.ra + 180 * u.deg, -here.dec)])
    for options in ({}, {"fwhm_gauss": True}, {"calgorithm": "none", "salgorithm": "median"}):
        table = sample.photometry(both, apertures=[3, 5], **options)
        assert table["flag"].tolist() == ["", "", P.FLAG_OFF_IMAGE, P.FLAG_OFF_IMAGE]
        assert table["pier"].tolist()[2:] == [301, 301] and np.isnan(table["mag"][2:].value).all()
        assert np.isfinite(table["mag"][:2].value).all()


def test_sky_positions_need_wcs() -> None:
    plain = Fits.from_data_header(np.zeros((20, 20)))
    with pytest.raises(NotSolvedError):
        plain.photometry(SkyCoord(10, 20, unit="deg"))
