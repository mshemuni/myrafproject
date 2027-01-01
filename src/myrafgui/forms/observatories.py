"""Tools → Observatories: the user's observatories, kept in the same file as ``myraf observatory``'s.

The list shows the user's own first, then every site astropy knows. Astropy may
have to download that list, so it is read in the background. The user's own can
be changed and removed. One of astropy's can only be copied: select it and give
it another name. ``MainWindow.observatories_changed`` tells the header
calculator to offer the new list.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from PySide6 import QtCore, QtGui, QtWidgets

from myrafgui import style
from myrafgui.forms.base import ToolWindow, read_number
from myrafgui.ui.ui_observatories import Ui_Observatories
from myrafgui.widgets import offer, search_list
from myraflib.config import config
from myraflib.errors import ConfigError

if TYPE_CHECKING:
    from myrafgui.main_window import MainWindow

READING = "reading the list…"
NO_SITES = "the list could not be read (it is downloaded once)"


def read_sites(progress: Any = None, cancel: Any = None) -> list[str]:
    """Return the names of astropy's sites, without the user's own (a job: they may have to be downloaded)."""
    own = set(config.own_observatories())
    return [name for name in config.observatories() if name not in own]


class ObservatoryNames(QtCore.QObject):
    """Lists the observatories in an editable ``box`` of a form: the user's own, and astropy's once they are read."""

    def __init__(self, window: MainWindow, box: QtWidgets.QComboBox) -> None:
        super().__init__(box)
        self.box = box
        self.sites: list[str] = []  # astropy's
        search_list(box)
        cast(QtWidgets.QLineEdit, box.lineEdit()).setPlaceholderText("from the header: OBSGEO or SITELAT")
        window.observatories_changed.connect(self.offer)
        window.jobs.submit("Reading observatory names", read_sites, on_result=self._read)
        self.offer()

    def _read(self, sites: list[str]) -> None:
        self.sites = sites
        self.offer()

    def offer(self) -> None:
        offer(self.box, config.own_observatories() + self.sites)


def plain(value: float, digits: int) -> str:
    """Return ``value`` with at most ``digits`` decimals, and none that are zero."""
    text = f"{value:.{digits}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text == "-0" else text


class ObservatoriesWindow(ToolWindow):
    """List the observatories; add, change and remove the user's own. See the module's description."""

    title = "Observatories"

    def __init__(self, window: MainWindow) -> None:
        super().__init__(window)
        self.ui = Ui_Observatories()
        self.ui.setupUi(self)
        ui = self.ui
        self.sites: list[str] = []
        self.missing = READING  # why astropy's sites are not listed
        style.set_role(ui.note, "dim")
        self.remove_action = QtGui.QAction("Remove", self)
        self.remove_action.setShortcut(QtGui.QKeySequence("Del"))
        self.remove_action.setShortcutContext(QtCore.Qt.ShortcutContext.WidgetShortcut)
        self.remove_action.triggered.connect(lambda checked=False: self.remove())
        ui.places.addAction(self.remove_action)
        ui.places.itemSelectionChanged.connect(self._show_selected)
        ui.filter.textChanged.connect(lambda text: self._fill())
        ui.nameEdit.textChanged.connect(lambda text: self._update())
        ui.newButton.clicked.connect(lambda checked=False: self.new())
        ui.removeButton.clicked.connect(lambda checked=False: self.remove())
        ui.saveButton.clicked.connect(lambda checked=False: self.save())
        for field in (ui.nameEdit, ui.latitude, ui.longitude, ui.elevation):
            field.returnPressed.connect(ui.saveButton.click)
        self.own = config.own_observatories()
        self._fill()
        self._update()
        window.jobs.submit("Reading observatory names", read_sites, on_result=self._sites_read)

    # ----- the list ---------------------------------------------------------------

    def _sites_read(self, sites: list[str]) -> None:
        self.sites, self.missing = sites, NO_SITES
        self._fill()
        self._update()

    def reread(self) -> None:
        """List the user's observatories as they are stored now."""
        if self.own != (own := config.own_observatories()):
            self.own = own
            self._fill()
            self._update()

    def _fill(self) -> None:
        """List the names that contain the filter's text; the one in the fields stays selected."""
        places, text = self.ui.places, self.ui.filter.text().strip().lower()
        places.blockSignals(True)
        places.clear()
        for title, names, empty in (("Yours", self.own, "none yet"), ("Known to astropy", self.sites, self.missing)):
            shown = [name for name in names if text in name.lower()]
            group = QtWidgets.QTreeWidgetItem(places, [f"{title} ({len(shown)})" if names else f"{title}: {empty}"])
            group.setFlags(QtCore.Qt.ItemFlag.ItemIsEnabled)
            group.addChildren([QtWidgets.QTreeWidgetItem([name]) for name in shown])
            group.setExpanded(True)
        places.blockSignals(False)
        self._select(self.ui.nameEdit.text().strip())

    def _select(self, name: str) -> None:
        """Select ``name`` in the list, without showing it in the fields; nothing when it is not listed."""
        places = self.ui.places
        places.blockSignals(True)
        places.clearSelection()
        for item in places.findItems(name, QtCore.Qt.MatchFlag.MatchFixedString | QtCore.Qt.MatchFlag.MatchCaseSensitive
                                     | QtCore.Qt.MatchFlag.MatchRecursive):
            if item.parent() is not None:
                places.setCurrentItem(item)
                break
        places.blockSignals(False)

    def _show_selected(self) -> None:
        for item in self.ui.places.selectedItems():
            self.show_place(item.text(0))

    # ----- the fields -------------------------------------------------------------

    def show_place(self, name: str) -> None:
        """Show the observatory ``name`` in the fields."""
        ui, texts, problem = self.ui, ("", "", ""), ""
        try:
            place = config.observatory(name)
            texts = (plain(place.lat.deg, 7), plain(place.lon.deg, 7), plain(place.height.to_value("m"), 3))
        except ConfigError as exc:  # a file changed by hand
            problem = str(exc)
        for field, text in zip((ui.nameEdit, ui.latitude, ui.longitude, ui.elevation), (name, *texts), strict=True):
            field.setText(text)
        self._update(problem)

    def new(self) -> None:
        """Empty the fields for another observatory."""
        ui = self.ui
        for field in (ui.nameEdit, ui.latitude, ui.longitude, ui.elevation):
            field.clear()
        self._select("")
        ui.nameEdit.setFocus()

    def _update(self, problem: str = "") -> None:
        """Say what the button does with the name typed, and whether it can."""
        ui, name = self.ui, self.ui.nameEdit.text().strip()
        mine = name in self.own
        theirs = not mine and name.lower() in {site.lower() for site in self.sites}
        ui.saveButton.setText("Change" if mine else "Add")
        ui.saveButton.setEnabled(bool(name) and not theirs)
        ui.removeButton.setEnabled(mine)
        self.remove_action.setEnabled(mine)
        ui.note.setText(problem or ("One of astropy's: it cannot be changed. To keep a copy as yours, give it another "
                                    "name." if theirs else ""))

    # ----- changing ---------------------------------------------------------------

    def save(self) -> None:
        """Keep the observatory in the fields as one of the user's, new or changed."""
        ui, name = self.ui, self.ui.nameEdit.text().strip()
        try:
            place = (read_number(ui.latitude.text().strip(), "latitude"),
                     read_number(ui.longitude.text().strip(), "longitude"),
                     read_number(ui.elevation.text().strip() or "0", "height"))
        except ValueError as exc:
            self._refused(exc)
            return

        def store(progress: Any = None, cancel: Any = None) -> str:
            config.add_observatory(name, *place)
            return name

        if not self.sites:  # the name is compared with astropy's, so their list may be downloaded again
            self.main.jobs.submit(f"Saving {name}", store, on_result=self._saved, on_error=self._refused)
            return
        try:
            self._saved(store())
        except (OSError, ValueError) as exc:
            self._refused(exc)

    def _saved(self, name: str) -> None:
        self.main.show_message(f"{self.title}: {name} {'changed' if name in self.own else 'added'}")
        self.reread()
        self._select(name)
        self.main.observatories_changed.emit()

    def _refused(self, exc: BaseException) -> None:
        self.main.show_error(self.title, exc)

    def remove(self) -> None:
        """Remove the user's observatory in the fields, after asking."""
        name = self.ui.nameEdit.text().strip()
        if not self.ask(f"Remove {name} from your observatories?"):
            return
        try:
            config.remove_observatory(name)
        except (OSError, ValueError) as exc:
            self._refused(exc)
            return
        self.new()
        self.reread()
        self.main.observatories_changed.emit()
