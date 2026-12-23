"""Small widgets shared by the main window and the forms."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, cast

from PySide6 import QtCore, QtGui, QtWidgets

from myrafgui import style
from myrafgui.jobs import Job, JobFunction, Jobs


def align_labels(*layouts: QtWidgets.QFormLayout) -> None:
    """Give the labels of several form layouts one width, so the fields of all of them line up."""
    role = QtWidgets.QFormLayout.ItemRole.LabelRole
    items = [layout.itemAt(row, role) for layout in layouts for row in range(layout.rowCount())]
    labels = [label for item in items if item is not None and (label := item.widget()) is not None]
    width = max(label.sizeHint().width() for label in labels)
    for label in labels:
        label.setMinimumWidth(width)


def search_list(box: QtWidgets.QComboBox) -> None:
    """While typing in an editable combo box, list its entries that contain the text."""
    completer = cast(QtWidgets.QCompleter, box.completer())  # an editable box has one
    completer.setFilterMode(QtCore.Qt.MatchFlag.MatchContains)
    completer.setCompletionMode(QtWidgets.QCompleter.CompletionMode.PopupCompletion)


def offer(box: QtWidgets.QComboBox, texts: Sequence[str]) -> None:
    """List ``texts`` in an editable combo box, keeping what is typed in it."""
    typed = box.currentText()
    box.blockSignals(True)
    box.clear()
    box.addItems(list(texts))
    box.setCurrentIndex(-1)
    box.setEditText(typed)
    box.blockSignals(False)


class NoWheel(QtCore.QObject):
    """Stop the mouse wheel from changing fields it only passes over: it turns those with the focus.

    For fields whose changes are stored at once.
    """

    def __init__(self, parent: QtCore.QObject, fields: Sequence[QtWidgets.QWidget]) -> None:
        super().__init__(parent)
        for field in fields:
            field.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)  # the wheel alone gives no focus
            field.installEventFilter(self)

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:  # noqa: N802 (Qt's name)
        if event.type() != QtCore.QEvent.Type.Wheel or not isinstance(watched, QtWidgets.QWidget) or watched.hasFocus():
            return False
        event.ignore()
        return True


class Toaster(QtWidgets.QFrame):
    """A short message over the bottom right corner of its parent, gone after a few seconds or a click.

    With ``buttons`` (a text and what it does) it stays until one is pressed.
    Several messages stand above each other, the oldest at the bottom.
    """

    def __init__(self, parent: QtWidgets.QWidget, message: str, error: bool = False, timeout: int = 6000,
                 buttons: Sequence[tuple[str, Callable[[], object]]] = ()) -> None:
        super().__init__(parent)
        self.setObjectName("toaster")
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setFrameShape(QtWidgets.QFrame.Shape.StyledPanel)
        self.setAutoFillBackground(True)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        self.label = QtWidgets.QLabel(message, self)
        self.label.setWordWrap(True)
        self.label.setMaximumWidth(420)
        if error:
            self.label.setStyleSheet("color: palette(bright-text);")
            palette = self.palette()
            palette.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor("#a33"))
            self.setPalette(palette)  # for the themes without a style sheet
            style.set_role(self, "error")
        layout.addWidget(self.label)
        self.buttons = [self._button(text, slot) for text, slot in buttons]
        if self.buttons:
            row = QtWidgets.QHBoxLayout()
            row.addStretch(1)
            for button in self.buttons:
                row.addWidget(button)
            layout.addLayout(row)
        self.timer = QtCore.QTimer(self, singleShot=True, interval=timeout)
        self.timer.timeout.connect(self.close)
        parent.installEventFilter(self)

    def _button(self, text: str, slot: Callable[[], object]) -> QtWidgets.QPushButton:
        """Return a button that closes the message and calls ``slot``."""
        button = QtWidgets.QPushButton(text, self)
        button.clicked.connect(lambda checked=False: (self.close(), slot()))
        return button

    @classmethod
    def show_message(cls, parent: QtWidgets.QWidget, message: str, error: bool = False, timeout: int = 6000,
                     buttons: Sequence[tuple[str, Callable[[], object]]] = ()) -> Toaster:
        """Show ``message`` on ``parent`` and return the toaster."""
        toaster = cls(parent, message, error, timeout, buttons)
        toaster.adjustSize()
        toaster.show()
        toaster.raise_()
        cls.arrange(parent)
        if not buttons:
            toaster.timer.start()
        return toaster

    @staticmethod
    def arrange(parent: QtWidgets.QWidget) -> None:
        """Put the messages of ``parent`` above each other in its bottom right corner, the oldest at the bottom."""
        bottom = parent.height() - 12
        for toaster in parent.findChildren(Toaster, options=QtCore.Qt.FindChildOption.FindDirectChildrenOnly):
            if not toaster.isHidden():
                toaster.move(max(0, parent.width() - toaster.width() - 12), max(0, bottom - toaster.height()))
                bottom = toaster.y() - 6

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:  # noqa: N802 (Qt's name)
        if event.type() == QtCore.QEvent.Type.Resize and isinstance(watched, QtWidgets.QWidget):
            self.arrange(watched)
        return False

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:  # noqa: N802 (Qt's name)
        """Let the messages above move down."""
        super().closeEvent(event)
        self.hide()
        if (parent := self.parentWidget()) is not None:
            self.arrange(parent)

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802 (Qt's name)
        if not self.buttons:
            self.close()


class JobDialog(QtWidgets.QProgressDialog):
    """A modal progress dialog for one job: the window is disabled until the job ends; Cancel stops it.

    The job's progress (``Reporter.advance``) moves the bar one step per item.
    Cancel sets the job's cancel event; the dialog stays up ("Cancelling…")
    until the job has stopped.
    """

    def __init__(self, parent: QtWidgets.QWidget, jobs: Jobs, title: str, label: str, total: int) -> None:
        super().__init__(label, "Cancel", 0, total, parent)
        self.setWindowTitle(title)
        self.setWindowModality(QtCore.Qt.WindowModality.WindowModal)
        self.setMinimumDuration(0)
        self.setAutoClose(False)
        self.setAutoReset(False)
        self.jobs = jobs
        self.job: Job | None = None
        self.ended = False
        self.canceled.connect(self._cancel)

    def run(self, desc: str, fn: JobFunction, on_result: Callable[[Any], object],
            on_error: Callable[[BaseException], object],
            on_cancelled: Callable[[], object] | None = None) -> Job:
        """Show the dialog and run ``fn`` as a job; each callback runs after the dialog closed."""
        self.setValue(0)
        self.show()

        def prepare(job: Job) -> None:
            job.reporter.advanced.connect(lambda segment: self.setValue(self.value() + 1))

        def ended(callback: Callable[..., object]) -> Callable[..., None]:
            def call(*args: Any) -> None:
                self._end()
                callback(*args)
            return call

        self.job = self.jobs.submit(desc, fn, on_result=ended(on_result), on_error=ended(on_error),
                                    on_cancelled=ended(on_cancelled or (lambda: None)), prepare=prepare)
        return self.job

    def _cancel(self) -> None:
        if self.job is not None:
            self.job.cancel.set()
        self.setLabelText("Cancelling…")
        self.show()  # QProgressDialog hides itself on Cancel: stay up until the job stops

    def _end(self) -> None:
        """Close without counting as a Cancel (QProgressDialog emits ``canceled`` when closed)."""
        self.ended = True
        self.canceled.disconnect(self._cancel)
        self.hide()
