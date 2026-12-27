"""The ``gui`` command: open the MYRaf desktop app (needs ``myraf[gui]``)."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common


def register(subparsers: Any) -> None:
    """Add ``gui``."""
    parser = _common.add_command(subparsers, "gui", run_gui,
                                 'Open the MYRaf desktop app (needs the GUI extra: pip install "myraf[gui]").')
    _common.add_examples(parser, "myraf gui")


def run_gui(args: argparse.Namespace) -> int:
    from myrafgui import app  # only now: the CLI works without Qt

    return app.main()
