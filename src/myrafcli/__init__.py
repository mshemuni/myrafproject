# PYTHON_ARGCOMPLETE_OK
"""The ``im`` command line interface of MYRaf.

The parser is built without importing heavy libraries (astropy, numpy, ...)
so that tab completion stays fast.
"""

import argparse
from collections.abc import Sequence

from myraflib import version_string

__all__ = ["build_parser", "main"]


def build_parser() -> argparse.ArgumentParser:
    """Build the ``im`` argument parser."""
    parser = argparse.ArgumentParser(
        prog="im",
        description="MYRaf command line interface.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"MYRaf {version_string()}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``im`` command and return its exit code."""
    parser = build_parser()
    try:
        import argcomplete
    except ImportError:  # pragma: no cover - argcomplete is a dependency
        pass
    else:
        argcomplete.autocomplete(parser)
    parser.parse_args(argv)
    parser.print_help()
    return 0
