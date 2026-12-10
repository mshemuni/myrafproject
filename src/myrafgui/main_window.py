"""The main window: the file tree on the left, the MDI area (viewers) on the right, and File → Import files…."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from importlib import resources
from pathlib import Path
from typing import cast

from PySide6 import QtCore, QtGui, QtWidgets

from myrafgui import settings, style
from myrafgui.filetree import FileTree
from myrafgui.hedit import HeditWindow
from myrafgui.importing import FILE_FILTER, ImportDialog
from myrafgui.jobs import Jobs
from myrafgui.ui.ui_main_window import Ui_MainWindow
from myrafgui.viewer import Viewer
from myrafgui.widgets import Toaster
from myraflib import version_string

logger = logging.getLogger(__name__)


def icon() -> QtGui.QIcon:
    """Return MYRaf's logo (package data)."""
    with resources.as_file(resources.files("myrafgui") / "assets" / "myraf.png") as path:
        return QtGui.QIcon(str(path))


class MainWindow(QtWidgets.QMainWindow):
    """MYRaf's window. Library calls run through :attr:`jobs`, one at a time, off the main thread."""

    def __init__(self) -> None:
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.setWindowIcon(icon())
        self.setWindowTitle(f"MYRaf {version_string()}")
        self.jobs = Jobs(self)
        self.files = FileTree(self.ui.fileTree, self)
        self.files.display_requested.connect(self.display)
        self.ui.actionImport.triggered.connect(lambda checked=False: self.import_files())
        self.ui.dockFiles.setTitleBarWidget(QtWidgets.QWidget())  # no title bar: the tree starts at the top
        if not settings.restore_window(self):
            self.resize(1280, 800)

    # ----- the MDI area -----------------------------------------------------

    def add_window(self, widget: QtWidgets.QWidget, title: str) -> QtWidgets.QMdiSubWindow:
        """Show ``widget`` as a window in the MDI area and return it."""
        window = self.ui.mdi.addSubWindow(widget)
        window.setWindowTitle(title)
        window.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        style.flatten_title(window)
        window.show()
        return window

    def display(self, paths: Sequence[str | Path], title: str, new: bool = True) -> Viewer:
        """Show ``paths`` in a viewer: a new one, or the active one when ``new`` is false and there is one."""
        active = self.ui.mdi.activeSubWindow()
        if not new and active is not None and isinstance(active.widget(), Viewer):
            viewer = active.widget()
            viewer.set_frames(paths)
            active.setWindowTitle(title)
            return viewer
        viewer = Viewer(paths)
        window = self.add_window(viewer, title)
        window.resize(640, 860)  # tall enough for a square image under the info and buttons
        return viewer

    def open_hedit(self) -> HeditWindow:
        """Open the one Hedit window, or bring it to the front; it follows the file tree."""
        for window in self.ui.mdi.subWindowList():
            if isinstance(window.widget(), HeditWindow):
                window.showNormal()
                self.ui.mdi.setActiveSubWindow(window)
                return cast(HeditWindow, window.widget())
        editor = HeditWindow(self)
        window = self.add_window(editor, "Hedit")
        window.resize(620, 620)
        return editor

    # ----- files ------------------------------------------------------------

    def import_files(self, paths: Sequence[str | Path] | None = None) -> ImportDialog | None:
        """Import files into a new group (asking which, when ``paths`` is not given); return the import dialog."""
        if paths is None:
            chosen, _ = QtWidgets.QFileDialog.getOpenFileNames(self, "Import files", "", FILE_FILTER)
            paths = chosen
        if not paths:
            return None
        dialog = ImportDialog(self, [Path(path) for path in paths])
        dialog.start()
        return dialog

    # ----- messages ---------------------------------------------------------

    def show_message(self, message: str, error: bool = False) -> Toaster:
        """Show a short message over the MDI area (errors in red); it also goes to the log."""
        (logger.error if error else logger.info)("%s", message)
        return Toaster.show_message(self.ui.mdi, message, error=error)

    # ----- closing ----------------------------------------------------------

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:  # noqa: N802 (Qt's name)
        """Save the window's layout; stop a running job (what it finished is kept)."""
        settings.save_window(self)
        if self.jobs.busy():
            self.jobs.stop_all()
            self.jobs.wait(10000)
        super().closeEvent(event)
