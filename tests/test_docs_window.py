"""The guide to the window (``docs/gui``) describes every tool and key, and names nothing the window does not have."""

import re
from pathlib import Path
from typing import Any

import pytest
from PySide6 import QtCore, QtGui, QtWidgets

from myrafgui import app
from myrafgui.compare import CompareViewer
from myrafgui.groupby import GroupByDialog, read_header
from myrafgui.main_window import MainWindow
from myrafgui.tools import GROUPS
from myrafgui.viewer import Viewer
from myraflib import Fits

GUIDE = {path.stem: path.read_text(encoding="utf-8")
         for path in sorted((Path(__file__).parents[1] / "docs" / "gui").glob("*.rst"))}
MODIFIERS = {"Ctrl", "Shift", "⌘"}  # named alone, for use with the mouse
HEADER = {"DATE-OBS": "2026-12-09T21:30:00", "EXPTIME": 60.0, "FILTER": "V"}


def said(text: str, role: str) -> set[str]:
    """Return what stands in ``:role:`` in a page, on one line each."""
    return {" ".join(name.split()) for name in re.findall(rf":{role}:`([^`]+)`", text)}


def in_italics(text: str) -> set[str]:
    """Return what a page has in italics: fields, entries of lists and menus, and titles of columns."""
    text = re.sub(r"``.+?``|`[^`]+`", "", text, flags=re.DOTALL).replace("**", "")
    return {" ".join(name.split()) for name in re.findall(r"(?<![\w*])\*(?=[^\s*-])([^*]+)(?<!\s)\*(?![\w*])", text)}


def plain(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text.replace("&", "")).strip()


def texts(root: QtCore.QObject) -> set[str]:
    """Return every text of ``root`` and what is in it: labels, buttons, entries of lists and titles of columns."""
    found: set[str] = set()
    for widget in [root, *root.findChildren(QtCore.QObject)]:
        if isinstance(widget, QtWidgets.QComboBox):
            found |= {widget.itemText(row) for row in range(widget.count())}
        elif isinstance(widget, QtWidgets.QTableView):
            model, across = widget.model(), QtCore.Qt.Orientation.Horizontal
            found |= {str(model.headerData(column, across)) for column in range(model.columnCount())}
        elif isinstance(widget, QtWidgets.QLabel | QtWidgets.QAbstractButton | QtGui.QAction):
            found.add(widget.text())
    return {plain(text) for text in found}


def keys(root: QtCore.QObject) -> set[str]:
    """Return every key of ``root`` and what is in it."""
    sequences = [shortcut.key() for shortcut in root.findChildren(QtGui.QShortcut)]
    for action in root.findChildren(QtGui.QAction):
        sequences += action.shortcuts()
    return {sequence.toString(QtGui.QKeySequence.SequenceFormat.PortableText) for sequence in sequences} - {""}


@pytest.fixture
def window(qtbot: Any, tmp_path: Path) -> MainWindow:
    """MYRaf's window with everything open that the guide is about."""
    main = app.create_window()
    qtbot.addWidget(main)
    main.show()
    image = Fits.sample().crop(300, 300, 60, 60)
    for key, value in HEADER.items():
        image.hedit(key, value)
    paths = [image.save(tmp_path / f"{name}.fits").path for name in ("one", "two")]
    main.import_files(paths)
    qtbot.waitUntil(lambda: not main.jobs.busy() and bool(main.files.groups()), timeout=20000)
    main.files.tree.setCurrentItem(main.files.groups()[0])
    for tools in GROUPS.values():
        for tool in tools:
            tool.open(main)
    main.show_table(image.imstat(), "Statistics").plot()
    main.show_table(image.photometry([(30, 30)], apertures=3), "Photometry")
    main.compare(*paths)
    main.display(paths, "Frames")
    GroupByDialog(main, [read_header(path) for path in paths])
    qtbot.waitUntil(lambda: not main.jobs.busy(), timeout=20000)
    return main


@pytest.fixture
def names(window: MainWindow, monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """Every text of the window, with the rows of the list of files and the menu of an image."""
    menus: list[QtWidgets.QMenu] = []
    monkeypatch.setattr(Viewer, "show_menu", lambda self, menu, position: menus.append(menu))
    viewer = next(each for each in window.viewers() if not isinstance(each, CompareViewer))
    viewer.open_menu(viewer.canvas, QtCore.QPointF(5, 5))
    file = window.files.groups()[0].child(0)
    assert file is not None
    return texts(window) | {plain(action.text()) for action in menus[0].actions()} | set(window.files.stats(file))


@pytest.mark.parametrize("group, name", [(group, tool.name) for group, tools in GROUPS.items() for tool in tools])
def test_every_tool_is_described(group: str, name: str) -> None:
    label = "import" if name.startswith("Import") else name.lower().replace(" ", "-")
    heading = f".. _tool-{label}:\n\n{name}\n{'-' * len(name)}\n"
    pages = [text for text in GUIDE.values() if heading in text]
    assert len(pages) == 1, f"no page has {heading!r}"
    section = re.split(r"\n\.\. _tool-", pages[0].split(heading)[1])[0]
    assert f"{group} --> {name}" in said(section, "menuselection")


def test_guide_names_what_the_window_has(window: MainWindow, names: set[str]) -> None:
    menus = {plain(action.text()): action.menu() for action in window.menuBar().actions()}
    for page, text in GUIDE.items():
        assert said(text, "guilabel") - names == set(), page
        assert in_italics(text) - names == set(), page
        for path in said(text, "menuselection"):
            menu, entry = path.split(" --> ")
            entries = menus[menu]
            assert isinstance(entries, QtWidgets.QMenu)
            assert entry in {plain(action.text()) for action in entries.actions()}, f"{page}: {path}"


def test_every_key_is_listed(window: MainWindow) -> None:
    there, listed = keys(window), said(GUIDE["keys"], "kbd")
    assert there - listed == set()
    for page, text in GUIDE.items():
        assert said(text, "kbd") - there - MODIFIERS == set(), page
