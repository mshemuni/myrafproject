"""The Light curve form: ``light_curve`` of one star of the list, compared with others, on many images.

It is the Photometry form with three things more: which star of the list is
which, by their numbers; where the images were taken, which the times need;
and the plot, which opens with the table. Both forms have the same settings for
how the stars are measured. Tracking has its own, and is on at first, as in
the library.

The observatory is the header calculator's, too. The numbers of the stars and
the target are not kept, as they belong to one set of images.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, cast

from PySide6 import QtWidgets

from myrafgui import style
from myrafgui.forms.base import Operation
from myrafgui.forms.header import EXPOSURE, LOCATION, PLACE, WEST_LONGITUDE, read_place, text_keywords
from myrafgui.forms.observatories import ObservatoryNames
from myrafgui.forms.photometry import StarsForm
from myrafgui.ui.ui_light_curve import Ui_LightCurve
from myrafgui.widgets import offer, search_list


def read_numbers(text: str, count: int) -> list[int]:
    """Return the stars typed as their numbers in a list of ``count``, separated by spaces or commas; from 0."""
    places = []
    for part in text.replace(",", " ").split():
        if not part.isdecimal() or not 1 <= int(part) <= count:
            raise ValueError(f"there is no star {part} in the list: it has 1 to {count}")
        places.append(int(part) - 1)
    return places


class LightCurveForm(StarsForm):
    """Follow a star through the images; its table and its plot open."""

    title = "Light curve"
    shared = (*StarsForm.shared, *PLACE)
    track_setting = "operations.light_curve.track"
    exposure = EXPOSURE

    def build(self) -> None:
        self.holder = QtWidgets.QWidget()
        self.more = Ui_LightCurve()
        self.more.setupUi(self.holder)  # drawn in one file; its parts go to their places in the other form
        super().build()
        form, more = self.form, self.more
        for box in (form.fwhmGauss, form.wide):  # not for a light curve
            form.optionsLayout.removeRow(box)
        form.track.setToolTip("The positions are given on one image, the reference; every other image is matched to "
                              "it, so the images need not be aligned")
        form.calgorithm.setToolTip("auto: centroid, with tracking or without (IRAF's calgorithm)")
        form.itime.setToolTip("Seconds, or the header keyword that has them (IRAF's itime). Empty: EXPTIME")
        form.starsLayout.addWidget(more.roles)
        form.tabsLayout.insertWidget(form.tabsLayout.indexOf(form.headersTab), more.timesTab)
        form.pages.addWidget(more.timesPage)
        style.set_role(more.timesTab, "switcher")
        more.timesTab.toggled.connect(lambda on: form.pages.setCurrentWidget(more.timesPage) if on else None)
        self.places = ObservatoryNames(self.main, more.location)
        search_list(more.target)
        cast(QtWidgets.QLineEdit, more.target.lineEdit()).setPlaceholderText(
            "the star, by the WCS; else RA and DEC of the header")

    def fields(self) -> Mapping[str, QtWidgets.QWidget]:
        return {**super().fields(), LOCATION: self.more.location, WEST_LONGITUDE: self.more.westLongitude}

    def _offer(self) -> None:
        super()._offer()
        offer(self.more.target, text_keywords(self.headers.header.cards))

    def _without_stars(self) -> str:
        return "Mark the star first, and then those to compare it with"

    def _stars(self) -> tuple[int, list[int], int | None]:
        """Return which positions of the list are the star, the comparison stars and the check star, if any."""
        count, more = len(self.positions.points()), self.more
        star, check = (read_numbers(field.text(), count) for field in (more.star, more.check))
        if len(star) > 1 or len(check) > 1:
            raise ValueError("give one number for the star, and one for the check star")
        star = star or [0]
        comparison = read_numbers(more.comparison.text(), count) or [
            place for place in range(count) if place not in (*star, *check)]
        if not comparison:
            raise ValueError("mark the star, and at least one more to compare it with")
        return star[0], comparison, check[0] if check else None

    def operation(self) -> Operation:
        star, comparison, check = self._stars()
        points, options = self.positions.points(), self._options()
        options |= {"itime": options["itime"] or EXPOSURE, "calgorithm": options["calgorithm"] or "centroid",
                    "target": self.more.target.currentText().strip() or None,
                    "location": read_place(self.more.location.currentText().strip()),
                    "west_longitude": self.more.westLongitude.isChecked()}
        return self._measuring(lambda images, reference: images.light_curve(
            points[star], [points[place] for place in comparison], None if check is None else points[check],
            reference=reference, **options))

    def done(self, result: Any) -> None:
        """Open the table and its plot, which starts with the difference in magnitude over the time."""
        self._show(result).plot()
