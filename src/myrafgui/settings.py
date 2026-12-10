"""The Qt side of the settings: themes and window state, on top of ``myraflib.config``.

The store itself is ``myraflib.config`` (shared with the CLI), so ``myraf config``
and the GUI read and write the same files.
"""

from __future__ import annotations

import logging
from typing import Any

import qt_themes
from PySide6 import QtCore, QtGui, QtWidgets

from myrafgui import style
from myraflib.config import config

logger = logging.getLogger(__name__)

SYSTEM = "system"
MYRAF = "myraf"
DEFAULT_THEME = style.DARK
MYRAF_PRIMARY = "#F5AE71"  # v3's custom colour (its SCHEMA)
MYRAF_BASE = "one_dark_two"  # the qt-themes theme v3's look is built on
_native_style: str | None = None  # the platform's own Qt style, put back for the other themes


def themes() -> list[str]:
    """Return the theme names: ``system``, the flat ones, ``myraf``, then qt-themes' own, sorted."""
    return [SYSTEM, *style.names(), MYRAF, *sorted(qt_themes.get_themes())]


def _myraf_theme() -> Any:
    """Return v3's look: the dark default with v3's orange as the primary colour."""
    base = qt_themes.get_theme(MYRAF_BASE)
    colours = {name: getattr(base, name) for name in vars(base)}
    colours["primary"] = QtGui.QColor(MYRAF_PRIMARY)
    return qt_themes.Theme(**colours)


def apply_theme(name: str | None = None) -> str:
    """Apply ``name`` (default: the ``gui.theme`` setting) to the application; return the name applied.

    ``flat-dark`` and ``flat-light`` are MYRaf's own flat look (:mod:`myrafgui.style`).
    ``system`` uses Qt's own palette and style. An unknown name falls back to
    the default theme, with a warning.
    """
    global _native_style
    name = name if name is not None else str(config.get("gui.theme"))
    if name not in themes():
        logger.warning("unknown theme %r: using %s", name, DEFAULT_THEME)
        name = DEFAULT_THEME
    app = QtWidgets.QApplication.instance()
    if not isinstance(app, QtWidgets.QApplication):
        raise RuntimeError("no QApplication to theme")
    if _native_style is None:
        _native_style = app.style().name()
    if name in style.names():
        qt_themes.set_theme(None)
        style.apply(app, name)
        return name
    style.clear(app)
    app.setStyle(_native_style)
    if name == SYSTEM:
        qt_themes.set_theme(None)
        app.setPalette(app.style().standardPalette())
    elif name == MYRAF:
        qt_themes.set_theme(_myraf_theme())
    else:
        qt_themes.set_theme(name)
    return name


# ----- window state -------------------------------------------------------------


def save_window(window: QtWidgets.QMainWindow) -> None:
    """Store the main window's size, place, docks and toolbars."""
    config.set("gui.geometry", bytes(window.saveGeometry().toBase64().data()).decode("ascii"))
    config.set("gui.state", bytes(window.saveState().toBase64().data()).decode("ascii"))


def restore_window(window: QtWidgets.QMainWindow) -> bool:
    """Put back what :func:`save_window` stored; return ``False`` when nothing was stored."""
    geometry, state = str(config.get("gui.geometry")), str(config.get("gui.state"))
    if not geometry:
        return False
    window.restoreGeometry(QtCore.QByteArray.fromBase64(geometry.encode("ascii")))
    if state:
        window.restoreState(QtCore.QByteArray.fromBase64(state.encode("ascii")))
    return True
