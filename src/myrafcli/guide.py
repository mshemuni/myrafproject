"""The ``guide`` command: print the guide for LLMs."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common


def register(subparsers: Any) -> None:
    """Add ``guide``."""
    _common.add_command(subparsers, "guide", run_guide,
                        "Print a short guide for LLMs: what to know before using MYRaf, and the way from raw images "
                        "to a light curve.")


def run_guide(args: argparse.Namespace) -> int:
    from myraflib import guide

    print(guide(), end="")
    return 0
