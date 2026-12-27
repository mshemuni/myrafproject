"""The Statistics form: ``imstat`` of the chosen files, what they are (``info``), or their pixel values (``value``)."""

from __future__ import annotations

from typing import Any

import numpy as np

from myrafgui.forms.base import BaseForm, Operation
from myrafgui.positions import PositionsBox
from myrafgui.ui.ui_statistics import Ui_Statistics


class StatisticsForm(BaseForm):
    """Statistics of the images, what they are, or their values at some pixels; the table opens in a result window."""

    title = "Statistics"

    def build(self) -> None:
        self.form = Ui_Statistics()
        self.form.setupUi(self.ui.body)
        self.positions = PositionsBox(self)
        self.form.positionsLayout.addWidget(self.positions)
        self.ui.formLayout.setStretchFactor(self.ui.body, 1)  # the list takes the window's free height
        self.positions.setEnabled(False)
        self.form.values.toggled.connect(self._values)
        self.form.info.toggled.connect(self.form.stars.setEnabled)

    def _values(self, on: bool) -> None:
        self.positions.setEnabled(on)
        if not on:
            self.positions.finish()

    def operation(self) -> Operation:
        if self.form.info.isChecked():
            stars = self.form.stars.isChecked()
            return lambda images: images.info(stars)
        if not self.form.values.isChecked():
            return lambda images: images.imstat()
        points = self.positions.points()
        if not points:
            raise ValueError("give the positions to read: pick them on the image, or type x and y")
        xs, ys = np.floor(np.asarray(points).T + 0.5).astype(int)  # the pixel each position is in

        def value(images: Any) -> Any:
            return images.value(xs, ys)

        return value
