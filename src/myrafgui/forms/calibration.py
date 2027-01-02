"""The calibration forms: Reduce, CCDProc, Fix sky, Combine and Cosmic clean.

- Reduce (``reduce``) makes the masters of a night, and corrects its objects.
- CCDProc (``ccdproc``) corrects the files with a master zero, dark and flat,
  each chosen as in the other forms that take a second image.
- Fix sky (``fix_sky``) brings the sky of the files to one level.
- Combine (``combine`` and its zero, dark and flat kinds) makes one file from
  many. Each kind has its own options in the settings, IRAF's to begin with, but
  flats are scaled by their median.
- Cosmic clean (``cosmic_clean``) removes cosmic rays with L.A.Cosmic.

The options are kept under v3's setting keys, with v3's numbers for the
entries of its lists.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from PySide6 import QtWidgets

from myrafgui import references, style
from myrafgui.choosing import ImageBox, MasterBox, SkyBox
from myrafgui.forms.base import BaseForm, Operation, copies_in, name_entries, read_number
from myrafgui.jobs import warnings_of_the_library
from myrafgui.ui.ui_ccdproc import Ui_CCDProc
from myrafgui.ui.ui_combine import Ui_Combine
from myrafgui.ui.ui_cosmic_clean import Ui_CosmicClean
from myrafgui.ui.ui_fix_sky import Ui_FixSky
from myrafgui.ui.ui_reduce import Ui_Reduce
from myrafgui.widgets import align_labels
from myraflib.choices import COMBINE_PRESETS, MINREPLACE, REJECTIONS, SCALINGS
from myraflib.config import config
from myraflib.files import read_kernel
from myraflib.fits import Fits

KINDS = ("plain", "zero", "dark", "flat")  # COMBINE_PRESETS, as the form lists them
IRAF: dict[str, dict[str, Any]] = {  # what IRAF's tasks have otherwise than COMBINE_PRESETS
    "plain": {"zero": None}, "flat": {"scale": "mode"}}
SETTINGS = {"plain": "combine", "zero": "zerocombine", "dark": "darkcombine", "flat": "flatcombine"}  # and IRAF's tasks
METHODS = ("average", "average", "median", "sum")  # by v3's number: it listed average and mean, which are the same
CLIPPINGS = ("none", "sigclip", "minmax", "avsigclip")  # by v3's number; the last one is new in v4


class ReduceForm(BaseForm):
    """Make the masters of a night, and correct its objects with those that fit."""

    title = "Reduce"
    makes_images = True
    replaces = True

    def build(self) -> None:
        self.form = Ui_Reduce()
        self.form.setupUi(self.ui.body)
        style.set_role(self.form.note, "dim")
        self.zero, self.dark, self.flat = (MasterBox(self) for _ in range(3))
        self.form.zeroLayout.addWidget(self.zero)
        self.form.darkLayout.addWidget(self.dark)
        self.form.flatLayout.addWidget(self.flat)
        name_entries(self.form.reject, ("auto", *REJECTIONS))
        self.form.mastersButton.clicked.connect(lambda checked=False: self._browse_masters())
        self.warnings: list[str] = []

    def fields(self) -> Mapping[str, QtWidgets.QWidget]:
        return {**{f"operations.reduce.{kind}": box.ui.image for kind, box in self._boxes().items()},
                "operations.reduce.reject": self.form.reject}

    def values(self) -> dict[str, Any]:
        words = [box.setting(f"operations.reduce.{kind}") for kind, box in self._boxes().items()]
        return {"operations.reduce.reject": self.form.reject.currentData(),
                **{key: word for one in words for key, word in one.items()}}

    def _boxes(self) -> dict[str, MasterBox]:
        return {"zero": self.zero, "dark": self.dark, "flat": self.flat}

    def _browse_masters(self) -> None:
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Masters to", self.form.masters.text())
        if folder:
            self.form.masters.setText(folder)

    def outputs(self, save_to: Path, paths: Sequence[Path]) -> list[Path]:
        """Return the files that Run may write: which masters these are, only the headers of the images say."""
        typed = self.form.masters.text().strip()
        folder = Path(typed).expanduser() if typed else save_to / "masters"
        made = [kind for kind, box in self._boxes().items() if box.masters() == "auto"]
        return [*copies_in(save_to, paths), *(path for kind in made for path in sorted(folder.glob(f"{kind}*.fits")))]

    def operation(self) -> Operation:
        masters = {kind: box.masters() for kind, box in self._boxes().items()}
        reject, folder = self.form.reject.currentData(), self.form.masters.text().strip()
        save_to, chosen = self.folder(), self.main.files.targets()
        if save_to is None:
            raise ValueError("choose a folder in \"Save to\": the images themselves never change")
        paths = [] if chosen is None else chosen[1]
        if {path.resolve() for path in copies_in(save_to, paths)} & set(references.files_of(paths)):
            raise ValueError("the images are in this folder, and never change: choose another one in \"Save to\"")
        replace = any(path.exists() for path in self.outputs(save_to, paths))  # Run asks before it does
        self.warnings = warnings = []

        def reduce(images: Any, save_to: Path) -> Any:
            with warnings_of_the_library() as said:
                reduced = images.reduce(save_to, **masters, reject=None if reject == "auto" else reject,
                                        masters=Path(folder).expanduser() if folder else None, overwrite=replace)
            warnings.extend(said)
            return reduced

        return reduce

    def done(self, result: Any) -> None:
        """Say how many objects were corrected, and what was left out."""
        super().done(result)
        for text in self.warnings:
            self.main.show_message(f"{self.title}: {text}")


class CCDProcForm(BaseForm):
    """Correct the files with a master zero, dark and flat."""

    title = "CCDProc"
    makes_images = True

    def build(self) -> None:
        self.form = Ui_CCDProc()
        self.form.setupUi(self.ui.body)
        self.zero, self.dark, self.flat = (ImageBox(self, "none") for _ in range(3))
        self.form.zeroLayout.addWidget(self.zero)
        self.form.darkLayout.addWidget(self.dark)
        self.form.flatLayout.addWidget(self.flat)
        self.dark.changed.connect(self._update_fields)
        self._update_fields()

    def fields(self) -> Mapping[str, QtWidgets.QWidget]:
        return {"operations.ccdproc.exposure": self.form.exposure, "operations.ccdproc.force": self.form.force}

    def _update_fields(self) -> None:
        self.form.exposure.setEnabled(bool(self.dark.ui.image.currentText().strip()))

    def operation(self) -> Operation:
        zero, dark, flat = self.zero.path(), self.dark.path(), self.flat.path()
        if zero is None and dark is None and flat is None:
            raise ValueError("choose a zero, a dark or a flat")
        typed = self.form.exposure.currentText().strip()
        if dark is not None and not typed:
            raise ValueError("say what the dark is scaled by: auto, None or a keyword")
        exposure = {"none": None, "auto": "auto"}.get(typed.lower(), typed)
        force = self.form.force.isChecked()

        def correct(images: Any, save_to: Path | None) -> Any:
            masters = [None if path is None else Fits.from_path(path) for path in (zero, dark, flat)]
            return images.ccdproc(*masters, exposure=exposure, force=force, save_to=save_to)

        return correct


class FixSkyForm(BaseForm):
    """Bring the sky of the files to one level."""

    title = "Fix sky"
    makes_images = True

    def build(self) -> None:
        self.form = Ui_FixSky()
        self.form.setupUi(self.ui.body)
        style.set_role(self.form.note, "dim")
        self.zero = SkyBox(self)
        self.form.zeroLayout.addWidget(self.zero)

    def fields(self) -> Mapping[str, QtWidgets.QWidget]:
        return {"operations.fix_sky.zero": self.zero.ui.image}

    def values(self) -> dict[str, Any]:
        return self.zero.setting("operations.fix_sky.zero")

    def operation(self) -> Operation:
        zero = self.zero.level()
        if zero is None:
            raise ValueError("choose a level: with none there is nothing to do")
        return lambda images, save_to: images.fix_sky(zero, save_to=save_to)


class CombineForm(BaseForm):
    """Combine the files into one."""

    title = "Combine"
    makes_images = True
    one_file = True

    def build(self) -> None:
        self.form = Ui_Combine()
        self.form.setupUi(self.ui.body)
        style.set_role(self.form.note, "dim")
        self.zero = SkyBox(self)
        self.form.zeroLayout.addWidget(self.zero)
        self.zero.changed.connect(self._update_fields)
        self.form.kind.currentIndexChanged.connect(lambda row: self.load_settings())
        for box in (self.form.method, self.form.reject, self.form.scale):
            box.currentIndexChanged.connect(self._update_fields)
        for spin in (self.form.nlow, self.form.nhigh, self.form.nkeep):
            spin.valueChanged.connect(self._update_fields)
        for line in (self.form.lsigma, self.form.hsigma, self.form.exposure, self.form.blank, self.form.minreplace):
            line.textChanged.connect(self._update_fields)

    @property
    def kind(self) -> str:
        """The kind chosen: ``plain``, ``zero``, ``dark`` or ``flat``."""
        return KINDS[self.form.kind.currentIndex()]

    # ----- settings -----------------------------------------------------------

    def fields(self) -> Mapping[str, QtWidgets.QWidget]:
        """Return the fields of the kind chosen whose setting is what they hold; the lists have v3's numbers."""
        names = ("nlow", "nhigh", "nkeep", "lsigma", "hsigma", "blank")
        prefix = f"operations.combine.{SETTINGS[self.kind]}"
        return {**{f"{prefix}.{name}": getattr(self.form, name)
                   for name in (*names, "minreplace") if name in names or self.kind == "flat"},
                f"{prefix}.zero": self.zero.ui.image}

    def load_settings(self, read: Callable[[str], Any] | None = None) -> None:
        """Fill the fields with the options of the kind chosen."""
        read = read or config.get
        super().load_settings(read)
        prefix, preset = f"operations.combine.{SETTINGS[self.kind]}", COMBINE_PRESETS[self.kind]
        for box, name, names, own in ((self.form.method, "method", METHODS, preset["method"]),
                                      (self.form.reject, "clipping", CLIPPINGS, preset["reject"])):
            number = read(f"{prefix}.{name}")
            box.setCurrentText(names[number] if 0 <= number < len(names) else own)
        weight = read(f"{prefix}.weight").strip()
        scaling = "none" if weight.lower() in ("", "none", "custom") else weight if weight in SCALINGS else "exposure"
        self.form.scale.setCurrentText(scaling)
        self.form.exposure.setText(weight if scaling == "exposure" and weight != "exposure" else preset["exposure"])
        self._update_fields()

    def values(self) -> dict[str, Any]:
        """Return the options of the kind chosen."""
        prefix, scaling = f"operations.combine.{SETTINGS[self.kind]}", self.form.scale.currentText()
        weight = {"none": "None", "exposure": self.form.exposure.text().strip()}.get(scaling, scaling)
        values = super().values()
        del values[f"{prefix}.zero"]
        return {**values, **self.zero.setting(f"{prefix}.zero"),
                f"{prefix}.method": METHODS.index(self.form.method.currentText()),
                f"{prefix}.clipping": CLIPPINGS.index(self.form.reject.currentText()), f"{prefix}.weight": weight}

    # ----- fields -------------------------------------------------------------

    def _update_fields(self) -> None:
        """Enable the fields in use, and say which options are not IRAF's."""
        reject, scaling = self.form.reject.currentText(), self.form.scale.currentText()
        for widget in (self.form.nlow, self.form.nhigh):
            widget.setEnabled(reject == "minmax")
        for widget in (self.form.lsigma, self.form.hsigma):
            widget.setEnabled(reject in ("avsigclip", "sigclip"))
        self.form.nkeep.setEnabled(reject == "avsigclip")
        self.form.exposure.setEnabled(scaling == "exposure")
        self.form.minreplace.setEnabled(self.kind == "flat")
        task = SETTINGS[self.kind]
        try:
            changed = self._changed()
        except ValueError:
            changed = []  # half typed; Run says what is wrong
        self.form.note.setText(f"not as IRAF's {task}: {', '.join(changed)}" if changed else f"as IRAF's {task}")

    def options(self) -> dict[str, Any]:
        """Return the options in use, as ``combine`` takes them; raise ``ValueError`` to refuse."""
        reject, scaling = self.form.reject.currentText(), self.form.scale.currentText()
        options: dict[str, Any] = {"method": self.form.method.currentText(), "reject": reject, "scale": scaling,
                                   "zero": self.zero.level(),
                                   "blank": read_number(self.form.blank.text().strip(), "blank")}
        if reject == "minmax":
            options |= {"nlow": self.form.nlow.value(), "nhigh": self.form.nhigh.value()}
        if reject in ("avsigclip", "sigclip"):
            options |= {"lsigma": read_number(self.form.lsigma.text().strip(), "sigma below"),
                        "hsigma": read_number(self.form.hsigma.text().strip(), "sigma above")}
        if reject == "avsigclip":
            options["nkeep"] = self.form.nkeep.value()
        if scaling == "exposure":
            options["exposure"] = self.form.exposure.text().strip()
            if not options["exposure"]:
                raise ValueError("give the keyword of the exposure time")
        if self.kind == "flat":
            options["minreplace"] = read_number(self.form.minreplace.text().strip(), "lowest value")
        return options

    def _changed(self) -> list[str]:
        """Return the options in use that are not IRAF's for the kind chosen."""
        own = {**COMBINE_PRESETS[self.kind], "minreplace": MINREPLACE, **IRAF.get(self.kind, {})}
        return [name for name, value in self.options().items() if value != own[name]]

    # ----- running ------------------------------------------------------------

    def operation(self) -> Operation:
        options, kind, replace = self.options(), self.kind, self.file().exists()
        name = "combine" if kind == "plain" else f"{kind}_combine"
        return lambda images, save_to: getattr(images, name)(save_to, overwrite=replace, **options)

    def done(self, result: Any) -> None:
        """Put the combined image in the tree, or show it again where it is already."""
        if not self.show_file():
            assert self.save_to is not None
            self.main.add_files([self.save_to], f"Combine · {self.save_to.name}")


class CosmicCleanForm(BaseForm):
    """Remove cosmic rays with L.A.Cosmic."""

    title = "Cosmic clean"
    makes_images = True

    NUMBERS = {"sigclip": "sigma limit", "sigfrac": "neighbours", "objlim": "contrast", "gain": "gain",
               "readnoise": "read noise", "satlevel": "saturation", "psffwhm": "PSF FWHM", "psfbeta": "Moffat beta"}

    def build(self) -> None:
        self.form = Ui_CosmicClean()
        self.form.setupUi(self.ui.body)
        align_labels(self.form.detectionLayout, self.form.cleaningLayout)
        self.form.fsmode.currentIndexChanged.connect(self._update_fields)
        self.form.psfmodel.currentIndexChanged.connect(self._update_fields)
        self.form.kernel.textChanged.connect(self._update_fields)
        self.form.kernelButton.clicked.connect(lambda checked=False: self._browse_kernel())
        self._update_fields()

    def fields(self) -> Mapping[str, QtWidgets.QWidget]:
        names = (*self.NUMBERS, "niter", "sepmed", "cleantype", "fsmode", "psfmodel", "psfsize", "stars")
        return {**{f"edit.cosmic_clean.{name}": getattr(self.form, name) for name in names},
                "edit.cosmic_clean.gain_apply": self.form.gainApply}

    def _update_fields(self) -> None:
        """Enable the PSF's fields only while they are used."""
        convolve = self.form.fsmode.currentText() == "convolve"
        model = convolve and not self.form.kernel.text().strip()
        for widget in (self.form.kernel, self.form.kernelButton):
            widget.setEnabled(convolve)
        for widget in (self.form.psfmodel, self.form.psffwhm, self.form.psfsize):
            widget.setEnabled(model)
        self.form.psfbeta.setEnabled(model and self.form.psfmodel.currentText() == "moffat")

    def _browse_kernel(self) -> None:
        name, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Cosmic clean: choose a PSF", "",
                                                        "PSF (*.npy *.txt *.dat);;All files (*)")
        if name:
            self.form.kernel.setText(name)

    def operation(self) -> Operation:
        options: dict[str, Any] = {}
        for name, called in self.NUMBERS.items():
            field = getattr(self.form, name)
            if field.isEnabled():  # one not in use keeps the library's default
                options[name] = read_number(field.text().strip(), called)
        for name in ("cleantype", "fsmode", "psfmodel"):
            options[name] = getattr(self.form, name).currentText()
        options |= {"niter": self.form.niter.value(), "psfsize": self.form.psfsize.value(),
                    "sepmed": self.form.sepmed.isChecked(), "gain_apply": self.form.gainApply.isChecked(),
                    "stars": self.form.stars.isChecked()}
        kernel = self.form.kernel.text().strip() if self.form.kernel.isEnabled() else ""
        psfk = read_kernel(kernel) if kernel else None
        return lambda images, save_to: images.cosmic_clean(**options, psfk=psfk, save_to=save_to)
