"""IRAF interpolants (_interp): properties that hold before the IRAF reference set exists."""

import numpy as np
import numpy.typing as npt
import pytest

from myraflib import _interp

Array = npt.NDArray[np.float64]

ALL = ("nearest", "linear", "poly3", "poly5", "spline3", "sinc", "lsinc", "drizzle")


def _grid(rows: int = 24, cols: int = 30) -> tuple[Array, Array]:
    """1-based pixel coordinates (x = column, y = row) of a block."""
    y, x = np.mgrid[1:rows + 1, 1:cols + 1].astype(np.float64)
    return x, y


def _random_block(rows: int = 24, cols: int = 30) -> npt.NDArray[np.float32]:
    return np.random.default_rng(3).uniform(100, 1000, size=(rows, cols)).astype(np.float32)


def _corners(x: Array, y: Array, half: float = 0.5) -> tuple[Array, Array]:
    """The four corners (counter-clockwise) of squares of side ``2 half`` centred at ``(x, y)``."""
    xs = np.stack([x - half, x + half, x + half, x - half], axis=-1)
    ys = np.stack([y - half, y - half, y + half, y + half], axis=-1)
    return xs.reshape(-1, 4), ys.reshape(-1, 4)


def _at(surface: _interp.Surface, x: Array, y: Array) -> npt.NDArray[np.float32]:
    if surface.interpolant == "drizzle":
        cx, cy = _corners(x, y)
        return _interp.evaluate(surface, cx, cy).reshape(x.shape)
    return _interp.evaluate(surface, x, y)


def _lsinc(block: npt.ArrayLike) -> _interp.Surface:
    return _interp.fit(block, "lsinc")


# ----- fitting ------------------------------------------------------------------------


@pytest.mark.parametrize("interpolant", ALL)
def test_pixel_centres_return_the_data(interpolant: str) -> None:
    block = _random_block()
    surface = _interp.fit(block, interpolant)
    x, y = _grid()
    inner = (slice(3, -3), slice(3, -3))
    values = _at(surface, x[inner], y[inner])
    assert values.dtype == np.float32
    if interpolant == "spline3":  # interpolating spline: equal to float32 rounding
        assert np.allclose(values, block[inner], rtol=2e-6)
    else:
        assert np.array_equal(values, block[inner])


def test_coefficient_layout() -> None:
    block = _random_block(6, 8)
    for interpolant, first, extra in (("nearest", 0, 0), ("linear", 0, 1), ("drizzle", 0, 1), ("poly3", 1, 3),
                                      ("poly5", 2, 5), ("spline3", 1, 3), ("sinc", 0, 0), ("lsinc", 0, 0)):
        surface = _interp.fit(block, interpolant)
        assert surface.coeff.shape == (6 + extra, 8 + extra)
        assert surface.first == first and surface.data_shape == (6, 8)
        assert surface.first_point == first * (8 + extra) + first
        if interpolant != "spline3":
            assert np.array_equal(surface.coeff[first:first + 6, first:first + 8], block)


def test_boundary_projection() -> None:
    block = _random_block(6, 8)
    linear = _interp.fit(block, "linear").coeff
    assert np.array_equal(linear[:6, 8], 2 * block[:, 7] - block[:, 6])
    assert np.array_equal(linear[6], 2 * linear[5] - linear[4])
    poly3 = _interp.fit(block, "poly3").coeff
    assert np.array_equal(poly3[1:7, 0], 2 * block[:, 0] - block[:, 1])
    assert np.array_equal(poly3[1:7, 10], 2 * block[:, 7] - block[:, 5])
    assert np.array_equal(poly3[8], 2 * poly3[6] - poly3[4])
    poly5 = _interp.fit(block, "poly5").coeff
    assert np.array_equal(poly5[2:8, 0], 2 * block[:, 0] - block[:, 2])
    assert np.array_equal(poly5[2:8, 12], 2 * block[:, 7] - block[:, 4])
    assert np.array_equal(poly5[10], 2 * poly5[7] - poly5[4])


def test_fit_errors() -> None:
    with pytest.raises(ValueError, match="interpolant="):
        _interp.fit(np.zeros((5, 5)), "cubic")
    with pytest.raises(ValueError, match="2-D"):
        _interp.fit(np.zeros(5), "linear")
    with pytest.raises(ValueError, match="at least 6 x 6"):
        _interp.fit(np.zeros((5, 9)), "poly5")
    with pytest.raises(ValueError, match="shift="):
        _interp.fit(np.zeros((5, 5)), "lsinc", nincr=1)


# ----- reproducing polynomials ----------------------------------------------------------


@pytest.mark.parametrize(("interpolant", "degree"), [
    ("linear", 1), ("poly3", 3), ("poly5", 5), ("spline3", 1), ("sinc", 0), ("lsinc", 0), ("drizzle", 0),
])
def test_polynomials_are_reproduced(interpolant: str, degree: int) -> None:
    """Each interpolant reproduces polynomials of its degree (in x and in y) between pixels."""
    def surface_function(x: Array, y: Array) -> Array:
        u, v = (x - 15) / 10, (y - 12) / 10
        return 500 + sum(30 / (p + 1) * (u ** p - 0.5 * v ** p) for p in range(1, degree + 1)) + 0 * x

    x, y = _grid()
    surface = _interp.fit(surface_function(x, y), interpolant)
    rng = np.random.default_rng(5)
    px, py = rng.uniform(8, 22, 200), rng.uniform(8, 16, 200)
    expected = surface_function(px, py)
    # float32 throughout: agreement to a few float32 roundings (kernel sums of up to 31 x 31 terms).
    assert np.allclose(_at(surface, px, py), expected, rtol=1e-5, atol=0)


def test_nearest_rounds_half_up() -> None:
    surface = _interp.fit(_random_block(), "nearest")
    block = surface.coeff
    assert _interp.evaluate(surface, [2.49, 2.5], [3.0, 3.0]).tolist() == [block[2, 1], block[2, 2]]


def test_sinc_follows_a_band_limited_signal() -> None:
    x, y = _grid(80, 80)
    signal = np.cos(2 * np.pi * 0.08 * x) * np.cos(2 * np.pi * 0.05 * y)
    surface = _interp.fit(signal, "sinc")
    px, py = np.random.default_rng(7).uniform(25, 55, (2, 300))
    expected = np.cos(2 * np.pi * 0.08 * px) * np.cos(2 * np.pi * 0.05 * py)
    assert np.allclose(_interp.evaluate(surface, px, py), expected, rtol=0, atol=2e-3)


def test_one_entry_lsinc_table_equals_sinc() -> None:
    block = _random_block(40, 40)
    dx, dy = 0.3, -0.45
    lsinc = _interp.fit(block, "lsinc", nincr=1, shift=(dx, dy))
    sinc = _interp.fit(block, "sinc")
    x, y = _grid(40, 40)
    px, py = x[15:25, 15:25] + dx, y[15:25, 15:25] + dy
    # Same weights, normalised in a different order: equal to float32 rounding of the data scale.
    scale = float(np.abs(block).max())
    assert np.allclose(_interp.evaluate(lsinc, px, py), _interp.evaluate(sinc, px, py), rtol=0, atol=1e-5 * scale)
    # The opposite offset gives different values, so the sign convention is checked too.
    opposite = _interp.fit(block, "lsinc", nincr=1, shift=(-dx, -dy))
    assert not np.allclose(_interp.evaluate(opposite, px, py), _interp.evaluate(sinc, px, py), rtol=1e-2)


def test_sinc_outside_the_block_is_zero() -> None:
    surface = _interp.fit(_random_block(), "sinc")
    assert _interp.evaluate(surface, [0.2, 40.0, 5.0], [5.0, 5.0, -1.0]).tolist() == [0.0, 0.0, 0.0]
    lsinc = _lsinc(_random_block())
    assert _interp.evaluate(lsinc, [0.2], [5.0]).tolist() == [0.0]


def test_sinctable_rows_are_normalised() -> None:
    table = _interp._sinctable(31, 21, None)
    assert table.shape == (21, 31)
    assert np.allclose(table.sum(axis=1), 1, atol=1e-6)
    assert table[10].tolist() == [0.0] * 15 + [1.0] + [0.0] * 15  # zero offset: the pixel itself


# ----- drizzle ---------------------------------------------------------------------------


def test_drizzle_area_weighted_average() -> None:
    block = _random_block()
    surface = _interp.fit(block, "drizzle")
    cx, cy = _corners(np.array([2.3]), np.array([2.0]))  # covers 0.7 of column 2 and 0.3 of column 3
    expected = 0.7 * block[1, 1] + 0.3 * block[1, 2]
    assert np.isclose(_interp.evaluate(surface, cx, cy)[0], expected, rtol=1e-6)
    # Orientation of the corners does not matter.
    assert np.isclose(_interp.evaluate(surface, cx[:, ::-1], cy[:, ::-1])[0], expected, rtol=1e-6)


def test_drizzle_pixfrac_and_bad_value() -> None:
    flat = np.full((10, 10), 42.0)
    small = _interp.fit(flat, "drizzle", pixfrac=(0.5, 0.5))
    assert small.pixfrac == (0.5, 0.5)
    assert _interp.fit(flat, "drizzle", pixfrac=(0.0, 3.0)).pixfrac == (0.001, 1.0)
    cx, cy = _corners(np.array([4.3, 6.0]), np.array([5.2, 6.0]))
    assert np.allclose(_interp.evaluate(small, cx, cy), 42.0)
    # A tiny output pixel between shrunken input pixels overlaps nothing: the bad value.
    tiny_x, tiny_y = _corners(np.array([4.5]), np.array([4.5]), half=0.01)
    bad = _interp.fit(flat, "drizzle", pixfrac=(0.5, 0.5), badval=-1.0)
    assert _interp.evaluate(bad, tiny_x, tiny_y).tolist() == [-1.0]


def test_drizzle_needs_corners() -> None:
    surface = _interp.fit(_random_block(), "drizzle")
    with pytest.raises(ValueError, match="four corners"):
        _interp.evaluate(surface, [3.0], [3.0])


# ----- evaluation ------------------------------------------------------------------------


def test_positions_outside_the_block_are_refused() -> None:
    surface = _interp.fit(_random_block(), "poly5")
    with pytest.raises(ValueError, match="wider margin"):
        _interp.evaluate(surface, [1.0], [-10.0])
    with pytest.raises(ValueError, match="same shape"):
        _interp.evaluate(surface, [1.0, 2.0], [1.0])


def test_chunks_give_the_same_result(monkeypatch: pytest.MonkeyPatch) -> None:
    surface = _interp.fit(_random_block(), "poly3")
    px, py = np.random.default_rng(9).uniform(4, 20, (2, 50))
    whole = _interp.evaluate(surface, px, py)
    monkeypatch.setattr(_interp, "_CHUNK", 7)
    assert np.array_equal(_interp.evaluate(surface, px, py), whole)


def test_evaluate_keeps_the_shape() -> None:
    surface = _interp.fit(_random_block(), "linear")
    x, y = _grid()
    assert _interp.evaluate(surface, x[2:5, 2:6] + 0.25, y[2:5, 2:6]).shape == (3, 4)


def test_nint_rounds_half_away_from_zero() -> None:
    values = np.array([-2.5, -1.5, -0.4, 0.5, 1.5, 2.49], dtype=np.float32)
    assert _interp._nint(values).tolist() == [-3, -2, 0, 1, 2, 2]
    assert _interp._int(np.array([-1.7, 1.7], dtype=np.float32)).tolist() == [-1, 1]
