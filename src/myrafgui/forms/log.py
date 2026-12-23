"""Tools → Log: what MYRaf wrote to its log file, in the settings folder (``app.setup_logging``).

The text follows the file while the window is open. A full log is set aside and
a new one started; the newest one set aside is shown too, so that the entries
from just before stay in sight. How much MYRaf writes is a setting
(Tools → Settings); here the entries can only be filtered.
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from PySide6 import QtCore, QtGui, QtWidgets

from myrafgui import style
from myrafgui.app import LOG_BACKUPS, LOG_FILE
from myrafgui.forms.base import ToolWindow
from myrafgui.ui.ui_log import Ui_Log
from myraflib.config import config

if TYPE_CHECKING:
    from myrafgui.main_window import MainWindow

LEVELS = (0, logging.WARNING, logging.ERROR)  # the lowest level each choice of the list shows
START = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3} (\w+) ")  # an entry's first line (``app.LOG_FORMAT``)


class Entry(NamedTuple):
    """An entry of the log: one line, or more with a traceback."""

    level: int
    text: str


class LogWindow(ToolWindow):
    """Show MYRaf's log; see the module's description."""

    title = "Log"

    def __init__(self, window: MainWindow) -> None:
        super().__init__(window)
        self.ui = Ui_Log()
        self.ui.setupUi(self)
        ui = self.ui
        self.path = config.folder / LOG_FILE
        self.entries: list[Entry] = []
        self.offset = 0  # how much of the file has been read
        self.file: tuple[int, int] | None = None  # which file that was: a new one takes its name when it is full
        ui.text.setFont(QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont))
        style.set_role(ui.summary, "dim")
        self.typing = QtCore.QTimer(self, singleShot=True, interval=200)  # filter once the typing pauses
        self.typing.timeout.connect(self._show)
        ui.filter.textChanged.connect(lambda text: self.typing.start())
        ui.level.currentIndexChanged.connect(lambda index: self._show())
        ui.copyButton.clicked.connect(lambda checked=False: self.copy())
        ui.saveButton.clicked.connect(lambda checked=False: self.save())
        ui.folderButton.clicked.connect(lambda checked=False: self.open_folder())
        ui.clearButton.clicked.connect(lambda checked=False: self.clear())
        self.timer = QtCore.QTimer(self, interval=1000)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        self._start_over()

    # ----- reading ----------------------------------------------------------------

    def _tick(self) -> None:
        if self.isVisible():
            self.reread()

    def reread(self) -> None:
        """Show what was written since the last time."""
        try:
            now = self.path.stat()
        except OSError:  # no log yet, or it was deleted
            if self.file is not None:
                self._start_over()
            return
        if (now.st_dev, now.st_ino) != self.file or now.st_size < self.offset:
            self._start_over()
        elif now.st_size > self.offset:
            count = len(self.entries)
            if self._add(self._read(self.path)):  # it went on with the last entry shown
                self._show()
            else:
                self._append(self.entries[count:])

    def _start_over(self) -> None:
        """Read the newest log set aside, then the one written now."""
        self.entries, self.offset, self.file = [], 0, None
        self._add(self._read(self.path.with_name(f"{LOG_FILE}.1")))
        self.offset, self.file = 0, None
        self._add(self._read(self.path))
        self._show()

    def _read(self, path: Path) -> str:
        """Return the whole lines of ``path`` after ``offset``, and move that behind them."""
        try:
            with path.open("rb") as stream:
                which = path.stat()  # as reread asks: not every system says the same of an open file
                stream.seek(self.offset)
                new = stream.read()
        except OSError:
            return ""
        end = new.rfind(b"\n") + 1  # what follows is still being written
        self.offset, self.file = self.offset + end, (which.st_dev, which.st_ino)
        return new[:end].decode("utf-8", errors="replace").replace("\r\n", "\n")

    def _add(self, text: str) -> bool:
        """Add the entries of ``text``; return whether it went on with the last one there was."""
        known, count, went_on = logging.getLevelNamesMapping(), len(self.entries), False
        for line in text.split("\n")[:-1]:
            start = START.match(line)
            if start is None and self.entries:  # a traceback, or the rest of a longer message
                last = self.entries.pop()
                self.entries.append(Entry(last.level, f"{last.text}\n{line}"))
                went_on = went_on or len(self.entries) == count
            else:
                self.entries.append(Entry(known.get(start[1], 0) if start is not None else 0, line))
        return went_on

    # ----- showing ----------------------------------------------------------------

    def _chosen(self, entries: list[Entry]) -> list[str]:
        """Return the texts of the entries of the level chosen that hold every word of the filter."""
        lowest, words = LEVELS[self.ui.level.currentIndex()], self.ui.filter.text().lower().split()
        return [entry.text for entry in entries
                if entry.level >= lowest and all(word in entry.text.lower() for word in words)]

    def _show(self) -> None:
        """Show the entries the filters leave, the newest in sight."""
        texts = self._chosen(self.entries)
        self.shown = len(texts)
        self.ui.text.setPlainText("\n".join(texts))
        self.ui.text.moveCursor(QtGui.QTextCursor.MoveOperation.End)
        self.ui.text.horizontalScrollBar().setValue(0)
        self._count()

    def _append(self, entries: list[Entry]) -> None:
        """Show new entries below the others; the text follows them only when its end was in sight."""
        if texts := self._chosen(entries):
            self.shown += len(texts)
            self.ui.text.appendPlainText("\n".join(texts))
        self._count()

    def _count(self) -> None:
        total = len(self.entries)
        entries = "entry" if total == 1 else "entries"
        self.ui.summary.setText(f"{total} {entries}" if self.shown == total else f"{self.shown} of {total} {entries}")

    # ----- the buttons ------------------------------------------------------------

    def copy(self) -> None:
        """Copy the selected text, or all that is shown."""
        text = self.ui.text
        if text.textCursor().hasSelection():
            text.copy()
        else:
            QtWidgets.QApplication.clipboard().setText(text.toPlainText())

    def save(self) -> None:
        """Write what is shown to a file."""
        name, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save the log", "myraf-log.txt", "Text (*.txt)")
        if not name:
            return
        try:
            Path(name).write_text(self.ui.text.toPlainText() + "\n", encoding="utf-8")
        except OSError as exc:
            self.main.show_message(f"{self.title}: {exc}", error=True)
            return
        self.main.show_message(f"{self.title}: {self.shown} entries saved to {Path(name).name}")

    def open_folder(self) -> None:
        """Open the folder of the log in the system's file manager."""
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(self.path.parent)))

    def clear(self) -> None:
        """Empty the log and delete the ones set aside, after asking."""
        if not self.ask("Empty MYRaf's log? What it holds cannot be brought back."):
            return
        try:
            for number in range(1, LOG_BACKUPS + 1):
                self.path.with_name(f"{LOG_FILE}.{number}").unlink(missing_ok=True)
            if self.path.exists():
                os.truncate(self.path, 0)  # MYRaf goes on writing to the same file
        except OSError as exc:
            self.main.show_message(f"{self.title}: {exc}", error=True)
        self._start_over()
