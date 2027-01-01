"""Combining, calibration, arithmetic and statistics compared with saved IRAF outputs (see ``golden/README.md``)."""

import csv
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import pytest
from astropy.io import fits
from astropy.nddata import CCDData

from myraflib import Fits, FitsArray

GOLDEN = Path(__file__).parent / "golden" / "iraf"
RTOL = 1e-6  # float32 precision; IRAF keeps the mean of a flat with seven digits
EXPOSURES = (10.0, 12.0, 9.0, 15.0, 8.0, 10.5, 14.0)
DARKTIMES = (10.2, 12.2, 9.3, 15.1, 8.2, 10.9, 14.3)
SKIES = (-35, 20, 60, 0, -50, 45, 10, 80, -15, 30, -60, 5)  # what the images with stars have more, and for how long
SKY_EXPOSURES = (10.0, 10.4, 9.7, 10.2, 9.8, 10.1, 10.6, 9.9, 10.0, 10.3, 9.6, 10.2)

OPERATORS = {"add": "+", "subtract": "-", "multiply": "*", "divide": "/"}


def _golden(name: str) -> npt.NDArray[Any]:
    return np.load(GOLDEN / f"{name}.npy")


def _image(name: str, **cards: Any) -> Fits:
    return Fits.from_data_header(_golden(name), fits.Header(cards))


def _stack(images: str, masked: bool = False) -> FitsArray:
    """The images of one ``.lis`` file of ``golden/iraf/make.py``; ``whole`` were real numbers only for IRAF."""
    if images in ("stars", "sky"):
        pixels, masks = _golden("combine/input_stars"), _golden("combine/input_borders")
        skies, exposures = (SKIES, SKY_EXPOSURES) if images == "sky" else ([0] * 12, [10.0] * 12)
        return FitsArray([Fits(ccd=CCDData(pixels[k] + np.float32(skies[k]), unit="adu",
                                           mask=masks[k] if masked else None,
                                           meta=fits.Header({"EXPTIME": exposures[k]}))) for k in range(len(pixels))])
    pixels = _golden("combine/input_short" if images in ("short", "whole") else "combine/input_real")
    masks = _golden("combine/input_masks")
    count = {"three": 3, "two": 2}.get(images, 7)
    return FitsArray([Fits(ccd=CCDData(pixels[k], unit="adu", mask=masks[k] if masked else None,
                                       meta=fits.Header({"EXPTIME": EXPOSURES[k], "DARKTIME": DARKTIMES[k]})))
                      for k in range(count)])


def _cases() -> list[Any]:
    rows = [line.split() for line in (GOLDEN / "combine" / "cases.txt").read_text().splitlines()]
    return [pytest.param(row, id=row[0]) for row in rows]


@pytest.mark.parametrize("case", _cases())
def test_combine(case: list[str], tmp_path: Path) -> None:
    """Every rejection, scaling, level and method gives IRAF's pixels to the last bit, for real and 16-bit images."""
    name, images, reject, scale, method, masks, nlow, nhigh, nkeep, lsigma, hsigma, blank, zero = case
    out = _stack(images, masks != "none").combine(
        tmp_path / "out.fits", method=method, reject=reject, scale=scale, zero=None if zero == "none" else zero,
        nlow=int(nlow), nhigh=int(nhigh), nkeep=int(nkeep), lsigma=float(lsigma), hsigma=float(hsigma),
        blank=float(blank))
    np.testing.assert_array_equal(out.data(), _golden(f"combine/{name}"))


def _headers() -> dict[str, dict[str, str]]:
    with open(GOLDEN / "combine" / "headers.csv", newline="") as file:
        return {row["name"]: row for row in csv.DictReader(file)}


@pytest.mark.parametrize("images", ["real", "short"])
@pytest.mark.parametrize("task", ["zerocombine", "darkcombine", "flatcombine"])
def test_presets(task: str, images: str, tmp_path: Path) -> None:
    options = {"scale": "mode"} if task == "flatcombine" else {}  # MYRaf's own is the median (issue #214)
    out = getattr(_stack(images), task.replace("combine", "_combine"))(tmp_path / "out.fits", **options)
    np.testing.assert_array_equal(out.data(), _golden(f"combine/{task}_{images}"))
    _check_header(out, f"{task}_{images}")


@pytest.mark.parametrize("name", ["real_minmax_mode_average", "real_none_exposure_median"])
def test_exposures_of_a_scaled_result(name: str, tmp_path: Path) -> None:
    images, reject, scale, method = name.split("_")
    out = _stack(images).combine(tmp_path / "out.fits", method=method, reject=reject, scale=scale, zero=None)
    _check_header(out, name)


def _check_header(out: Fits, name: str) -> None:
    header, wanted = out.pure_header(), _headers()[name]
    assert header["NCOMBINE"] == int(wanted["ncombine"])
    for key in ("EXPTIME", "DARKTIME"):
        assert header[key] == pytest.approx(float(wanted[key.lower()]), rel=RTOL)  # IRAF writes seven digits


ZERO = ("ccdproc/zero", {"EXPTIME": 0.0})
DARK = ("ccdproc/dark", {"EXPTIME": 90.0, "DARKTIME": 91.5})
FLAT = ("ccdproc/flat", {"EXPTIME": 2.0})


@pytest.mark.parametrize("name, science, masters", [
    ("zero_only", {"EXPTIME": 60.0, "DARKTIME": 61.0}, {"zero": ZERO}),
    ("dark_only", {"EXPTIME": 60.0, "DARKTIME": 61.0}, {"dark": DARK}),
    ("dark_exptime", {"EXPTIME": 60.0}, {"dark": ("ccdproc/dark", {"EXPTIME": 90.0})}),
    ("flat_only", {"EXPTIME": 60.0, "DARKTIME": 61.0}, {"flat": FLAT}),
    ("all", {"EXPTIME": 60.0, "DARKTIME": 61.0}, {"zero": ZERO, "dark": DARK, "flat": FLAT}),
])
def test_ccdproc(name: str, science: dict[str, float], masters: dict[str, tuple[str, dict[str, float]]]) -> None:
    out = _image("ccdproc/science", **science).ccdproc(
        **{kind: _image(file, **cards) for kind, (file, cards) in masters.items()})
    np.testing.assert_allclose(out.data(), _golden(f"ccdproc/{name}"), rtol=RTOL)


def test_dark_of_which_only_one_image_has_a_darktime() -> None:
    """On purpose: MYRaf compares EXPTIME with EXPTIME here, IRAF the image's EXPTIME with the dark's DARKTIME."""
    science, dark = _golden("ccdproc/science").astype(np.float64), _golden("ccdproc/dark").astype(np.float64)
    out = _image("ccdproc/science", EXPTIME=60.0).ccdproc(dark=_image(*DARK[:1], **DARK[1]))
    np.testing.assert_allclose(_golden("ccdproc/dark_mixed"), science - dark * 60 / 91.5, rtol=RTOL)
    np.testing.assert_allclose(out.data(), science - dark * 60 / 90, rtol=RTOL)


def _flats(name: str) -> FitsArray:
    return FitsArray([Fits.from_data_header(pixels, fits.Header({"EXPTIME": 5.0})) for pixels in _golden(name)])


@pytest.mark.parametrize("minreplace", [1, 400])
def test_dead_pixels_of_flats(minreplace: int, tmp_path: Path) -> None:
    """Flats with dead pixels, corrected with the zero and combined, are IRAF's to the last bit."""
    out = _flats("flats/input_raw").zero_correction(_image("ccdproc/zero")).flat_combine(
        tmp_path / "out.fits", minreplace=minreplace, scale="mode")
    np.testing.assert_array_equal(out.data(), _golden(f"flats/minreplace_{minreplace}"))
    assert out.data().min() > 0


def test_flats_with_a_mean_of_1(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """IRAF has nothing to correct in them, so it does not raise pixels; MYRaf knows them by their median."""
    out = _flats("flats/input_normalised").flat_combine(tmp_path / "out.fits", scale="mode")
    np.testing.assert_array_equal(out.data(), _golden("flats/normalised"))
    assert "minreplace=1 is not used for 5 of 5 flats" in caplog.text


@pytest.mark.parametrize("name", OPERATORS)
def test_imarith(name: str) -> None:
    """With ``pixtype`` and ``calctype`` real, which MYRaf always uses."""
    operator = OPERATORS[name]
    results = {
        "real": _image("arith/ra").imarith(_image("arith/rb"), operator),
        "short": _image("arith/sa").imarith(_image("arith/sb"), operator),
        "number": _image("arith/ra").imarith(3.7, operator),
        "reverse": _image("arith/ra").imarith(3.7, operator, reverse=True),
    }
    for kind, out in results.items():
        np.testing.assert_array_equal(out.data(), _golden(f"arith/{kind}_{name}"), err_msg=kind)


def test_imstat() -> None:
    with open(GOLDEN / "arith" / "imstat.csv", newline="") as file:
        rows = list(csv.DictReader(file))
    assert [row["image"] for row in rows] == ["ra", "rb", "sa", "sb"]
    for wanted in rows:
        found = _image(f"arith/{wanted['image']}").imstat()[0]
        assert found["npix"] == int(wanted["npix"])
        for key in ("mean", "stddev", "min", "max"):
            assert found[key] == pytest.approx(float(wanted[key]), rel=RTOL), key  # IRAF prints seven digits
