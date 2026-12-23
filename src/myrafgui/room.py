"""What a viewer shows at its size: the image comes first, and the other parts get the room that is left.

A viewer that gets smaller leaves them out step by step:

1. the panner and the magnifier; the lines at the top then stand in two columns;
2. these lines as well;
3. the buttons as well, so the image and the colour bar are left.

They come back when there is room again. There is room for a part as long as
every image has :data:`IMAGE` of the height, or its width if that is less.
Before a part is left out for the width, the buttons get narrower, and those that
stood in one long row take two. The mouse, the keys, the context menu and the
status bar work without the parts.

How much room the parts need is measured, for it depends on the theme and the
fonts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from PySide6 import QtCore, QtWidgets

if TYPE_CHECKING:
    from myrafgui.viewer import Viewer

IMAGE = 250  # the height an image has before the other parts get any, in Qt's units
SMALLEST = 150  # the smallest side of an image


class Line(NamedTuple):
    """A line at the top of a viewer: the longest text it usually has, and its place when they stand in two columns."""

    longest: str
    row: int
    column: int
    across: bool = False  # over both columns


LINES = {  # in the order they have in one column; long names lose their middle, so they need no room
    "file": Line("", 0, 0, across=True),
    "object": Line("", 2, 1),
    "value": Line("-0.000123457", 1, 1),
    "wcs": Line("α 00:00:00.00  δ +00:00:00.0", 2, 0),
    "image": Line("x 10000.0  y 10000.0 (0-based)", 1, 0),
    "view": Line("Zoom 0.0536  Angle -175° flip xy", 3, 0),
    "frame": Line("1000/1000", 3, 1),
}


class Parts(NamedTuple):
    """What a viewer shows besides the image and the colour bar."""

    panels: bool  # the panner and the magnifier
    columns: int  # those of the lines at the top; 0: no lines
    buttons: bool
    narrow: int  # the space beside the buttons' texts: 0 is the usual one, 1 less, 2 the least


STEPS = [Parts(panels, columns, True, narrow)  # from large to small
         for panels, columns in ((True, 1), (False, 2), (False, 0)) for narrow in range(3)]
NOTHING = Parts(False, 0, False, 2)


class Room:
    """Shows the parts of ``viewer`` that have room (see the module's description)."""

    def __init__(self, viewer: Viewer) -> None:
        self.viewer = viewer
        self.images = 1  # side by side
        self.parts = STEPS[0]  # what is shown now
        self._needs: dict[Parts, QtCore.QSize] = {}  # without the images and the margins
        self._first_column = 0  # the width of the values in the first of two columns
        for panel in (viewer.ui.pannerHost, viewer.ui.magnifierHost):
            policy = panel.sizePolicy()
            policy.setRetainSizeWhenHidden(True)  # so that they can be measured; hidden, they are not in the layout
            panel.setSizePolicy(policy)

    def changed(self) -> None:
        """The parts need other room from now on: another theme, more images, picking begins or ends."""
        self._needs.clear()
        self.viewer.updateGeometry()
        if self.viewer.isVisible():
            self.arrange()

    def arrange(self) -> None:
        """Show the parts that have room at the size the viewer has now."""
        needs, size = self._measured(), self.viewer.size().shrunkBy(self.viewer.ui.layout.contentsMargins())
        image = min(IMAGE, size.width() // self.images)
        parts = next((parts for parts in STEPS if needs[parts].width() <= size.width()
                      and needs[parts].height() + image <= size.height()), NOTHING)
        if parts != self.parts:
            self._show(parts)

    def whole(self) -> QtCore.QSize:
        """Return the size at which everything is shown."""
        return self.size_for(STEPS[0], IMAGE)

    def smallest(self) -> QtCore.QSize:
        """Return the size that the images and the colour bar need, and the bar of a picker: a form may start one."""
        ui = self.viewer.ui
        bar = ui.pickBar.sizeHint().height() + ui.layout.spacing() if ui.pickBar.isHidden() else 0
        return self.size_for(NOTHING, SMALLEST + bar)

    def size_for(self, parts: Parts, height: int) -> QtCore.QSize:
        """Return the size of a viewer that shows ``parts`` and has ``height`` for the image."""
        layout, images = self.viewer.ui.layout, self.viewer.ui.canvasHost.minimumSizeHint()
        size = (self._measured()[parts] + QtCore.QSize(0, height)).expandedTo(images)
        return size.grownBy(layout.contentsMargins())  # a window has other margins than a part of one

    # ----- measuring --------------------------------------------------------

    def _measured(self) -> dict[Parts, QtCore.QSize]:
        """Return the size that each choice of parts needs. Nothing is shown or hidden for this."""
        if not self._needs:
            lines = {name: line for name, line in self.viewer.lines.items() if line.longest}
            values = {name: self._line(name)[1] for name in lines}
            texts = {name: value.text() for name, value in values.items()}
            for name, line in lines.items():
                values[name].setText(line.longest)
            self._first_column = max(values[name].sizeHint().width() for name, line in lines.items()
                                     if line.column == 0 and not line.across)
            for parts in sorted([*STEPS, NOTHING], key=lambda parts: parts.narrow):
                self._lay_out(parts)
                self._needs[parts] = self._need(parts)
            for name, text in texts.items():
                values[name].setText(text)
            self._lay_out(self.parts)
        return self._needs

    def _need(self, parts: Parts) -> QtCore.QSize:
        """Return the size that ``parts`` need as they are laid out now."""
        ui = self.viewer.ui
        for layout in self.viewer.findChildren(QtWidgets.QLayout):
            layout.invalidate()  # or Qt gives the sizes it kept until its next events
        ui.buttons.updateGeometry()
        shown = [part for part, on in self._hosts(parts).items() if on]
        if not ui.pickBar.isHidden():
            shown.append(ui.pickBar)
        captions = ui.canvasHost.minimumSizeHint().height() - SMALLEST  # those of Compare
        return QtCore.QSize(max((part.minimumSizeHint().width() for part in shown), default=0),
                            sum(part.sizeHint().height() + ui.layout.spacing() for part in shown)
                            + captions + ui.layout.spacing() + ui.colorbarHost.minimumHeight())

    # ----- showing ----------------------------------------------------------

    def _hosts(self, parts: Parts) -> dict[QtWidgets.QWidget, bool]:
        """Return the widgets that hold the lines and the buttons, and whether they are shown."""
        return {self.viewer.ui.infoHost: parts.columns > 0, self.viewer.ui.buttonsHost: parts.buttons}

    def _show(self, parts: Parts) -> None:
        ui = self.viewer.ui
        self.parts = parts
        self._lay_out(parts)
        for host, on in self._hosts(parts).items():
            host.setVisible(on)
        for panel in (ui.pannerHost, ui.magnifierHost):
            panel.setVisible(parts.panels)
        ui.layout.activate()

    def _lay_out(self, parts: Parts) -> None:
        """Put the lines, the panels and the slider in their places, and give the buttons their margins."""
        ui = self.viewer.ui
        grid, columns = ui.info, max(1, parts.columns)
        for number, (name, line) in enumerate(self.viewer.lines.items()):
            title, value = self._line(name)
            row, column = (number, 0) if columns == 1 else (line.row, 2 * line.column)
            grid.removeWidget(title)
            grid.removeWidget(value)
            grid.addWidget(title, row, column)
            grid.addWidget(value, row, column + 1, 1, 3 if line.across else 1)
        for column, panel in ((2, ui.pannerHost), (3, ui.magnifierHost)):
            grid.removeWidget(panel)
            if parts.panels:
                grid.addWidget(panel, 1, column, 6, 1, QtCore.Qt.AlignmentFlag.AlignTop)
        grid.setColumnMinimumWidth(1, self._first_column if columns == 2 else 0)  # so the second one never moves
        grid.setColumnStretch(1, 2 - columns)
        grid.setColumnStretch(3, columns - 1)
        row, place = (ui.sliderRow, 0) if parts.narrow else (ui.frameRow, 3)
        if row.indexOf(ui.frame) < 0:
            for other in (ui.sliderRow, ui.frameRow):
                other.removeWidget(ui.frame)
                other.removeWidget(ui.frameLabel)
            row.insertWidget(place, ui.frame, 1)
            row.insertWidget(place + 1, ui.frameLabel)
        rows = ui.regionButtons, ui.moreRegionButtons
        buttons = [item.widget() for row in rows for index in range(row.count()) if (item := row.itemAt(index))]
        half = (len(buttons) + 1) // 2 if parts.narrow else len(buttons)
        for number, button in enumerate(buttons):
            for row in rows:
                row.removeWidget(button)
            rows[number >= half].addWidget(button)
        self._make_narrow(parts.narrow)

    def _line(self, name: str) -> tuple[QtWidgets.QLabel, QtWidgets.QLabel]:
        """Return the title and the value of a line."""
        return getattr(self.viewer.ui, f"{name}ValueLabel"), getattr(self.viewer.ui, f"{name}Value")

    def _make_narrow(self, narrow: int) -> None:
        """Give the buttons their margins (the flat themes' style sheet asks for the property)."""
        for button in self.viewer.ui.buttonsHost.findChildren(QtWidgets.QToolButton):
            if (button.property("narrow") or 0) != narrow:
                button.setProperty("narrow", narrow)
                button.style().unpolish(button)
                button.style().polish(button)
