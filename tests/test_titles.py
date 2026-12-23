"""The title bars of the windows in the MDI area: they can be read in every theme."""

from collections import Counter
from collections.abc import Iterator
from typing import Any

import pytest

pytest.importorskip("PySide6")
from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from myrafgui import app, settings, titles  # noqa: E402
from myrafgui.main_window import MainWindow  # noqa: E402
from myraflib.config import config  # noqa: E402

Part = QtWidgets.QStyle.SubControl
TITLE = QtWidgets.QStyle.ComplexControl.CC_TitleBar, QtWidgets.QStyleOptionTitleBar
IN_THE_MENU_BAR = QtWidgets.QStyle.ComplexControl.CC_MdiControls, QtWidgets.QStyleOptionComplex
BUTTONS = (Part.SC_TitleBarMinButton, Part.SC_TitleBarMaxButton, Part.SC_TitleBarCloseButton)
LEFT = QtCore.Qt.MouseButton.LeftButton


@pytest.fixture
def window(qtbot: Any) -> Iterator[MainWindow]:
    made = app.create_window()
    qtbot.addWidget(made)
    made.resize(700, 500)  # all of it on the test's screen: the mouse is placed there
    made.show()
    yield made
    config.reset("gui.theme")
    settings.apply_theme()  # the next tests use the same application


def _two(window: MainWindow) -> tuple[QtWidgets.QMdiSubWindow, QtWidgets.QMdiSubWindow]:
    """Two windows; the second one is active. In large, bold letters, most pixels have the full colour."""
    first, second = (window.add_window(QtWidgets.QLabel("content"), title, 320, 120)
                     for title in ("HHHHHHHHHHHH 1", "HHHHHHHHHHHH 2"))
    for shown in (first, second):
        font = shown.font()
        font.setBold(True)
        font.setPixelSize(16)
        shown.setFont(font)
    window.ui.mdi.setActiveSubWindow(second)
    QtWidgets.QApplication.processEvents()
    return first, second


def _place(widget: QtWidgets.QWidget, part: Part, kind: tuple[Any, Any] = TITLE) -> QtCore.QRect:
    """Where ``part`` of the title bar, or of the buttons in the menu bar, is on ``widget``."""
    control, option = kind[0], kind[1]()
    option.initFrom(widget)
    option.subControls = Part.SC_MdiMinButton | Part.SC_MdiNormalButton | Part.SC_MdiCloseButton
    if kind is TITLE:
        option.rect = QtCore.QRect(0, 0, widget.width(), widget.contentsMargins().top())
        option.titleBarFlags, option.titleBarState = widget.windowFlags(), widget.windowState().value
    return widget.style().subControlRect(control, option, part, widget)


def _light(colour: QtGui.QColor) -> float:
    """The luminance of the web's rules for contrast (WCAG): 0 is black, 1 is white."""
    parts = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
             for value in (colour.redF(), colour.greenF(), colour.blueF())]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def _contrast(one: QtGui.QColor, other: QtGui.QColor) -> float:
    dark, light = sorted((_light(one), _light(other)))
    return (light + 0.05) / (dark + 0.05)


def _cut(widget: QtWidgets.QWidget, area: QtCore.QRect) -> QtGui.QImage:
    """A picture of ``area`` of the widget, in the pixels of the screen."""
    return widget.grab(area).toImage()


def _letters(widget: QtWidgets.QWidget, area: QtCore.QRect) -> float:
    """The contrast of the letters in ``area`` to the bar behind them, which its left edge shows."""
    image, seen = _cut(widget, area), Counter[str]()
    for row in range(image.height()):
        behind = image.pixelColor(0, row)
        line = Counter(image.pixelColor(column, row).name() for column in range(image.width()))
        seen.update({name: count for name, count in line.items() if _contrast(QtGui.QColor(name), behind) > 1.1})
    letters = QtGui.QColor(seen.most_common(1)[0][0]) if seen else image.pixelColor(0, 0)
    return _contrast(letters, image.pixelColor(0, image.height() // 2))


def _sign(widget: QtWidgets.QWidget, button: QtCore.QRect) -> float:
    """The contrast of the sign on ``button`` to the button: there is nothing else in its inner part."""
    image = _cut(widget, button.adjusted(4, 4, -4, -4))
    seen = sorted((image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())), key=_light)
    return _contrast(seen[0], seen[-1])


@pytest.mark.parametrize("theme", settings.themes())
def test_titles_and_signs_can_be_read(window: MainWindow, theme: str) -> None:
    config.set("gui.theme", theme)
    window.apply_theme()
    bars = []
    for shown in _two(window):
        title = _place(shown, Part.SC_TitleBarLabel).adjusted(20, 3, -20, -3)
        assert _letters(shown, title) >= 4.5, shown.windowTitle()
        assert min(_sign(shown, _place(shown, part)) for part in BUTTONS) >= 4.5, shown.windowTitle()
        bars.append(_cut(shown, title).pixelColor(0, title.height() // 2))
    assert _contrast(*bars) > 1.15  # the active window has another bar
    shown.showMaximized()
    QtWidgets.QApplication.processEvents()
    assert min(_signs(window.ui.menubar.cornerWidget(QtCore.Qt.Corner.TopRightCorner))) >= 4.5


def _signs(corner: QtWidgets.QWidget) -> list[float]:
    """The contrast of the three signs in the menu bar."""
    return [_sign(corner, _place(corner, part, IN_THE_MENU_BAR))
            for part in (Part.SC_MdiMinButton, Part.SC_MdiNormalButton, Part.SC_MdiCloseButton)]


def test_the_button_under_the_mouse_is_marked(window: MainWindow) -> None:
    _, shown = _two(window)
    button, title = _place(shown, Part.SC_TitleBarCloseButton), _place(shown, Part.SC_TitleBarLabel)
    buttons, others = [_cut(shown, button)], [_cut(shown, title)]
    QTest.mouseMove(shown, button.center())
    QtWidgets.QApplication.processEvents()
    buttons.append(_cut(shown, button))
    others.append(_cut(shown, title))
    QTest.mousePress(shown, LEFT, pos=button.center())
    buttons.append(_cut(shown, button))
    others.append(_cut(shown, title))
    assert len({image.pixelColor(image.width() // 2, image.height() // 6).name() for image in buttons}) == 3
    assert others[0] == others[1] == others[2]
    QTest.mouseRelease(shown, LEFT, pos=title.center())  # not on the button: the window stays
    QTest.mouseMove(shown, title.center())
    QtWidgets.QApplication.processEvents()
    assert _cut(shown, button) == buttons[0]


def test_a_minimised_window_and_long_titles(window: MainWindow) -> None:
    config.set("gui.theme", "flat-light")
    window.apply_theme()
    first, second = _two(window)
    second.showMinimized()
    QtWidgets.QApplication.processEvents()
    assert _letters(second, _place(second, Part.SC_TitleBarLabel).adjusted(3, 3, -3, -3)) >= 4.5
    pictures = []
    for title in ("NGC7331_" * 20 + "1.fits", "NGC7331_" * 20 + "2.fits"):
        first.setWindowTitle(title)
        pictures.append(first.grab().toImage())
    assert pictures[0] != pictures[1]  # the end of a long name can be read


def test_the_buttons_of_a_maximised_window_work(window: MainWindow) -> None:
    first, second = _two(window)
    bar = window.ui.menubar
    for shown in (first, second, first):  # Qt makes new buttons each time
        window.ui.mdi.setActiveSubWindow(shown)
        shown.showMaximized()
        QtWidgets.QApplication.processEvents()
        corner = bar.cornerWidget(QtCore.Qt.Corner.TopRightCorner)
        assert min(_signs(corner)) >= 4.5
        button = _place(corner, Part.SC_MdiNormalButton, IN_THE_MENU_BAR)
        before = _cut(corner, button)
        QTest.mouseMove(corner, QtCore.QPoint(2, 2))  # from another place: Qt has to see that it moves
        QTest.mouseMove(corner, button.center())
        QTest.mousePress(corner, LEFT, pos=button.center())
        assert _cut(corner, button) != before
        QTest.mouseRelease(corner, LEFT, pos=button.center())
        QtWidgets.QApplication.processEvents()
        assert not shown.isMaximized()


def test_a_native_style_is_left_as_it_is(window: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    config.set("gui.theme", "flat-dark")
    window.apply_theme()
    monkeypatch.setattr(titles, "_fusion", lambda: False)
    first, second = _two(window)
    assert _sign(first, _place(first, Part.SC_TitleBarCloseButton)) < 2  # black on dark, as Fusion alone does it
    second.showMaximized()
    QtWidgets.QApplication.processEvents()
    assert max(_signs(window.ui.menubar.cornerWidget(QtCore.Qt.Corner.TopRightCorner))) < 2.5
