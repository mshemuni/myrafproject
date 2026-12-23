"""The status bar: the running job, its segmented progress, Cancel, and the cursor's position and value."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6 import QtCore, QtGui, QtWidgets

from myrafgui import style
from myrafgui.jobs import Job, Jobs


class SegmentedBar(QtWidgets.QWidget):
    """A progress bar with one segment per worker, each as wide as its share of the items."""

    GAP = 2

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.sizes: list[int] = []
        self.done: list[int] = []
        self.setFixedSize(220, 10)

    def start(self, sizes: Sequence[int]) -> None:
        """Begin at zero, with one segment of ``sizes[i]`` items per worker."""
        self.sizes = list(sizes)
        self.done = [0] * len(self.sizes)
        self._changed()

    def advance(self, segment: int) -> None:
        """Count one more item done in ``segment``."""
        if 0 <= segment < len(self.done):
            self.done[segment] = min(self.done[segment] + 1, self.sizes[segment])
            self._changed()

    def _changed(self) -> None:
        self.setToolTip(f"{sum(self.done)} of {sum(self.sizes)}")
        self.update()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802 (Qt's name)
        total = sum(self.sizes)
        if not total:
            return
        theme = style.colours()
        painter = QtGui.QPainter(self)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        room = self.width() - self.GAP * (len(self.sizes) - 1)
        left = 0.0
        for size, done in zip(self.sizes, self.done, strict=True):
            width = room * size / total
            painter.setBrush(QtGui.QColor(theme.checked))
            painter.drawRect(QtCore.QRectF(left, 0, width, self.height()))
            if done:
                painter.setBrush(QtGui.QColor(theme.accent))
                painter.drawRect(QtCore.QRectF(left, 0, width * done / size, self.height()))
            left += width + self.GAP
        painter.end()


class StatusBar(QtCore.QObject):
    """Fills the main window's status bar and follows its jobs."""

    def __init__(self, bar: QtWidgets.QStatusBar, jobs: Jobs) -> None:
        super().__init__(bar)
        self.jobs = jobs
        self.job = QtWidgets.QLabel(bar)
        self.progress = SegmentedBar(bar)
        self.cancel = QtWidgets.QPushButton("Cancel", bar)
        self.cursor = QtWidgets.QLabel(bar)
        self.source: QtCore.QObject | None = None  # the viewer the cursor was on last
        style.set_role(self.cursor, "value")
        for widget in (self.job, self.progress, self.cancel):
            bar.addWidget(widget)
        bar.addPermanentWidget(self.cursor)
        self.cancel.clicked.connect(self._cancel)
        jobs.job_queued.connect(self._queued)
        jobs.job_started.connect(self._started)
        jobs.job_finished.connect(self._finished)
        self._idle()

    def show_cursor(self, position: str = "", value: str = "") -> None:
        """Show the cursor's position and the pixel's value (nothing without a position)."""
        self.source = self.sender()
        self.cursor.setText(f"{position}   {value}".strip())

    def show_value(self, position: str, value: str) -> None:
        """Show the value of another image there; a viewer the cursor was not on last changes nothing."""
        if self.sender() is self.source:
            self.cursor.setText(f"{position}   {value}".strip())

    def _idle(self) -> None:
        for widget in (self.job, self.progress, self.cancel):
            widget.hide()

    def _queued(self, job: Job) -> None:
        """Follow ``job``'s progress from before it starts, so no step is missed."""
        job.reporter.started.connect(lambda desc, sizes: self.progress.start(sizes))
        job.reporter.advanced.connect(self.progress.advance)
        self._label()

    def _started(self, job: Job) -> None:
        self.progress.start([])
        self.cancel.setEnabled(True)
        for widget in (self.job, self.progress, self.cancel):
            widget.show()
        self._label()

    def _finished(self, job: Job) -> None:
        if self.jobs.current is None:
            self._idle()
        else:
            self._label()

    def _label(self) -> None:
        job = self.jobs.current
        if job is None:
            return
        waiting = self.jobs.waiting()
        self.job.setText(("Cancelling " if job.cancel.is_set() else "") + job.desc
                         + (f" ({waiting} waiting)" if waiting else ""))

    def _cancel(self) -> None:
        self.jobs.cancel()
        self.cancel.setEnabled(False)
        self._label()
