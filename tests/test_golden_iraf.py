"""Geometry compared with saved IRAF outputs (see ``golden/README.md`` for the version and commands)."""

from pathlib import Path

import numpy as np
import numpy.typing as npt
import pytest

from myraflib.fits import Fits

GOLDEN = Path(__file__).parent / "golden" / "iraf"
RTOL = 1e-6  # float32 precision

Array = npt.NDArray[np.float32]


def _golden(name: str) -> Array:
    return np.load(GOLDEN / f"{name}.npy")


@pytest.fixture
def image() -> Fits:
    return Fits.from_data_header(_golden("input"))


@pytest.mark.parametrize("match_iraf", [True, False])
def test_reflect_whole_shift(image: Fits, match_iraf: bool) -> None:
    """A whole-pixel shift only copies pixels, so this checks the boundary alone."""
    out = image.shift(5, -4, boundary="reflect", match_iraf=match_iraf).data()
    assert np.array_equal(out, _golden("imshift_whole"))


@pytest.mark.parametrize("interpolant", ["linear", "poly3", "poly5", "spline3", "drizzle"])
def test_reflect_shift(image: Fits, interpolant: str) -> None:
    out = image.shift(4.25, -3.5, interpolant=interpolant, boundary="reflect", match_iraf=True).data()
    np.testing.assert_allclose(out, _golden(f"imshift_{interpolant}"), rtol=RTOL)


@pytest.mark.parametrize("interpolant", [
    "nearest", "linear", "poly3", "poly5", "spline3", "sinc", "lsinc", "drizzle",
])
def test_reflect_rotate(image: Fits, interpolant: str) -> None:
    out = image.rotate(30, interpolant=interpolant, boundary="reflect", match_iraf=True).data()
    np.testing.assert_allclose(out, _golden(f"rotate_{interpolant}"), rtol=RTOL)


def test_reflect_fast_path(image: Fits) -> None:
    """The scipy path uses the same boundary; it only rounds positions differently (float64)."""
    out = image.shift(4.25, -3.5, boundary="reflect").data()
    np.testing.assert_allclose(out, _golden("imshift_linear"), rtol=RTOL)


@pytest.mark.parametrize("method", ["average", "sum"])
def test_bin_with_partial_edge_blocks(image: Fits, method: str) -> None:
    out = image.bin((4, 3), method=method).data()
    expected = _golden(f"blkavg_{method}")
    assert out.shape == expected.shape == (23, 21)  # 67 / 3 and 83 / 4, rounded up
    np.testing.assert_allclose(out, expected, rtol=RTOL)
