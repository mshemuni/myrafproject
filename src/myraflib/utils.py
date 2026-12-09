"""Shared helpers for the operation modules.

``Checker`` methods only check: they return nothing and raise an error when a
check fails. ``Fixer`` methods return a corrected value. All methods are
static.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any, TypeVar

import numpy as np
import numpy.typing as npt

from myraflib.errors import DisplayError, OperatorError, ShapeMismatchError

T = TypeVar("T")

OPERATORS = ("+", "-", "*", "/", "**")
POSITION_COLUMNS = (("x_centroid", "y_centroid"), ("x", "y"), ("xcentroid", "ycentroid"))


class Checker:
    """Checks that raise an error when they fail."""

    @staticmethod
    def operator(operator: str) -> None:
        """Raise :class:`OperatorError` unless ``operator`` is one of ``+ - * / **``."""
        if operator not in OPERATORS:
            raise OperatorError(f"operator {operator!r} is not supported; use one of {', '.join(OPERATORS)}")

    @staticmethod
    def shape(expected: tuple[int, ...], actual: tuple[int, ...], what: str = "operand") -> None:
        """Raise :class:`ShapeMismatchError` if the two shapes differ."""
        if tuple(expected) != tuple(actual):
            raise ShapeMismatchError(f"{what} has shape {tuple(actual)}, expected {tuple(expected)}")

    @staticmethod
    def number(value: object, name: str = "value") -> None:
        """Raise ``ValueError`` unless ``value`` is a number or a string that reads as one."""
        try:
            float(value)  # type: ignore[arg-type]
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name}={value!r} is not a number") from exc

    @staticmethod
    def display() -> None:
        """Raise ``DisplayError`` unless matplotlib can open a window (an interactive backend is in use)."""
        import matplotlib
        from matplotlib.backends import BackendFilter, backend_registry

        if matplotlib.get_backend().lower() not in backend_registry.list_builtin(BackendFilter.INTERACTIVE):
            raise DisplayError(
                "no window can be opened here: save to a file instead (output=... in Python, --output in the "
                "CLI), or install Tk (e.g. the python3-tk package) or the GUI extra (pip install \"myraf[gui]\")")

    @staticmethod
    def choice(name: str, value: str, choices: Sequence[str]) -> None:
        """Raise ``ValueError`` unless ``value`` is one of ``choices``."""
        if value not in choices:
            raise ValueError(f"{name}={value!r} is not valid; use one of {', '.join(map(repr, choices))}")


class Fixer:
    """Helpers that return a corrected value."""

    @staticmethod
    def to_list(value: T | Sequence[T]) -> list[T]:
        """Return ``value`` as a list: a single value becomes a one-item list."""
        if isinstance(value, (str, bytes)) or not isinstance(value, Iterable):
            return [value]
        return list(value)

    @staticmethod
    def positions(xs: Any, ys: Any = None) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        """Return pixel positions as two float arrays.

        Accepts ``xs`` and ``ys`` (numbers or lists), or ``xs`` alone as a table
        with ``x_centroid``/``y_centroid``, ``x``/``y`` or ``xcentroid``/``ycentroid``
        columns (``extract``, ``daofind``, ``coordinate_picker``, ``photometry``),
        or as (x, y) pairs.
        """
        columns = getattr(xs, "colnames", None) or list(getattr(xs, "columns", []))
        if columns:
            if ys is not None:
                raise ValueError("give a table of positions, or xs and ys, not both")
            for x_name, y_name in POSITION_COLUMNS:
                if x_name in columns and y_name in columns:
                    return Fixer._floats(xs[x_name]), Fixer._floats(xs[y_name])
            names = ", ".join(f"{x}/{y}" for x, y in POSITION_COLUMNS)
            raise ValueError(f"the table has no position columns ({names})")
        if ys is not None:
            x_values, y_values = Fixer._floats(xs), Fixer._floats(ys)
            Checker.shape(x_values.shape, y_values.shape, "ys")
            return x_values, y_values
        pairs = np.asarray(xs, dtype=np.float64)
        if pairs.ndim == 1 and pairs.size == 2:
            pairs = pairs.reshape(1, 2)
        if pairs.ndim != 2 or pairs.shape[1] != 2:
            raise ValueError("give xs and ys, a table with x/y columns, or (x, y) pairs")
        return pairs[:, 0].copy(), pairs[:, 1].copy()

    @staticmethod
    def _floats(values: Any) -> npt.NDArray[np.float64]:
        return np.atleast_1d(np.asarray(getattr(values, "value", values), dtype=np.float64)).ravel()

    @staticmethod
    def like(value: Any, example: Any) -> Any:
        """Return ``value`` converted to the type of ``example`` (text from the CLI included).

        bool accepts true/false, yes/no, on/off, 1/0; int accepts whole floats;
        list accepts JSON (``"[3, 5]"``) or comma-separated text (``"3, 5"``).
        Raises ``ValueError`` when the value does not fit.
        """
        import json

        kind = type(example)
        if isinstance(value, kind) and not (kind is int and isinstance(value, bool)):
            return value
        text = str(value).strip()
        if kind is bool:
            words = {"true": True, "yes": True, "on": True, "1": True,
                     "false": False, "no": False, "off": False, "0": False}
            if text.lower() not in words:
                raise ValueError(f"{value!r} is not true or false")
            return words[text.lower()]
        if kind is int:
            number = float(text)
            if number != int(number):
                raise ValueError(f"{value!r} is not a whole number")
            return int(number)
        if kind is float:
            return float(text)
        if kind is list:
            if isinstance(value, (tuple, list)):
                return list(value)
            if text.startswith("["):
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    return parsed
            return [Fixer._scalar(part.strip()) for part in text.split(",") if part.strip()]
        return text

    @staticmethod
    def _scalar(text: str) -> Any:
        for kind in (int, float):
            try:
                return kind(text)
            except ValueError:
                pass
        return text

    @staticmethod
    def flatten(tree: dict[str, Any], prefix: str = "") -> dict[str, Any]:
        """Return a nested dict as one level with dotted keys: ``{"a": {"b": 1}}`` -> ``{"a.b": 1}``."""
        flat: dict[str, Any] = {}
        for key, value in tree.items():
            name = f"{prefix}{key}"
            if isinstance(value, dict):
                flat.update(Fixer.flatten(value, f"{name}."))
            else:
                flat[name] = value
        return flat

    @staticmethod
    def merge(base: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
        """Return a copy of ``base`` updated with ``update``, nested dicts merged; keys only in ``update`` kept."""
        import copy

        merged = copy.deepcopy(base)
        for key, value in update.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                merged[key] = Fixer.merge(merged[key], value)
            else:
                merged[key] = value
        return merged
