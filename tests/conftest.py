"""Shared fixtures."""

import warnings
from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits
from astropy.wcs import FITSFixedWarning

from myraflib.fits import Fits


@pytest.fixture(autouse=True)
def _quiet_wcs_warnings() -> None:
    warnings.simplefilter("ignore", FITSFixedWarning)


@pytest.fixture(autouse=True)
def config_folder(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Keep every test away from the user's real settings: config uses a fresh empty folder."""
    folder = tmp_path_factory.mktemp("config") / "MYRaf"
    monkeypatch.setattr("myraflib.config._default_folder", lambda: folder)
    return folder


@pytest.fixture
def sample() -> Fits:
    return Fits.sample()


@pytest.fixture
def small_header() -> fits.Header:
    """A small header with a plain TAN WCS."""
    header = fits.Header()
    header["CTYPE1"], header["CTYPE2"] = "RA---TAN", "DEC--TAN"
    header["CRPIX1"], header["CRPIX2"] = 5.0, 5.0
    header["CRVAL1"], header["CRVAL2"] = 10.0, 20.0
    header["CD1_1"], header["CD1_2"], header["CD2_1"], header["CD2_2"] = -1e-4, 0.0, 0.0, 1e-4
    header["OBJECT"] = "test"
    return header


@pytest.fixture
def small(small_header: fits.Header) -> Fits:
    data = np.arange(100, dtype=np.uint16).reshape(10, 10)
    return Fits.from_data_header(data, small_header)


@pytest.fixture
def small_file(tmp_path: Path, small_header: fits.Header) -> Path:
    path = tmp_path / "small.fits"
    fits.PrimaryHDU(np.arange(100, dtype=np.int16).reshape(10, 10), small_header).writeto(path)
    return path
