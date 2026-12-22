"""The header forms: Header (headers and history) and Hselect (chosen keywords). They only read.

- Header shows, in a result window, the headers of the chosen files
  (``header``), the operations MYRaf recorded in them or every ``HISTORY``
  card (``history``), or every card as text, ``COMMENT`` and ``HISTORY``
  included (``pure_header``). The library leaves out the keywords that only
  describe the pixel array (``BITPIX``, ``NAXIS``...).
- Hselect shows chosen keywords of the chosen files (``hselect``), one row
  per file and keyword; one a file lacks keeps an empty row. The keywords
  offered are those of the file last clicked in the tree, with its values;
  others can be typed.

Editing headers is the Hedit window's (:mod:`myrafgui.hedit`).
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from astropy.table import QTable
from PySide6 import QtCore, QtWidgets

from myrafgui.forms.base import BaseForm, Operation
from myrafgui.hedit import read_cards, show_value
from myrafgui.keywords import KeywordPicker
from myrafgui.ui.ui_header import Ui_Header
from myraflib.fitsarray import FitsArray

logger = logging.getLogger(__name__)


def cards_table(images: FitsArray) -> QTable:
    """Return every header card as text, one row per card: ``image, card``."""
    rows = [(label, line.rstrip()) for label, header in zip(images.labels(), images.pure_header(), strict=True)
            for line in header.tostring(sep="\n", endcard=False, padding=False).rstrip().split("\n")]
    return QTable(rows=rows, names=("image", "card"), dtype=(str, str))


class HeaderForm(BaseForm):
    """The files' headers or their history, in a result window."""

    title = "Header"

    def build(self) -> None:
        self.form = Ui_Header()
        self.form.setupUi(self.ui.body)
        self.showing = self.title  # what the last run read, for the result's title

    def operation(self, save_to: Path | None) -> Operation:
        if self.form.myrafHistory.isChecked():
            self.showing = "MYRaf history"
            return lambda images: images.history()
        if self.form.allHistory.isChecked():
            self.showing = "HISTORY"
            return lambda images: images.history(myraf_only=False)
        if self.form.cards.isChecked():
            self.showing = "Header cards"
            return cards_table
        self.showing = self.title
        return lambda images: images.header()

    def done(self, result: Any) -> None:
        if len(result):
            self.main.show_table(result, f"{self.showing} · {self.subject}")
        else:
            self.main.show_message(f"{self.showing}: nothing in {self.subject}")


class HselectForm(BaseForm):
    """Chosen header keywords of the files, in a result window."""

    title = "Hselect"

    def build(self) -> None:
        self.picker = KeywordPicker("Tick the keywords to show", "Order in the table", typing=True)
        layout = QtWidgets.QVBoxLayout(self.ui.body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.picker)
        self.ui.formLayout.setStretchFactor(self.ui.body, 1)  # the lists take the window's free height
        self.shown: Path | None = None
        self._pending = False
        self.main.files.selection_changed.connect(self._tree_changed)
        self.main.files_changed.connect(self._files_changed)
        self._offer()

    def _tree_changed(self) -> None:
        """Offer the keywords of the file clicked, once the tree has settled."""
        if not self._pending:
            self._pending = True
            QtCore.QTimer.singleShot(0, self, self._follow)

    def _follow(self) -> None:
        self._pending = False
        path = self.main.files.current_file()
        if path is not None and path != self.shown:
            self._offer()

    def _files_changed(self, paths: Sequence[Path]) -> None:
        if self.shown in paths:
            self._offer()

    def _offer(self) -> None:
        """List the keywords of the file last clicked in the tree, with their values."""
        path = self.main.files.current_file() or self.shown
        if path is None:
            self.picker.set_keywords({}, "Click a file to list its keywords")
            return
        self.shown = path
        try:
            cards = read_cards(path)
        except Exception as exc:
            logger.warning("cannot read the header of %s: %s", path, exc)
            self.picker.set_keywords({}, f"{path.name}: cannot be read ({exc})")
            return
        self.picker.set_keywords({key: show_value(value) for key, (value, _) in cards.items()},
                                 f"Keywords of {path.name}")

    def operation(self, save_to: Path | None) -> Operation:
        keys = self.picker.chosen()
        if not keys:
            raise ValueError("tick the keywords to show, or type one and press Enter")
        return lambda images: images.hselect(keys)
