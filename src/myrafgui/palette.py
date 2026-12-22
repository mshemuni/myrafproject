"""The command palette (Ctrl+K): type part of a name, press Enter to run it.

It lists every action of the menu bar, so it has nothing of its own to keep
up to date. Each word typed must appear in the action's menu, name or
tooltip. Actions that cannot run now are greyed and come last.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6 import QtCore, QtGui, QtWidgets


@dataclass(frozen=True)
class Entry:
    """An action and the menu it is in."""

    menu: str
    action: QtGui.QAction

    @property
    def name(self) -> str:
        return plain(self.action.text())

    def matches(self, words: list[str]) -> bool:
        """Return whether every one of ``words`` (lower case) is in the menu, name or tooltip."""
        text = f"{self.menu} {self.name} {self.action.toolTip()}".lower()
        return all(word in text for word in words)

    def rank(self, typed: str) -> tuple[bool, bool, bool]:
        """Sort key: enabled first, then names starting with ``typed``, then names containing it."""
        name = self.name.lower()
        return not self.action.isEnabled(), not name.startswith(typed), typed not in name


def plain(text: str) -> str:
    """Return an action's text without its ``&`` and trailing ``…``."""
    return text.replace("&", "").rstrip("…")


def entries(menubar: QtWidgets.QMenuBar, skip: QtGui.QAction | None = None) -> list[Entry]:
    """Return the actions of the menus of ``menubar``, in order, without ``skip``."""
    found = []
    for top in menubar.actions():
        menu = top.menu()
        if isinstance(menu, QtWidgets.QMenu):
            found += [Entry(plain(top.text()), action) for action in menu.actions()
                      if not action.isSeparator() and action is not skip]
    return found


class CommandPalette(QtWidgets.QDialog):
    """A search box over the list of actions."""

    def __init__(self, parent: QtWidgets.QWidget, found: list[Entry]) -> None:
        super().__init__(parent)
        self.setWindowTitle("Find a tool")
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        self.entries = found
        self.shown: list[Entry] = []
        self.search = QtWidgets.QLineEdit(self)
        self.search.setPlaceholderText("Type a tool's name")
        self.list = QtWidgets.QListWidget(self)
        self.list.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.search)
        layout.addWidget(self.list)
        self.resize(460, 380)
        self.search.textChanged.connect(self.filter)
        self.search.returnPressed.connect(self.run)
        self.search.installEventFilter(self)
        self.list.itemClicked.connect(lambda item: self.run())
        self.filter("")

    def filter(self, text: str) -> None:
        """Show the actions that match ``text``, the best first."""
        typed = text.strip().lower()
        self.shown = sorted((entry for entry in self.entries if entry.matches(typed.split())),
                            key=lambda entry: entry.rank(typed))
        self.list.clear()
        for entry in self.shown:
            keys = entry.action.shortcut().toString(QtGui.QKeySequence.SequenceFormat.NativeText)
            item = QtWidgets.QListWidgetItem(f"{entry.menu} › {entry.name}" + (f"   ({keys})" if keys else ""))
            item.setToolTip(entry.action.toolTip())
            if not entry.action.isEnabled():
                item.setFlags(QtCore.Qt.ItemFlag.NoItemFlags)
            self.list.addItem(item)
        if self.shown and self.shown[0].action.isEnabled():
            self.list.setCurrentRow(0)

    def move_by(self, step: int) -> None:
        """Move the choice by ``step`` rows, within the actions that can run."""
        last = sum(entry.action.isEnabled() for entry in self.shown) - 1
        if last >= 0:
            self.list.setCurrentRow(max(0, min(last, self.list.currentRow() + step)))

    def run(self) -> None:
        """Close, then run the chosen action (nothing when none is chosen)."""
        row = self.list.currentRow()
        if not 0 <= row < len(self.shown) or not self.shown[row].action.isEnabled():
            return
        action = self.shown[row].action
        self.accept()
        action.trigger()

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:  # noqa: N802 (Qt's name)
        """Up, Down, Page Up and Page Down in the search box move in the list."""
        steps = {QtCore.Qt.Key.Key_Up: -1, QtCore.Qt.Key.Key_Down: 1,
                 QtCore.Qt.Key.Key_PageUp: -10, QtCore.Qt.Key.Key_PageDown: 10}
        if isinstance(event, QtGui.QKeyEvent) and event.type() == QtCore.QEvent.Type.KeyPress:
            step = steps.get(QtCore.Qt.Key(event.key()))
            if step is not None:
                self.move_by(step)
                return True
        return super().eventFilter(watched, event)
