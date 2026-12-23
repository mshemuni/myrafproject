"""Title bars that can be read in every theme, for the windows in the MDI area.

Qt's Fusion style always writes the title of the active window, and the signs on its buttons, in white. The signs of
the other windows are always black. The buttons of a maximised window, which are in the menu bar, have grey signs.

- :class:`SubWindow` has a title in the colour of the theme's text, and signs that stand out from the bar. The active
  window has the bar in another colour.
- :class:`MaximisedButtons` gives the signs in the menu bar the colour of the theme's text.

A style of the system's own, which the theme *System* may have, is left as it is.
"""

from __future__ import annotations

from PySide6 import QtCore, QtGui, QtWidgets

from myrafgui import style

_Style = QtWidgets.QStyle
_BUTTONS = (_Style.SubControl.SC_TitleBarMinButton, _Style.SubControl.SC_TitleBarMaxButton,
            _Style.SubControl.SC_TitleBarNormalButton, _Style.SubControl.SC_TitleBarCloseButton)
_SIGNS = ((_Style.SubControl.SC_MdiMinButton, _Style.StandardPixmap.SP_TitleBarMinButton),
          (_Style.SubControl.SC_MdiNormalButton, _Style.StandardPixmap.SP_TitleBarNormalButton),
          (_Style.SubControl.SC_MdiCloseButton, _Style.StandardPixmap.SP_TitleBarCloseButton))


def _fusion() -> bool:
    """Return True where Fusion draws. With a style sheet on it, as in the flat look, the style has no name."""
    return QtWidgets.QApplication.style().name().lower() in ("", "fusion")


class SubWindow(QtWidgets.QMdiSubWindow):
    """A window in the MDI area, with a title bar in the theme's colours."""

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802 (Qt's name)
        super().paintEvent(event)
        height = self.contentsMargins().top()  # 0: a maximised window has no title bar
        if event.rect().top() < height and _fusion():
            self._paint_title(height)

    def _paint_title(self, height: int) -> None:
        """Paint the title bar over Qt's: by Fusion too, but in the right colours, and with our own title."""
        theme, active = style.colours(), bool(self.windowState() & QtCore.Qt.WindowState.WindowActive)
        bar, text = QtGui.QColor(theme.hover if active else theme.window), QtGui.QColor(theme.text)
        control, painter = _Style.ComplexControl.CC_TitleBar, QtWidgets.QStylePainter(self)
        option = QtWidgets.QStyleOptionTitleBar()
        option.initFrom(self)
        option.rect = QtCore.QRect(0, 0, self.width(), height)
        option.icon, option.titleBarFlags = self.windowIcon(), self.windowFlags()
        option.titleBarState = self.windowState().value
        if text.lightness() > bar.lightness():  # then the signs are white
            option.titleBarState |= _Style.StateFlag.State_Active.value
        for role in (QtGui.QPalette.ColorRole.Window, QtGui.QPalette.ColorRole.Highlight):
            option.palette.setColor(role, bar)
        option.subControls = _Style.SubControl.SC_All
        option.state &= ~_Style.StateFlag.State_MouseOver
        under = self.style().hitTestComplexControl(control, option, self.mapFromGlobal(QtGui.QCursor.pos()), self)
        if self.underMouse() and under in _BUTTONS:
            pressed = QtWidgets.QApplication.mouseButtons() & QtCore.Qt.MouseButton.LeftButton
            option.state |= _Style.StateFlag.State_Sunken if pressed else _Style.StateFlag.State_MouseOver
            option.activeSubControls = under
        painter.drawComplexControl(control, option)
        place = self.style().subControlRect(control, option, _Style.SubControl.SC_TitleBarLabel, self)
        painter.setPen(text)
        painter.drawText(place, QtCore.Qt.AlignmentFlag.AlignCenter, painter.fontMetrics().elidedText(
            self.windowTitle(), QtCore.Qt.TextElideMode.ElideMiddle, place.width() - 14))
        painter.end()


class MaximisedButtons(QtCore.QObject):
    """Paints the signs on the buttons of a maximised window, which Qt puts into ``menubar``."""

    def __init__(self, menubar: QtWidgets.QMenuBar) -> None:
        super().__init__(menubar)
        menubar.installEventFilter(self)

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:  # noqa: N802 (Qt's name)
        if isinstance(event, QtCore.QChildEvent) and event.added():
            if event.child().metaObject().className() == "QMdi::ControllerWidget":  # each window makes its own
                event.child().installEventFilter(self)
        elif event.type() == QtCore.QEvent.Type.Paint and watched is not self.parent() and _fusion():
            assert isinstance(watched, QtWidgets.QWidget)
            watched.removeEventFilter(self)
            QtWidgets.QApplication.sendEvent(watched, event)  # Qt paints the buttons, with grey signs
            watched.installEventFilter(self)
            self._paint_signs(watched)
            return True
        return super().eventFilter(watched, event)

    @staticmethod
    def _paint_signs(buttons: QtWidgets.QWidget) -> None:
        """Paint the same signs over them in the colour of the text."""
        control, look, painter = _Style.ComplexControl.CC_MdiControls, buttons.style(), QtGui.QPainter(buttons)
        option = QtWidgets.QStyleOptionComplex()
        option.initFrom(buttons)
        for part, _ in _SIGNS:
            option.subControls |= part
        size = look.pixelMetric(_Style.PixelMetric.PM_TitleBarButtonIconSize, option, buttons)
        for part, sign in _SIGNS:
            pixmap = look.standardIcon(sign, option, buttons).pixmap(QtCore.QSize(size, size),
                                                                     buttons.devicePixelRatioF())
            tint = QtGui.QPainter(pixmap)
            tint.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_SourceIn)
            tint.fillRect(pixmap.rect(), QtGui.QColor(style.colours().text))
            tint.end()
            place = look.subControlRect(control, option, part, buttons)
            look.drawItemPixmap(painter, place, QtCore.Qt.AlignmentFlag.AlignCenter, pixmap)
        painter.end()
