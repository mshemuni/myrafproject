"""Phase 7f: the Observatories and Log windows, and Help → About MYRaf."""

import json
import logging
import logging.handlers
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from astropy import units as u
from astropy.coordinates import EarthLocation

pytest.importorskip("PySide6")
from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402

from myrafgui import app  # noqa: E402
from myrafgui.forms import about  # noqa: E402
from myrafgui.forms.header import HeaderCalculatorForm  # noqa: E402
from myrafgui.forms.log import LogWindow  # noqa: E402
from myrafgui.forms.observatories import NO_SITES, ObservatoriesWindow, plain  # noqa: E402
from myrafgui.main_window import MainWindow  # noqa: E402
from myrafgui.widgets import Toaster  # noqa: E402
from myraflib import __version__  # noqa: E402
from myraflib.config import OBSERVATORIES_FILE, Config, config  # noqa: E402

SITES = {"Keck Observatory": (19.826, -155.4744, 4160.0), "TUG": (36.824166, 30.335555, 2500.0)}


@pytest.fixture(autouse=True)
def astropy_sites(monkeypatch: pytest.MonkeyPatch) -> None:
    """Astropy's list of sites is downloaded: use a short one."""
    def of_site(name: str) -> EarthLocation:
        lat, lon, height = SITES[name]
        return EarthLocation.from_geodetic(lon * u.deg, lat * u.deg, height * u.m)

    monkeypatch.setattr(Config, "_astropy_sites", staticmethod(lambda: list(SITES)))
    monkeypatch.setattr(EarthLocation, "of_site", of_site)


@pytest.fixture
def window(qtbot: Any) -> MainWindow:
    main = app.create_window()
    qtbot.addWidget(main)
    main.show()
    return main


def _open(window: MainWindow, qtbot: Any, name: str, kind: type[QtWidgets.QWidget]) -> Any:
    window.tools[name].trigger()
    qtbot.waitUntil(lambda: not window.jobs.busy(), timeout=10000)
    (form,) = window.ui.mdi.findChildren(kind)
    return form


def _messages(window: MainWindow) -> str:
    return " | ".join(toast.label.text() for toast in window.ui.mdi.findChildren(Toaster))


def _to_front(form: QtWidgets.QWidget) -> None:
    """Tell the window what Qt tells it when MYRaf comes to the front."""
    QtWidgets.QApplication.sendEvent(form, QtCore.QEvent(QtCore.QEvent.Type.WindowActivate))


# ----- observatories ------------------------------------------------------------------


def _listed(form: ObservatoriesWindow) -> list[str]:
    """Return what the list shows, each group's title before its names."""
    places, found = form.ui.places, []
    for at in range(places.topLevelItemCount()):
        group = places.topLevelItem(at)
        assert group is not None and group.isExpanded()
        found += [group.text(0), *(group.child(index).text(0) for index in range(group.childCount()))]
    return found


def _click(form: ObservatoriesWindow, name: str) -> None:
    """Select a name in the list."""
    (item,) = form.ui.places.findItems(name, QtCore.Qt.MatchFlag.MatchExactly | QtCore.Qt.MatchFlag.MatchRecursive)
    form.ui.places.setCurrentItem(item)


def _fields(form: ObservatoriesWindow) -> list[str]:
    ui = form.ui
    return [ui.nameEdit.text(), ui.latitude.text(), ui.longitude.text(), ui.elevation.text()]


def _fill(form: ObservatoriesWindow, *texts: str) -> None:
    ui = form.ui
    for field, text in zip((ui.nameEdit, ui.latitude, ui.longitude, ui.elevation), texts, strict=True):
        field.setText(text)


@pytest.fixture
def places(window: MainWindow, qtbot: Any) -> ObservatoriesWindow:
    form: ObservatoriesWindow = _open(window, qtbot, "Observatories", ObservatoriesWindow)
    return form


def test_lists_your_observatories_then_astropys(window: MainWindow, qtbot: Any) -> None:
    config.add_observatory("MyHill", 36.8243875, -30.3355555, 2500)
    form = _open(window, qtbot, "Observatories", ObservatoriesWindow)
    assert _listed(form) == ["Yours (1)", "MyHill", "Known to astropy (2)", *SITES]
    _click(form, "MyHill")
    assert _fields(form) == ["MyHill", "36.8243875", "-30.3355555", "2500"]
    assert form.ui.saveButton.text() == "Change" and form.ui.removeButton.isEnabled()
    form.ui.filter.setText("tu")
    assert _listed(form) == ["Yours (0)", "Known to astropy (1)", "TUG"]
    form.ui.filter.setText("hill")
    assert [item.text(0) for item in form.ui.places.selectedItems()] == ["MyHill"]  # the one in the fields


def test_add_change_and_remove(places: ObservatoriesWindow, qtbot: Any) -> None:
    ui = places.ui
    assert _listed(places)[0] == "Yours: none yet" and not ui.saveButton.isEnabled()
    _fill(places, " MyHill ", "36.8", "350", "")
    assert ui.saveButton.text() == "Add" and not ui.removeButton.isEnabled()
    qtbot.keyClick(ui.elevation, QtCore.Qt.Key.Key_Return)
    place = config.observatory("MyHill")
    assert (place.lat.deg, place.lon.deg) == pytest.approx((36.8, -10)) and abs(place.height.to_value("m")) < 1e-6
    assert _listed(places)[:2] == ["Yours (1)", "MyHill"] and "MyHill added" in _messages(places.main)
    assert ui.saveButton.text() == "Change"
    ui.elevation.setText("1200.5")
    ui.saveButton.click()
    assert config.observatory("MyHill").height.to_value("m") == pytest.approx(1200.5)
    assert "MyHill changed" in _messages(places.main)
    places.ask = lambda question: False  # type: ignore[method-assign]
    ui.removeButton.click()
    assert config.own_observatories() == ["MyHill"]
    questions: list[str] = []
    places.ask = lambda question: questions.append(question) is None  # type: ignore[method-assign]
    places.main.activateWindow()
    qtbot.waitUntil(places.main.isActiveWindow, timeout=5000)
    ui.places.setFocus()
    qtbot.keyClick(ui.places, QtCore.Qt.Key.Key_Delete)
    assert questions == ["Remove MyHill from your observatories?"] and config.own_observatories() == []
    assert _fields(places) == [""] * 4 and _listed(places)[0] == "Yours: none yet"
    assert not places.remove_action.isEnabled()


def test_a_site_of_astropys_can_only_be_copied(places: ObservatoriesWindow) -> None:
    _click(places, "TUG")
    ui = places.ui
    assert _fields(places) == ["TUG", "36.824166", "30.335555", "2500"]
    assert not ui.saveButton.isEnabled() and not ui.removeButton.isEnabled() and "cannot be changed" in ui.note.text()
    ui.nameEdit.setText("tug")
    assert not ui.saveButton.isEnabled()  # the same name to astropy
    ui.nameEdit.setText("TUG T100")
    assert ui.saveButton.isEnabled() and ui.note.text() == ""
    ui.saveButton.click()
    assert config.own_observatories() == ["TUG T100"]
    assert [item.text(0) for item in ui.places.selectedItems()] == ["TUG T100"]
    ui.newButton.click()
    assert _fields(places) == [""] * 4 and ui.places.selectedItems() == [] and not ui.saveButton.isEnabled()


@pytest.mark.parametrize(("texts", "message"), [
    (("36,8", "30", "0"), "latitude: '36,8' is not a number"), (("", "30", "0"), "give the latitude"),
    (("36.8", "east", "0"), "longitude: 'east' is not a number"), (("36.8", "30", "high"), "height: 'high'"),
    (("96", "30", "0"), "latitude 96.0 is outside"), (("36.8", "30335", "0"), "longitude 30335.0 is outside")])
def test_a_place_that_is_none_is_refused(places: ObservatoriesWindow, texts: tuple[str, ...], message: str) -> None:
    _fill(places, "MyHill", *texts)
    places.ui.saveButton.click()
    assert message in _messages(places.main) and config.own_observatories() == []
    assert _fields(places) == ["MyHill", *texts]  # to be put right


def test_a_broken_entry_can_be_put_right_or_removed(window: MainWindow, qtbot: Any, config_folder: Path) -> None:
    config_folder.mkdir(parents=True, exist_ok=True)
    (config_folder / OBSERVATORIES_FILE).write_text(json.dumps({"Bad": {"lat": "x"}, "Worse": {}}))
    form = _open(window, qtbot, "Observatories", ObservatoriesWindow)
    _click(form, "Bad")
    assert _fields(form) == ["Bad", "", "", ""] and "is broken" in form.ui.note.text()
    _fill(form, "Bad", "1", "2", "3")
    form.ui.saveButton.click()
    assert config.observatory("Bad").lat.deg == pytest.approx(1)
    _click(form, "Worse")
    form.ask = lambda question: True
    form.ui.removeButton.click()
    assert config.own_observatories() == ["Bad"]


def test_without_astropys_list(window: MainWindow, qtbot: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Config, "_astropy_sites", staticmethod(lambda: []))  # no network
    form = _open(window, qtbot, "Observatories", ObservatoriesWindow)
    assert _listed(form) == ["Yours: none yet", f"Known to astropy: {NO_SITES}"]
    _fill(form, "MyHill", "36.8", "30.3", "2500")
    form.ui.saveButton.click()
    assert window.jobs.busy()  # the list may be downloaded for it: not on the main thread
    qtbot.waitUntil(lambda: not window.jobs.busy(), timeout=10000)
    assert config.own_observatories() == ["MyHill"] and _listed(form)[:2] == ["Yours (1)", "MyHill"]
    form.ui.latitude.setText("99")
    form.ui.saveButton.click()
    qtbot.waitUntil(lambda: "latitude 99.0 is outside" in _messages(window), timeout=10000)


def test_failures_to_write_are_told(places: ObservatoriesWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    config.add_observatory("MyHill", 1, 2)
    _to_front(places)
    _click(places, "MyHill")

    def refuse(*args: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(Config, "_write", refuse)
    places.ask = lambda question: True  # type: ignore[method-assign]
    places.ui.saveButton.click()
    places.ui.removeButton.click()
    assert _messages(places.main).count("Observatories: disk full") == 2 and places.own == ["MyHill"]
    monkeypatch.undo()  # closing the window stores its size


def test_the_header_calculator_offers_the_new_list(window: MainWindow, qtbot: Any,
                                                   places: ObservatoriesWindow) -> None:
    calculator = _open(window, qtbot, "Header calculator", HeaderCalculatorForm)
    box = calculator.form.location

    def offered() -> list[str]:
        return [box.itemText(index) for index in range(box.count())]

    assert offered() == list(SITES)
    box.setEditText("Keck Observatory")
    _fill(places, "MyHill", "36.8", "30.3", "2500")
    places.ui.saveButton.click()
    assert offered() == ["MyHill", *SITES] and box.currentText() == "Keck Observatory"  # what is typed stays
    places.ask = lambda question: True  # type: ignore[method-assign]
    places.ui.removeButton.click()
    assert offered() == list(SITES)


def test_shows_what_a_command_added(places: ObservatoriesWindow) -> None:
    config.add_observatory("MyHill", 1, 2)  # myraf observatory add, in a terminal
    _to_front(places)
    assert _listed(places)[:2] == ["Yours (1)", "MyHill"]


def test_numbers_without_noise() -> None:
    assert plain(36.82400000000001, 7) == "36.824" and plain(-0.00000001, 7) == "0" and plain(2500.0, 3) == "2500"
    assert plain(100, 0) == "100"


# ----- the log ------------------------------------------------------------------------


@pytest.fixture
def log() -> Iterator[logging.Logger]:
    """MYRaf's log set up as ``app.main`` does it; undone after the test."""
    handler = app.setup_logging()
    yield logging.getLogger("myrafgui.test")
    for name in app.PACKAGES:
        logging.getLogger(name).removeHandler(handler)
        logging.getLogger(name).setLevel(logging.NOTSET)
    handler.close()


def _lines(form: LogWindow) -> list[str]:
    """Return the lines shown, without the dates."""
    return [line.partition("myrafgui.test: ")[2] or line for line in form.ui.text.toPlainText().split("\n")]


def _fail(log: logging.Logger) -> None:
    try:
        raise ValueError("the reason")
    except ValueError:
        log.exception("Align failed")


def test_the_log_is_shown_and_followed(window: MainWindow, qtbot: Any, log: logging.Logger) -> None:
    log.info("first")
    log.warning("second\nand more of it")
    form: LogWindow = _open(window, qtbot, "Log", LogWindow)
    assert _lines(form)[-3:] == ["first", "second", "and more of it"]
    assert form.ui.text.isReadOnly() and form.ui.summary.text() == f"{len(form.entries)} entries"
    entries = form.entries
    form.reread()
    assert form.entries is entries  # the same file: it is not read from the start again
    log.info("third")
    qtbot.waitUntil(lambda: _lines(form)[-1] == "third", timeout=5000)  # by itself
    form.hide()
    log.info("fourth")
    form._tick()
    assert _lines(form)[-1] == "third"  # nothing is read for a window nobody sees
    form.show()
    assert _lines(form)[-1] == "fourth"


def test_only_the_serious_or_with_these_words(window: MainWindow, qtbot: Any, log: logging.Logger) -> None:
    log.info("Shift done")
    log.warning("no EXPTIME")
    _fail(log)
    log.info("Align done")
    form: LogWindow = _open(window, qtbot, "Log", LogWindow)
    total = len(form.entries)
    form.ui.level.setCurrentText("Errors")
    shown = _lines(form)
    assert shown[0] == "Align failed" and shown[-1] == "ValueError: the reason"  # with its traceback
    assert form.ui.summary.text() == f"1 of {total} entries"
    form.ui.level.setCurrentText("Warnings and errors")
    assert _lines(form)[:2] == ["no EXPTIME", "Align failed"]
    form.ui.level.setCurrentText("Everything")
    form.ui.filter.setText("align REASON")  # every word, also in the traceback
    qtbot.waitUntil(lambda: form.ui.summary.text() == f"1 of {total} entries", timeout=5000)
    log.info("Bin done")
    log.info("Align again, for this REASON")
    form.reread()
    assert _lines(form)[-1] == "Align again, for this REASON" and "Bin done" not in _lines(form)
    assert form.ui.summary.text() == f"2 of {total + 2} entries"


def test_an_entry_still_being_written(window: MainWindow, qtbot: Any, config_folder: Path) -> None:
    config_folder.mkdir(parents=True, exist_ok=True)
    path = config_folder / app.LOG_FILE
    form: LogWindow = _open(window, qtbot, "Log", LogWindow)
    assert form.ui.text.toPlainText() == "" and form.ui.summary.text() == "0 entries"  # no file yet
    start = b"2026-12-23 10:00:00,000 ERROR myrafgui.test: "
    path.write_bytes(b"from another program\n" + start + b"Align failed\nTrace")
    form.reread()
    assert _lines(form) == ["from another program", "Align failed"]
    with path.open("ab") as stream:
        stream.write(b"back\r\n\xff\n")
    form.reread()
    assert _lines(form)[1:] == ["Align failed", "Traceback", "\N{REPLACEMENT CHARACTER}"]
    assert [entry.level for entry in form.entries] == [0, logging.ERROR]
    path.unlink()
    form.reread()
    assert form.ui.text.toPlainText() == "" and form.file is None
    path.write_bytes(start + b"a new file\n")
    form.reread()
    assert _lines(form) == ["a new file"] and form.ui.summary.text() == "1 entry"


def test_a_full_log_is_set_aside(window: MainWindow, qtbot: Any, log: logging.Logger, config_folder: Path) -> None:
    form: LogWindow = _open(window, qtbot, "Log", LogWindow)
    (handler,) = [each for each in logging.getLogger("myrafgui").handlers
                  if isinstance(each, logging.handlers.RotatingFileHandler)]
    log.info("before")
    form.reread()
    handler.doRollover()
    log.info("after")
    form.reread()
    assert _lines(form)[-2:] == ["before", "after"]  # the newest one set aside stays in sight
    handler.doRollover()
    handler.doRollover()
    log.info("much later")
    form.reread()
    assert _lines(form) == ["much later"]


def test_clear_empties_every_file(window: MainWindow, qtbot: Any, log: logging.Logger, config_folder: Path) -> None:
    form: LogWindow = _open(window, qtbot, "Log", LogWindow)
    log.info("old")
    path = config_folder / app.LOG_FILE
    for number in range(1, app.LOG_BACKUPS + 1):
        path.with_name(f"{app.LOG_FILE}.{number}").write_text("older\n")
    kept = path.with_name(f"{app.LOG_FILE}.txt")
    kept.write_text("the user's copy")
    form.ask = lambda question: False  # type: ignore[method-assign]
    form.ui.clearButton.click()
    assert "old" in path.read_text()
    form.ask = lambda question: True  # type: ignore[method-assign]
    form.ui.clearButton.click()
    assert path.read_text() == form.ui.text.toPlainText() == "" and kept.exists()
    assert not list(path.parent.glob(f"{app.LOG_FILE}.[0-9]"))
    log.info("new")
    form.reread()
    assert _lines(form) == ["new"] and path.read_text().count("\n") == 1  # MYRaf writes on, from the start


def test_copy_save_and_the_folder(window: MainWindow, qtbot: Any, log: logging.Logger, tmp_path: Path,
                                  monkeypatch: pytest.MonkeyPatch) -> None:
    log.info("one")
    log.info("two")
    form: LogWindow = _open(window, qtbot, "Log", LogWindow)
    clipboard = QtWidgets.QApplication.clipboard()
    form.ui.copyButton.click()
    assert clipboard.text() == form.ui.text.toPlainText() and "two" in clipboard.text()
    form.ui.text.find("one", QtGui.QTextDocument.FindFlag.FindBackward)
    form.ui.copyButton.click()
    assert clipboard.text() == "one"
    names = iter(["", str(tmp_path / "log.txt"), str(tmp_path / "nowhere" / "log.txt")])
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *args: (next(names), ""))
    form.ui.saveButton.click()  # cancelled
    assert not list(tmp_path.iterdir())
    form.ui.saveButton.click()
    assert (tmp_path / "log.txt").read_text(encoding="utf-8") == form.ui.text.toPlainText() + "\n"
    assert "saved to log.txt" in _messages(window)
    form.ui.saveButton.click()
    assert "Log: " in _messages(window) and "nowhere" in _messages(window)
    opened: list[QtCore.QUrl] = []
    monkeypatch.setattr(QtGui.QDesktopServices, "openUrl", lambda url: opened.append(url))
    form.ui.folderButton.click()
    assert [Path(url.toLocalFile()) for url in opened] == [config.folder]


def test_a_log_that_cannot_be_cleared(window: MainWindow, qtbot: Any, log: logging.Logger,
                                      monkeypatch: pytest.MonkeyPatch) -> None:
    log.info("one")
    form: LogWindow = _open(window, qtbot, "Log", LogWindow)

    def refuse(*args: object) -> None:
        raise OSError("in use")

    monkeypatch.setattr("myrafgui.forms.log.os.truncate", refuse)
    form.ask = lambda question: True  # type: ignore[method-assign]
    form.ui.clearButton.click()
    assert "Log: in use" in _messages(window) and "one" in _lines(form)


# ----- about --------------------------------------------------------------------------


def test_about(window: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    window.ui.actionAbout.trigger()
    (dialog,) = window.findChildren(about.AboutDialog)
    ui = dialog.ui
    assert dialog.isVisible() and __version__ in ui.title.text() and "Arf" in ui.title.text()
    assert not ui.logo.pixmap().isNull() and "no warranty" in ui.licence.text()
    assert ui.links.openExternalLinks() and "issues" in ui.links.text()
    ui.copyButton.click()
    copied = QtWidgets.QApplication.clipboard().text()
    assert copied == ui.versions.toPlainText() and f"MYRaf {__version__}" in copied and "\nastropy " in copied
    ui.closeButton.click()
    assert not dialog.isVisible()


def test_about_agrees_with_the_package() -> None:
    project = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert list(about.AUTHORS) == [author["name"] for author in project["authors"]]
    assert about.LINKS["Homepage"] == project["urls"]["Homepage"]
    assert about.LINKS["Report a problem"] == project["urls"]["Issues"]
    assert project["license"].startswith("GPL-3.0")
    needed = [*project["dependencies"], *project["optional-dependencies"]["gui"]]
    assert set(about.LIBRARIES) <= set(needed)


def test_a_library_without_a_version(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(about, "LIBRARIES", ("no-such-package",))
    assert about.versions().endswith("\nno-such-package (version unknown)")
