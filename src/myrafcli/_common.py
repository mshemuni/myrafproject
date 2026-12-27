"""What every ``myraf`` command shares: the command registry, shared options, loading files, printing results.

Only the standard library is imported here at module level, so building the
parser (which tab completion does on every key press) stays fast; ``myraflib``
is imported inside the functions that run a command.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from myrafcli._complete import attach, column_names
from myraflib.choices import TABLE_FILES, TABLE_FORMATS, TableFormat

if TYPE_CHECKING:
    from myraflib.fits import Fits
    from myraflib.fitsarray import FitsArray

Handler = Callable[[argparse.Namespace], int]

FORMAT_VARIABLE = "MYRAF_FORMAT"  # the format of tables for all commands, in the environment

COMMANDS: dict[str, tuple[str, ...]] = {}
"""Every command, with the library methods it calls (read by the parity test)."""

EXAMPLES: dict[str, tuple[str, ...]] = {}
"""The examples of every command, also of ``myraf hcalc timing`` and the like (read by the docs and the tests)."""


class UsageError(Exception):
    """The command line asks for something that cannot be done (printed as one line, exit code 2)."""


class _Help(argparse.HelpFormatter):
    """The help of a command: as always, but its examples keep their lines."""

    def _fill_text(self, text: str, width: int, indent: str) -> str:
        return text if text.startswith("examples:\n") else super()._fill_text(text, width, indent)


def add_examples(parser: argparse.ArgumentParser, *examples: str) -> None:
    """Put examples at the end of the help of a command; all commands use the same files in them.

    These are ``night/*.fits`` (raw), ``master/zero.fits``, ``reduced/*.fits``, ``image.fits`` and ``stars.ecsv``. The
    tests run the examples. One that would change files has ``-o``.
    """
    EXAMPLES[parser.prog] = examples
    parser.formatter_class = _Help
    parser.epilog = "\n  ".join(["examples:", *examples])


def add_command(subparsers: Any, name: str, func: Handler, help: str,
                covers: Sequence[str] = ()) -> argparse.ArgumentParser:
    """Add the command ``name`` running ``func``, and record the library methods it ``covers``."""
    parser: argparse.ArgumentParser = subparsers.add_parser(name, help=help, description=help)
    parser.set_defaults(func=func)
    COMMANDS[name] = tuple(covers)
    return parser


# ----- shared options ---------------------------------------------------------------


FILES = "FITS files: paths or patterns (*, ?, [...], **); 'mosaic.fits[2]' is only HDU 2 of a file with several images"


def add_files(parser: argparse.ArgumentParser, help: str = FILES) -> None:
    """Add the ``file`` argument: one or more paths or patterns, and the options for reading them."""
    parser.add_argument("file", nargs="+", help=help)
    add_run(parser)


def add_run(parser: argparse.ArgumentParser) -> None:
    """Add ``--quiet`` and ``--workers``."""
    parser.add_argument("--quiet", "-q", action="store_true", help="hide the progress bar and notes")
    parser.add_argument("--workers", type=int, metavar="N",
                        help="worker processes for a batch (default: the 'workers' setting, half the CPUs)")


def add_output(parser: argparse.ArgumentParser, required: bool = False) -> None:
    """Add ``--output-dir`` and ``--overwrite``.

    For commands that change images ``--output-dir`` is optional: without it
    the files themselves are changed. Commands that make new files require it.
    """
    if required:
        parser.add_argument("--output-dir", "-o", required=True, metavar="DIR",
                            help="folder for the new images; each keeps the name of the file it came from")
    else:
        parser.add_argument("--output-dir", "-o", metavar="DIR",
                            help="write changed copies to this folder, each under its file's name, instead of "
                                 "changing the files themselves")
    parser.add_argument("--overwrite", action="store_true",
                        help="replace files that already exist there" + ("" if required else " (needs --output-dir)"))


def add_format(parser: argparse.ArgumentParser, table: str = "") -> None:
    """Add ``--format`` for commands that print a table.

    ``table`` is for those that measure or look something up: the name of theirs in ``choices.TABLE_COLUMNS``. They
    get the options that choose what is printed, and ``--save``.
    """
    parser.add_argument("--format", "-f", choices=TABLE_FORMATS,
                        help="how to print the result; compact is short, for LLMs and a quick look (default: table, "
                             f"or what {FORMAT_VARIABLE} or the setting 'format' says)")
    if table:
        names = column_names(table)
        attach(parser.add_argument("--columns", nargs="+", action="extend", metavar="NAME",
                                   help="print only these columns, in this order"), names)
        attach(parser.add_argument("--sort", metavar="NAME",
                                   help="sort the rows by this column; -NAME: the largest first"), names)
        parser.add_argument("--limit", type=int, metavar="N",
                            help="print at most this many rows, after sorting (default: all; compact: 20)")
        parser.set_defaults(columns_of=names)
        parser.add_argument("--save", metavar="FILE",
                            help="also write the whole table, with all digits, to this file: "
                                 + ", ".join(TABLE_FILES))
        if "--overwrite" not in parser._option_string_actions:
            parser.add_argument("--overwrite", action="store_true", help="replace the file of --save if it exists")


def add_origin(parser: argparse.ArgumentParser) -> None:
    """Add ``--one-based`` for commands that read or print pixel positions."""
    parser.add_argument("--one-based", action="store_true",
                        help="read and print pixel positions counted from 1, as IRAF and DS9 do (default: from 0)")


def add_positions(parser: argparse.ArgumentParser, sky: bool = True) -> None:
    """Add the ways to give positions: ``--xy``, ``--positions`` and (with ``sky``) ``--sky``."""
    parser.add_argument("--xy", nargs=2, type=float, action="append", metavar=("X", "Y"),
                        help="a pixel position (repeat for more)")
    parser.add_argument("--positions", "-p", metavar="TABLE",
                        help="a table file with x/y (or x_centroid/y_centroid) columns"
                             + (", a sky column, or ra/dec columns (in degrees unless they have a unit)" if sky else "")
                             + ", e.g. written by 'myraf extract --format csv'")
    if sky:
        parser.add_argument("--sky", action="append", metavar="'RA DEC'",
                            help="a sky position, e.g. '05:41:00 -02:27:00' or '85.25 -2.45' (repeat for more)")
    add_origin(parser)


def add_resampling(parser: argparse.ArgumentParser) -> None:
    """Add the resampling options of ``shift``, ``rotate`` and ``align``."""
    from myraflib.choices import BOUNDARIES, INTERPOLANTS

    parser.add_argument("--interpolant", choices=INTERPOLANTS, default="linear",
                        help="interpolant (poly3, poly5, sinc, lsinc and drizzle need --match-iraf; default: linear)")
    parser.add_argument("--boundary", choices=BOUNDARIES, default="nearest",
                        help="how pixels outside the image are filled (default: nearest)")
    parser.add_argument("--constant", type=float, default=0.0, help="the value for --boundary constant (default: 0)")
    parser.add_argument("--match-iraf", action=argparse.BooleanOptionalAction, default=False,
                        help="compute the pixels exactly as IRAF does (slower; default: no)")


# ----- reading ----------------------------------------------------------------------


def load(args: argparse.Namespace) -> FitsArray:
    """Return the images named by ``args.file`` (paths or patterns), in order; all of a file with several.

    An image that is named more than once, however its path is written, is taken
    once, where it comes first: ``combine`` would count it twice.
    """
    _check_table(args)
    from myraflib.fitsarray import FitsArray

    images = FitsArray([], progress=progress(args), workers=args.workers)
    for pattern in args.file:
        images.merge(FitsArray.from_pattern(pattern))
    first = {label: position for position, label in reversed(list(enumerate(images.labels())))}
    if len(first) < len(images):
        note(args, f"left out {len(images) - len(first)} image(s) that were given more than once")
    return images[sorted(first.values())]


def progress(args: argparse.Namespace) -> bool:
    """Return whether to draw progress bars: not with ``--quiet``, and only on a terminal."""
    return not getattr(args, "quiet", False) and sys.stderr.isatty()


def open_image(path: str) -> Fits:
    """Return the one image in ``path`` (a reference, a master frame...), which may name one of several."""
    from myraflib.fits import Fits

    try:
        return Fits.from_path(Path(path).expanduser())
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"no such file: {path}") from exc


def positions(args: argparse.Namespace, required: bool = True) -> Any:
    """Return the positions given with ``--xy``, ``--positions`` or ``--sky``, as MYRaf's methods take them.

    With ``--one-based`` pixel positions are moved to MYRaf's 0-based count.
    Rows of a table that have no position are left out. Returns ``None`` when
    none is given and ``required`` is False.
    """
    import numpy as np

    given = [name for name in ("xy", "positions", "sky") if getattr(args, name, None)]
    if len(given) > 1:
        raise UsageError(f"give positions one way, not with {' and '.join('--' + name for name in given)}")
    if not given:
        if required:
            raise UsageError("give positions with --xy, --positions" + (" or --sky" if hasattr(args, "sky") else ""))
        return None
    offset = -1.0 if args.one_based else 0.0
    if args.xy:
        return np.asarray(args.xy, dtype=np.float64) + offset
    from myraflib.positions import parse_coords, table_positions
    from myraflib.tables import read_table

    if getattr(args, "sky", None):
        return parse_coords(skys=args.sky)
    table = read_table(args.positions)
    try:
        found = table_positions(table)
    except KeyError as exc:
        raise UsageError(f"{args.positions}: {exc.args[0]}") from exc
    if not (isinstance(found, np.ndarray) or hasattr(args, "sky")):
        raise UsageError(f"{args.positions}: it has sky positions, and pixels are needed (x/y columns)")
    rows = _rows_shown(args.positions)
    if rows:
        note(args, f"{args.positions}: it has only {rows} rows; --save writes all")
    if len(found) < len(table):
        note(args, f"{args.positions}: left out {len(table) - len(found)} row(s) without a position")
    return found + offset if isinstance(found, np.ndarray) else found


def _rows_shown(path: str) -> str:
    """Return ``"20 of 162"`` if the table in ``path`` was printed with rows left out, as with ``--limit``."""
    with Path(path).expanduser().open("rb") as file:
        found = re.match(rb"# rows: (\d+ of \d+)", file.readline(100))
    return found[1].decode() if found else ""


# ----- writing ----------------------------------------------------------------------


def note(args: argparse.Namespace, message: str) -> None:
    """Print a note for the user on stderr, unless ``--quiet``."""
    if not getattr(args, "quiet", False):
        print(message, file=sys.stderr)


def write_images(args: argparse.Namespace, images: FitsArray,
                 run: Callable[[FitsArray, str | Path | None], FitsArray]) -> int:
    """Run ``run(images, save_to)``: in place, or as copies in ``--output-dir``; return the exit code.

    - No ``--output-dir``: the files themselves change (``save_to=None``).
    - ``--output-dir``: each copy is written there as soon as it is made; if one of the
      files exists, nothing is done.
    - ``--output-dir`` with ``--overwrite``: the copies replace what is there when
      all of them are ready (see ``replace_files``).
    """
    if not args.output_dir:
        if args.overwrite and not getattr(args, "save", None):
            raise UsageError("--overwrite needs --output-dir (without it the files themselves are changed)")
        run(images, None)
        note(args, f"changed {len(images)} image(s) in place")
        return 0
    from myraflib.files import replace_files

    made = (replace_files(args.output_dir, lambda folder: run(images, folder), images) if args.overwrite
            else run(images, args.output_dir))
    note(args, f"wrote {len(made)} image(s) to {args.output_dir}")
    return 0


def table_format(args: argparse.Namespace) -> TableFormat:
    """Return the format for a table: ``--format``, else ``MYRAF_FORMAT``, else the setting ``format``."""
    if args.format:
        return cast(TableFormat, args.format)
    chosen = os.environ.get(FORMAT_VARIABLE)
    if chosen:
        if chosen not in TABLE_FORMATS:
            raise UsageError(f"{FORMAT_VARIABLE}={chosen}: choose one of {', '.join(TABLE_FORMATS)}")
        return chosen
    from myraflib.config import config

    return cast(TableFormat, config.get("format"))


def refuse_table_options(args: argparse.Namespace, why: str) -> None:
    """Raise :class:`UsageError` for an option about a table that this command does not print now."""
    given = next((name for name in ("columns", "sort", "limit", "save") if getattr(args, name) is not None), None)
    if given:
        raise UsageError(f"{why}: it takes no --{given}")


def _check_table(args: argparse.Namespace) -> None:
    """Find what is wrong with the options for a table before the work is done."""
    if hasattr(args, "format"):
        args.format = table_format(args)
    if hasattr(args, "columns_of"):
        names = args.columns_of(parsed_args=args)
        for option, name in (*(("columns", name) for name in args.columns or ()), ("sort", args.sort)):
            if name is not None and name.removeprefix("-" if option == "sort" else "") not in names:
                raise UsageError(f"--{option} {name}: there is no such column; choose from {', '.join(names)}")
        if args.limit is not None and args.limit < 1:
            raise UsageError(f"--limit {args.limit}: at least 1 row is printed")
    if getattr(args, "save", None):
        from myraflib.tables import table_file

        table_file(args.save, args.overwrite)


def print_table(args: argparse.Namespace, table: Any, whole: bool = False) -> int:
    """Print ``table`` in the format asked for, and write it to the file of ``--save``; return the exit code.

    ``whole``: also ``compact`` prints every row, as of a list that is never long.
    """
    from myraflib.tables import table_text, write_table

    origin = 1 if getattr(args, "one_based", False) else 0
    rest = "--save FILE writes all" if hasattr(args, "save") else ""
    if getattr(args, "save", None):
        write_table(table, args.save, args.overwrite, origin)
        note(args, f"wrote {len(table)} row(s) to {args.save}")
        rest = f"all in {args.save}"
    limit = getattr(args, "limit", None) or (max(len(table), 1) if whole else None)
    print(table_text(table, table_format(args), getattr(args, "columns", None), getattr(args, "sort", None), limit,
                     origin, rest))
    return 0


def print_groups(args: argparse.Namespace, keys: Sequence[str], groups: dict[tuple[Any, ...], Any]) -> int:
    """Print ``group_by``'s groups in ``--format``: each group's values, then its files; return the exit code.

    A table or CSV gets a ``# group N: KEY=value, ...`` line above each
    group's ``image`` column; JSON is ``{"groups": [{"values": {...}, "images": [...]}]}``. ``compact`` has
    one row for each group, with the first and the last of more than three images, and 20 groups at most.
    """
    from astropy.table import QTable

    from myraflib.tables import compact, json_value, short_names

    names, chosen = [key.strip().upper() for key in keys], table_format(args)
    if chosen == "compact":
        folder, short = short_names([label for images in groups.values() for label in images.labels()])
        left = iter(short)
        members = [[next(left) for _ in images] for images in groups.values()]
        table = QTable(rows=[(*(str(value) for value in values), len(files),
                              " ".join(files if len(files) <= 3 else [files[0], "...", files[-1]]))
                             for values, files in zip(groups, members, strict=True)], names=[*names, "count", "images"])
        print((f"# folder={folder}\n" if folder else "") + compact(table, rest="--format csv prints all"))
        return 0
    if chosen == "json":
        result = {"groups": [
            {"values": {name: json_value(value) for name, value in zip(names, values, strict=True)},
             "images": images.labels()}
            for values, images in groups.items()]}
        print(json.dumps(result, indent=2))
        return 0
    for number, (values, images) in enumerate(groups.items(), start=1):
        shared = ", ".join(f"{name}={value!r}" for name, value in zip(names, values, strict=True))
        print(f"# group {number}: {shared} ({len(images)} image(s))")
        print_table(args, QTable({"image": images.labels()}))
    return 0


def print_json(value: Any) -> int:
    """Print a plain value (settings, lists) as JSON; return the exit code."""
    print(json.dumps(value, indent=2, default=str))
    return 0
