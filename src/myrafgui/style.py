"""MYRaf's flat look (close to GNOME's Adwaita): Fusion, a palette and a style sheet, dark or light.

Widgets opt in to a few looks through dynamic properties:

- ``linked`` = ``first``, ``middle``, ``last`` or ``only``: buttons joined in a row
  (see :func:`link`);
- ``role`` = ``switcher``: the full-width group tabs; ``dim``: a quiet label;
  ``value``: a monospace value; ``banner``: a bar saying that a mode is on;
  ``error``: a message (toaster) about an error.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from importlib import resources

from PySide6 import QtGui, QtWidgets

DARK = "flat-dark"
LIGHT = "flat-light"


@dataclass(frozen=True)
class Colours:
    """The few colours the flat look is made of."""

    window: str
    view: str
    text: str
    dim: str
    button: str
    hover: str
    pressed: str
    checked: str
    border: str
    accent: str
    accent_text: str


COLOURS = {
    DARK: Colours(window="#242424", view="#1e1e1e", text="#ffffff", dim="#9a9a9a", button="#3a3a3a",
                  hover="#454545", pressed="#505050", checked="#5a5a5a", border="#151515",
                  accent="#3584e4", accent_text="#ffffff"),
    LIGHT: Colours(window="#fafafa", view="#ffffff", text="#1e1e1e", dim="#6e6e6e", button="#e8e8e8",
                   hover="#dcdcdc", pressed="#cfcfcf", checked="#c4c4c4", border="#d0d0d0",
                   accent="#3584e4", accent_text="#ffffff"),
}

STYLE_SHEET = """
QWidget {{ font-size: 10pt; }}
QMainWindow, QDialog, QDockWidget, QMdiSubWindow {{ background: {window}; }}
QMdiArea {{ background: {view}; }}
QToolTip {{ background: {button}; color: {text}; border: 1px solid {border}; border-radius: 6px; padding: 4px; }}

QFrame#toaster {{ background: {button}; border: 1px solid {border}; border-radius: 6px; }}
QFrame#toaster[role="error"] {{ background: #aa3333; }}
QFrame#toaster QPushButton {{ background: {checked}; }}
QFrame#toaster QPushButton:hover {{ background: {accent}; color: {accent_text}; }}

QPushButton, QToolButton {{
    background: {button}; color: {text}; border: none; border-radius: 6px;
    padding: 5px 10px; min-height: 18px;
}}
QPushButton:hover, QToolButton:hover {{ background: {hover}; }}
QPushButton:pressed, QToolButton:pressed {{ background: {pressed}; }}
QPushButton:checked, QToolButton:checked {{ background: {checked}; }}
QPushButton:disabled, QToolButton:disabled {{ color: {dim}; }}
QPushButton:default {{ background: {accent}; color: {accent_text}; }}

QToolButton[linked="first"]  {{ border-top-right-radius: 0; border-bottom-right-radius: 0; }}
QToolButton[linked="middle"] {{ border-radius: 0; }}
QToolButton[linked="last"]   {{ border-top-left-radius: 0; border-bottom-left-radius: 0; }}

QToolButton[role="switcher"] {{ background: transparent; font-weight: bold; padding: 6px 14px; }}
QToolButton[narrow="1"] {{ padding: 5px; }}
QToolButton[narrow="2"] {{ padding: 5px 3px; }}
QToolButton[role="switcher"][narrow="1"] {{ padding: 6px 7px; }}
QToolButton[role="switcher"][narrow="2"] {{ padding: 6px 3px; }}
QToolButton[role="switcher"]:hover {{ background: {hover}; }}
QToolButton[role="switcher"]:checked {{ background: {checked}; }}

QToolBar {{ background: {window}; border: none; padding: 4px; spacing: 2px; }}
QToolBar#toolPanel {{ border-right: 1px solid {border}; }}
QToolBar QToolButton {{ background: transparent; padding: 6px 4px; font-size: 8pt; }}
QToolBar QToolButton:hover, QToolBar QToolButton:pressed {{ background: {hover}; }}
QToolBar QToolButton::menu-indicator {{ image: none; }}
QStatusBar {{ background: {window}; border-top: 1px solid {border}; }}
QStatusBar::item {{ border: none; }}
QStatusBar QPushButton {{ padding: 1px 10px; }}

QWidget[role="banner"] {{ background: {accent}; border-radius: 6px; }}
QWidget[role="banner"] QLabel {{ background: transparent; color: {accent_text}; }}

QLabel[role="dim"] {{ color: {dim}; }}
QLabel[role="value"] {{ font-family: monospace; }}

QLineEdit, QSpinBox, QComboBox {{
    background: {button}; color: {text}; border: 1px solid transparent; border-radius: 6px;
    padding: 4px 8px; min-height: 18px;
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border: 1px solid {accent}; }}
QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled, QCheckBox:disabled, QRadioButton:disabled {{ color: {dim}; }}
QComboBox QLineEdit {{ background: transparent; border: none; padding: 0; }}
QComboBox::drop-down {{ border: none; width: 18px; }}
QComboBox::down-arrow {{ image: url("{down}"); width: 12px; height: 12px; }}
QSpinBox {{ padding-right: 20px; }}
QSpinBox::up-button, QSpinBox::down-button {{ background: transparent; border: none; width: 18px; }}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background: {hover}; border-radius: 4px; }}
QSpinBox::up-arrow {{ image: url("{up}"); width: 10px; height: 10px; }}
QSpinBox::down-arrow {{ image: url("{down}"); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{ background: {view}; border: 1px solid {border}; border-radius: 6px;
    selection-background-color: {accent}; selection-color: {accent_text}; }}

QCheckBox {{ spacing: 6px; }}
QCheckBox::indicator, QListView::indicator {{ width: 16px; height: 16px; border-radius: 4px; background: {button};
    border: 1px solid {border}; }}
QCheckBox::indicator:checked, QListView::indicator:checked {{
    background: {accent}; border: 1px solid {accent}; image: url("{check}"); }}

QRadioButton {{ spacing: 6px; }}
QRadioButton::indicator {{ width: 14px; height: 14px; border-radius: 8px; background: {button};
    border: 1px solid {dim}; }}
QRadioButton::indicator:checked {{ width: 6px; height: 6px; background: {accent_text}; border: 5px solid {accent}; }}

QSlider::groove:horizontal {{ height: 4px; background: {button}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: #ffffff; border: 1px solid {border}; width: 16px; height: 16px;
    margin: -7px 0; border-radius: 9px; }}

QPlainTextEdit {{ background: {button}; color: {text}; border: 1px solid transparent; border-radius: 6px; }}
QPlainTextEdit:focus {{ border: 1px solid {accent}; }}
QPlainTextEdit:disabled {{ color: {dim}; }}

QTreeView, QListView {{ background: {view}; border: none; border-radius: 6px;
    selection-background-color: {accent}; selection-color: {accent_text}; outline: 0; }}
QTreeView::item, QListView::item {{ padding: 3px 2px; }}
QTableView {{ background: {view}; border: none; border-radius: 6px; gridline-color: transparent; }}
QTableView::item {{ padding: 4px 10px; }}
QTableView::item:selected {{ background: {accent}; color: {accent_text}; }}
QHeaderView::section {{ background: {window}; color: {dim}; border: none; padding: 4px 10px; }}
QDockWidget::title {{ padding: 6px; font-weight: bold; }}

QMenuBar {{ background: {window}; border-bottom: 1px solid {border}; padding: 2px; }}
QMenuBar::item {{ padding: 4px 10px; border-radius: 6px; }}
QMenuBar::item:selected {{ background: {hover}; }}
QMenu {{ background: {view}; border: 1px solid {border}; border-radius: 8px; padding: 6px; }}
QMenu::item {{ padding: 6px 24px 6px 12px; border-radius: 6px; }}
QMenu::item:selected {{ background: {hover}; }}
QMenu::item:disabled {{ color: {dim}; }}
QMenu::separator {{ height: 1px; background: {border}; margin: 4px 6px; }}

QProgressBar {{ background: {button}; border: none; border-radius: 4px; height: 8px; text-align: center; }}
QProgressBar::chunk {{ background: {accent}; border-radius: 4px; }}

QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; }}
QScrollBar::handle {{ background: {checked}; border-radius: 4px; min-height: 24px; min-width: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QFrame[frameShape="6"] {{ border: 1px solid {border}; border-radius: 8px; }}
"""


def names() -> list[str]:
    """Return the flat themes' names."""
    return list(COLOURS)


def style_sheet(name: str) -> str:
    """Return the style sheet of the flat theme ``name``."""
    return STYLE_SHEET.format(**vars(COLOURS[name]), check=asset("check.svg"),
                              up=asset("up.svg"), down=asset("down.svg"))


def asset(name: str) -> str:
    """Return the path of the packaged asset ``name``, with forward slashes (as style sheets want)."""
    return str(resources.files("myrafgui") / "assets" / name).replace("\\", "/")


def tool_icon(name: str) -> QtGui.QIcon:
    """Return the packaged drawing ``name`` (black lines) in the theme's text colour."""
    drawing = (resources.files("myrafgui") / "assets" / name).read_text(encoding="utf-8")
    pixmap = QtGui.QPixmap()
    pixmap.loadFromData(drawing.replace("#000000", colours().text).replace(
        "<svg ", '<svg width="48" height="48" ', 1).encode("utf-8"), "SVG")
    return QtGui.QIcon(pixmap)


def dot_icon(colour: str) -> QtGui.QIcon:
    """Return a round dot in ``colour``."""
    pixmap = QtGui.QPixmap(32, 32)
    pixmap.fill(QtGui.QColor(0, 0, 0, 0))
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.setBrush(QtGui.QColor(colour))
    painter.setPen(QtGui.QColor(colours().border))
    painter.drawEllipse(4, 4, 24, 24)
    painter.end()
    return QtGui.QIcon(pixmap)


def colours() -> Colours:
    """Return the colours of the flat theme in use, or ones read from the application's palette."""
    app = QtWidgets.QApplication.instance()
    palette = app.palette() if isinstance(app, QtWidgets.QApplication) else QtGui.QPalette()
    for theme in COLOURS.values():
        if palette.color(QtGui.QPalette.ColorRole.Window).name() == theme.window:
            return theme
    window = palette.color(QtGui.QPalette.ColorRole.Window).name()
    text = palette.color(QtGui.QPalette.ColorRole.WindowText).name()
    return Colours(window=window, view=window, text=text, dim=text, button=window, hover=window, pressed=window,
                   checked=window, border=text, accent=palette.color(QtGui.QPalette.ColorRole.Highlight).name(),
                   accent_text=text)


def palette(name: str) -> QtGui.QPalette:
    """Return the palette of the flat theme ``name`` (for what the style sheet does not reach)."""
    colours = COLOURS[name]
    role = QtGui.QPalette.ColorRole
    result = QtGui.QPalette()
    for which, colour in [(role.Window, colours.window), (role.Base, colours.view),
                          (role.AlternateBase, colours.window), (role.Button, colours.button),
                          (role.Text, colours.text), (role.WindowText, colours.text),
                          (role.ButtonText, colours.text), (role.ToolTipBase, colours.button),
                          (role.ToolTipText, colours.text), (role.PlaceholderText, colours.dim),
                          (role.Highlight, colours.accent), (role.HighlightedText, colours.accent_text),
                          (role.Mid, colours.border), (role.Dark, colours.border),
                          (role.Link, colours.accent)]:
        result.setColor(which, QtGui.QColor(colour))
    result.setColor(QtGui.QPalette.ColorGroup.Disabled, role.Text, QtGui.QColor(colours.dim))
    result.setColor(QtGui.QPalette.ColorGroup.Disabled, role.ButtonText, QtGui.QColor(colours.dim))
    return result


def apply(app: QtWidgets.QApplication, name: str) -> None:
    """Give ``app`` the flat theme ``name``."""
    app.setStyle("Fusion")
    app.setPalette(palette(name))
    app.setStyleSheet(style_sheet(name))


def clear(app: QtWidgets.QApplication) -> None:
    """Remove the flat look (before another theme is applied)."""
    app.setStyleSheet("")


def flatten_title(window: QtWidgets.QMdiSubWindow) -> None:
    """Give an MDI window's title bar the flat colours (Fusion paints it with the selection colour).

    What is selected inside the window keeps the application's selection colour.
    """
    theme, usual, role = colours(), QtWidgets.QApplication.palette(), QtGui.QPalette.ColorRole
    title, content = window.palette(), window.widget().palette()
    for group in (QtGui.QPalette.ColorGroup.Active, QtGui.QPalette.ColorGroup.Inactive):
        for which, colour in ((role.Highlight, theme.hover), (role.HighlightedText, theme.text)):
            title.setColor(group, which, QtGui.QColor(colour))
            content.setColor(group, which, usual.color(group, which))
    window.setPalette(title)
    window.widget().setPalette(content)


def link(buttons: Sequence[QtWidgets.QAbstractButton], spacing_layout: QtWidgets.QLayout | None = None) -> None:
    """Join ``buttons`` into one row: rounded only at the ends, no gaps (set the layout's spacing to 0)."""
    for index, button in enumerate(buttons):
        position = ("only" if len(buttons) == 1 else "first" if index == 0
                    else "last" if index == len(buttons) - 1 else "middle")
        button.setProperty("linked", position)
    if spacing_layout is not None:
        spacing_layout.setSpacing(0)


def set_role(widget: QtWidgets.QWidget, role: str) -> None:
    """Give ``widget`` one of the style sheet's roles (see the module's description)."""
    widget.setProperty("role", role)
