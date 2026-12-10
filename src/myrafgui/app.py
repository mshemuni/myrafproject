"""Entry point of the MYRaf desktop app, started by ``myraf gui``."""

import importlib.util
import sys

INSTALL_HINT = 'The MYRaf GUI needs extra packages. Install them with: pip install "myraf[gui]"'
NOT_BUILT = "The MYRaf GUI is not available yet in this development version."

REQUIRED_MODULES = ("PySide6", "ginga", "qt_themes")


def missing_modules() -> list[str]:
    """Return the GUI packages that are not installed."""
    return [name for name in REQUIRED_MODULES if importlib.util.find_spec(name) is None]


def main() -> int:
    """Start the MYRaf GUI and return its exit code."""
    if missing_modules():
        print(INSTALL_HINT, file=sys.stderr)
        return 1
    print(NOT_BUILT, file=sys.stderr)
    return 1
