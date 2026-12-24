"""The Fits skeleton: constructors, reading, saving and labels."""

from pathlib import Path

import cv2
import numpy as np
import pytest
from astropy.io import fits
from astropy.nddata import CCDData
from astropy.table import QTable, vstack

import myraflib
from myraflib.errors import FileFormatError
from myraflib.fits import Fits


def test_fits_is_exported_lazily() -> None:
    assert myraflib.Fits is Fits
    with pytest.raises(AttributeError):
        _ = myraflib.NoSuchThing  # type: ignore[attr-defined]


def test_needs_path_or_data() -> None:
    with pytest.raises(ValueError):
        Fits()


def test_from_path_is_lazy(small_file: Path) -> None:
    image = Fits.from_path(small_file)
    assert image._ccd is None
    assert image.path == small_file.resolve()
    assert image.label == str(small_file.resolve())
    image.data()
    assert image._ccd is not None


def test_from_path_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Fits.from_path(tmp_path / "nope.fits")


def test_from_path_with_hdu(tmp_path: Path) -> None:
    path = tmp_path / "mef.fits"
    fits.HDUList([fits.PrimaryHDU(np.zeros((2, 2))), fits.ImageHDU(np.ones((2, 2)), name="B")]).writeto(path)
    assert Fits.from_path(path, hdu="B").data().sum() == 4


def test_memory_labels_are_unique_and_fixed(small: Fits) -> None:
    other = Fits.from_data_header(np.zeros((2, 2)))
    assert small.label.startswith("memory_") and other.label.startswith("memory_")
    assert small.label != other.label
    assert small.path is None
    assert repr(small) == f"Fits({small.label!r})"


def test_from_data_header_generates_header_with_history() -> None:
    image = Fits.from_data_header(np.ones((3, 4), dtype=np.float32))
    assert image.data().shape == (3, 4)
    assert image.history() == [image.history()[0]]
    assert image.history()[0].startswith("from_data_header(data=array(shape=(3, 4), dtype='float32'), header=None)")


def test_from_data_header_keeps_given_header(small: Fits) -> None:
    assert small.pure_header()["OBJECT"] == "test"
    assert small.history() == []


def test_from_data_header_needs_2d() -> None:
    with pytest.raises(FileFormatError):
        Fits.from_data_header(np.zeros(5))


def test_from_image_grey_and_colour(tmp_path: Path) -> None:
    grey = tmp_path / "grey.png"
    colour = tmp_path / "colour.png"
    rgba = tmp_path / "rgba.png"
    cv2.imwrite(str(grey), np.full((4, 5), 7, np.uint8))
    cv2.imwrite(str(colour), np.full((4, 5, 3), 9, np.uint8))
    cv2.imwrite(str(rgba), np.full((4, 5, 4), 9, np.uint8))
    assert Fits.from_image(grey).data().shape == (4, 5)
    assert Fits.from_image(colour).data()[0, 0] == 9
    assert Fits.from_image(rgba).data().shape == (4, 5)
    assert Fits.from_image(grey).history()[0].startswith("from_image(path=")


def test_from_image_errors(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Fits.from_image(tmp_path / "nope.png")
    bad = tmp_path / "bad.png"
    bad.write_text("not a picture")
    with pytest.raises(FileFormatError):
        Fits.from_image(bad)


def test_sample(sample: Fits) -> None:
    assert sample.data().shape == (893, 891)
    assert sample.data().dtype.kind == "i"
    assert sample.ccd().wcs is not None


def test_data_is_read_only(sample: Fits) -> None:
    with pytest.raises(ValueError):
        sample.data()[0, 0] = 1


def test_ccd_returns_a_copy(sample: Fits) -> None:
    copy = sample.ccd()
    assert isinstance(copy, CCDData)
    copy.data[0, 0] = -5
    assert sample.data()[0, 0] != -5


def test_header_table(small: Fits) -> None:
    result = small + 1
    table = result.header()
    assert isinstance(table, QTable) and table.colnames == ["image", "key", "value", "comment"]
    assert set(table["image"]) == {result.label}
    found = {row["key"]: row["value"] for row in table}
    assert found["OBJECT"] == "test" and found["CRVAL1"] == 10.0
    assert "HISTORY" not in found and "COMMENT" not in found  # history() gives those


def test_header_keeps_comments() -> None:
    image = Fits.from_data_header(np.zeros((2, 2)), fits.Header([("EXPTIME", 30, "seconds"), ("FILTER", "V")]))
    table = image.header()
    rows = {row["key"]: (row["value"], row["comment"]) for row in table}
    assert rows["EXPTIME"] == (30, "seconds") and rows["FILTER"] == ("V", "")


def test_hselect(small: Fits) -> None:
    table = small.hselect(["object", "CRVAL2", "MISSING"])
    assert table.colnames == ["image", "key", "value", "comment"]
    assert table["key"].tolist() == ["OBJECT", "CRVAL2", "MISSING"]  # upper case, in the order given
    assert table["value"].mask.tolist() == [False, False, True] and table["comment"].mask.tolist()[2]
    assert table["value"][0] == "test" and table["value"][1] == 20.0
    assert small.hselect("OBJECT")["value"].tolist() == ["test"]
    present = table[~table["value"].mask]
    assert present["key"].tolist() == ["OBJECT", "CRVAL2"]
    with pytest.raises(ValueError, match="keywords repeat: OBJECT"):
        small.hselect(["OBJECT", "object"])
    with pytest.raises(ValueError, match="at least one keyword"):
        small.hselect([])


def test_header_tables_stack_with_mixed_types() -> None:
    first = Fits.from_data_header(np.zeros((2, 2)), fits.Header({"EXPTIME": 30, "FLAG": True}))
    second = Fits.from_data_header(np.zeros((2, 2)), fits.Header({"EXPTIME": "30s"}))
    table = vstack([first.hselect(["EXPTIME", "FLAG"]), second.hselect(["EXPTIME", "FLAG"])])
    assert table["value"].tolist()[0] == 30 and table["value"][1] is True and table["value"][2] == "30s"
    assert table["value"].mask.tolist() == [False, False, False, True]


def test_header_tables_convert_to_pandas() -> None:
    pytest.importorskip("pandas")  # optional: pandas is not a dependency
    first = Fits.from_data_header(np.zeros((2, 2)), fits.Header({"EXPTIME": 30}))
    second = Fits.from_data_header(np.zeros((2, 2)), fits.Header({"EXPTIME": "30s"}))
    table = vstack([first.hselect("EXPTIME"), second.hselect("EXPTIME")])
    assert table.to_pandas()["value"].tolist() == [30, "30s"]


def test_history_all_cards(small_header: fits.Header) -> None:
    small_header.add_history("written by another program")
    image = Fits.from_data_header(np.zeros((2, 2)), small_header) * 2
    assert image.history() == [image.history()[0]]
    assert image.history(myraf_only=False)[0] == "written by another program"


def test_value(small: Fits) -> None:
    assert small.value(3, 2) == 23
    assert small.value([0, 9], [0, 9]).tolist() == [0, 99]
    with pytest.raises(IndexError):
        small.value(10, 0)
    with pytest.raises(TypeError):
        small.value(1.5, 0)


def test_imstat(small: Fits) -> None:
    stats = small.imstat()
    row = stats[0]
    assert isinstance(stats, QTable) and stats.colnames == ["image", "npix", "mean", "stddev", "min", "max"]
    assert row["image"] == small.label
    assert row["npix"] == 100 and row["min"] == 0 and row["max"] == 99
    assert row["mean"] == pytest.approx(49.5)
    assert row["stddev"] == pytest.approx(np.std(np.arange(100), ddof=1))


def test_imstat_leaves_out_masked_pixels() -> None:
    ccd_data = np.array([[1.0, 2.0], [3.0, 100.0]])
    image = Fits.from_data_header(ccd_data)
    image._loaded().mask = ccd_data > 50
    assert image.imstat()[0]["max"] == 3.0


def test_imstat_of_fully_masked_image() -> None:
    image = Fits.from_data_header(np.ones((2, 2)))
    image._loaded().mask = np.ones((2, 2), bool)
    row = image.imstat()[0]
    assert row["npix"] == 0 and np.isnan(row["mean"]) and np.isnan(row["stddev"])


def test_save_returns_lazy_fits_at_path(tmp_path: Path, small: Fits) -> None:
    saved = small.save(tmp_path / "out" / "s.fits")
    assert saved.path == (tmp_path / "out" / "s.fits").resolve()
    assert saved.label == str(saved.path)
    assert saved._ccd is None
    assert np.array_equal(saved.data(), small.data())
    assert saved.data().dtype == np.uint8  # 0..99 fits in 8 bits


def test_save_keeps_fractions(tmp_path: Path, small: Fits) -> None:
    saved = (small / 3).save(tmp_path / "third.fits")
    assert saved.data().dtype.kind == "f"
    assert saved.data()[0, 1] == pytest.approx(1 / 3, rel=1e-6)
    assert saved.history()[0].startswith("imarith(other=3, operator='/', reverse=False)")


def test_an_image_does_not_follow_the_array_and_header_it_was_made_from() -> None:
    array, header = np.zeros((3, 3)), fits.Header({"EXPTIME": 1.0})
    images = []
    for number in range(3):  # one array and one header, filled again and again
        array[:] = header["EXPTIME"] = number
        images.append(Fits.from_data_header(array, header))
    assert [image.data()[0, 0] for image in images] == [0, 1, 2]
    assert [image.pure_header()["EXPTIME"] for image in images] == [0, 1, 2]
