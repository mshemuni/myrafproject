# PYTHON_ARGCOMPLETE_OK
"""The ``myraf`` command line interface of MYRaf (``myraf gui`` opens the desktop app).

Each module of this package adds its commands with ``register(subparsers)``;
every command calls ``set_defaults(func=...)`` and :func:`main` runs
``args.func(args)``. Commands are thin: they read the files, call one
``FitsArray`` method, then save the images or print the table.

The parser is built without importing heavy libraries (astropy, numpy, ...)
so that tab completion stays fast; commands import ``myraflib`` when they run.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
import traceback
from collections.abc import Sequence
from typing import TYPE_CHECKING, NoReturn

from myraflib import version_string
from myrafcli import (
    _common, analyze, arith, astrometry, calibration, completion, config, convert, detection, geometry, gui, guide,
    header, photometry, view,
)
from myrafcli._complete import LOG_LEVELS

if TYPE_CHECKING:
    from myraflib.errors import Advice

__all__ = ["build_parser", "main"]

MODULES = (header, arith, view, geometry, calibration, detection, photometry, astrometry, convert, config, analyze,
           completion, guide, gui)
WORDS = {  # for the advice of an error; the other arguments and methods have the name of their option or command
    "save_to": "--output-dir",
    "xs": "--xy",
    "location": "--site LAT LON HEIGHT, or --location NAME",
    "config.add_observatory": "myraf observatory add",
}


class _WrongWords(SystemExit):
    """argparse does not understand the command: it has said so on stderr, and the program ends with exit code 2."""

    def __init__(self, message: str, prints: bool) -> None:
        super().__init__(2)
        self.message = message
        self.prints = prints  # whether the command has --format


class _Parser(argparse.ArgumentParser):
    """A parser, also for each command, whose error can be printed as JSON, too."""

    def error(self, message: str) -> NoReturn:
        try:
            super().error(message)
        except SystemExit:
            raise _WrongWords(message, "--format" in self._option_string_actions) from None


def build_parser() -> argparse.ArgumentParser:
    """Build the ``myraf`` argument parser, with every command."""
    parser = _Parser(
        prog="myraf",
        description="MYRaf command line interface: astronomical image reduction and photometry. "
                    "LLMs: run 'myraf guide' first.",  # up here, as an LLM often reads only the first lines
        epilog="Run 'myraf COMMAND --help' for a command's options. Pixel positions count from 0 "
               "(--one-based for IRAF/DS9's count from 1).",
    )
    parser.add_argument("--version", action="version", version=f"MYRaf {version_string()}")
    parser.add_argument("--log-level", choices=LOG_LEVELS, default="WARNING", type=str.upper,
                        help="show log messages of this level and above (default: WARNING)")
    parser.add_argument("--debug", action="store_true", help="show the full traceback when a command fails")
    subparsers = parser.add_subparsers(title="commands", metavar="COMMAND")
    for module in MODULES:
        module.register(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``myraf`` command and return its exit code.

    0: done; 1: the command failed (one line on stderr; ``--debug`` shows the
    traceback); 2: a usage error; 130: cancelled with Ctrl+C. With ``--format json``
    stdout has the error, too, where the result would be.
    """
    parser = build_parser()
    try:
        import argcomplete
    except ImportError:  # pragma: no cover - argcomplete is a dependency
        pass
    else:
        argcomplete.safe_actions.add(argparse._ExtendAction)  # so that completers see --apertures and --headers
        argcomplete.autocomplete(parser)
    args = _parsed(parser, _joined(sys.argv[1:] if argv is None else argv))
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    args.warned, args.summary = [], []
    logging.basicConfig(level=args.log_level, format="%(levelname)s: %(name)s: %(message)s")
    try:
        from myraflib import temp

        if hasattr(args, "format"):
            args.format = _common.table_format(args)
        with _common.warnings_kept(args), _common.summary_kept(args):
            temp.auto_clean()
            return int(args.func(args))
    except KeyboardInterrupt:
        print("myraf: cancelled", file=sys.stderr)
        _common.print_error(args, "Cancelled", "cancelled")
        return 130
    except BrokenPipeError:  # the reader stopped early (e.g. `myraf extract ... | head`): not an error
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except _common.UsageError as exc:
        if args.debug:
            traceback.print_exc()
        _common.print_error(args, type(exc).__name__, str(exc))
        parser.exit(2, f"myraf: error: {exc}\n")
    except Exception as exc:
        if args.debug:
            traceback.print_exc()
        print(f"myraf: error: {_message(exc)}", file=sys.stderr)
        advice = getattr(exc, "advice", None)
        _common.print_error(args, type(exc).__name__, _message(exc, advised=False), _advice(advice) if advice else "")
        return 1


def _parsed(parser: argparse.ArgumentParser, words: Sequence[str]) -> argparse.Namespace:
    """Return the options in ``words``; a command that asks for JSON gets an error of argparse as JSON, too."""
    prints = False
    try:
        args, unknown = parser.parse_known_args(words)
        if not unknown:
            return args
        prints = hasattr(args, "format")
        parser.error(f"unrecognized arguments: {' '.join(unknown)}")
    except _WrongWords as exc:
        if (prints or exc.prints) and _common.format_in(words) == "json":
            _common.print_error(argparse.Namespace(format="json", warned=[], summary=[]), "UsageError", exc.message)
        raise


def _joined(argv: Sequence[str]) -> list[str]:
    """Return ``argv`` with ``--sort -flux`` as ``--sort=-flux``: argparse takes ``-flux`` for ``--format lux``."""
    words = list(argv)
    end = words.index("--") if "--" in words else len(words)
    for at in reversed(range(1, end)):
        if words[at - 1] == "--sort" and re.fullmatch(r"-([xy]|\w[\w-]+)", words[at]):
            words[at - 1:at + 1] = [f"--sort={words[at]}"]
    return words


def _message(exc: Exception, advised: bool = True) -> str:
    """Return the one-line message for an error; its advice names the options and commands of the command line."""
    from myraflib.utils import Fixer

    return Fixer.error_text(exc, _advice if advised else lambda advice: "")


def _advice(advice: Advice) -> str:
    """Return the advice of an error for the command line: ``use overwrite=True`` reads ``use --overwrite``."""
    name = advice.method or advice.option
    if name in WORDS:
        words = WORDS[name]
    elif advice.method:
        method = name.rpartition(".")[2]
        words = "myraf " + next((command for command, covers in _common.COMMANDS.items() if method in covers), method)
    else:
        words = "--" + name.replace("_", "-")
    if advice.value not in (True, ...):
        words += " none" if advice.value is None else f" {advice.value}"
    return advice.text.format(words)
