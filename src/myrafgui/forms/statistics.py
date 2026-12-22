"""The Statistics form: ``imstat`` of the chosen files, or their pixel values at given positions (``value``)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from myrafgui.forms.base import BaseForm, Operation
from myrafgui.ui.ui_statistics import Ui_Statistics


def parse_pixels(text: str) -> tuple[list[int], list[int]]:
    """Return the ``x`` and ``y`` of the pixels in ``text``, one ``x y`` or ``x, y`` per line (blank lines skipped)."""
    xs, ys = [], []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        match = re.fullmatch(r"\s*(\d+)\s*[\s,;]\s*(\d+)\s*", line)
        if match is None:
            raise ValueError(f"line {number}: {line.strip()!r} is not a pixel; type x y, whole numbers from 0")
        xs.append(int(match[1]))
        ys.append(int(match[2]))
    if not xs:
        raise ValueError("type the pixels to read, one x y per line")
    return xs, ys


class StatisticsForm(BaseForm):
    """Statistics of the images, or their values at some pixels; the table opens in a result window."""

    title = "Statistics"

    def build(self) -> None:
        self.form = Ui_Statistics()
        self.form.setupUi(self.ui.body)
        self.form.pixels.setEnabled(False)
        self.form.values.toggled.connect(self.form.pixels.setEnabled)

    def operation(self, save_to: Path | None) -> Operation:
        if not self.form.values.isChecked():
            return lambda images: images.imstat()
        xs, ys = parse_pixels(self.form.pixels.toPlainText())

        def value(images: Any) -> Any:
            return images.value(xs, ys)

        return value
