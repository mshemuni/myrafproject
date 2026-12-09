"""Arithmetic, history entries and the utils helpers."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest import mock

import numpy as np
import pandas as pd
import pytest
from astropy import units as u
from astropy.io import fits
from astropy.table import QTable
from astropy.nddata import CCDData, StdDevUncertainty, VarianceUncertainty

from myraflib import _arith, _geometry, _header
from myraflib.errors import (
    ApiKeyError, DisplayError, NotSolvedError, OperatorError, OverCorrectionError, ShapeMismatchError,
    UnitMismatchError,
)
from myraflib.fits import Fits
from myraflib.utils import FAST_INTERPOLANTS, Checker, Fixer

# ----- arithmetic ----------------------------------------------------------


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        (lambda a: a + 2, lambda d: d + 2),
        (lambda a: 2 + a, lambda d: 2 + d),
        (lambda a: a - 2, lambda d: d - 2),
        (lambda a: 2 - a, lambda d: 2 - d),
        (lambda a: a * 2, lambda d: d * 2),
        (lambda a: 2 * a, lambda d: 2 * d),
        (lambda a: a / 2, lambda d: d / 2),
        (lambda a: 2 / (a + 1), lambda d: 2 / (d + 1)),
        (lambda a: a ** 2, lambda d: d ** 2),
    ],
)
def test_operators_with_numbers(small: Fits, result, expected) -> None:  # type: ignore[no-untyped-def]
    data = small.data().astype(np.float64)
    out = result(small)
    assert out.data().dtype == np.float32
    assert np.allclose(out.data(), expected(data))


def test_operators_with_images_and_arrays(small: Fits) -> None:
    data = small.data().astype(np.float32)
    assert np.allclose((small + small).data(), 2 * data)
    assert np.allclose((small - small).data(), 0)
    assert np.allclose((small * np.full(data.shape, 3)).data(), 3 * data)


def test_original_is_unchanged(small: Fits) -> None:
    before = small.data().copy()
    _ = small * 10
    assert np.array_equal(small.data(), before)
    assert small.history() == []


def test_integers_do_not_overflow() -> None:
    image = Fits.from_data_header(np.full((2, 2), 40000, np.uint16))
    assert (image * 2).data()[0, 0] == 80000


def test_wcs_and_header_kept(small: Fits) -> None:
    out = small + 1
    assert out.pure_header()["OBJECT"] == "test"
    assert out.pure_header()["CRVAL1"] == 10.0


def test_shape_mismatch(small: Fits) -> None:
    with pytest.raises(ShapeMismatchError):
        small + Fits.from_data_header(np.zeros((2, 2)))
    with pytest.raises(ShapeMismatchError):
        small + np.zeros((2, 2))


def test_unit_mismatch() -> None:
    a = CCDData(np.ones((2, 2)), unit="adu")
    b = CCDData(np.ones((2, 2)), unit="electron")
    with pytest.raises(UnitMismatchError):
        _arith.imarith(a, b, "+")
    with pytest.raises(UnitMismatchError):
        _arith.imarith(a, b, "-")
    assert _arith.imarith(a, b, "*").unit == u.adu * u.electron
    assert _arith.imarith(a, b, "/").unit == u.adu / u.electron
    assert _arith.imarith(a, 2, "**").unit == u.adu**2


def test_power_restrictions(small: Fits) -> None:
    with pytest.raises(OperatorError):
        small ** small
    with pytest.raises(OperatorError):
        small.imarith(2, "**", reverse=True)
    with pytest.raises(TypeError):
        2 ** small  # type: ignore[operator]


def test_bad_operator(small: Fits) -> None:
    with pytest.raises(OperatorError):
        small.imarith(2, "%")


def test_uncertainty_propagation() -> None:
    a = CCDData(np.full((2, 2), 4.0), unit="adu", uncertainty=StdDevUncertainty(np.full((2, 2), 0.3)))
    b = CCDData(np.full((2, 2), 2.0), unit="adu", uncertainty=VarianceUncertainty(np.full((2, 2), 0.16)))
    assert np.allclose(_arith.imarith(a, b, "+").uncertainty.array, 0.5)
    assert np.allclose(_arith.imarith(a, b, "*").uncertainty.array, np.hypot(2 * 0.3, 4 * 0.4))
    assert np.allclose(_arith.imarith(a, b, "/").uncertainty.array, np.hypot(0.3 / 2, 4 * 0.4 / 4))
    assert np.allclose(_arith.imarith(a, 2, "**").uncertainty.array, 2 * 4 * 0.3)
    assert np.allclose(_arith.imarith(a, 5, "+").uncertainty.array, 0.3)
    assert _arith.imarith(CCDData(np.ones((2, 2)), unit="adu"), 1, "+").uncertainty is None


def test_masks_are_combined() -> None:
    a = CCDData(np.ones((2, 2)), unit="adu", mask=np.array([[True, False], [False, False]]))
    b = CCDData(np.ones((2, 2)), unit="adu", mask=np.array([[False, False], [False, True]]))
    assert _arith.imarith(a, b, "+").mask.tolist() == [[True, False], [False, True]]
    assert _arith.imarith(a, 1, "+").mask.tolist() == [[True, False], [False, False]]
    assert _arith.imarith(CCDData(np.ones((2, 2)), unit="adu"), 1, "+").mask is None


# ----- history ----------------------------------------------------------------


def test_make_entry_format() -> None:
    when = datetime(2026, 12, 9, 14, 2, 11, tzinfo=UTC)
    entry = _header.make_entry("shift", {"xs": 1.5, "ys": [1, 2], "pair": (3,), "name": "a#b"}, now=when)
    assert entry.endswith("# 4.0.0.dev0 2026-12-09T14:02:11Z")
    assert entry.startswith("shift(xs=1.5, ys=[1, 2], pair=(3,), name='a#b')")


def test_format_value_of_fits(small: Fits) -> None:
    assert _header.format_value(small) == f"Fits({small.label!r})"
    assert _header.format_value((1, 2)) == "(1, 2)"


def test_long_entries_continue_and_join() -> None:
    header = fits.Header()
    long_path = "/data/" + "very_long_directory_name_" * 8 + "file #1.fits"
    entry = _header.make_entry("zero_correction", {"zero": long_path, "method": "median"})
    _header.add_entry(header, entry)
    _header.add_entry(header, _header.make_entry("bin", {"factor": 2}))
    cards = _header.history_cards(header)
    assert len(cards) > 3
    assert all(card.startswith(_header.PREFIX) and len(card) <= 72 for card in cards)
    entries = _header.myraf_entries(header)
    assert entries[0] == entry
    assert entries[1].startswith("bin(factor=2)")


def test_split_entry_ignores_hash_inside_strings() -> None:
    command, comment = _header.split_entry("f(path='/a/#b.fits') # 4.0.0 2026-12-09T14:02:11Z")
    assert command == "f(path='/a/#b.fits')"
    assert comment == "4.0.0 2026-12-09T14:02:11Z"
    assert _header.split_entry("f(x=1)") == ("f(x=1)", "")


def test_incomplete_entry_is_still_returned() -> None:
    header = fits.Header()
    header.add_history("MYRaf: broken(entry")
    header.add_history("not MYRaf")
    assert _header.myraf_entries(header) == ["broken(entry"]


def test_entry_with_unbalanced_quote_is_not_complete() -> None:
    assert not _header._is_complete("f(x='oops) # 4.0.0 2026-12-09T14:02:11Z")


def test_history_written_through_save(tmp_path: Path, small: Fits) -> None:
    result = ((small + 1) * 2).save(tmp_path / "h.fits")
    assert [entry.split("(")[0] for entry in result.history()] == ["imarith", "imarith"]


# ----- utils ------------------------------------------------------------------


def test_checker() -> None:
    Checker.operator("+")
    with pytest.raises(OperatorError):
        Checker.operator("//")
    Checker.shape((2, 3), (2, 3))
    with pytest.raises(ShapeMismatchError):
        Checker.shape((2, 3), (3, 2))
    Checker.number("1.5e3")
    Checker.number(7)
    for bad in ("05:41:00", None, "abc"):
        with pytest.raises(ValueError):
            Checker.number(bad)
    with pytest.raises(DisplayError, match="--output"):
        Checker.display()  # tests run on Agg
    with mock.patch("matplotlib.get_backend", return_value="QtAgg"):
        Checker.display()
    Checker.positive(0.5)
    for bad in (0, -1.0, float("nan"), float("inf"), "2"):
        with pytest.raises(ValueError, match="above zero"):
            Checker.positive(bad)  # type: ignore[arg-type]
    Checker.choice("mode", "a", ["a", "b"])
    with pytest.raises(ValueError):
        Checker.choice("mode", "c", ["a", "b"])


def test_checker_resampling() -> None:
    for interpolant in ("nearest", "linear", "spline3"):
        Checker.resampling(interpolant, "constant", False)
    with pytest.raises(ValueError, match="no fast equivalent"):
        Checker.resampling("poly5", "nearest", False)
    with pytest.raises(ValueError, match="interpolant="):
        Checker.resampling("cubic", "nearest", False)
    with pytest.raises(ValueError, match="boundary="):
        Checker.resampling("linear", "edge", False)
    for interpolant in ("poly3", "poly5", "sinc", "lsinc", "drizzle"):  # IRAF's own interpolants
        Checker.resampling(interpolant, "reflect", True)
    with pytest.raises(ValueError, match="interpolant="):
        Checker.resampling("cubic", "nearest", True)
    # The fast names are exactly the ones _geometry can resample.
    assert tuple(_geometry._SPLINE_ORDER) == FAST_INTERPOLANTS


def test_checker_not_corrected() -> None:
    header = fits.Header({"ZEROCOR": "done"})
    Checker.not_corrected(header, "DARKCOR", "dark", False)
    Checker.not_corrected(None, "ZEROCOR", "zero", False)
    Checker.not_corrected(header, "ZEROCOR", "zero", True)
    with pytest.raises(OverCorrectionError, match="already zero corrected .*force=True"):
        Checker.not_corrected(header, "ZEROCOR", "zero", False)


def test_checker_solved(small: Fits) -> None:
    Checker.solved(small.ccd())
    unsolved = Fits.from_data_header(np.zeros((3, 3))).ccd()
    with pytest.raises(NotSolvedError, match="the image has no celestial WCS"):
        Checker.solved(unsolved)
    with pytest.raises(NotSolvedError, match="the reference has no celestial WCS"):
        Checker.solved(unsolved, "reference")


def test_checker_api_key() -> None:
    Checker.api_key("abc123")
    for missing in (None, ""):
        with pytest.raises(ApiKeyError, match="nova.astrometry.net"):
            Checker.api_key(missing)


def test_checker_shift_bounds() -> None:
    Checker.shift_bounds(30.0, -20.0, (20, 30))  # the whole width and height are allowed
    with pytest.raises(ValueError, match="x shift 30.5 is out of bounds"):
        Checker.shift_bounds(30.5, 0.0, (20, 30))
    with pytest.raises(ValueError, match="y shift -21 is out of bounds"):
        Checker.shift_bounds(0.0, -21, (20, 30))


def test_fixer_to_list() -> None:
    assert Fixer.to_list(3) == [3]
    assert Fixer.to_list("abc") == ["abc"]
    assert Fixer.to_list((1, 2)) == [1, 2]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"xs": QTable({"x_centroid": [1.0, 2.0], "y_centroid": [3.0, 4.0]})},
        {"xs": QTable({"x": [1.0, 2.0] * u.pix, "y": [3.0, 4.0] * u.pix})},
        {"xs": pd.DataFrame({"xcentroid": [1.0, 2.0], "ycentroid": [3.0, 4.0]})},
        {"xs": [(1.0, 3.0), (2.0, 4.0)]},
        {"xs": [1, 2], "ys": [3, 4]},
        {"xs": np.array([1.0, 2.0]), "ys": np.array([3.0, 4.0])},
    ],
)
def test_fixer_positions(kwargs: dict[str, Any]) -> None:
    xs, ys = Fixer.positions(**kwargs)
    assert xs.tolist() == [1, 2] and ys.tolist() == [3, 4] and xs.dtype == np.float64


def test_fixer_positions_single_and_errors() -> None:
    assert [a.tolist() for a in Fixer.positions(5, 6)] == [[5], [6]]
    assert [a.tolist() for a in Fixer.positions((5, 6))] == [[5], [6]]
    table = QTable({"x": [1.0], "y": [2.0]})
    with pytest.raises(ValueError, match="not both"):
        Fixer.positions(table, [1])
    with pytest.raises(ValueError, match="no position columns"):
        Fixer.positions(QTable({"a": [1.0]}))
    with pytest.raises(ValueError, match="pairs"):
        Fixer.positions([1, 2, 3])
    with pytest.raises(ShapeMismatchError):
        Fixer.positions([1, 2], [1])


def test_fixer_flatten_and_merge() -> None:
    assert Fixer.flatten({"a": {"b": 1, "c": {"d": [2]}}, "e": 3}) == {"a.b": 1, "a.c.d": [2], "e": 3}
    assert Fixer.flatten({}) == {}
    base = {"a": {"b": 1, "c": 2}, "d": [1]}
    merged = Fixer.merge(base, {"a": {"b": 9, "x": 0}, "y": {"z": 1}, "d": [5]})
    assert merged == {"a": {"b": 9, "c": 2, "x": 0}, "d": [5], "y": {"z": 1}}
    assert base == {"a": {"b": 1, "c": 2}, "d": [1]}  # the base is not changed
    assert Fixer.merge({"a": {"b": 1}}, {"a": 5}) == {"a": 5}


@pytest.mark.parametrize(("boundary", "expected"), [
    ("nearest", [0, 0, 0, 1, 2, 3, 3, 3]),
    ("constant", [0, 0, 0, 1, 2, 3, 3, 3]),  # filled with the constant afterwards
    ("wrap", [2, 3, 0, 1, 2, 3, 0, 1]),
    ("reflect", [2, 1, 0, 1, 2, 3, 2, 1]),  # mirrored about the edge pixel
])
def test_fixer_boundary_index(boundary: str, expected: list[int]) -> None:
    index = np.arange(-2, 6, dtype=np.int64)
    assert Fixer.boundary_index(index, 4, boundary).tolist() == expected


def test_fixer_boundary_index_single_pixel_axis() -> None:
    index = np.array([-3, 0, 4], dtype=np.int64)
    for boundary in ("nearest", "wrap", "reflect"):
        assert Fixer.boundary_index(index, 1, boundary).tolist() == [0, 0, 0]
