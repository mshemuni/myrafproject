"""The image areas of a viewer: ginga's, drawn in the pixels of the screen.

ginga draws an image area in Qt's units. On a scaled screen (150 %, for
example) one of these is more than a pixel, so Qt would enlarge what ginga
has drawn, and the image would not be sharp. :class:`CanvasView` lets ginga
draw as many pixels as the screen has in the area.

So everything ginga counts in its window is in pixels of the screen: the
zoom (at 1, a pixel of the image takes one of the screen), the places it
draws at, and the width of lines and the size of text it is given.
``CanvasView.ratio`` says how many of them one of Qt's units has: multiply by
it what shall have the same size in the window on every screen. For a place
of the mouse, ask :meth:`CanvasView.position_at`.
"""

from __future__ import annotations

import logging
import math
from typing import Any

from ginga.canvas.types.utils import ColorBar
from ginga.qtw import ImageViewQt
from PySide6 import QtCore, QtGui


def format_number(value: float, digits: int = 6) -> str:
    """Return ``value`` rounded to ``digits`` digits, but with every digit it has before the decimal point."""
    whole = len(f"{abs(value):.0f}") if abs(value) < 1e15 else 0  # more than a float holds: 1e+20; also nan, inf
    return f"{value:.{max(digits, whole)}g}"


class _Widget(ImageViewQt.RenderWidgetZoom):
    """ginga's widget, painted without enlarging what ginga has drawn."""

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802 (Qt's name)
        view = self.viewer
        if view.pixmap is None:
            return
        width, height = view.get_window_size()
        painter = QtGui.QPainter(self)
        painter.drawPixmap(QtCore.QRectF(0, 0, width / view.ratio, height / view.ratio), view.pixmap,
                           QtCore.QRectF(0, 0, width, height))
        painter.end()

    def event(self, event: QtCore.QEvent) -> bool:
        if event.type() == QtCore.QEvent.Type.DevicePixelRatioChange:  # the window is on another screen now
            self.viewer.configure_window(self.width(), self.height())
        return bool(super().event(event))


class CanvasView(ImageViewQt.CanvasView):
    """An image area. When ``ratio`` changes, the callback ``rescaled`` says by how much, for the zoom to follow."""

    def __init__(self, logger: logging.Logger) -> None:
        self.ratio = 1.0  # pixels of the screen for one of Qt's units
        super().__init__(logger=logger, render="widget")
        self.imgwin = _Widget()  # in place of ginga's own, in the way ginga's class does it with its parent's
        self.imgwin.viewer = self
        ImageViewQt.QtEventMixin.__init__(self)
        self.enable_callback("rescaled")

    def configure_window(self, width: int, height: int) -> None:
        """Take the size of the widget, in Qt's units (the widget calls this)."""
        before, self.ratio = self.ratio, self.imgwin.devicePixelRatioF()
        super().configure_window(math.ceil(width * self.ratio), math.ceil(height * self.ratio))
        if self.ratio != before:
            self.make_callback("rescaled", self.ratio / before)

    def position_at(self, place: QtCore.QPointF | QtCore.QPoint) -> tuple[float, float]:
        """Return the position on the image at ``place`` of the widget, as an event of the mouse gives it."""
        x, y = self.get_data_xy(place.x() * self.ratio, place.y() * self.ratio)
        return float(x), float(y)

    def _get_pos(self, event: Any) -> tuple[float, float]:
        """The place of the mouse for what ginga does itself: zoom, pan, contrast."""
        x, y = super()._get_pos(event)
        return x * self.ratio, y * self.ratio


class ColourBar(ColorBar):
    """ginga's colour bar, with the same size in the window on every screen."""

    def draw(self, viewer: CanvasView) -> None:
        self.height, self.fontsize = round(40 * viewer.ratio), round(8 * viewer.ratio)
        self.linewidth, self.tick_ht, self.t_spacing = viewer.ratio, round(4 * viewer.ratio), round(40 * viewer.ratio)
        super().draw(viewer)
