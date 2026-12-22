"""The Align form: resample the chosen files onto a reference image's pixels (``align``), by their stars or WCS."""

from __future__ import annotations

from pathlib import Path

from myrafgui.choosing import ImageBox
from myrafgui.forms.base import BaseForm, Operation
from myrafgui.forms.geometry import ResamplingBox
from myrafgui.ui.ui_align import Ui_Align
from myrafgui.widgets import align_labels
from myraflib._geometry import ALIGN_METHODS
from myraflib.fits import Fits


class AlignForm(BaseForm):
    """Put the same stars on the same pixels in every image."""

    title = "Align"
    makes_images = True

    def build(self) -> None:
        self.form = Ui_Align()
        self.form.setupUi(self.ui.body)
        self.reference = ImageBox(self, "the first of the files")
        self.form.referenceLayout.addWidget(self.reference)
        self.resampling = ResamplingBox(self)
        self.form.boxLayout.addWidget(self.resampling)
        align_labels(self.form.alignLayout, self.resampling.ui.resamplingLayout)

    def operation(self, save_to: Path | None) -> Operation:
        path, options = self.reference.path(), self.resampling.options()
        method = ALIGN_METHODS[self.form.method.currentIndex()]
        chosen = self.main.files.targets()
        if path is None and chosen is not None and len(chosen[1]) == 1:
            raise ValueError("choose the reference: one file cannot be aligned onto itself")
        return lambda images: images.align(0 if path is None else Fits.from_path(path), method, **options,
                                           save_to=save_to)
