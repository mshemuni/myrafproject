"""FitsArray (phase 4a): the shared Protocol, per-image methods, batch methods, and Fits.hedit."""

import inspect
import logging
from pathlib import Path

import numpy as np
import pytest
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.table import QTable

import myraflib
from myraflib import _calibration, _timing
from myraflib.errors import HeaderKeyError
from myraflib.fits import Fits
from myraflib.fitsarray import FitsArray
from myraflib.protocol import METHODS, ImageOps
from myraflib.utils import Checker

SKY = 100.0


def _star(x: float = 20.3, y: float = 18.7, flux: float = 5e4, shape: tuple[int, int] = (40, 40),
          sky: float = SKY) -> np.ndarray:
    rows, cols = np.indices(shape)
    sigma = 1.5
    return sky + flux / (2 * np.pi * sigma**2) * np.exp(-((cols - x) ** 2 + (rows - y) ** 2) / (2 * sigma**2))


def _image(value: float = 1.0, **keys: object) -> Fits:
    return Fits.from_data_header(np.full((6, 8), value, dtype=np.float32), fits.Header(keys))


@pytest.fixture
def files(tmp_path: Path) -> list[Path]:
    paths = []
    for index, filt in enumerate(["V", "R", "V"], start=1):
        path = tmp_path / "raw" / f"frame{index}.fits"
        path.parent.mkdir(exist_ok=True)
        header = fits.Header({"FILTER": filt, "EXPTIME": 10.0 * index})
        fits.PrimaryHDU(np.full((6, 8), index, dtype=np.int16), header).writeto(path)
        paths.append(path)
    return paths


# ----- the Protocol --------------------------------------------------------------------


def test_protocol_methods_match_both_classes() -> None:
    assert "crop" in METHODS and "photometry" in METHODS and "save" not in METHODS
    for name in METHODS:
        shared = list(inspect.signature(getattr(ImageOps, name)).parameters)
        for cls in (Fits, FitsArray):
            own = list(inspect.signature(getattr(cls, name)).parameters)
            assert own[:len(shared)] == shared, (cls.__name__, name)


def test_fitsarray_is_exported_lazily() -> None:
    assert myraflib.FitsArray is FitsArray


# ----- building and indexing -----------------------------------------------------------


def test_from_paths_and_pattern(files: list[Path]) -> None:
    by_paths = FitsArray.from_paths(files)
    by_pattern = FitsArray.from_pattern(files[0].parent / "frame*.fits")
    assert by_pattern.files() == [path.resolve() for path in files] == by_paths.files()
    assert len(by_pattern) == 3 and repr(by_pattern) == "FitsArray(3 images)"
    with pytest.raises(FileNotFoundError, match="no file matches"):
        FitsArray.from_pattern(files[0].parent / "nothing*.fits")


def test_only_fits_images() -> None:
    with pytest.raises(TypeError, match="holds Fits images"):
        FitsArray([np.zeros((2, 2))])  # type: ignore[list-item]


def test_indexing(files: list[Path]) -> None:
    images = FitsArray.from_paths(files)
    assert isinstance(images[1], Fits) and images[1].path == files[1].resolve()
    assert images[1:].files() == images.files()[1:]
    assert images[[2, 0]].files() == [files[2].resolve(), files[0].resolve()]
    assert images[[images[2].label]].files() == [files[2].resolve()]
    assert [image.label for image in images] == images.labels()
    with pytest.raises(KeyError, match="no image labelled"):
        images[["memory_nothing"]]
    with pytest.raises(TypeError, match="list of labels"):
        images["memory_1"]  # type: ignore[call-overload]


def test_merge_is_in_place_and_append_returns_a_new_array() -> None:
    first, second = FitsArray([_image(1)]), FitsArray([_image(2)])
    assert first.merge(second) is None  # type: ignore[func-returns-value]
    assert (len(first), len(second)) == (2, 1)
    appended = first.append(_image(3))
    assert (len(first), len(appended)) == (2, 3)
    assert [float(image.data()[0, 0]) for image in appended] == [1.0, 2.0, 3.0]


# ----- per-image results ---------------------------------------------------------------


def test_operations_return_arrays_and_leave_the_original(files: list[Path]) -> None:
    images = FitsArray.from_paths(files)
    cropped = images.crop(1, 1, 4, 3)
    assert isinstance(cropped, FitsArray) and len(cropped) == 3
    assert [image.data().shape for image in cropped] == [(3, 4)] * 3
    assert images[0].data().shape == (6, 8)
    assert all("crop(" in image.history()[-1] for image in cropped)


def test_progress_bar(files: list[Path]) -> None:
    images = FitsArray.from_paths(files, progress=True)
    assert images.bin(2).progress
    assert len(images.bin(2)) == 3


def test_arithmetic(files: list[Path]) -> None:
    images = FitsArray.from_paths(files)
    assert [float(image.data()[0, 0]) for image in images + 10] == [11.0, 12.0, 13.0]
    assert [float(image.data()[0, 0]) for image in 10 - images] == [9.0, 8.0, 7.0]
    assert [float(image.data()[0, 0]) for image in images * images[0]] == [1.0, 2.0, 3.0]
    paired = images / FitsArray([_image(2), _image(4), _image(6)])
    assert [float(image.data()[0, 0]) for image in paired] == [0.5, 0.5, 0.5]
    assert [float(image.data()[0, 0]) for image in images ** 2] == [1.0, 4.0, 9.0]
    assert [float(image.data()[0, 0]) for image in 2 * images] == [2.0, 4.0, 6.0]
    assert [float(image.data()[0, 0]) for image in 6 / images] == [6.0, 3.0, 2.0]
    assert [float(image.data()[0, 0]) for image in 1 + images - images] == [1.0, 1.0, 1.0]
    with pytest.raises(ValueError, match="other has 1 items, expected 3"):
        images + FitsArray([_image(1)])


def test_lists_one_item_per_image(files: list[Path]) -> None:
    images = FitsArray.from_paths(files)
    table = images.value(0, 0)
    assert table.colnames == ["image", "x", "y", "value"]
    assert table["image"].tolist() == images.labels() and table["value"].tolist() == [1, 2, 3]
    assert table["x"].tolist() == [0, 0, 0] and table["y"].tolist() == [0, 0, 0]
    two = images.value([0, 7], 5)
    assert two["image"].tolist() == [label for label in images.labels() for _ in range(2)]
    assert two["x"].tolist() == [0, 7] * 3 and two["y"].tolist() == [5] * 6
    assert two["value"].tolist() == [1, 1, 2, 2, 3, 3]
    with pytest.raises(TypeError, match="integer pixel positions"):
        images.value(0.5, 0)
    assert [array.shape for array in images.data()] == [(6, 8)] * 3
    assert [header["FILTER"] for header in images.pure_header()] == ["V", "R", "V"]
    assert len(images.ccd()) == 3


def test_tables_are_stacked(files: list[Path]) -> None:
    images = FitsArray.from_paths(files)
    stats = images.imstat()
    assert stats["image"].tolist() == images.labels() and stats["mean"].tolist() == [1.0, 2.0, 3.0]
    header = images.header()
    assert header["image"].tolist() == images.labels() and header["FILTER"].tolist() == ["V", "R", "V"]


def test_header_stacks_mixed_types_and_missing_keys() -> None:
    images = FitsArray([_image(EXPTIME=30, FILTER="V"), _image(EXPTIME="30s")])
    table = images.header()
    assert table["EXPTIME"].tolist() == [30, "30s"]
    assert table["FILTER"].mask.tolist() == [False, True]


def test_history_table() -> None:
    images = FitsArray([_image(1), _image(2)]).crop(0, 0, 2, 2).bin(2)
    table = images.history()
    assert table.colnames == ["image", "history"] and len(table) == 4
    assert table["history"][1].startswith("bin(")
    assert len(FitsArray([_image(1)]).history()) == 0  # from_data_header with a header writes no entry...
    assert len(FitsArray([Fits.from_data_header(np.zeros((2, 2)))]).history()) == 1  # ...without one it does


def test_hselect_and_group_by(files: list[Path]) -> None:
    images = FitsArray.from_paths(files).append(_image(EXPTIME=5.0))
    table = images.hselect(["filter", "EXPTIME"])
    assert table.colnames == ["image", "FILTER", "EXPTIME"]
    assert table["FILTER"].mask.tolist() == [False, False, False, True]
    assert table["EXPTIME"].tolist() == [10.0, 20.0, 30.0, 5.0]
    groups = images.group_by("FILTER")
    assert [list(group["image"]) for group in groups.groups] == [
        [images[0].label, images[2].label], [images[1].label], [images[3].label]]
    assert images[list(groups.groups[0]["image"])].files() == [files[0].resolve(), files[2].resolve()]
    with pytest.raises(ValueError, match="keywords repeat: FILTER"):
        images.hselect(["FILTER", "filter"])
    with pytest.raises(ValueError, match="at least one keyword"):
        images.hselect([])


def test_group_by_keeps_types_apart() -> None:
    images = FitsArray([_image(EXPTIME=30), _image(EXPTIME="30"), _image(EXPTIME=30)])
    assert images.group_by("EXPTIME")["group"].tolist() == [0, 0, 1]


# ----- saving ----------------------------------------------------------------------


def test_save_keeps_file_names(files: list[Path], tmp_path: Path) -> None:
    images = FitsArray.from_paths(files).shift(1, 0).append(_image(7))
    saved = images.save(tmp_path / "out")
    names = [path.name for path in saved.files() if path is not None]
    assert names == ["frame1.fits", "frame2.fits", "frame3.fits", f"{images[3].label}.fits"]
    assert float(saved[3].data()[0, 0]) == 7.0
    with pytest.raises(ValueError, match="output file names repeat: frame1.fits"):
        FitsArray.from_paths([files[0], files[0]]).save(tmp_path / "twice")


# ----- combine -------------------------------------------------------------------------


def test_combine_and_presets(files: list[Path]) -> None:
    images = FitsArray.from_paths(files)
    plain = images.combine()
    expected = _calibration.combine([image.ccd() for image in images])
    np.testing.assert_array_equal(plain.data(), expected.data)
    assert plain.history()[-1].startswith("combine(images=") and "method='average'" in plain.history()[-1]
    zero = images.zero_combine()
    np.testing.assert_array_equal(zero.data(), _calibration.combine(
        [image.ccd() for image in images], **_calibration.PRESETS["zero"]).data)
    assert zero.history()[-1].startswith("zero_combine(")
    dark = images.dark_combine(reject="none")
    assert "reject='none'" in dark.history()[-1] and "scale='exposure'" in dark.history()[-1]
    flat = images.flat_combine(nkeep=2)
    assert "nkeep=2" in flat.history()[-1]
    with pytest.raises(TypeError, match="unknown combine option"):
        images.zero_combine(sigma=3)
    with pytest.raises(ValueError, match="nothing to combine"):
        FitsArray([]).combine()


# ----- detection, photometry, astrometry -------------------------------------------------


def test_photometry_order_and_files() -> None:
    images = FitsArray([Fits.from_data_header(_star()), Fits.from_data_header(_star(flux=1e5))])
    table = images.photometry(20.3, 18.7, apertures=4.0, annulus=8.0, dannulus=4.0)
    assert table["order"].tolist() == [1, 2]
    assert table["file"].tolist() == images.labels()
    assert table["flux"][1] > table["flux"][0]


def test_detection_tables_get_an_image_column() -> None:
    images = FitsArray([Fits.from_data_header(_star(shape=(80, 80))),
                        Fits.from_data_header(_star(x=50.0, y=40.0, shape=(80, 80)))])
    table = images.daofind(fwhm=3.0, threshold=5.0, sigma=1.0)
    assert table.colnames[0] == "image" and table["image"].tolist() == images.labels()


def test_positions_on_every_image(small_header: fits.Header) -> None:
    first = Fits.from_data_header(np.zeros((10, 10)), small_header)
    moved = first.shift(1, 0)
    images = FitsArray([first, moved])
    skys = images.pixels_to_skys([4.0], [4.0])
    assert skys["image"].tolist() == images.labels()
    pixels = images.skys_to_pixels(skys["sky"][0])
    assert pixels["x"].value.tolist() == pytest.approx([4.0, 5.0])


def test_background_and_timing_lists(small_header: fits.Header) -> None:
    small_header["DATE-OBS"] = "2026-01-01T00:00:00"
    small_header["EXPTIME"] = 10.0
    images = FitsArray([Fits.from_data_header(np.ones((32, 32)), small_header)] * 2)
    assert len(images.background(box_size=16)) == 2
    target = SkyCoord(130.0, 40.0, unit="deg")  # high in the sky at 00:00 UTC from (40 N, 30 E)
    values = images.timing(target=target, location=(40.0, 30.0, 100.0))
    assert len(values) == 2 and values[0].jd == values[1].jd
    written = images.set_timing(target=target, location=(40.0, 30.0, 100.0)).shift_time(30 * u.s)
    assert written[0].pure_header()[_timing.KEYS["jd"]] == values[0].jd
    assert _timing.KEYS["time"] in written.header().colnames


def test_show_writes_a_gif(tmp_path: Path, small_header: fits.Header) -> None:
    images = FitsArray([Fits.from_data_header(_star()), Fits.from_data_header(_star(x=10.0))])
    output = images.show(sources=[(20.3, 18.7)], output=tmp_path / "movie.gif", interval=100)
    assert output == tmp_path / "movie.gif" and output.stat().st_size > 0


def test_every_operation_reaches_the_images(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each FitsArray method calls the Fits method of the same name with the same arguments."""
    calls: list[tuple[str, tuple[object, ...], dict[str, object]]] = []

    def recorder(name: str):  # type: ignore[no-untyped-def]
        def method(self: Fits, *args: object, **kwargs: object) -> object:
            calls.append((name, args, kwargs))
            return self if name not in ("map_to_sky", "coordinate_picker") else QTable({"x": [1.0]})
        return method

    names = ("align", "zero_correction", "dark_correction", "flat_correction", "ccdproc", "cosmic_clean",
             "solve_field", "rotate", "map_to_sky", "coordinate_picker", "hedit")
    for name in names:
        monkeypatch.setattr(Fits, name, recorder(name))
    image = _image(1)
    images = FitsArray([image, _image(2)])
    images.align(image)
    images.zero_correction(image, True)
    images.dark_correction(image, None)
    images.flat_correction(image)
    images.ccdproc(flat=image)
    images.cosmic_clean(niter=2)
    images.solve_field("key", 30)
    images.rotate(90)
    images.hedit("OBJECT", "M42")
    assert images.map_to_sky()["image"].tolist() == images.labels()
    assert images.coordinate_picker(scale=False)["image"].tolist() == images.labels()
    assert [call[0] for call in calls][::2] == ["align", "zero_correction", "dark_correction", "flat_correction",
                                                "ccdproc", "cosmic_clean", "solve_field", "rotate", "hedit",
                                                "map_to_sky", "coordinate_picker"]
    assert calls[0][1][0] is image and calls[10][2]["niter"] == 2


# ----- Fits.hedit ----------------------------------------------------------------------


def test_hedit_sets_and_comments(small: Fits) -> None:
    edited = small.hedit("observer", "Ada", comments="who observed")
    assert edited.pure_header()["OBSERVER"] == "Ada"
    assert edited.pure_header().comments["OBSERVER"] == "who observed"
    assert "OBSERVER" not in small.pure_header()
    assert edited.history()[-1].startswith("hedit(keys='observer', values='Ada'")
    several = small.hedit(["A", "B"], [1, 2.5], ["first", "second"])
    assert (several.pure_header()["A"], several.pure_header()["B"]) == (1, 2.5)
    same = small.hedit(["C", "D"], 0)
    assert same.pure_header()["C"] == same.pure_header()["D"] == 0


def test_hedit_delete_and_copy(small: Fits, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="myraflib._header"):
        deleted = small.hedit(["OBJECT", "NOTHERE"], delete=True)
    assert "OBJECT" not in deleted.pure_header()
    assert "NOTHERE is not in the header" in caplog.text
    copied = small.hedit("TARGET", "OBJECT", value_is_key=True)
    assert copied.pure_header()["TARGET"] == "test"
    with pytest.raises(HeaderKeyError, match="MISSING is not in the header"):
        small.hedit("TARGET", "MISSING", value_is_key=True)


def test_hedit_refusals(small: Fits) -> None:
    with pytest.raises(ValueError, match="written by save"):
        small.hedit("NAXIS1", 4)
    with pytest.raises(ValueError, match="cannot be empty"):
        small.hedit(" ", 4)
    with pytest.raises(ValueError, match="give values"):
        small.hedit("A")
    with pytest.raises(ValueError, match="values has 3 items, expected 2"):
        small.hedit(["A", "B"], [1, 2, 3])
    with pytest.raises(ValueError, match="comments has 1 items, expected 2"):
        small.hedit(["A", "B"], [1, 2], ["one"])
    with pytest.raises(ValueError, match="at least one keyword"):
        small.hedit([], 1)


def test_hedit_rebuilds_wcs_and_unit(small: Fits) -> None:
    moved = small.hedit("CRVAL1", 11.0)
    assert moved.pixels_to_skys([4.0], [4.0])["sky"][0].ra.deg == pytest.approx(11.0)
    assert small.pixels_to_skys([4.0], [4.0])["sky"][0].ra.deg == pytest.approx(10.0)
    assert moved.pure_header()["CRVAL1"] == 11.0
    unsolved = small.hedit(["CTYPE1", "CTYPE2"], delete=True)
    assert unsolved.ccd().wcs is None
    electrons = small.hedit("BUNIT", "electron")
    assert electrons.ccd().unit == u.electron
    np.testing.assert_array_equal(electrons.data(), small.data())


def test_checker_length_unique_and_keywords() -> None:
    Checker.length("x", [1, 2], 2)
    with pytest.raises(ValueError, match="x has 1 items, expected 2"):
        Checker.length("x", [1], 2)
    Checker.unique("names", ["a", "b"])
    with pytest.raises(ValueError, match="names repeat: a, b"):
        Checker.unique("names", ["b", "a", "b", "a", "c"])
    Checker.editable_keyword("OBJECT", ("NAXIS",))
    with pytest.raises(ValueError, match="written by save"):
        Checker.editable_keyword("naxis", ("NAXIS",))
