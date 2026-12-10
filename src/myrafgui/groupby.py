"""Group by: split a group by one or more header keywords.

The group's headers are read once, as a job behind a modal dialog with
Cancel. The Group by dialog then lists every keyword with how many values it
has across the group (keywords with one value only last), lets the user tick
several, order them, and shows how many groups the choice makes.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from PySide6 import QtCore, QtWidgets

from myrafgui.jobs import Reporter
from myrafgui.ui.ui_group_by import Ui_GroupByDialog
from myraflib.errors import Cancelled
from myraflib.fits import Fits

SKIPPED = ("", "COMMENT", "HISTORY")
KEY = QtCore.Qt.ItemDataRole.UserRole

Headers = list[dict[str, Any]]


def read_header(path: Path) -> dict[str, Any]:
    """Return a file's header as ``{keyword: value}`` (no COMMENT, HISTORY or blank cards)."""
    header = Fits.from_path(path).pure_header()
    return {key: header[key] for key in header.keys() if key not in SKIPPED}


def read_headers(paths: Sequence[Path], progress: Reporter, cancel: threading.Event) -> Headers:
    """Read every file's header, in order; raise ``Cancelled`` when ``cancel`` is set."""
    headers = []
    progress.start("Reading headers", [len(paths)])
    try:
        for path in paths:
            if cancel.is_set():
                raise Cancelled("group by cancelled")
            headers.append(read_header(path))
            progress.advance(0)
    finally:
        progress.close()
    return headers


def value_counts(headers: Headers) -> dict[str, int]:
    """Return each keyword (in order of first appearance) with how many values it has; missing counts as one."""
    keys = list(dict.fromkeys(key for header in headers for key in header))
    return {key: len({_hashable(header.get(key)) for header in headers}) for key in keys}


def split(headers: Headers, keys: Sequence[str]) -> dict[tuple[Any, ...], list[int]]:
    """Return ``{values: positions}``: the files sharing each combination of values, in order of first appearance."""
    groups: dict[tuple[Any, ...], list[int]] = {}
    for position, header in enumerate(headers):
        groups.setdefault(tuple(_hashable(header.get(key)) for key in keys), []).append(position)
    return groups


def _hashable(value: Any) -> Any:
    try:
        hash(value)
    except TypeError:
        return repr(value)
    return value


class GroupByDialog(QtWidgets.QDialog):
    """Choose the keywords to group by: tick several, order them, and see how many groups they make."""

    def __init__(self, parent: QtWidgets.QWidget, headers: Headers) -> None:
        super().__init__(parent)
        self.ui = Ui_GroupByDialog()
        self.ui.setupUi(self)
        self.headers = headers
        self.ok = self.ui.buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Ok)
        self.ok.setText("Group")
        counts = value_counts(headers)
        ordered = [key for key in counts if counts[key] > 1] + [key for key in counts if counts[key] <= 1]
        for key in ordered:
            count = counts[key]
            item = QtWidgets.QListWidgetItem(f"{key}    {count} value" + ("" if count == 1 else "s"))
            item.setData(KEY, key)
            item.setFlags(item.flags() | QtCore.Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(QtCore.Qt.CheckState.Unchecked)
            self.ui.keys.addItem(item)
        self.ui.keys.itemChanged.connect(self._ticked)
        self.ui.search.textChanged.connect(self.filter)
        self.ui.up.clicked.connect(lambda: self.move_key(-1))
        self.ui.down.clicked.connect(lambda: self.move_key(1))
        self.ui.buttons.accepted.connect(self.accept)
        self.ui.buttons.rejected.connect(self.reject)
        self._update()

    def tick(self, *keys: str) -> None:
        """Tick ``keys`` (as clicking their boxes does)."""
        for index in range(self.ui.keys.count()):
            item = self.ui.keys.item(index)
            if item.data(KEY) in keys:
                item.setCheckState(QtCore.Qt.CheckState.Checked)

    def chosen(self) -> list[str]:
        """Return the ticked keywords in the chosen order."""
        return [self.ui.order.item(index).text() for index in range(self.ui.order.count())]

    def filter(self, text: str) -> None:
        """Show only the keywords containing ``text`` (case ignored)."""
        text = text.strip().upper()
        for index in range(self.ui.keys.count()):
            item = self.ui.keys.item(index)
            item.setHidden(text not in str(item.data(KEY)))

    def move_key(self, step: int) -> None:
        """Move the selected keyword of the order up (-1) or down (+1)."""
        row = self.ui.order.currentRow()
        target = row + step
        if row < 0 or not 0 <= target < self.ui.order.count():
            return
        item = self.ui.order.takeItem(row)
        self.ui.order.insertItem(target, item)
        self.ui.order.setCurrentRow(target)
        self._update()

    def _ticked(self, item: QtWidgets.QListWidgetItem) -> None:
        key = str(item.data(KEY))
        present = self.chosen()
        if item.checkState() == QtCore.Qt.CheckState.Checked and key not in present:
            self.ui.order.addItem(key)
        elif item.checkState() != QtCore.Qt.CheckState.Checked and key in present:
            self.ui.order.takeItem(present.index(key))
        self._update()

    def _update(self) -> None:
        keys = self.chosen()
        if keys:
            count = len(split(self.headers, keys))
            self.ui.summary.setText(f"Makes {count} group" + ("" if count == 1 else "s"))
        else:
            self.ui.summary.setText("Tick one or more keywords")
        self.ok.setEnabled(bool(keys))
