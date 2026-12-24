"""Draw the pictures in ``docs/images`` again: ``python docs/pictures.py`` (needs ``myraf[gui]``).

Each one is made by the steps its page describes. No window appears on the screen, and your
own settings are not used. Names after the command draw only these: ``python docs/pictures.py stars hedit``.
"""

from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
from PIL import Image

if TYPE_CHECKING:
    from PySide6 import QtWidgets

IMAGES = Path(__file__).parent / "images"
SIDE = 320  # the simulated images are squares of this many pixels
FWHM = 4.0


def shrink(path: Path, width: int, colours: int = 256) -> None:
    """Make a picture at most ``width`` pixels wide, with few enough colours for a small file."""
    with Image.open(path) as opened:
        picture = opened.convert("RGB")
    if picture.width > width:
        picture = picture.resize((width, round(picture.height * width / picture.width)), Image.Resampling.LANCZOS)
    picture.quantize(colours, kmeans=1).save(path, optimize=True)  # kmeans: rare colours stay as they are


def side_by_side(left: Path, right: Path, name: str) -> None:
    """Join two pictures, on the colour the left one has in its corner."""
    with Image.open(left) as opened, Image.open(right) as other:
        one, two = opened.convert("RGB"), other.convert("RGB")
    size = one.width + 16 + two.width, max(one.height, two.height)
    both = Image.new("RGB", size, one.getpixel((2, one.height - 3)))
    both.paste(one, (0, 0))
    both.paste(two, (one.width + 16, 0))
    both.save(IMAGES / name)
    shrink(IMAGES / name, both.width)


# ----- images to work on --------------------------------------------------------


def simulate(path: Path, changed: float = 1.0, shift: tuple[float, float] = (0.0, 0.0), **header: Any) -> Path:
    """Write an image of the same 40 stars; the first one is ``changed`` times as bright, all are moved by ``shift``."""
    from astropy.io import fits

    places = np.random.default_rng(4)
    xs, ys = places.uniform(20, SIDE - 20, (2, 40)) + np.array(shift)[:, None]
    peaks = 10 ** places.uniform(2.3, 4.0, 40)
    xs[0], ys[0], peaks[0] = 150 + shift[0], 170 + shift[1], 6000 * changed
    noise = np.random.default_rng(len(list(path.parent.iterdir())))
    rows, columns = np.mgrid[:SIDE, :SIDE]
    data = np.full((SIDE, SIDE), 500.0)
    for x, y, peak in zip(xs, ys, peaks, strict=True):
        data += peak * np.exp(-4 * np.log(2) * ((columns - x) ** 2 + (rows - y) ** 2) / FWHM ** 2)
    cards = fits.Header({"OBJECT": "simulated", "EXPTIME": 60.0, **header})
    fits.PrimaryHDU(noise.poisson(data).astype(np.float32), cards).writeto(path)
    return path


def observing_run(folder: Path) -> list[Path]:
    """Write a few zeros, darks, flats and images in two filters."""
    kinds = [("zero", "", 0.0)] * 3 + [("dark", "", 60.0)] * 3 + [
        ("flat", band, 5.0) for band in "VVRR"] + [("object", band, 60.0) for band in "VRVR"]
    return [simulate(folder / f"night1-{number:03}.fits", EXPTIME=exposure, IMAGETYP=kind,
                     **({"FILTER": band} if band else {}))
            for number, (kind, band, exposure) in enumerate(kinds, start=1)]


# ----- the window ---------------------------------------------------------------


class Session:
    """MYRaf's window, and what is needed to use it from here."""

    def __init__(self, folder: Path, width: int = 1600, height: int = 960) -> None:
        from myrafgui import app

        self.folder = folder
        self.main = app.create_window()
        self.main.resize(width, height)
        self.main.show()

    def settle(self) -> None:
        """Let the window work until it has nothing to do."""
        from PySide6 import QtCore

        loop = QtCore.QEventLoop()
        timer = QtCore.QTimer(interval=100)
        quiet = [0]

        def look() -> None:
            quiet[0] = 0 if self.main.jobs.busy() else quiet[0] + 1
            if quiet[0] == 4:
                loop.quit()

        timer.timeout.connect(look)
        timer.start()
        loop.exec()
        timer.stop()

    def load(self, paths: list[Path]) -> QtWidgets.QTreeWidgetItem:
        """Import files, select their group and return it."""
        self.main.import_files(paths)
        self.settle()
        group = self.main.files.groups()[-1]
        self.main.files.tree.setCurrentItem(group)
        return group

    def windows(self, kind: str) -> list[QtWidgets.QMdiSubWindow]:
        """Return the open windows whose content is a ``kind``."""
        return [sub for sub in self.main.ui.mdi.subWindowList() if type(sub.widget()).__name__ == kind]

    def tool(self, name: str, kind: str) -> Any:
        """Open a tool from its menu and return its form."""
        self.main.tools[name].trigger()
        return self.windows(kind)[0].widget()

    def quiet(self) -> None:
        """Take the messages away."""
        from myrafgui.widgets import Toaster

        for note in self.main.findChildren(Toaster):
            note.close()
        self.settle()

    def picture(self, name: str, *places: tuple[QtWidgets.QMdiSubWindow, int, int, int, int]) -> None:
        """Put windows at their ``x, y, width, height`` and draw the part of the area they take."""
        from PySide6 import QtCore

        whole = QtCore.QRect()
        for sub, *place in places:
            sub.setGeometry(*place)
            sub.raise_()
            whole = whole.united(QtCore.QRect(*place))
        self.quiet()
        self.main.ui.mdi.viewport().grab(whole).save(str(IMAGES / name))
        shrink(IMAGES / name, whole.width())

    def close(self) -> None:
        """Close the window."""
        self.main.close()


# ----- the pictures -------------------------------------------------------------


def stars(folder: Path) -> None:
    """The sample image with its stars marked (Getting started, in Python)."""
    from myraflib import Fits

    image = Fits.sample()
    found = image.daofind(fwhm=5, threshold=10)
    measured = image.photometry(found, apertures=5, calgorithm="centroid")
    image.show(output=IMAGES / "stars.png", sources=measured[measured["flag"] == ""])
    shrink(IMAGES / "stars.png", 640)


def window(folder: Path) -> None:
    """The window after detection and photometry (Getting started, in the window)."""
    from myraflib import Fits

    session = Session(folder)
    main = session.main
    path = folder / "horsehead.fits"
    Fits.sample().save(path)
    item = session.load([path]).child(0)
    main.files.tree.setCurrentItem(item)
    main.files.tree.itemDoubleClicked.emit(item, 0)
    session.settle()
    detection = session.tool("Detection", "DetectionForm")
    detection.form.find.setCurrentText("stars (daofind)")
    detection.form.fwhm.setText("5")
    detection.form.daofindThreshold.setText("10")
    detection.ui.runButton.click()
    session.settle()
    session.windows("ResultWindow")[0].widget().ui.photometryButton.click()
    session.settle()
    photometry = session.windows("PhotometryForm")[0].widget()
    photometry.form.optionsTab.click()
    photometry.form.apertures.setText("5")
    photometry.ui.runButton.click()
    session.settle()
    found, measured = session.windows("ResultWindow")
    measured.widget().ui.marksButton.click()
    for sub in (*session.windows("DetectionForm"), found):
        sub.close()
    width, height = main.ui.mdi.width(), main.ui.mdi.height()
    viewer = session.windows("Viewer")[0]
    viewer.widget().ui.groupZoom.click()
    viewer.setGeometry(0, 0, 640, height)
    session.windows("PhotometryForm")[0].setGeometry(640, 0, width - 640, 470)
    measured.setGeometry(640, 470, width - 640, height - 470)
    session.quiet()
    main.grab().save(str(IMAGES / "window.png"))
    shrink(IMAGES / "window.png", main.width())
    session.close()


def groups(folder: Path) -> None:
    """A group split by two keywords: the window that asks for them, and the list after it (Files and groups)."""
    from PySide6 import QtCore

    from myrafgui.groupby import GroupByDialog, read_header

    session = Session(folder)
    files, keys = session.main.files, ["IMAGETYP", "FILTER"]
    paths = observing_run(folder)
    group = session.load(paths)
    headers = [read_header(path) for path in paths]
    dialog = GroupByDialog(session.main, headers)
    dialog.picker.choose(keys)
    dialog.show()
    session.settle()
    dialog.grab().save(str(folder / "dialog.png"))
    dialog.close()
    files.group_by(group, keys, headers)
    session.main.ui.dockFiles.setMinimumWidth(300)
    session.quiet()
    last = files.groups()[-1]
    end = files.tree.visualItemRect(last.child(last.childCount() - 1)).bottom() + 8
    files.tree.viewport().grab(QtCore.QRect(0, 0, files.tree.viewport().width(), end)).save(str(folder / "tree.png"))
    session.close()
    side_by_side(folder / "dialog.png", folder / "tree.png", "gui-groups.png")


def viewer(folder: Path) -> None:
    """An image with the mouse on a star (Looking at images)."""
    from PySide6 import QtCore, QtGui, QtWidgets

    from myraflib import Fits

    session = Session(folder)
    Fits.sample().save(folder / "horsehead.fits")
    session.load([folder / "horsehead.fits"])
    session.main.files.display()
    session.settle()
    sub = session.windows("Viewer")[0]
    sub.setGeometry(0, 0, 640, 860)
    sub.widget().ui.groupScale.click()
    session.settle()
    view = sub.widget().canvas
    x, y = view.get_canvas_xy(341, 345)
    place = QtCore.QPointF(x / view.ratio, y / view.ratio)
    none = QtCore.Qt.MouseButton.NoButton
    QtWidgets.QApplication.sendEvent(view.get_widget(), QtGui.QMouseEvent(
        QtCore.QEvent.Type.MouseMove, place, view.get_widget().mapToGlobal(place), none, none,
        QtCore.Qt.KeyboardModifier.NoModifier))
    session.picture("gui-viewer.png", (sub, 0, 0, 640, 860))
    session.close()


def compare(folder: Path) -> None:
    """Two images of a field in which one star changed, and their difference (Looking at images)."""
    session = Session(folder)
    first, second = simulate(folder / "monday.fits"), simulate(folder / "friday.fits", changed=0.3)
    session.main.compare(first, second).ui.difference.click()
    sub = session.windows("CompareViewer")[0]
    session.picture("gui-compare.png", (sub, 0, 0, 1000, 640))
    session.close()


def calibrate(folder: Path) -> None:
    """Combining flats, and correcting images (Calibrating)."""
    session = Session(folder)
    files = session.main.files
    masters = [simulate(folder / f"{kind}.fits") for kind in ("zero", "dark", "flat-V")]
    files.group_by(session.load(observing_run(folder)), ["IMAGETYP", "FILTER"])
    combine = session.tool("Combine", "CombineForm")
    combine.form.kind.setCurrentText("flat")
    combine.ui.folder.setText("flat-V.fits")
    correct = session.tool("CCDProc", "CCDProcForm")
    for box, master in zip((correct.zero, correct.dark, correct.flat), masters, strict=True):
        box.ui.image.setEditText(master.name)
    correct.ui.folder.setText("calibrated")
    for form, group in ((combine, "flat · V"), (correct, "object · V")):
        files.tree.setCurrentItem(next(item for item in files.groups() if files.name(item).endswith(group)))
        form.parentWidget().setGeometry(0, 0, 480, 470)
        session.settle()
        form.parentWidget().grab().save(str(folder / f"{form.title}.png"))
    session.close()
    side_by_side(folder / "Combine.png", folder / "CCDProc.png", "gui-calibrate.png")


def picking(folder: Path) -> None:
    """Marking stars for the Photometry form (Measuring)."""
    session = Session(folder)
    session.load([simulate(folder / "night1-011.fits")])
    form = session.tool("Photometry", "PhotometryForm")
    form.positions.pick()
    session.settle()
    image = session.windows("Viewer")[0]
    picker = form.positions.picker
    picker.snap_action.setChecked(True)
    for x, y in brightest(form.positions.picker.data(), 6):
        picker.place(x, y, 5)
    picker.select([1])
    session.picture("gui-picking.png", (session.windows("PhotometryForm")[0], 0, 0, 520, 760),
                    (image, 520, 0, 640, 760))
    session.close()


def brightest(data: Any, count: int) -> list[tuple[float, float]]:
    """Return the positions of the first simulated star and of the brightest others."""
    data = np.array(data)
    places = [(150.0, 170.0)]
    rows, columns = np.mgrid[:SIDE, :SIDE]
    while len(places) < count:
        x, y = places[-1]
        data[np.hypot(columns - x, rows - y) < 15] = 0
        row, column = np.unravel_index(np.argmax(data), data.shape)
        places.append((float(column), float(row)))
    return places


def light_curve(folder: Path) -> None:
    """A star followed through 40 images, its table and its light curve (Measuring)."""
    session = Session(folder)
    start = datetime(2026, 8, 14, 20)
    paths = []
    for number in range(40):
        phase = number / 40
        dimmed = 1 - 0.45 * np.exp(-((phase - 0.5) / 0.1) ** 2)
        paths.append(simulate(folder / f"night1-{number + 1:03}.fits", changed=float(dimmed),
                              shift=(0.35 * number, -0.2 * number),
                              **{"DATE-OBS": (start + timedelta(minutes=5 * number)).isoformat()}))
    group = session.load(paths)
    tree = session.main.files.tree
    tree.setCurrentItem(group.child(0))
    session.main.files.display()
    session.settle()
    form = session.tool("Photometry", "PhotometryForm")
    form.positions.pick()
    for x, y in brightest(form.positions.picker.data(), 5):
        form.positions.picker.place(x, y, 5)
    form.positions.finish()
    form.form.track.setChecked(True)
    form.form.optionsTab.click()
    form.form.apertures.setText("5")
    form.form.itime.setEditText("EXPTIME")
    tree.setCurrentItem(group)
    form.ui.runButton.click()
    session.settle()
    result = session.windows("ResultWindow")[0]
    result.widget().ui.filter.setText("id = 1")
    result.widget().apply_filter()
    result.widget().ui.plotButton.click()
    session.settle()
    session.picture("gui-light-curve.png", (result, 0, 0, 740, 500),
                    (session.windows("PlotWindow")[0], 740, 0, 560, 500))
    session.close()


def hedit(folder: Path) -> None:
    """The header of a file, with one keyword chosen (Headers and times)."""
    session = Session(folder)
    group = session.load(observing_run(folder)[10:])
    session.main.files.tree.setCurrentItem(group)
    session.main.tools["Hedit"].trigger()
    session.settle()
    sub = session.windows("HeditWindow")[0]
    sub.widget().select("OBJECT")
    sub.widget().ui.value.setText("M 51")
    session.picture("gui-hedit.png", (sub, 0, 0, 640, 440))
    session.close()


PICTURES: dict[str, Callable[[Path], None]] = {
    picture.__name__: picture
    for picture in (stars, window, groups, viewer, compare, calibrate, picking, light_curve, hedit)}


if __name__ == "__main__":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["LC_ALL"] = "C.UTF-8"  # English dates on every computer
    IMAGES.mkdir(exist_ok=True)
    for chosen in sys.argv[1:] or PICTURES:
        with tempfile.TemporaryDirectory() as name:
            import myraflib.config

            settings, work, kept = (Path(name) / part for part in ("settings", "work", "temporary"))
            work.mkdir()
            kept.mkdir()
            myraflib.config._default_folder = lambda folder=settings: folder
            myraflib.config.config.set("temp.folder", str(kept))  # MYRaf cleans it when it starts: not yours
            PICTURES[chosen](work)
            print(f"drew {chosen}")
