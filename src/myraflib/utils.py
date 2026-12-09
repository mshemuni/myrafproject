"""Shared helpers for the operation modules.

``Checker`` methods only check: they return nothing and raise an error when a
check fails. ``Fixer`` methods return a corrected value. All methods are
static.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import TypeVar

from myraflib.errors import DisplayError, OperatorError, ShapeMismatchError

T = TypeVar("T")

OPERATORS = ("+", "-", "*", "/", "**")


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
