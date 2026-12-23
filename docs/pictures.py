"""Draw the pictures in ``docs/images`` again: ``python docs/pictures.py`` (needs ``myraf[gui]``).

Each one is made by the steps its page describes. No window appears on the screen, and your
own settings are not used.
"""

import os
import tempfile
from pathlib import Path

from PIL import Image

IMAGES = Path(__file__).parent / "images"


def shrink(path: Path, width: int, colours: int = 256) -> None:
    """Make a picture ``width`` pixels wide, with few enough colours for a small file."""
    with Image.open(path) as opened:
        picture = opened.convert("RGB")
    picture = picture.resize((width, round(picture.height * width / picture.width)), Image.Resampling.LANCZOS)
    picture.quantize(colours, kmeans=1).save(path, optimize=True)  # kmeans: rare colours stay as they are


def stars() -> None:
    """The sample image with its stars marked (Getting started, in Python)."""
    from myraflib import Fits

    image = Fits.sample()
    found = image.daofind(fwhm=5, threshold=10)
    measured = image.photometry(found, apertures=5, calgorithm="centroid")
    image.show(output=IMAGES / "stars.png", sources=measured[measured["flag"] == ""])
    shrink(IMAGES / "stars.png", 640)


def window(folder: Path) -> None:
    """MYRaf's window after detection and photometry (Getting started, in the window)."""
    from PySide6 import QtCore, QtWidgets

    from myrafgui import app
    from myrafgui.widgets import Toaster
    from myraflib import Fits

    main = app.create_window()
    main.resize(1600, 960)
    main.show()

    def settle() -> None:
        """Let the window work until it has nothing to do."""
        loop = QtCore.QEventLoop()
        timer = QtCore.QTimer(interval=100)
        quiet = [0]

        def look() -> None:
            quiet[0] = 0 if main.jobs.busy() else quiet[0] + 1
            if quiet[0] == 4:
                loop.quit()

        timer.timeout.connect(look)
        timer.start()
        loop.exec()
        timer.stop()

    def windows(kind: str) -> list[QtWidgets.QMdiSubWindow]:
        return [sub for sub in main.ui.mdi.subWindowList() if type(sub.widget()).__name__ == kind]

    path = folder / "horsehead.fits"
    Fits.sample().save(path)
    main.import_files([path])
    settle()
    item = main.files.tree.topLevelItem(0).child(0)
    main.files.tree.setCurrentItem(item)
    main.files.tree.itemDoubleClicked.emit(item, 0)
    settle()
    main.tools["Detection"].trigger()
    detection = windows("DetectionForm")[0].widget()
    detection.form.find.setCurrentText("stars (daofind)")
    detection.form.fwhm.setText("5")
    detection.form.daofindThreshold.setText("10")
    detection.ui.runButton.click()
    settle()
    windows("ResultWindow")[0].widget().ui.photometryButton.click()
    settle()
    photometry = windows("PhotometryForm")[0].widget()
    photometry.form.optionsTab.click()
    photometry.form.apertures.setText("5")
    photometry.ui.runButton.click()
    settle()
    found, measured = windows("ResultWindow")
    measured.widget().ui.marksButton.click()
    for sub in (*windows("DetectionForm"), found):
        sub.close()
    width, height = main.ui.mdi.width(), main.ui.mdi.height()
    viewer = windows("Viewer")[0]
    viewer.widget().ui.groupZoom.click()
    viewer.setGeometry(0, 0, 640, height)
    windows("PhotometryForm")[0].setGeometry(640, 0, width - 640, 470)
    measured.setGeometry(640, 470, width - 640, height - 470)
    for note in main.findChildren(Toaster):
        note.close()
    settle()
    main.grab().save(str(IMAGES / "window.png"))
    shrink(IMAGES / "window.png", main.width())
    main.close()


if __name__ == "__main__":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    with tempfile.TemporaryDirectory() as name:
        import myraflib.config

        myraflib.config._default_folder = lambda: Path(name) / "MYRaf"
        IMAGES.mkdir(exist_ok=True)
        stars()
        window(Path(name))
