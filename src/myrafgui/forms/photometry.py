"""The Photometry form: ``photometry`` of the marked stars, as IRAF's ``phot``, with star tracking.

:class:`StarsForm` is what it shares with the Light curve form: the stars, how
they are measured, and the header keywords for the table. Both have the same
settings for these, and follow each other while both are open.

Without tracking, the same positions are measured on every image. With it,
they are given on one image, the reference, and followed through the others;
without positions, the reference's own stars are measured. The reference is
the image the stars were marked on unless another is chosen: the viewer may
have moved on to another frame since.

The options are kept in the settings under v3's keys, where v3 had them; the
stars and the reference are not, as they belong to one set of images.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, ClassVar, cast

from PySide6 import QtWidgets

from myrafgui import style
from myrafgui.choosing import ImageBox
from myrafgui.forms.base import BaseForm, Operation, name_entries, read_number
from myrafgui.forms.header import HeaderKeywords
from myrafgui.jobs import warnings_of_the_library
from myrafgui.picking import Point
from myrafgui.positions import PositionsBox
from myrafgui.results import ResultWindow
from myrafgui.ui.ui_photometry import Ui_Photometry
from myrafgui.widgets import offer, search_list
from myraflib.choices import CENTER_ALGORITHMS, SKY_ALGORITHMS
from myraflib.config import config
from myraflib.fits import Fits
from myraflib.utils import Fixer

SETTINGS = "operations.photometry"
ZMAG, APERTURES, HEADERS = "ZMag", f"{SETTINGS}.apertures", f"{SETTINGS}.headers_to_extract"
EXPOSURE_TIME = f"{SETTINGS}.exposure"
AUTO = "auto"  # the library's own choice of centring
PLACED = {"match": "matched", "wcs": "placed by the WCS", "none": "not matched", "skipped": "skipped"}


def read_apertures(text: str) -> list[float]:
    """Return the radii typed, separated by spaces or commas; raise ``ValueError`` when there is none."""
    radii = [read_number(part, "apertures") for part in text.replace(",", " ").split()]
    if not radii:
        raise ValueError("give the radius of an aperture, in pixels")
    return radii


class StarsForm(BaseForm):
    """What the forms Photometry and Light curve share; see the module's description."""

    shared = (ZMAG, APERTURES, HEADERS, EXPOSURE_TIME, *(f"{SETTINGS}.{name}" for name in (
        "annulus", "dannulus", "cbox", "epadu", "readnoise", "salgorithm", "calgorithm")))
    track_setting: ClassVar[str] = f"{SETTINGS}.track"
    exposure: ClassVar[str] = "1"  # what an empty field stands for

    def build(self) -> None:
        self.form = Ui_Photometry()
        self.form.setupUi(self.ui.body)
        self.tracked = False  # whether the last run tracked the stars
        self.warnings: list[str] = []  # what the library said in the last run
        self.ui.formLayout.setStretchFactor(self.ui.body, 1)  # the list takes the window's free height
        for page, button in enumerate((self.form.starsTab, self.form.optionsTab, self.form.headersTab)):
            style.set_role(button, "switcher")
            button.toggled.connect(lambda on, page=page: self.form.pages.setCurrentIndex(page) if on else None)
        style.set_role(self.form.note, "dim")
        self.reference = ImageBox(self, "")
        self.form.referenceLayout.addWidget(self.reference)
        self.positions = PositionsBox(self)
        self.form.positionsLayout.addWidget(self.positions)
        self.headers = HeaderKeywords(self.main, "Tick the keywords to add to the table, as KEYWORD_hea")
        self.form.headersLayout.addWidget(self.headers)
        name_entries(self.form.salgorithm, SKY_ALGORITHMS)
        name_entries(self.form.calgorithm, (AUTO, *CENTER_ALGORITHMS))
        for box in (self.form.itime, self.form.epadu):
            search_list(box)
        cast(QtWidgets.QLineEdit, self.form.itime.lineEdit()).setPlaceholderText(self.exposure)
        self.headers.header.changed.connect(self._offer)
        self.form.track.toggled.connect(self._update_fields)
        self.form.calgorithm.currentIndexChanged.connect(self._update_fields)
        self.reference.changed.connect(self._update_fields)
        self.positions.picker.changed.connect(self._update_fields)
        self._offer()
        self._update_fields()

    # ----- settings -----------------------------------------------------------

    def fields(self) -> Mapping[str, QtWidgets.QWidget]:
        """Return the fields whose setting is what they hold."""
        names = {"annulus": self.form.annulus, "dannulus": self.form.dannulus, "cbox": self.form.cbox,
                 "epadu": self.form.epadu, "readnoise": self.form.readnoise, "salgorithm": self.form.salgorithm,
                 "calgorithm": self.form.calgorithm}
        return {ZMAG: self.form.zmag, EXPOSURE_TIME: self.form.itime, self.track_setting: self.form.track,
                **{f"{SETTINGS}.{name}": field for name, field in names.items()}}

    def load_settings(self, read: Callable[[str], Any] | None = None) -> None:
        super().load_settings(read)
        for key in (APERTURES, HEADERS):
            self._load_setting(key, read or config.get)

    def _load_setting(self, key: str, read: Callable[[str], Any]) -> None:
        """Show a setting; v3's empty list of apertures and its exposure "None" stand for IRAF's defaults."""
        if key == APERTURES:
            self.form.apertures.setText(" ".join(str(radius) for radius in read(key) or config.default(key)))
        elif key == HEADERS:
            self.headers.choose([str(name) for name in read(key)])
        else:
            super()._load_setting(key, read)
            if key == EXPOSURE_TIME and self.form.itime.currentText().strip().lower() == "none":
                self.form.itime.setEditText("")

    def values(self) -> dict[str, Any]:
        return {**super().values(), APERTURES: read_apertures(self.form.apertures.text()),
                HEADERS: self.headers.chosen()}

    # ----- fields -------------------------------------------------------------

    def _offer(self) -> None:
        """Offer the keywords with a number, of the file last clicked in the tree, for the exposure and the gain."""
        numbers = [key for key, (value, _) in self.headers.header.cards.items()
                   if isinstance(value, int | float) and not isinstance(value, bool)]
        offer(self.form.itime, [key for key in numbers if "EXP" in key or "TIME" in key])
        offer(self.form.epadu, [key for key in numbers if "GAIN" in key or "EPADU" in key])

    def _update_fields(self) -> None:
        """Enable the fields in use, and say which image the positions are on."""
        track, marked = self.form.track.isChecked(), self._marked_on()
        self.reference.setEnabled(track)
        self.form.referenceLabel.setEnabled(track)
        cast(QtWidgets.QLineEdit, self.reference.ui.image.lineEdit()).setPlaceholderText(
            "the first of the files" if marked is None else f"{marked.name}, where the stars were marked")
        note = ""
        if track and marked is not None:
            try:
                other = self.reference.path()
            except ValueError:
                other = None  # half typed; Run says what is wrong
            if other not in (None, marked):
                note = f"The stars were marked on {marked.name}: they are taken as positions on the reference"
        elif not self.positions.points():
            note = self._without_stars()
        self.form.note.setText(note)
        self.form.note.setVisible(bool(note))
        centring = self.form.calgorithm.currentText()
        self.form.cbox.setEnabled(centring == "centroid" or centring == AUTO and self._auto_centres())

    def _without_stars(self) -> str:
        """Return what to say while the list is empty."""
        return ""

    def _auto_centres(self) -> bool:
        """Return whether the library centres the stars when it may choose."""
        return True

    def _marked_on(self) -> Path | None:
        """Return the image the stars were marked on, if there are any and it is known."""
        return self.positions.picker.marked_on if self.positions.points() else None

    # ----- running ------------------------------------------------------------

    def _options(self) -> dict[str, Any]:
        """Return how the stars are measured, as the library takes it; raise ``ValueError`` to refuse.

        What the library is to choose itself is ``None``: the centring, and an exposure that was not given.
        """
        form = self.form

        def number(field: QtWidgets.QLineEdit, name: str) -> float:
            return read_number(field.text().strip(), name)

        def number_or_key(box: QtWidgets.QComboBox, name: str) -> float | str:
            value = Fixer.text_value(box.currentText())
            if isinstance(value, bool) or value == "":
                raise ValueError(f"give the {name}: a number, or a header keyword")
            return cast("float | str", value)

        centring, given = form.calgorithm.currentText(), bool(form.itime.currentText().strip())
        return {
            "apertures": read_apertures(form.apertures.text()), "annulus": number(form.annulus, "sky ring's radius"),
            "dannulus": number(form.dannulus, "sky ring's width"), "salgorithm": form.salgorithm.currentText(),
            "calgorithm": None if centring == AUTO else centring, "cbox": number(form.cbox, "centring box"),
            "zmag": number(form.zmag, "zero point"),
            "itime": number_or_key(form.itime, "exposure time") if given else None,
            "epadu": number_or_key(form.epadu, "gain"), "readnoise": number(form.readnoise, "read noise"),
            "headers": self.headers.chosen(), "track": form.track.isChecked(),
        }

    def _measuring(self, measure: Callable[[Any, Fits | int], Any]) -> Operation:
        """Return the operation that calls ``measure`` with the images and the reference, and keeps the warnings."""
        self.tracked = self.form.track.isChecked()
        path = (self.reference.path() or self._marked_on()) if self.tracked else None
        self.warnings = warnings = []

        def run(images: Any) -> Any:
            with warnings_of_the_library() as said:
                table = measure(images, 0 if path is None else Fits.from_path(path))
            warnings.extend(said)
            return table

        return run

    def _show(self, result: Any) -> ResultWindow:
        """Open the table; show the warnings, and after tracking how the images were placed."""
        window = self.main.show_table(result, f"{self.title} · {self.subject}")
        for text in self.warnings:
            self.main.show_message(f"{self.title}: {text}")
        if self.tracked:
            counts = Counter(result.meta["tracking"].values())
            placed = ", ".join(f"{counts[how]} {words}" for how, words in PLACED.items() if counts[how])
            self.main.show_message(f"{self.title}: {len(self.paths)} image(s): {placed}")
        return window


class PhotometryForm(StarsForm):
    """Measure stars; the table opens in a result window."""

    title = "Photometry"

    def fields(self) -> Mapping[str, QtWidgets.QWidget]:
        return {**super().fields(), f"{SETTINGS}.fwhm_gauss": self.form.fwhmGauss, f"{SETTINGS}.wide": self.form.wide}

    def _without_stars(self) -> str:
        return "No position given: the reference's own stars are measured" if self.form.track.isChecked() else ""

    def _auto_centres(self) -> bool:
        return self.form.track.isChecked()

    def use(self, points: list[Point], path: Path) -> None:
        """Measure ``points`` of the image ``path`` (a result table's "Use in Photometry")."""
        self.form.starsTab.setChecked(True)
        self.positions.use(points, path)

    def operation(self) -> Operation:
        points, options = self.positions.points(), self._options()
        if not points and not options["track"]:
            raise ValueError("mark the stars to measure, or track those of a reference image")
        options |= {"fwhm_gauss": self.form.fwhmGauss.isChecked(), "wide": self.form.wide.isChecked()}
        return self._measuring(
            lambda images, reference: images.photometry(points or None, reference=reference, **options))

    def done(self, result: Any) -> None:
        """Open the table; after tracking, mark the stars where they were measured."""
        window = self._show(result)
        if self.tracked:
            window.show_marks()
