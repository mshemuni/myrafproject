"""Choosing header keywords and their order: used by the Group by dialog and the Hselect form.

The upper list has every keyword offered, with a text after it (its value,
or how many values it has); the search box shows only those containing the
text typed. The ticked ones are in the lower list, in the order they were
ticked, and can be moved up and down there. Where typing is allowed, Enter in
the search box ticks the keyword typed, also one the list does not have.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from PySide6 import QtCore, QtWidgets

from myrafgui import style
from myrafgui.ui.ui_keywords import Ui_Keywords

KEY = QtCore.Qt.ItemDataRole.UserRole
ABSENT = "not in this header"


class KeywordPicker(QtWidgets.QWidget):
    """Two lists: the keywords offered, and those ticked in their order; see the module's description."""

    changed = QtCore.Signal()  # the keywords chosen, or their order

    def __init__(self, tip: str, order: str, typing: bool = False, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.ui = Ui_Keywords()
        self.ui.setupUi(self)
        style.set_role(self.ui.source, "dim")
        self.ui.source.hide()
        self.ui.keys.setToolTip(tip)
        self.ui.orderLabel.setText(order)
        self.ui.keys.itemChanged.connect(self._ticked)
        self.ui.search.textChanged.connect(self.filter)
        self.ui.up.clicked.connect(lambda: self.move_key(-1))
        self.ui.down.clicked.connect(lambda: self.move_key(1))
        if typing:
            self.ui.search.setPlaceholderText("Search keywords, or type one and press Enter")
            self.ui.search.returnPressed.connect(self.add_typed)

    def set_keywords(self, keywords: Mapping[str, str], source: str = "") -> None:
        """Offer ``keywords`` (each with the text after it) from ``source``; those chosen before stay chosen."""
        chosen = self.chosen()
        self.ui.keys.blockSignals(True)
        self.ui.keys.clear()
        for key, text in keywords.items():
            self._offer(key, text, key in chosen)
        for key in chosen:
            if key not in keywords:  # still listed, so it can be unticked
                self._offer(key, ABSENT, True)
        self.ui.keys.blockSignals(False)
        self.ui.source.setText(source)
        self.ui.source.setVisible(bool(source))
        self.filter(self.ui.search.text())

    def _offer(self, key: str, text: str, ticked: bool) -> None:
        item = QtWidgets.QListWidgetItem(f"{key}    {text}")
        item.setData(KEY, key)
        item.setFlags(item.flags() | QtCore.Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(QtCore.Qt.CheckState.Checked if ticked else QtCore.Qt.CheckState.Unchecked)
        self.ui.keys.addItem(item)

    def tick(self, *keys: str) -> None:
        """Tick ``keys`` (as clicking their boxes does)."""
        for index in range(self.ui.keys.count()):
            item = self.ui.keys.item(index)
            if item.data(KEY) in keys:
                item.setCheckState(QtCore.Qt.CheckState.Checked)

    def choose(self, keys: Sequence[str]) -> None:
        """Tick ``keys`` in this order and no others, adding those the list does not have."""
        for index in range(self.ui.keys.count()):
            self.ui.keys.item(index).setCheckState(QtCore.Qt.CheckState.Unchecked)
        for key in keys:
            self._add(key)

    def _add(self, key: str) -> None:
        """Tick ``key``, adding it when the list does not have it."""
        if key not in [self.ui.keys.item(index).data(KEY) for index in range(self.ui.keys.count())]:
            self._offer(key, ABSENT, False)
        self.tick(key)

    def chosen(self) -> list[str]:
        """Return the ticked keywords in the chosen order."""
        return [self.ui.order.item(index).text() for index in range(self.ui.order.count())]

    def add_typed(self) -> None:
        """Tick the keyword typed in the search box, adding it when the list does not have it."""
        key = self.ui.search.text().strip().upper()
        if not key:
            return
        self.ui.search.clear()
        self._add(key)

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
        self.changed.emit()

    def _ticked(self, item: QtWidgets.QListWidgetItem) -> None:
        key = str(item.data(KEY))
        present = self.chosen()
        if item.checkState() == QtCore.Qt.CheckState.Checked and key not in present:
            self.ui.order.addItem(key)
        elif item.checkState() != QtCore.Qt.CheckState.Checked and key in present:
            self.ui.order.takeItem(present.index(key))
        else:
            return
        self.changed.emit()
