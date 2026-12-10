"""The Hedit window: a header table, Key / Value / Comment boxes, Delete and Add/Update (like MYRaf 3's).

- Opened from the file tree (Edit header… on a group or on selected files)
  after the files' headers are read behind the modal progress dialog.
- The table lists every keyword of the files (COMMENT and HISTORY left out),
  with its value and comment. A keyword whose value differs between files
  shows how many values it has; one missing from some files says in how
  many it is. Keywords describing the pixel array (``BITPIX``, ``NAXIS``...)
  are shown dimmed and cannot be selected.
- Rows are selected whole, several at a time. Clicking one row puts its key,
  value and comment in the boxes.
- Below: Key, Value and Comment boxes. "Value from key" swaps the Value box
  for a list of "KEY = value": each file then gets that key's value from its
  own header (IRAF's ``(keyword)``).
- Delete removes the selected keys from every file. Add/Update (or Enter in
  a box) writes Key = Value / Comment to every file.
- Edits change the files themselves; the first one asks for confirmation.
  They run behind the modal progress dialog; Cancel stops before the next
  file. Afterwards the headers are read again and the table refreshed.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6 import QtCore, QtGui, QtWidgets

from myrafgui import style
from myrafgui.groupby import SKIPPED
from myrafgui.jobs import Reporter
from myrafgui.ui.ui_hedit import Ui_Hedit
from myrafgui.widgets import JobDialog
from myraflib._storage import STORAGE_KEYWORDS
from myraflib.errors import Cancelled
from myraflib.fits import Fits
from myraflib.utils import Checker, Fixer

if TYPE_CHECKING:
    from myrafgui.main_window import MainWindow

logger = logging.getLogger(__name__)

Cards = dict[str, tuple[Any, str]]  # keyword: (value, comment), in header order
KEY_ROLE = QtCore.Qt.ItemDataRole.UserRole + 20


def read_cards(path: Path) -> Cards:
    """Return a file's header cards (COMMENT, HISTORY and blank cards left out)."""
    header = Fits.from_path(path).pure_header()
    return {key: (header[key], header.comments[key]) for key in header if key not in SKIPPED}


def read_all(paths: Sequence[Path], progress: Reporter, cancel: threading.Event) -> list[Cards]:
    """Read every file's cards, in order; raise ``Cancelled`` when ``cancel`` is set."""
    headers = []
    progress.start("Reading headers", [len(paths)])
    try:
        for path in paths:
            if cancel.is_set():
                raise Cancelled("reading headers cancelled")
            headers.append(read_cards(path))
            progress.advance(0)
    finally:
        progress.close()
    return headers


@dataclass
class EditResult:
    """What an edit did: each file's cards read again (``None`` if unreadable), and the failures."""

    headers: list[Cards | None] = field(default_factory=list)
    failed: list[tuple[Path, str]] = field(default_factory=list)
    cancelled: bool = False


def edit_files(paths: Sequence[Path], keys: Sequence[str], value: Any, comment: str | None, delete: bool,
               progress: Reporter, cancel: threading.Event, copy: bool = False) -> EditResult:
    """Set ``keys`` to ``value`` (or delete them) in each file, in place; a failing file does not stop the rest.

    With ``copy`` the value is a keyword: each file gets that keyword's value.
    Cancel stops before the next file; files already edited stay edited.
    """
    result = EditResult()
    progress.start("Editing headers", [len(paths)])
    try:
        for path in paths:
            if cancel.is_set():
                result.cancelled = True
                break
            try:
                if delete:
                    Fits.from_path(path).hedit(list(keys), delete=True)
                else:
                    Fits.from_path(path).hedit(list(keys), value, comment, value_is_key=copy)
            except Exception as exc:
                logger.warning("hedit %s on %s failed: %s", ", ".join(keys), path, exc)
                result.failed.append((path, str(exc)))
            progress.advance(0)
        for path in paths:
            try:
                result.headers.append(read_cards(path))
            except Exception as exc:
                logger.warning("cannot read the header of %s again: %s", path, exc)
                result.headers.append(None)
    finally:
        progress.close()
    return result


def show_value(value: Any) -> str:
    """Return a header value as the table shows it."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


@dataclass
class Row:
    """One keyword across the files: its value (if all files agree), first comment, and counts."""

    key: str
    value: Any
    comment: str
    present: int
    values: int

    def value_text(self) -> str:
        """Return the value, or how many values there are when files differ."""
        return f"({self.values} values)" if self.values > 1 else show_value(self.value)

    def tip(self, total: int) -> str:
        """Return a note for the value cell: missing from some files, or different values."""
        if self.present < total:
            return f"in {self.present} of {total} files"
        return f"differs between files ({self.values} values)" if self.values > 1 else ""


def rows(headers: Sequence[Cards]) -> list[Row]:
    """Return one :class:`Row` per keyword, in order of first appearance."""
    found: dict[str, Row] = {}
    seen: dict[str, list[Any]] = {}
    for header in headers:
        for key, (value, comment) in header.items():
            if key not in found:
                found[key] = Row(key, value, comment, 0, 0)
                seen[key] = []
            row = found[key]
            row.present += 1
            row.comment = row.comment or comment
            if not any(value == other and type(value) is type(other) for other in seen[key]):
                seen[key].append(value)
            row.values = len(seen[key])
    return list(found.values())


class HeditWindow(QtWidgets.QWidget):
    """Edit the headers of many files; see the module's description."""

    edited = QtCore.Signal()

    def __init__(self, window: MainWindow, paths: Sequence[Path], headers: Sequence[Cards]) -> None:
        super().__init__()
        self.ui = Ui_Hedit()
        self.ui.setupUi(self)
        self.main = window
        self.paths = list(paths)
        self.headers: list[Cards] = [dict(header) for header in headers]
        self.confirmed = False
        self.dialog: JobDialog | None = None
        header = self.ui.table.horizontalHeader()
        header.setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        header.setMinimumSectionSize(90)
        style.set_role(self.ui.summary, "dim")
        self.ui.table.itemSelectionChanged.connect(self._selection_changed)
        self.ui.key.textChanged.connect(self._update_buttons)
        for box in (self.ui.key, self.ui.value, self.ui.comment):
            box.returnPressed.connect(self.save)
        self.ui.saveButton.clicked.connect(self.save)
        self.ui.source.setVisible(False)
        self.ui.fromKey.toggled.connect(self._from_key_toggled)
        self.ui.source.currentIndexChanged.connect(self._update_buttons)
        self.ui.deleteButton.clicked.connect(self.delete)
        shortcut = QtGui.QShortcut(QtGui.QKeySequence(QtCore.Qt.Key.Key_Delete), self.ui.table)
        shortcut.setContext(QtCore.Qt.ShortcutContext.WidgetShortcut)
        shortcut.activated.connect(self.delete)
        self._fill()
        self.ui.table.setColumnWidth(1, 160)

    # ----- the table --------------------------------------------------------

    def _fill(self) -> None:
        """Fill the table from ``headers``."""
        table = self.ui.table
        table.blockSignals(True)
        table.clearSelection()
        listed = rows(self.headers)
        table.setRowCount(len(listed))
        dim = QtGui.QColor(style.colours().dim)
        total = len(self.headers)
        for index, row in enumerate(listed):
            fixed = row.key in STORAGE_KEYWORDS
            for column, text in enumerate([row.key, row.value_text(), row.comment]):
                item = QtWidgets.QTableWidgetItem(text)
                item.setData(KEY_ROLE, row.key)
                if fixed:  # describes the pixel array: shown, not selectable
                    item.setFlags(QtCore.Qt.ItemFlag.ItemIsEnabled)
                    item.setForeground(dim)
                    item.setToolTip("Describes the pixel array; it cannot be edited")
                elif column == 1 and row.tip(total):
                    item.setToolTip(row.tip(total))
                    if row.values > 1:
                        item.setForeground(dim)
                table.setItem(index, column, item)
        table.blockSignals(False)
        source = self.ui.source
        chosen = source.currentData()
        source.blockSignals(True)
        source.clear()
        for row in listed:
            source.addItem(f"{row.key} = {row.value_text()}", row.key)
        found = source.findData(chosen)
        source.setCurrentIndex(found if found >= 0 else 0)
        source.blockSignals(False)
        self._update_buttons()

    def selected_keys(self) -> list[str]:
        """Return the keys of the selected rows, in table order."""
        table = self.ui.table
        indexes = sorted({index.row() for index in table.selectionModel().selectedRows()})
        return [str(table.item(row, 0).data(KEY_ROLE)) for row in indexes]

    def select(self, *keys: str) -> None:
        """Select the rows of ``keys`` (others deselected)."""
        table = self.ui.table
        selection = QtCore.QItemSelection()
        for row in range(table.rowCount()):
            if table.item(row, 0).data(KEY_ROLE) in keys:
                selection.select(table.model().index(row, 0), table.model().index(row, 2))
        table.selectionModel().select(selection, QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect)

    def _from_key_toggled(self, on: bool) -> None:
        """Swap the Value box for the list of keys to copy from."""
        self.ui.value.setVisible(not on)
        self.ui.source.setVisible(on)
        self._update_buttons()

    def _selection_changed(self) -> None:
        """One row selected: put its key, value and comment in the boxes."""
        keys = self.selected_keys()
        if len(keys) == 1:
            row = next(row for row in rows(self.headers) if row.key == keys[0])
            self.ui.key.setText(row.key)
            self.ui.value.setText("" if row.values > 1 else show_value(row.value))
            self.ui.comment.setText(row.comment)
        self._update_buttons()

    # ----- buttons ----------------------------------------------------------

    def key(self) -> str:
        """Return the keyword typed, upper case."""
        return self.ui.key.text().strip().upper()

    def _refusal(self) -> str:
        """Return why the typed key cannot be saved, or ``""``."""
        if not self.key():
            return ""
        try:
            Checker.editable_keyword(self.key(), STORAGE_KEYWORDS)
        except ValueError as exc:
            return str(exc)
        return ""

    def _busy(self) -> bool:
        return self.dialog is not None and not self.dialog.ended

    def _update_buttons(self) -> None:
        keys = self.selected_keys()
        refusal = self._refusal()
        busy = self._busy()
        self.ui.deleteButton.setEnabled(bool(keys) and not busy)
        source_ok = not self.ui.fromKey.isChecked() or self.ui.source.currentData() is not None
        self.ui.saveButton.setEnabled(bool(self.key()) and not refusal and not busy and source_ok)
        count = len(self.paths)
        if refusal:
            self.ui.summary.setText(refusal)
        elif keys:
            self.ui.summary.setText(f"{len(keys)} selected · {count} file(s)")
        else:
            self.ui.summary.setText(f"{self.ui.table.rowCount()} keywords · {count} file(s)")

    # ----- editing ----------------------------------------------------------

    def confirm(self, text: str) -> bool:
        """Ask the user; return whether they said yes (tests replace this)."""
        answer = QtWidgets.QMessageBox.question(self, "Edit headers", text)
        return answer == QtWidgets.QMessageBox.StandardButton.Yes

    def save(self) -> JobDialog | None:
        """Add/Update: write Key = Value / Comment to every file (asks once before the first edit); return the dialog.

        With "Value from key" each file gets the chosen key's value from its own header.
        """
        key = self.key()
        refusal = self._refusal()
        if not key or refusal:
            self.main.show_message(refusal or "Type a key", error=bool(refusal))
            return None
        copy = self.ui.fromKey.isChecked()
        if copy and self.ui.source.currentData() is None:
            self.main.show_message("Pick the key to take the value from")
            return None
        value = self.ui.source.currentData() if copy else Fixer.text_value(self.ui.value.text())
        comment = self.ui.comment.text().strip() or None
        return self._edit(f"Add/Update {key}", [key], value, comment, delete=False, copy=copy)

    def delete(self) -> JobDialog | None:
        """Remove the selected keys from every file; return the dialog."""
        keys = self.selected_keys()
        if not keys:
            self.main.show_message("Select the keys to delete")
            return None
        return self._edit(f"Delete {', '.join(keys)}", keys, None, None, delete=True)

    def _edit(self, action: str, keys: list[str], value: Any, comment: str | None,
              delete: bool, copy: bool = False) -> JobDialog | None:
        if self._busy():
            return None
        count = len(self.paths)
        if not self.confirmed:
            if not self.confirm(f"{action} in {count} file(s)? This changes the files themselves."):
                return None
            self.confirmed = True
        dialog = JobDialog(self.main, self.main.jobs, "Edit headers", f"{action} in {count} file(s)…", count)
        self.dialog = dialog
        self._update_buttons()
        dialog.run("Edit headers",
                   lambda progress, cancel: edit_files(self.paths, keys, value, comment, delete, progress, cancel,
                                                       copy),
                   on_result=lambda result: self._done(action, keys, delete, result),
                   on_error=lambda exc: self._failed(action, exc))
        return dialog

    def _done(self, action: str, keys: list[str], delete: bool, result: EditResult) -> None:
        for index, header in enumerate(result.headers):
            if header is not None:
                self.headers[index] = header
        self._fill()
        if not delete:
            self.select(*keys)
        if result.cancelled:
            self.main.show_message(f"{action}: cancelled")
        elif result.failed:
            names = ", ".join(f"{path.name} ({reason})" for path, reason in result.failed[:3])
            more = f" and {len(result.failed) - 3} more" if len(result.failed) > 3 else ""
            self.main.show_message(f"{action}: {len(result.failed)} file(s) failed: {names}{more}", error=True)
        # success says nothing: the refreshed table shows the result
        self.edited.emit()

    def _failed(self, action: str, exc: BaseException) -> None:
        self._update_buttons()
        self.main.show_message(f"{action} failed: {exc}", error=True)
