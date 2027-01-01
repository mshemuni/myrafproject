"""What every ``myraf`` command shares: the command registry, shared options, loading files, printing results.

Only the standard library is imported here at module level, so building the
parser (which tab completion does on every key press) stays fast; ``myraflib``
is imported inside the functions that run a command.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import warnings
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from myrafcli._complete import attach, column_names, observatories
from myraflib.choices import TABLE_FILES, TABLE_FORMATS, TableFormat

if TYPE_CHECKING:
    from myraflib.fits import Fits
    from myraflib.fitsarray import FitsArray

Handler = Callable[[argparse.Namespace], int]

FORMAT_VARIABLE = "MYRAF_FORMAT"  # the format of tables for all commands, in the environment
SUMMARY = "myraflib.summary"  # the logger on which the library says what an operation did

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


def add_output(parser: argparse.ArgumentParser, required: bool = False, table: bool = False) -> None:
    """Add ``--output-dir``, ``--overwrite`` and the ``--format`` of commands that write files.

    For commands that change images ``--output-dir`` is optional: without it
    the files themselves are changed. Commands that make new files require it.
    ``table``: the command prints a table, too, and gets its ``--format`` from :func:`add_format`.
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
    if not table:
        add_files_format(parser)


def add_files_format(parser: argparse.ArgumentParser) -> None:
    """Add ``--format`` for commands that print no table, but write files."""
    parser.add_argument("--format", "-f", choices=TABLE_FORMATS,
                        help="json prints which files were written, for a program; the others print nothing more than "
                             f"the note (default: table, or what {FORMAT_VARIABLE} or the setting 'format' says)")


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


def add_place(parser: argparse.ArgumentParser) -> None:
    """Add the ways to say where the observatory is: ``--location`` or ``--site``, and ``--west-longitude``."""
    place = parser.add_mutually_exclusive_group()
    attach(place.add_argument("--location", help="an observatory name, or a header keyword holding one "
                                                 "(default: OBSGEO/SITELAT keywords)"), observatories)
    place.add_argument("--site", nargs=3, type=float, metavar=("LAT", "LON", "HEIGHT"),
                       help="the observatory's latitude and east longitude in degrees, height in metres")
    parser.add_argument("--west-longitude", action=argparse.BooleanOptionalAction, default=False,
                        help="read SITELONG/LONG-OBS as west-positive (default: no)")


def place(args: argparse.Namespace) -> Any:
    """Return the observatory that was given, as the library takes it."""
    return tuple(args.site) if args.site else args.location


def add_resampling(parser: argparse.ArgumentParser) -> None:
    """Add the resampling options of ``shift``, ``rotate`` and ``align``."""
    from myraflib.choices import BOUNDARIES, INTERPOLANTS

    parser.add_argument("--interpolant", choices=INTERPOLANTS, default="linear",
                        help="interpolant (poly3, poly5, sinc, lsinc and drizzle need --match-iraf; default: linear)")
    parser.add_argument("--boundary", choices=BOUNDARIES, default="nearest",
                        help="how the masked pixels outside the image are filled (default: nearest)")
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
        warn(args, f"left out {len(images) - len(first)} image(s) that were given more than once")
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
    if args.xy:
        return np.asarray(args.xy, dtype=np.float64) - args.one_based
    from myraflib.positions import parse_coords
    from myraflib.tables import read_table

    if getattr(args, "sky", None):
        return parse_coords(skys=args.sky)
    table = read_table(args.positions)
    found = _positions_in(args, table)
    if not (isinstance(found, np.ndarray) or hasattr(args, "sky")):
        raise UsageError(f"{args.positions}: it has sky positions, and pixels are needed (x/y columns)")
    rows = _rows_shown(args.positions)
    if rows:
        warn(args, f"{args.positions}: it has only {rows} rows; --save writes all")
    if len(found) < len(table):
        warn(args, f"{args.positions}: left out {len(table) - len(found)} row(s) without a position")
    return found


def stars_in(args: argparse.Namespace, numbers: Sequence[str]) -> Any:
    """Return the positions of the stars with these ``numbers`` in the table of ``--positions``.

    Each is the ``id`` or the ``label`` of a star there; in a table without them, its row, from 1.
    """
    import numpy as np

    from myraflib.tables import read_table

    table = read_table(args.positions)
    key = next((name for name in ("id", "label") if name in table.colnames), "")
    known = [str(value) for value in table[key]] if key else [str(row + 1) for row in range(len(table))]
    rows = []
    for number in numbers:
        same = [row for row, value in enumerate(known) if value == number.strip()]
        if not same:
            raise UsageError(f"{args.positions}: it has no star with the {key or 'row'} {number}")
        found = _positions_in(args, table[same])
        if len(found) < len(same):
            raise UsageError(f"{args.positions}: the star with the {key or 'row'} {number} has no position")
        far = np.ptp(found, axis=0) > 0.01 if isinstance(found, np.ndarray) else found.separation(found[0]).deg > 1e-5
        if np.any(far):
            raise UsageError(f"{args.positions}: the {key} {number} is there {len(found)} times, at different places: "
                             "give a table of one image")
        rows.append(same[0])
    return _positions_in(args, table[rows])


def _positions_in(args: argparse.Namespace, table: Any) -> Any:
    """Return the positions in ``table``, which is from the file of ``--positions``; pixels from 0."""
    import numpy as np

    from myraflib.positions import table_positions

    try:
        found = table_positions(table)
    except KeyError as exc:
        raise UsageError(f"{args.positions}: {exc.args[0]}") from exc
    return found - args.one_based if isinstance(found, np.ndarray) else found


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


def warn(args: argparse.Namespace, message: str) -> None:
    """Print a note about something in the input that was left out; JSON has it among its ``warnings``."""
    note(args, message)
    args.warned.append(message)


class _Keeper(logging.Handler):
    """Keeps the text of each warning that is logged, or of all from another ``level`` on, once."""

    def __init__(self, texts: list[str], level: int = logging.WARNING) -> None:
        super().__init__(level)
        self.texts = texts
        self.heard = 0

    def emit(self, record: logging.LogRecord) -> None:
        self.keep(record.getMessage())

    def keep(self, text: str) -> None:
        self.heard += 1
        if text not in self.texts:
            self.texts.append(text)


@contextmanager
def warnings_kept(args: argparse.Namespace) -> Iterator[None]:
    """Keep the warnings in ``args.warned`` for ``--format json``; they are still said on stderr, too."""
    if getattr(args, "format", None) != "json":
        yield
        return
    import astropy  # noqa: F401 - it puts its own function in the place of warnings.showwarning: do that first

    keeper, shown = _Keeper(args.warned), warnings.showwarning

    def show(message: Warning | str, category: type[Warning], *rest: Any, **more: Any) -> None:
        heard = keeper.heard
        shown(message, category, *rest, **more)
        if keeper.heard == heard:  # astropy logs its own warnings, and the keeper has heard them
            keeper.keep(f"{category.__name__}: {message}")

    logging.getLogger().addHandler(keeper)
    warnings.showwarning = show
    try:
        yield
    finally:
        warnings.showwarning = shown
        logging.getLogger().removeHandler(keeper)


@contextmanager
def summary_kept(args: argparse.Namespace) -> Iterator[None]:
    """Keep in ``args.summary`` what the library says that it did; with ``--quiet`` it is not even measured."""
    if getattr(args, "quiet", False):
        yield
        return
    logger, keeper = logging.getLogger(SUMMARY), _Keeper(args.summary, logging.INFO)
    level, propagate = logger.level, logger.propagate
    logger.addHandler(keeper)
    logger.setLevel(min(logging.INFO, logger.getEffectiveLevel()))
    logger.propagate = False  # it is printed with the note, and not again as a message of the log
    try:
        yield
    finally:
        logger.propagate = propagate
        logger.setLevel(level)
        logger.removeHandler(keeper)


def summary(args: argparse.Namespace) -> list[str]:
    """Return what the library said that it did, a line for each image or one for all; JSON has it itself."""
    return [] if getattr(args, "format", None) == "json" else args.summary


def write_images(args: argparse.Namespace, images: FitsArray,
                 run: Callable[[FitsArray, str | Path | None], FitsArray]) -> int:
    """Do what :func:`change_images` does, and print the files with ``--format json``; return the exit code."""
    files = change_images(args, images, run)
    return print_json(args, files) if args.format == "json" else 0


def change_images(args: argparse.Namespace, images: FitsArray,
                  run: Callable[[FitsArray, str | Path | None], FitsArray]) -> dict[str, Any]:
    """Run ``run(images, save_to)``: in place, or as copies in ``--output-dir``; return what JSON says of the files.

    What the library says that it did is printed, and a note about the files.

    - No ``--output-dir``: the files themselves change (``save_to=None``).
    - ``--output-dir``: each copy is written there as soon as it is made; if one of the
      files exists, nothing is done.
    - ``--output-dir`` with ``--overwrite``: the copies replace what is there when
      all of them are ready (see ``replace_files``).
    """
    if not args.output_dir:
        if args.overwrite and not getattr(args, "save", None):
            raise UsageError("--overwrite needs --output-dir (without it the files themselves are changed)")
        changed = run(images, None)
        note(args, "\n".join([*summary(args), f"changed {len(images)} image(s) in place"]))
        return written(changed.files(), in_place=True)
    from myraflib.files import replace_files

    made = (replace_files(args.output_dir, lambda folder: run(images, folder), images) if args.overwrite
            else run(images, args.output_dir))
    note(args, "\n".join([*summary(args), f"wrote {len(made)} image(s) to {args.output_dir}"]))
    return written(made.files())


def written(files: Iterable[str | Path | None], in_place: bool = False) -> dict[str, Any]:
    """Return what JSON says of the files that were written: a file with several images is there once."""
    paths = dict.fromkeys(os.path.abspath(file) for file in files if file is not None)
    return {"files": list(paths), "in_place": in_place}


def print_files(args: argparse.Namespace, files: Iterable[str | Path | None], message: str) -> int:
    """Print the note about new files, and with ``--format json`` which they are; return the exit code."""
    note(args, message)
    return print_json(args, written(files)) if args.format == "json" else 0


def table_format(args: argparse.Namespace) -> TableFormat:
    """Return the format to print in: ``--format``, else ``MYRAF_FORMAT``, else the setting ``format``.

    ``main`` puts it into ``args.format`` before it runs a command.
    """
    if args.format:
        return cast(TableFormat, args.format)
    chosen = os.environ.get(FORMAT_VARIABLE)
    if chosen:
        if chosen not in TABLE_FORMATS:
            raise UsageError(f"{FORMAT_VARIABLE}={chosen}: choose one of {', '.join(TABLE_FORMATS)}")
        return chosen
    from myraflib.config import config

    return cast(TableFormat, config.get("format"))


def format_in(words: Sequence[str]) -> str:
    """Return the format that a command asks for which argparse does not understand."""
    parser = argparse.ArgumentParser(add_help=False, exit_on_error=False)
    parser.add_argument("--format", "-f")
    try:
        return table_format(parser.parse_known_args(words)[0])
    except (argparse.ArgumentError, UsageError, ValueError, OSError):  # not even that, or no such format
        return ""


def refuse_table_options(args: argparse.Namespace, why: str) -> None:
    """Raise :class:`UsageError` for an option about a table that this command does not print now."""
    given = next((name for name in ("columns", "sort", "limit", "save") if getattr(args, name) is not None), None)
    if given:
        raise UsageError(f"{why}: it takes no --{given}")


def _check_table(args: argparse.Namespace) -> None:
    """Find what is wrong with the options for a table before the work is done."""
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


def print_table(args: argparse.Namespace, table: Any, whole: bool = False, files: dict[str, Any] | None = None) -> int:
    """Print ``table`` in the format asked for, and write it to the file of ``--save``; return the exit code.

    ``whole``: also ``compact`` prints every row, as of a list that is never long. ``files``: what JSON says of the
    files that the command wrote before, from :func:`change_images`.
    """
    from myraflib.tables import json_table, table_text, write_table

    origin = 1 if getattr(args, "one_based", False) else 0
    rest = "--save FILE writes all" if hasattr(args, "save") else ""
    if getattr(args, "save", None):
        write_table(table, args.save, args.overwrite, origin)
        note(args, f"wrote {len(table)} row(s) to {args.save}")
        rest = f"all in {args.save}"
    limit = getattr(args, "limit", None) or (max(len(table), 1) if whole else None)
    columns, sort = getattr(args, "columns", None), getattr(args, "sort", None)
    if args.format == "json":
        return print_json(args, {**json_table(table, columns, sort, limit, origin), **(files or {})})
    print(table_text(table, args.format, columns, sort, limit, origin, rest))
    return 0


def print_groups(args: argparse.Namespace, keys: Sequence[str], groups: dict[tuple[Any, ...], Any]) -> int:
    """Print ``group_by``'s groups in ``--format``: each group's values, then its files; return the exit code.

    A table or CSV gets a ``# group N: KEY=value, ...`` line above each
    group's ``image`` column; JSON is ``{"groups": [{"values": {...}, "images": [...]}]}``. ``compact`` has
    one row for each group, with the first and the last of more than three images, and 20 groups at most.
    """
    from astropy.table import QTable

    from myraflib.tables import compact, json_value, short_names

    names = [key.strip().upper() for key in keys]
    if args.format == "compact":
        folder, short = short_names([label for images in groups.values() for label in images.labels()])
        left = iter(short)
        members = [[next(left) for _ in images] for images in groups.values()]
        table = QTable(rows=[(*(str(value) for value in values), len(files),
                              " ".join(files if len(files) <= 3 else [files[0], "...", files[-1]]))
                             for values, files in zip(groups, members, strict=True)], names=[*names, "count", "images"])
        print((f"# folder={folder}\n" if folder else "") + compact(table, rest="--format csv prints all"))
        return 0
    if args.format == "json":
        return print_json(args, {"groups": [
            {"values": {name: json_value(value) for name, value in zip(names, values, strict=True)},
             "images": images.labels()}
            for values, images in groups.items()]})
    for number, (values, images) in enumerate(groups.items(), start=1):
        shared = ", ".join(f"{name}={value!r}" for name, value in zip(names, values, strict=True))
        print(f"# group {number}: {shared} ({len(images)} image(s))")
        print_table(args, QTable({"image": images.labels()}))
    return 0


def print_json(args: argparse.Namespace, result: dict[str, Any]) -> int:
    """Print the result of a command as JSON, with what was done and the warnings; return the exit code."""
    done = {"summary": args.summary} if args.summary else {}
    return print_value({**result, **done, "warnings": args.warned})


def print_error(args: argparse.Namespace, kind: str, message: str, advice: str = "") -> None:
    """With ``--format json``, print an error where the result would be; stderr has it in every format."""
    if getattr(args, "format", None) == "json":
        print_json(args, {"error": {"kind": kind, "message": message, "advice": advice or None}})


def print_value(value: Any) -> int:
    """Print a plain value (settings, lists) as JSON; return the exit code."""
    print(json.dumps(value, indent=2, default=str))
    return 0
