"""A WCS writes only its own keywords: an image keeps the times and the observer of its header (issue #228)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.io import fits
from astropy.nddata import CCDData, StdDevUncertainty
from astropy.wcs import WCS

import myrafcli
from myraflib import Fits, FitsArray, _storage

OLD, NEW, LATER = "2026-07-15T21:00:00", "2026-07-15T18:00:00", "2026-07-15T23:00:00"
PLACE: dict[str, Any] = {"CTYPE1": "RA---TAN", "CTYPE2": "DEC--TAN", "CRPIX1": 60.0, "CRPIX2": 50.0, "CRVAL1": 10.0,
                         "CRVAL2": 20.0, "CD1_1": -1e-4, "CD2_2": 1e-4, "RADESYS": "ICRS"}
# Everything else that astropy's WCS reads from a header and writes again.
OTHERS: dict[str, Any] = {
    "DATE-OBS": OLD, "DATE-BEG": "2026-07-15T21:00:01", "DATE-AVG": "2026-07-15T21:00:02",
    "DATE-END": "2026-07-15T21:00:03", "MJD-OBS": 61236.875, "MJD-BEG": 61236.876, "MJD-AVG": 61236.877,
    "MJD-END": 61236.878, "DATEREF": "2020-01-01", "MJDREF": 58849.0, "JEPOCH": 2026.5, "BEPOCH": 2026.4,
    "TSTART": 1.0, "TSTOP": 2.0, "TIMESYS": "UTC", "TIMEUNIT": "s", "TIMEOFFS": 0.5, "TIMEDEL": 0.3, "TIMEPIXR": 0.4,
    "TIMSYER": 0.1, "TIMRDER": 0.2, "TREFPOS": "TOPOCENTER", "TREFDIR": "RA,DEC", "PLEPHEM": "DE405", "XPOSURE": 10.0,
    "TELAPSE": 11.0, "OBSGEO-X": 1e6, "OBSGEO-Y": 2e6, "OBSGEO-Z": 3e6, "OBSORBIT": "orbit.fits", "RESTFRQ": 1.4e9,
    "RESTWAV": 0.21, "SPECSYS": "BARYCENT", "SSYSOBS": "TOPOCENT", "SSYSSRC": "BARYCENT", "VELOSYS": 5.0,
    "VELANGL": 3.0, "ZSOURCE": 0.01, "CZPHS1": 0.1, "CPERI1": 0.2,
}
EDITS: dict[str, Callable[[Any, Path | None], Any]] = {
    "shift_time": lambda image, folder: image.shift_time(-3, "h", output_key="DATE-OBS", save_to=folder),
    "hedit": lambda image, folder: image.hedit("DATE-OBS", NEW, save_to=folder),
}
CHANGES: dict[str, Callable[[Fits], Fits]] = {
    "crop": lambda image: image.crop(3, 2, 80, 70),
    "bin": lambda image: image.bin(2),
    "shift": lambda image: image.shift(1.5, -2),
    "rotate": lambda image: image.rotate(30),
}


def pixels(dx: float = 0.0, dy: float = 0.0) -> np.ndarray[Any, np.dtype[np.float32]]:
    """Return a field of stars, moved by (dx, dy)."""
    rng = np.random.default_rng(4)
    rows, cols = np.mgrid[0:200, 0:240]
    data = 100 + rng.normal(0, 1, (200, 240))
    for x, y, peak in zip(rng.uniform(15, 225, 15), rng.uniform(15, 185, 15), rng.uniform(300, 3000, 15), strict=True):
        data += peak * np.exp(-((cols - x - dx) ** 2 + (rows - y - dy) ** 2) / 8)
    return data.astype(np.float32)


def write(path: Path, *cards: dict[str, Any], data: Any = None) -> Path:
    header = fits.Header()
    for some in cards:
        header.update(some)
    fits.PrimaryHDU(pixels() if data is None else data, header).writeto(path)
    return path


def in_memory(path: Path) -> Fits:
    return Fits(ccd=Fits.from_path(path).ccd())


def others(header: fits.Header) -> dict[str, Any]:
    """Return what astropy's WCS knows besides the WCS, as the header has it."""
    return {key: header[key] for key in OTHERS if key in header}


@pytest.mark.parametrize("solved", [True, False], ids=["wcs", "no wcs"])
@pytest.mark.parametrize("edit", EDITS)
@pytest.mark.parametrize("many", [False, True], ids=["Fits", "FitsArray"])
@pytest.mark.parametrize("place", ["memory", "file", "save_to"])
def test_a_new_date_is_written(tmp_path: Path, solved: bool, edit: str, many: bool, place: str) -> None:
    paths = [write(tmp_path / f"{name}.fits", PLACE if solved else {}, {"DATE-OBS": OLD}) for name in "ab"]
    images = [in_memory(path) if place == "memory" else Fits.from_path(path) for path in paths]
    folder = tmp_path / "out" if place == "save_to" else None
    done = list(EDITS[edit](FitsArray(images), folder)) if many else [EDITS[edit](images[0], folder)]
    assert len(done) == (2 if many else 1)
    for image in done:
        file = image.path or image.save(tmp_path / f"{image.label}.fits").path
        for header in (image.pure_header(), fits.getheader(file)):
            assert header["DATE-OBS"][:19] == NEW and "MJD-OBS" not in header
            assert {key: header.get(key) for key in PLACE} == (PLACE if solved else dict.fromkeys(PLACE))
        assert edit in image.history()[-1]
    if place == "save_to":
        assert fits.getheader(paths[0])["DATE-OBS"] == OLD


@pytest.mark.parametrize("command", [
    ("hcalc", "shift", "FILE", "--amount", "-3", "--unit", "h", "--output-key", "DATE-OBS"),
    ("hedit", "FILE", "-k", "DATE-OBS", "-v", NEW),
], ids=["hcalc shift", "hedit"])
def test_a_new_date_on_the_command_line(tmp_path: Path, command: tuple[str, ...]) -> None:
    path = write(tmp_path / "a.fits", PLACE, {"DATE-OBS": OLD})
    words = [str(path) if word == "FILE" else word for word in command]
    assert myrafcli.main([*words, "-o", str(tmp_path / "out")]) == 0
    assert fits.getheader(tmp_path / "out" / "a.fits")["DATE-OBS"][:19] == NEW


@pytest.mark.parametrize("key", [*OTHERS, "CNAME1"])
def test_every_other_keyword_can_be_changed_and_deleted(tmp_path: Path, key: str) -> None:
    path = write(tmp_path / "a.fits", PLACE, OTHERS, {"CNAME1": "right ascension"})
    old = fits.getheader(path)[key]
    value = NEW if key.startswith("DATE") else old + 1 if isinstance(old, float) else "other"
    before = in_memory(path).pure_header()
    changed = in_memory(path).hedit(key, value).pure_header()
    assert changed[key] == value
    assert {name for name in before if name != "HISTORY" and before[name] != changed[name]} == {key}
    deleted = in_memory(path).hedit(key, delete=True).pure_header()
    assert set(before) - set(deleted) == {key}


@pytest.mark.parametrize("change", CHANGES)
def test_a_new_wcs_leaves_the_others_alone(tmp_path: Path, change: str) -> None:
    whole = CHANGES[change](in_memory(write(tmp_path / "a.fits", PLACE, OTHERS))).pure_header()
    assert others(whole) == OTHERS
    header = CHANGES[change](Fits.from_path(write(tmp_path / "b.fits", PLACE, {"DATE-OBS": "15/07/99"}))).pure_header()
    assert others(header) == {"DATE-OBS": "15/07/99"}  # as it was written, and no MJD-OBS
    # The middle of the sky is at the same star as before.
    x, y = WCS(header).world_to_pixel_values(10.0, 20.0)
    wanted = {"crop": (56, 47), "bin": (29.25, 24.25), "shift": (60.5, 47)}
    if change in wanted:
        assert (float(x), float(y)) == pytest.approx(wanted[change], abs=1e-6)
    assert header["CRPIX1"] != 60 or header["CD1_1"] != -1e-4


@pytest.mark.parametrize("method", ["stars", "wcs"])
@pytest.mark.parametrize("match_iraf", [False, True])
def test_align_leaves_every_image_its_own_time(tmp_path: Path, method: str, match_iraf: bool) -> None:
    mine = {"DATE-OBS": LATER, "XPOSURE": 99.0, "OBSGEO-X": 7.0, "OBSGEO-Y": 8.0, "OBSGEO-Z": 9.0}
    first = write(tmp_path / "a.fits", PLACE, OTHERS, {"CNAME1": "first"})
    second = write(tmp_path / "b.fits", PLACE, mine, {"CRPIX1": 62.0, "CRPIX2": 49.0, "CNAME1": "second"},
                   data=pixels(2, -1))
    images = FitsArray.from_paths([first, second]).align(0, method=method, match_iraf=match_iraf,
                                                         save_to=tmp_path / "out")
    headers = [fits.getheader(image.path) for image in images]
    assert others(headers[0]) == OTHERS and others(headers[1]) == mine
    for header in headers:  # the WCS is that of the reference
        assert {key: header[key] for key in PLACE} == PLACE and header["CNAME1"] == "first"
    np.testing.assert_allclose(images[1].data()[20:180, 20:220], pixels()[20:180, 20:220], rtol=0.05, atol=10)
    reference = Fits.from_path(first)
    assert others(in_memory(second).align(reference, method=method).pure_header()) == mine


def test_an_image_without_a_wcs_gets_only_that_of_the_reference(tmp_path: Path) -> None:
    reference = Fits.from_path(write(tmp_path / "a.fits", PLACE, OTHERS))
    image = in_memory(write(tmp_path / "b.fits", {"DATE-OBS": LATER}, data=pixels(2, -1))).align(reference)
    for header in (image.pure_header(), image.shift(1, 0).pure_header()):
        assert others(header) == {"DATE-OBS": LATER} and header["CRVAL1"] == 10.0


@pytest.mark.parametrize("change", ["hedit", "shift_time", "align"])
def test_other_packages_get_the_new_date(tmp_path: Path, change: str) -> None:
    """``CCDData.write`` writes the date in the WCS object over that in the header."""
    image = in_memory(write(tmp_path / "a.fits", PLACE, {"DATE-OBS": OLD, "XPOSURE": 5.0}, {"CRPIX1": 61.0}))
    reference = Fits.from_path(write(tmp_path / "b.fits", PLACE, {"DATE-OBS": LATER, "XPOSURE": 9.0}))
    image = image.align(reference, method="wcs") if change == "align" else EDITS[change](image, None)
    ccd = image.ccd()
    ccd.write(tmp_path / "c.fits")
    header = fits.getheader(tmp_path / "c.fits")
    assert header["DATE-OBS"][:19] == (OLD if change == "align" else NEW) and header["XPOSURE"] == 5.0
    assert header["CRPIX1"] == (60 if change == "align" else 61) and ccd.wcs.pixel_shape == image.ccd().wcs.pixel_shape


def test_the_tables_of_a_wcs_are_handed_out_too(lookup_file: Path) -> None:
    image = in_memory(lookup_file).hedit("DATE-OBS", NEW)
    old, new = Fits.from_path(lookup_file).ccd().wcs, image.ccd().wcs
    assert new.wcs.dateobs == NEW and old.wcs.dateobs == ""
    places = [[3, 4], [50, 30]]
    np.testing.assert_allclose(new.all_pix2world(places, 0), old.all_pix2world(places, 0), rtol=0, atol=1e-12)


def test_the_date_is_not_a_part_of_the_wcs() -> None:
    first, second = (WCS(fits.Header(PLACE | {"DATE-OBS": date})) for date in (OLD, NEW))
    assert _storage._same_wcs(first, second)


# ----- images that astropy has read: it takes the times out of the header, and only its WCS has them -------------


def test_an_image_from_astropy_keeps_its_times(tmp_path: Path) -> None:
    ccd = CCDData.read(write(tmp_path / "a.fits", PLACE, OTHERS, {"OBJECT": "M42"}), unit="adu")
    ccd.mask, ccd.uncertainty = ccd.data > 1000, StdDevUncertainty(np.ones_like(ccd.data))
    assert "TIMESYS" not in ccd.meta and "CTYPE1" not in ccd.meta
    image = Fits(ccd=ccd)
    assert others(image.pure_header()) == OTHERS and image.pure_header()["OBJECT"] == "M42"
    assert image.ccd().mask.sum() == ccd.mask.sum() and image.ccd().uncertainty.array.sum() == ccd.data.size
    assert "TIMESYS" not in ccd.meta  # what was given is not changed
    np.testing.assert_allclose(WCS(image.pure_header()).wcs_pix2world([[7, 8]], 0), ccd.wcs.wcs_pix2world([[7, 8]], 0))

    edited = Fits(ccd=ccd).hedit("DATE-OBS", NEW).hedit("TIMESYS", delete=True).shift(1, 0)
    assert others(edited.pure_header()) == {key: NEW if key == "DATE-OBS" else value
                                            for key, value in OTHERS.items() if key != "TIMESYS"}
    reference = Fits.from_path(write(tmp_path / "b.fits", PLACE, {"DATE-OBS": LATER, "XPOSURE": 1.0}))
    assert others(Fits(ccd=ccd).align(reference).pure_header()) == OTHERS


def test_no_date_is_made_up_for_an_image_from_astropy(tmp_path: Path) -> None:
    """astropy works out MJD-OBS from DATE-OBS, and the other way round; the header had only one of them."""
    for name, cards in (("a", {"DATE-OBS": OLD}), ("b", {"MJD-OBS": 61236.875})):
        ccd = CCDData.read(write(tmp_path / f"{name}.fits", PLACE, cards), unit="adu")
        assert others(Fits(ccd=ccd).pure_header()) == cards  # and no MJDREF, which it writes for every WCS


def test_an_image_made_from_pixels_and_a_wcs() -> None:
    ccd = CCDData(pixels(), unit="adu", wcs=WCS(fits.Header(PLACE | {"DATE-OBS": OLD, "XPOSURE": 10.0})))
    header = Fits(ccd=ccd).pure_header()
    assert (header["DATE-OBS"], header["XPOSURE"], header["CRVAL1"]) == (OLD, 10.0, 10.0)
    assert Fits(ccd=ccd).hedit("DATE-OBS", NEW).pure_header()["DATE-OBS"] == NEW
