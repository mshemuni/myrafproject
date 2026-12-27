"""``info``: what an image is, from its header and, if asked for, from its pixels."""

from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import pytest
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.nddata import CCDData, StdDevUncertainty
from astropy.wcs import WCS

from myrafcli import main
from myraflib import Fits, FitsArray, _storage
from myraflib.choices import STAR_COLUMNS, TABLE_COLUMNS


def _write(path: Path, pixels: Any = None, **cards: Any) -> Fits:
    header = fits.Header([(key.replace("_", "-"), value) for key, value in cards.items()])
    fits.writeto(path, np.zeros((20, 30), np.int16) if pixels is None else pixels, header)
    return Fits.from_path(path)


def _field(width: float, count: int = 5, peak: float = 5000.0, hot: int = 0) -> npt.NDArray[np.float32]:
    """Return ``count`` x ``count`` round stars on a flat sky, with ``hot`` pixels between them, at most one a star."""
    rng = np.random.default_rng(202)
    rows, cols = np.indices((60 * count, 60 * count))
    light = np.full(rows.shape, 400.0)
    for row, col in product(range(count), repeat=2):
        x, y = np.array([col, row]) * 60 + 30 + rng.uniform(-0.5, 0.5, 2)
        light += peak * 2 ** -(((cols - x) ** 2 + (rows - y) ** 2) / (width / 2) ** 2)
    image = (rng.poisson(light) + rng.normal(0, 5, light.shape)).astype(np.float32)
    for number in range(hot):
        row, col = np.array(divmod(number, count)) * 60 + rng.integers(1, 5, 2)
        image[row, col] = 50000
    return image


def _is_missing(row: Any, *names: str) -> bool:
    return all(np.ma.is_masked(row[name]) for name in names)


# ----- the header ------------------------------------------------------------


def test_what_the_header_says(tmp_path: Path) -> None:
    image = _write(tmp_path / "a.fits", IMAGETYP="Light", OBJECT="HU Aqr", FILTER="V", EXPTIME=25.0, EGAIN=0.57,
                   GAIN=120, DATE_OBS="2014-07-26T22:10:08.55", BUNIT="adu", NCOMBINE=5)
    row = image.info()[0]
    assert (row["image"], row["size"], row["type"], row["unit"]) == (image.label, "30x20", "int16", "adu")
    assert (row["kind"], row["object"], row["filter"]) == ("Light", "HU Aqr", "V")
    assert (row["exposure"], row["gain"], row["date"]) == (25.0, 0.57, "2014-07-26T22:10:08.55")
    assert row["keywords"] == "IMAGETYP OBJECT FILTER EXPTIME EGAIN DATE-OBS"  # GAIN is only a setting here
    assert (row["corrected"], row["combined"], row["planes"], row["in_file"]) == ("", 5, "", 1)
    assert _is_missing(row, "ra", "dec", "scale", "field")


def test_the_second_keyword_counts_where_the_first_has_no_value(tmp_path: Path) -> None:
    image = _write(tmp_path / "a.fits", OBJECT=" ", EXPTIME="", EXPOSURE="30.5", EGAIN="high", GAIN=2, FILTERS="R")
    row = image.info()[0]
    assert _is_missing(row, "object", "kind", "date", "combined")
    assert (row["exposure"], row["gain"], row["filter"]) == (30.5, 2.0, "R")
    assert row["keywords"] == "FILTERS EXPOSURE GAIN"


def test_where_the_image_is_on_the_sky(tmp_path: Path) -> None:
    wcs = WCS(naxis=2)
    wcs.wcs.ctype, wcs.wcs.crval, wcs.wcs.crpix = ["RA---TAN", "DEC--TAN"], [85.25, -2.45], [15.5, 10.5]
    wcs.wcs.cdelt = [-0.5 / 3600, 0.5 / 3600]
    image = _write(tmp_path / "a.fits", **{key.replace("-", "_"): value for key, value in wcs.to_header().items()})
    row = image.info()[0]
    assert row["ra"].unit == u.deg and row["scale"].unit == u.arcsec
    assert [row[name].value for name in ("ra", "dec", "scale")] == pytest.approx([85.25, -2.45, 0.5])
    assert SkyCoord(row["ra"], row["dec"]).separation(SkyCoord("85.25d -2.45d")).arcsec < 0.001
    assert row["field"] == "0.25x0.1667 arcmin"
    table = FitsArray([image, _write(tmp_path / "b.fits")]).info()  # the other one has no WCS
    assert table["dec"].mask.tolist() == [False, True] and table["field"].mask.tolist() == [False, True]
    assert table["dec"].unmasked[0].value == pytest.approx(-2.45)


def test_corrections_and_planes() -> None:
    pixels = np.random.default_rng(1).normal(1000, 5, (20, 30)).astype(np.float32)
    raw = Fits.from_data_header(pixels, fits.Header({"EXPTIME": 10.0, "BUNIT": "adu"}))
    zero, flat = Fits.from_data_header(np.full_like(pixels, 100)), Fits.from_data_header(np.full_like(pixels, 2))
    assert raw.info()["corrected"][0] == ""
    assert raw.zero_correction(zero).info()["corrected"][0] == "zero"
    assert raw.flat_correction(flat).info()["corrected"][0] == "zero flat"
    ccd = CCDData(pixels, unit="adu", mask=pixels > 1010, uncertainty=StdDevUncertainty(np.ones_like(pixels)))
    image = Fits(ccd=ccd)
    assert image.info()["planes"][0] == "mask uncertainty"


def test_from_the_file_as_from_the_memory(tmp_path: Path) -> None:
    pixels = np.full((20, 30), 40000, np.uint16)
    error = StdDevUncertainty(np.ones((20, 30), np.float32))
    ccd = CCDData(pixels, unit="electron", mask=pixels > 50000, uncertainty=error, meta={"OBJECT": "x"})
    path = tmp_path / "a.fits"
    Fits(ccd=ccd).save(path)
    image = Fits.from_path(path)
    lazy = image.info()
    image.data()
    assert [str(value) for value in lazy[0]] == [str(value) for value in image.info()[0]]
    assert lazy["type"][0] == "uint16" and lazy["planes"][0] == "mask uncertainty"
    assert lazy["in_file"][0] == 1 and lazy["unit"][0] == "electron"


@pytest.mark.parametrize("bits, cards", [
    *((bits, {}) for bits in ("uint8", "int8", "int16", "uint16", "int32", "uint32", "float32", "float64")),
    *product(("uint8", "int16", "int32"), ({"BSCALE": 2, "BZERO": 5}, {"BLANK": 3})),
])
def test_the_type_is_that_of_the_pixels(bits: str, cards: dict[str, int], tmp_path: Path) -> None:
    path = tmp_path / "a.fits"
    hdu = fits.PrimaryHDU(np.arange(600).reshape(20, 30).astype(bits))
    hdu.writeto(path)
    raw = path.read_bytes()
    header = fits.Header.fromstring(raw[:2880])
    header.update(cards)
    path.write_bytes(header.tostring().encode() + raw[2880:])
    assert Fits.from_path(path).info()["type"][0] == Fits.from_path(path).data().dtype.name


def test_the_images_of_one_file(tmp_path: Path) -> None:
    path = tmp_path / "mosaic.fits"
    extensions = [fits.ImageHDU(np.zeros((10, 10 + n)), name=f"im{n}") for n in (1, 2)]
    fits.HDUList([fits.PrimaryHDU(), *extensions]).writeto(path)
    table = FitsArray.from_paths([path]).info()
    assert table["size"].tolist() == ["11x10", "12x10"] and table["in_file"].tolist() == [2, 2]


def test_no_pixels_are_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    paths = [tmp_path / f"{band}.fits" for band in "VR"]
    for path in paths:
        _write(path, FILTER=path.stem)
    images = FitsArray.from_paths(paths)
    monkeypatch.setattr(_storage, "read_pixels", lambda *args: pytest.fail("pixels were read"))
    assert images.info()["filter"].tolist() == ["V", "R"]


def test_many_images_of_which_some_lack_a_value(tmp_path: Path) -> None:
    images = [_write(tmp_path / "a.fits", OBJECT="x", EXPTIME=5), _write(tmp_path / "b.fits", FILTER="V")]
    table = FitsArray(images).info()
    assert tuple(table.colnames) == tuple(name for name in TABLE_COLUMNS["info"] if name not in STAR_COLUMNS)
    assert table["filter"].mask.tolist() == [True, False] and table["exposure"].mask.tolist() == [False, True]


# ----- the stars -------------------------------------------------------------


@pytest.mark.parametrize("width", [2.0, 4.0, 9.0])
def test_the_width_of_the_stars(width: float) -> None:
    row = Fits.from_data_header(_field(width)).info(stars=True)[0]
    assert row["stars"] == 25 and row["fwhm"] == pytest.approx(width, abs=0.45)
    assert row["sky"] == pytest.approx(400, abs=5) and row["noise"] == pytest.approx(np.sqrt(425), rel=0.1)
    assert _is_missing(row, "saturated")  # nothing says where numbers of this type end


def test_hot_pixels_and_faint_stars_do_not_count() -> None:
    clean, dirty = (Fits.from_data_header(_field(4.0, hot=hot)).info(stars=True)[0] for hot in (0, 25))
    assert dirty["stars"] == 25 and dirty["fwhm"] == pytest.approx(clean["fwhm"], abs=0.1)
    assert Fits.from_data_header(_field(4.0, peak=100.0)).info(stars=True)["stars"][0] == 0


def test_saturated_pixels(tmp_path: Path) -> None:
    pixels = _field(4.0)
    pixels[28:33, 28:33] = 6000
    row = _write(tmp_path / "a.fits", pixels, SATURATE=6000.0).info(stars=True)[0]
    assert row["saturated"] == 25 and row["stars"] == 24
    full = np.clip(pixels, 0, 255).astype(np.uint8)
    assert Fits.from_data_header(full).info(stars=True)["saturated"][0] == np.count_nonzero(full == 255)


def test_an_image_without_stars_and_one_with_a_mask() -> None:
    sky = np.random.default_rng(3).normal(100, 3, (120, 120)).astype(np.float32)
    row = Fits.from_data_header(sky).info(stars=True)[0]
    assert row["stars"] == 0 and _is_missing(row, "fwhm") and row["sky"] == pytest.approx(100, abs=1)
    pixels = _field(4.0)
    mask = np.zeros(pixels.shape, bool)
    mask[:60] = True  # the first five stars
    pixels[mask] = 1e6
    row = Fits(ccd=CCDData(pixels, unit="adu", mask=mask)).info(stars=True)[0]
    assert row["stars"] == 20 and row["fwhm"] == pytest.approx(4, abs=0.45)


# ----- the command -----------------------------------------------------------


def test_the_command_reads_pixels_only_if_it_has_to(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                    capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "a.fits"
    _write(path, _field(4.0), FILTER="V")
    asked = []
    real = Fits.info
    monkeypatch.setattr(Fits, "info", lambda self, stars=False: asked.append(stars) or real(self, stars))
    for options in ([], ["--columns", "filter"], ["--stars"], ["--columns", "fwhm"], ["--sort", "-stars"]):
        assert main(["info", str(path), "-f", "csv", *options]) == 0
    assert asked == [False, False, True, True, True]
    assert "fwhm" in capsys.readouterr().out
