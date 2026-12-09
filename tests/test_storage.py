"""Reading and writing images (_storage)."""

import bz2
from pathlib import Path

import numpy as np
import pytest
from astropy import units as u
from astropy.io import fits
from astropy.nddata import CCDData, InverseVariance, StdDevUncertainty, VarianceUncertainty
from astropy.wcs import WCS

from myraflib import _storage
from myraflib.errors import FileFormatError, OverwriteError
from myraflib.fits import Fits


def test_load_keeps_type_unit_and_header(small_file: Path) -> None:
    ccd = _storage.load(small_file)
    assert ccd.data.dtype == np.int16
    assert ccd.unit == u.adu
    assert ccd.meta["OBJECT"] == "test"
    assert ccd.wcs is not None
    assert "BITPIX" not in ccd.meta and "NAXIS1" not in ccd.meta


def test_load_uses_bunit(tmp_path: Path) -> None:
    path = tmp_path / "e.fits"
    fits.PrimaryHDU(np.zeros((3, 3)), fits.Header({"BUNIT": "electron"})).writeto(path)
    assert _storage.load(path).unit == u.electron


def test_load_unreadable_bunit_falls_back_to_adu(tmp_path: Path) -> None:
    path = tmp_path / "e.fits"
    fits.PrimaryHDU(np.zeros((3, 3)), fits.Header({"BUNIT": "not a unit"})).writeto(path)
    assert _storage.load(path).unit == u.adu


def test_load_uint16_via_bzero(tmp_path: Path) -> None:
    path = tmp_path / "u16.fits"
    fits.PrimaryHDU(np.array([[0, 65535]], dtype=np.uint16)).writeto(path)
    ccd = _storage.load(path)
    assert ccd.data.dtype == np.uint16
    assert ccd.data.max() == 65535
    assert "BZERO" not in ccd.meta


@pytest.mark.parametrize("suffix", [".fits.gz", ".fit"])
def test_load_gzip_and_fit(tmp_path: Path, small_file: Path, suffix: str) -> None:
    path = tmp_path / f"x{suffix}"
    fits.open(small_file).writeto(path)
    assert np.array_equal(_storage.load(path).data, _storage.load(small_file).data)


def test_load_bzip2(tmp_path: Path, small_file: Path) -> None:
    path = tmp_path / "x.fits.bz2"
    path.write_bytes(bz2.compress(small_file.read_bytes()))
    assert np.array_equal(_storage.load(path).data, _storage.load(small_file).data)


def test_load_fpack(tmp_path: Path) -> None:
    path = tmp_path / "x.fits.fz"
    data = np.arange(64, dtype=np.int32).reshape(8, 8)
    fits.HDUList([fits.PrimaryHDU(), fits.CompImageHDU(data, compression_type="RICE_1")]).writeto(path)
    assert np.array_equal(_storage.load(path).data, data)


def test_load_multi_extension_first_image_or_chosen(tmp_path: Path) -> None:
    path = tmp_path / "mef.fits"
    first, second = np.zeros((2, 2)), np.ones((2, 2))
    fits.HDUList([fits.PrimaryHDU(), fits.ImageHDU(first, name="A"), fits.ImageHDU(second, name="B")]).writeto(path)
    assert np.array_equal(_storage.load(path).data, first)
    assert np.array_equal(_storage.load(path, hdu="B").data, second)
    assert np.array_equal(_storage.load(path, hdu=2).data, second)
    with pytest.raises(FileFormatError):
        _storage.load(path, hdu="C")


def test_load_without_image_data(tmp_path: Path) -> None:
    path = tmp_path / "empty.fits"
    fits.PrimaryHDU().writeto(path)
    with pytest.raises(FileFormatError):
        _storage.load(path)


def test_load_not_a_fits_file(tmp_path: Path) -> None:
    path = tmp_path / "text.fits"
    path.write_text("hello")
    with pytest.raises(FileFormatError):
        _storage.load(path)


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([0, 255], np.uint8),
        ([-1, 100], np.int16),
        ([0, 65535], np.uint16),
        ([-1, 70000], np.int32),
        ([0, 4_000_000_000], np.uint32),
        ([-1, 4_000_000_000], np.int64),
        ([1.0, 2.0], np.uint8),
        ([1.5, 2.0], np.float32),
        ([np.nan, 1.0], np.float32),
    ],
)
def test_smallest_dtype(values: list[float], expected: type) -> None:
    assert _storage.smallest_dtype(np.array(values)) == np.dtype(expected)


def test_smallest_dtype_special_cases() -> None:
    assert _storage.smallest_dtype(np.array([True, False])) == np.uint8
    assert _storage.smallest_dtype(np.array([], dtype=np.float64)) == np.float32
    assert _storage.smallest_dtype(np.array([], dtype=np.int16)) == np.int16
    assert _storage.smallest_dtype(np.array([2.0**70])) == np.float64


def test_save_refuses_overwrite(tmp_path: Path, small_file: Path) -> None:
    ccd = _storage.load(small_file)
    with pytest.raises(OverwriteError):
        _storage.save(ccd, small_file)
    _storage.save(ccd, small_file, overwrite=True)


def test_save_dtype_override(tmp_path: Path, small_file: Path) -> None:
    path = tmp_path / "f64.fits"
    _storage.save(_storage.load(small_file), path, dtype=np.float64)
    assert fits.getdata(path).dtype == np.dtype(">f8")


@pytest.mark.parametrize("kind", [StdDevUncertainty, VarianceUncertainty, InverseVariance])
def test_mask_and_uncertainty_round_trip(tmp_path: Path, kind: type) -> None:
    data = np.arange(9, dtype=np.float32).reshape(3, 3) + 0.5
    mask = data > 5
    ccd = CCDData(data, unit="adu", mask=mask, uncertainty=kind(np.full((3, 3), 2.0)))
    path = tmp_path / "mu.fits"
    _storage.save(ccd, path)
    back = _storage.load(path)
    assert np.array_equal(back.mask, mask)
    assert isinstance(back.uncertainty, kind)
    assert np.allclose(back.uncertainty.array, 2.0)
    assert back.uncertainty.array.dtype == np.dtype(">f4")


def test_save_without_mask_or_uncertainty_writes_one_hdu(tmp_path: Path, small_file: Path) -> None:
    path = tmp_path / "plain.fits"
    _storage.save(_storage.load(small_file), path)
    assert len(fits.open(path)) == 1


def test_full_header_keeps_unchanged_wcs_as_written(small_file: Path) -> None:
    ccd = _storage.load(small_file)
    header = _storage.full_header(ccd)
    assert header["CD1_1"] == -1e-4
    assert "PC1_1" not in header
    assert header["BUNIT"] == "adu"


def test_full_header_rewrites_changed_wcs_and_drops_old_keywords(small_file: Path) -> None:
    ccd = _storage.load(small_file)
    ccd.meta["AMDX1"] = 1.0  # a stale DSS plate keyword
    ccd.wcs.wcs.crpix = [6.0, 7.0]
    header = _storage.full_header(ccd)
    assert "CD1_1" not in header and "AMDX1" not in header
    assert WCS(header).wcs.crpix.tolist() == [6.0, 7.0]


def test_full_header_without_meta() -> None:
    header = _storage.full_header(CCDData(np.zeros((2, 2)), unit="adu"))
    assert header["BUNIT"] == "adu"


def test_sample_wcs_survives_save_and_reload(tmp_path: Path, sample: Fits) -> None:
    saved = sample.save(tmp_path / "s.fits")
    xs, ys = [0, 100, 445, 890], [0, 50, 446, 892]
    before = WCS(sample.pure_header()).pixel_to_world_values(xs, ys)
    after = WCS(saved.pure_header()).pixel_to_world_values(xs, ys)
    assert np.allclose(before, after, rtol=0, atol=1e-12)


def test_broken_wcs_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "bad_wcs.fits"
    header = fits.Header({"AMDX1": 1.0})  # a lone DSS plate keyword: wcslib finds the matrix singular
    fits.PrimaryHDU(np.zeros((3, 3)), header).writeto(path)
    assert _storage.load(path).wcs is None
