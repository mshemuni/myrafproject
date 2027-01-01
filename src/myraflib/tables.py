"""Result tables for programs that show, print or read them, as the command line and the window do.

MYRaf's results are astropy tables with columns of quantities, sky positions and times,
and header values of any type. :func:`table_text` gives one as text, in each format that the commands
have, :func:`compact` in the shortest of them, and :func:`write_table` writes one to a file.

:func:`plain_table` and :func:`json_value` return what is simpler to write: columns of numbers
and text, and one cell for JSON. The others are about the columns that hold pixel positions.
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
import warnings
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from myraflib import _writing
from myraflib.choices import IRAF_TIMING_KEYS, TABLE_FILES, TABLE_FORMATS, TIMING_KEYS, TableFormat

if TYPE_CHECKING:
    from astropy.table import QTable

    from myraflib._timing import Timing

#: The pairs of columns that hold pixel positions; the first pair that a table has is taken.
POSITION_COLUMNS = (("x_centroid", "y_centroid"), ("x", "y"), ("xcentroid", "ycentroid"))
#: How many rows :func:`compact` shows at most, unless it is told otherwise.
COMPACT_ROWS = 20

# What ``compact`` shows of the tables with many columns, which it knows by a column that only they have; and the
# column that says which stars are the brightest (``-``: the largest value).
_MAIN_COLUMNS = {
    "cier": (("image", "id", "x_centroid", "y_centroid", "aperture", "mag", "mag_err", "flag"), "mag"),  # photometry
    "dmag": (("image", "aperture", "bjd", "airmass", "dmag", "dmag_err", "dmag_check", "dmag_err_check", "flag"),
             ""),  # light_curve
    "kron_flux": (("image", "label", "x_centroid", "y_centroid", "kron_flux", "flags"), "-kron_flux"),  # extract
    "daofind_mag": (("image", "id", "x_centroid", "y_centroid", "flux"), "-flux"),  # daofind
    "comment": (("image", "key", "value"), ""),  # header and hselect
}
_OPTIONS = ("itime", "epadu", "zmag")  # of photometry and light_curve: magnitudes mean nothing without them


def read_table(path: str | Path) -> QTable:
    """Return the table in ``path`` (ECSV, CSV, FITS, VOTable, or any ASCII table astropy reads)."""
    from astropy.table import QTable

    file = Path(path).expanduser()
    if not file.is_file():
        raise FileNotFoundError(f"no such file: {path}")
    try:
        return QTable.read(file)
    except Exception:  # astropy cannot tell the format from the name: try ASCII
        return QTable.read(file, format="ascii")


def table_text(table: Any, format: TableFormat = "table", columns: Sequence[str] | None = None, sort: str | None = None,
               limit: int | None = None, origin: int = 0, rest: str = "") -> str:
    """Return ``table`` as text in ``format``, one of :data:`~myraflib.choices.TABLE_FORMATS`, as the commands print it.

    - ``table``: columns side by side, to read;
    - ``csv``: with all digits, for a spreadsheet or another program;
    - ``json``: the same for a program, with units and options, as :func:`json_table` has it;
    - ``compact``: what one needs first, in few characters; see :func:`compact`.

    ``columns``, ``sort`` and ``limit`` choose what is shown, as in :func:`compact`. Without them it is every column
    and row, but for ``compact``, which has its own columns and :data:`COMPACT_ROWS` rows. When rows are left out, the
    first line says how many there are, and what ``rest`` says; ``json`` has their number in ``total_rows``.

    With ``origin=1`` the pixel positions count from 1, as in IRAF and DS9. All formats say where they count from:
    ``json`` in ``pixel_origin``, the others in a line that begins with ``#``.
    """
    from myraflib.utils import Checker  # which imports this module

    Checker.choice("format", format, TABLE_FORMATS)
    if format == "compact":
        return compact(table, columns, sort, COMPACT_ROWS if limit is None else limit, origin, rest)
    if format == "json":
        return json.dumps(json_table(table, columns, sort, limit, origin), indent=2)
    if origin:
        table = moved_positions(table, origin)
    plain = plain_table(table)
    names, rows, said = _chosen(plain, columns or plain.colnames, sort, limit)
    note = origin_note(plain[names], origin)
    plain = plain[names][rows]
    lines = [f"# {line}" for line in ("; ".join([said, *([rest] if rest else [])]) if said else "", note) if line]
    if format == "csv":
        return "\n".join([*lines, _csv(plain).removesuffix("\n")])
    lines += plain.pformat(max_lines=-1, max_width=-1) if len(plain) else ["(no rows)"]
    return "\n".join(lines)


def json_table(table: Any, columns: Sequence[str] | None = None, sort: str | None = None, limit: int | None = None,
               origin: int = 0) -> dict[str, Any]:
    """Return ``table`` as the plain values that JSON has: numbers, text, lists and dictionaries.

    - ``rows``: a dictionary for each row; a missing value is ``None``.
    - ``units``: the unit of each column that has one.
    - ``meta``: the options of the measurement, from the ``meta`` of the table. After photometry with ``track=True`` its
      ``tracking`` says how each image was placed.
    - ``pixel_origin``: where pixel positions count from, if the table has any.
    - ``total_rows``: how many rows there are, if some are left out.

    ``columns``, ``sort``, ``limit`` and ``origin`` are as in :func:`table_text`.

    >>> from myraflib.tables import json_table
    >>> table = Fits.sample().photometry([[107, 519]], apertures=5, itime=30)
    >>> values = json_table(table, columns=["id", "aperture"])
    >>> values["rows"], values["units"]
    ([{'id': 1, 'aperture': 5.0}], {'aperture': 'pix'})
    >>> values["meta"]["itime"], values["meta"]["zmag"]
    (30, 25.0)
    """
    if origin:
        table = moved_positions(table, origin)
    plain = plain_table(table)
    names, rows, said = _chosen(plain, columns or plain.colnames, sort, limit)
    return {"rows": _json_rows(table[rows], names),
            "units": {name: str(plain[name].unit) for name in names if str(plain[name].unit or "")},
            "meta": json_value(dict(table.meta)),
            **({"pixel_origin": origin} if origin_note(plain[names], origin) else {}),
            **({"total_rows": len(plain)} if said else {})}


def compact(table: Any, columns: Sequence[str] | None = None, sort: str | None = None,
            limit: int | None = COMPACT_ROWS, origin: int = 0, rest: str = "") -> str:
    """Return ``table`` as a short CSV that says once what others repeat in every row.

    It is made for LLMs, which pay for each character, and for a quick look. Lines with ``#`` come first:
    how many rows there are, the columns that are the same in all of them, also in those left out, and the units.

    - ``columns``: which columns to show, by their names in :func:`plain_table`. Without it the main ones of
      photometry, light curves, ``extract``, ``daofind`` and headers, and all of other tables.
    - ``sort``: the column to sort by; with ``-`` before its name, from the largest value. Missing values come last.
      Without it the rows keep their order, but of the stars of one image the brightest are shown if there
      are more than ``limit``.
    - ``limit``: how many rows to show at most, after sorting; ``None`` shows all.
    - ``origin``: 1 counts pixel positions from 1, as IRAF and DS9 do.
    - ``rest``: what to add when rows or columns are left out, such as where all of them are.

    Numbers have the digits that mean something: 0.01 pixel, 0.0001 mag, 5 decimals of a degree or a JD, and 6
    digits otherwise. Values from a header stay as they are. A missing value is empty.

    >>> from myraflib.tables import compact
    >>> stars = Fits.sample().daofind(fwhm=5, threshold=10)
    >>> print(compact(stars, limit=3))
    # rows: 3 of 162, the brightest; columns: 4 of 11
    # pixels count from 0
    id,x_centroid,y_centroid,flux
    144,170.49,739.63,463586
    96,340.34,345.01,380850
    92,318.79,320.21,371359
    """
    known = plain_table(moved_positions(table, origin) if origin else table)
    main, brightest = _main_columns(known)
    one_image = "image" not in known.colnames or _is_same(known["image"])
    names, rows, said_rows = _chosen(known, columns or main, sort, limit, brightest if one_image else "")
    count = len(known)

    exact = {name for name in table.colnames if getattr(table[name], "dtype", None) == object}
    cells = {name: _texts(known[name], rows, name in exact) for name in names}
    folder = ""
    if "image" in cells:
        folder, short = short_names([str(value) for value in known["image"]])
        cells["image"] = [short[row] for row in rows]
    same = [name for name in names if count > 1 and _is_same(known[name])]
    shown = [name for name in names if name not in same] or names[:1]

    parts = [said_rows or f"rows: {count}"]
    if len(names) < len(known.colnames):
        parts.append(f"columns: {len(names)} of {len(known.colnames)}")
    lines = ["; ".join([*parts, *([rest] if rest and (said_rows or len(parts) > 1) else [])])]
    said = [*([f"folder={folder}"] if folder else []), *(f"{name}={cells[name][0] or '\"\"'}" for name in same)]
    if said and said_rows:  # not only those that are shown
        said[0] = f"all rows: {said[0]}"
    if {"cier", "dmag"} & set(known.colnames):
        said += [f"{name}={_number(known.meta[name])}" for name in _OPTIONS if name in known.meta]
    lines += [", ".join(said)] if said else []
    units: dict[str, list[str]] = {}
    for name in names:  # that a position is in pixels and mag in magnitudes needs no words
        if known[name].unit is not None and not (_is_position(name) or "mag" in name):
            units.setdefault(str(known[name].unit), []).append(name)
    about = [f"pixels count from {origin}"] if any(map(_is_position, names)) else []
    about += [f"{', '.join(those)} in {unit}" for unit, those in units.items()]
    lines += ["; ".join(about)] if about else []

    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(shown)
    writer.writerows(zip(*(cells[name] for name in shown), strict=True))
    return "\n".join([*(f"# {line}" for line in lines), stream.getvalue().removesuffix("\n")])


def write_table(table: Any, path: str | Path, overwrite: bool = False, origin: int = 0) -> Path:
    """Write ``table`` with all its rows, columns and digits to the file ``path``, and return the path.

    The ending of the name says what it becomes: ``.ecsv`` keeps units, times and sky positions; ``.csv``,
    ``.fits`` and ``.vot`` (VOTable) get plain columns. :func:`read_table` reads all of them. A file that is there
    already is refused unless ``overwrite``. With ``origin=1`` pixel positions count from 1, and the file says so:
    a CSV in its first line, the others as ``pixel_origin`` in the table's ``meta`` (not a VOTable, which has none).
    """
    file = table_file(path, overwrite)
    if origin:
        table = moved_positions(table, origin)
        table.meta["pixel_origin"] = origin
    kind = TABLE_FILES[file.suffix.lower()]
    with _writing.replacing(file) as new:
        if kind == "ascii.csv":
            note = origin_note(table, origin)
            text = (f"# {note}\n" if note else "") + _csv(plain_table(table))
            new.write_text(text, encoding="utf-8", newline="\n")
        else:
            with warnings.catch_warnings():  # FITS keywords are short: astropy warns for each longer one
                warnings.simplefilter("ignore")
                (table if kind == "ascii.ecsv" else plain_table(table)).write(new, format=kind)
    return file


def table_file(path: str | Path, overwrite: bool = False) -> Path:
    """Return ``path`` if :func:`write_table` can write a table there; raise its error if not, before the work."""
    from myraflib.utils import Checker

    file = Path(path).expanduser()
    if file.suffix.lower() not in TABLE_FILES:
        raise ValueError(f"{path}: a table can be written to {', '.join(TABLE_FILES)}")
    Checker.overwrite([file], overwrite)
    return file


def short_names(names: list[str]) -> tuple[str, list[str]]:
    """Return the folder that the images ``names`` share, as seen from the current one, and their names in it.

    One image, and images that are not files, have their names only: ``""``.
    """
    here = Path.cwd()
    try:
        folder = Path(os.path.commonpath([Path(name).parent for name in names]))
    except ValueError:  # none, on several drives, or some have no folder
        return "", names
    if not folder.is_absolute():
        return "", names
    shown = folder.relative_to(here) if folder.is_relative_to(here) else folder
    if len(set(names)) == 1:
        return "", [str(shown / Path(name).name) for name in names]
    return "" if shown == Path() else str(shown), [str(Path(name).relative_to(folder)) for name in names]


def plain_table(table: Any) -> Any:
    """Return a copy of ``table`` with plain columns only, ready to print or write as CSV or JSON.

    A ``SkyCoord`` column ``sky`` becomes ``ra`` and ``dec`` in degrees
    (``<name>_ra``/``<name>_dec`` for other names), a ``Time`` column its
    ISO text, and object columns text; units are kept as column units.
    """
    from astropy.coordinates import SkyCoord
    from astropy.table import Column, MaskedColumn, Table
    from astropy.time import Time

    plain = Table(masked=False)
    plain.meta.update(table.meta)
    for name in table.colnames:
        column = table[name]
        if isinstance(column, SkyCoord):
            icrs = column.icrs
            prefix = "" if name == "sky" else f"{name}_"
            for part, angle in (("ra", icrs.ra.deg), ("dec", icrs.dec.deg)):
                mask = getattr(angle, "mask", None)  # positions missing: images without a WCS in a batch
                plain[f"{prefix}{part}"] = Column(angle, unit="deg") if mask is None or not np.any(mask) else (
                    MaskedColumn(np.asarray(angle.unmasked), mask=np.asarray(mask), unit="deg"))
        elif isinstance(column, Time):
            mask = np.ma.getmaskarray(column.mask) if column.masked else None
            values = np.asarray(column.isot, dtype=object)
            plain[name] = MaskedColumn(values.astype(str), mask=mask) if mask is not None else Column(
                values.astype(str))
        else:
            unit = getattr(column, "unit", None)
            values = getattr(column, "value", column)  # a Quantity's numbers
            mask = getattr(values, "mask", None)
            if hasattr(values, "unmasked"):  # astropy Masked array (MaskedQuantity)
                data = np.asarray(values.unmasked)
            else:
                data = np.ma.getdata(np.asarray(values) if mask is None else values)
            if data.dtype == object:  # header values: one type if they share one, else text
                items = data.ravel()
                missing = np.array([item is None for item in items], dtype=bool)
                if mask is not None:
                    missing |= np.asarray(mask, dtype=bool).ravel()
                kinds = {type(item) for item, gone in zip(items, missing, strict=True) if not gone}
                kind = kinds.pop() if len(kinds) == 1 and kinds <= {int, float, bool, str} else str
                filler = kind()
                data = np.array([filler if gone else kind(item) for item, gone in zip(items, missing, strict=True)]
                                ).reshape(data.shape)
                mask = missing.reshape(data.shape)
            if mask is not None and np.any(mask):
                plain[name] = MaskedColumn(data, mask=mask, unit=unit)
            else:
                plain[name] = Column(data, unit=unit)
    return plain


def json_value(value: Any) -> Any:
    """Return a table cell, or what a table has in ``meta``, as a JSON value.

    Numbers of numpy become those of Python, arrays lists, and masked values and NaN ``None``. What JSON does not know
    becomes text.
    """
    if value is np.ma.masked:
        return None
    if isinstance(value, dict):
        return {str(key): json_value(each) for key, each in value.items()}
    if isinstance(value, (np.ndarray, np.generic)):
        value = value.tolist()
    if isinstance(value, (list, tuple)):
        return [json_value(each) for each in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, bytes):
        return value.decode()
    return value if value is None or isinstance(value, (str, int, float)) else str(value)


def _json_rows(table: Any, names: Sequence[str]) -> list[dict[str, Any]]:
    """Return the rows of ``table`` as JSON objects with the columns ``names``.

    Header values keep their own types (``30``, ``'V'``, ``True``).
    """
    plain = plain_table(table)
    objects = {name for name in plain.colnames
               if name in table.colnames and getattr(table[name], "dtype", None) == object}
    result = []
    for index, row in enumerate(plain):
        item = {}
        for name in names:
            if name in objects:
                missing = np.ma.getmaskarray(table[name])[index]
                item[name] = None if missing else json_value(table[name][index])
            else:
                item[name] = json_value(row[name])
        result.append(item)
    return result


def _csv(plain: Any) -> str:
    """Return a table of plain columns as CSV; on every system its lines end in the same way."""
    stream = io.StringIO()
    plain.write(stream, format="ascii.csv")
    return stream.getvalue().replace("\r\n", "\n")


def _main_columns(plain: Any) -> tuple[list[str], str]:
    """Return the columns that ``compact`` shows of a table, and how to sort it to have the brightest stars first."""
    for mark, (names, brightest) in _MAIN_COLUMNS.items():
        if mark in plain.colnames:
            radii = [name.removeprefix("mag_err_") for name in plain.colnames
                     if mark == "cier" and name.startswith("mag_err_") and not name.endswith("_hea")]
            if radii:  # photometry with ``wide=True``
                names += tuple(f"{name}_{radius}" for radius in radii for name in ("mag", "mag_err", "flag"))
                brightest = f"mag_{radii[0]}"
            asked = [name for name in plain.colnames if name.endswith("_hea")]  # with ``headers=``
            if plain.meta.get("fwhm_gauss"):
                asked.append("fwhm_gauss")
            return [*(name for name in names if name in plain.colnames), *asked], brightest
    return list(plain.colnames), ""


def _missing(column: Any) -> Any:
    """Return which values of a plain column are masked or NaN."""
    missing = np.ma.getmaskarray(column).copy()
    if column.dtype.kind == "f":
        missing |= np.isnan(np.ma.getdata(column))
    return missing


def _is_same(column: Any) -> bool:
    """Return whether a plain column has the same value in every row, or none at all."""
    missing, values = _missing(column), np.ma.getdata(column)
    return bool(len(values)) and bool(missing.all() or not missing.any() and (values == values[0]).all())


def _sorted_rows(column: Any, descending: bool) -> Any:
    """Return the numbers of the rows sorted by ``column``, with missing values last."""
    missing, values = _missing(column), np.asarray(np.ma.getdata(column))
    present = np.flatnonzero(~missing)
    _, rank = np.unique(values[present], return_inverse=True)
    order = np.argsort(-rank if descending else rank, kind="stable")
    return np.concatenate([present[order], np.flatnonzero(missing)])


def _is_position(name: str) -> bool:
    return any(name in pair for pair in POSITION_COLUMNS)


def _chosen(plain: Any, columns: Sequence[str], sort: str | None, limit: int | None,
            brightest: str = "") -> tuple[list[str], Any, str]:
    """Return the columns and the numbers of the rows to show, and in words which rows, when some are left out.

    ``brightest`` is how to sort the rows when some are left out and ``sort`` does not say how.
    """
    from myraflib.utils import Checker

    names, count = list(dict.fromkeys(columns)), len(plain)
    for name in (*names, *([sort.removeprefix("-")] if sort else [])):
        Checker.choice("column", name, plain.colnames)
    if limit is not None and limit < 1:
        raise ValueError(f"limit={limit}: at least 1 row is shown")
    cut = limit is not None and count > limit
    by = sort or (brightest if cut else "")
    rows = _sorted_rows(plain[by.removeprefix("-")], by.startswith("-")) if by else np.arange(count)
    if not cut:
        return names, rows, ""
    which = "the first" if not by else "the brightest" if not sort else (
        f"{'largest' if by.startswith('-') else 'smallest'} {by.removeprefix('-')} first")
    # not "10 of 162 rows": astropy takes a comment that begins with a number for the header of a SExtractor file
    return names, rows[:limit], f"rows: {limit} of {count}, {which}"


def _texts(column: Any, rows: Any, exact: bool) -> list[str]:
    """Return the cells of a plain column in these ``rows``, numbers with the digits that mean something."""
    missing, values, name = _missing(column), np.ma.getdata(column), column.name
    unit, decimals, is_jd = str(column.unit or ""), None, "JD" in name.upper()
    if unit == "pix" or _is_position(name):
        decimals = 2
    elif unit == "mag" or name.startswith("mag"):
        decimals = 4
    elif unit == "deg" or is_jd:
        decimals = 5
    number = str if exact and not is_jd else lambda value: _number(value, decimals)
    return ["" if missing[row] else number(values[row].item()) for row in rows]


def _number(value: Any, decimals: int | None = None) -> str:
    """Return ``value`` as short text: a float with ``decimals``, or 6 digits; whole numbers and text as they are."""
    if not isinstance(value, float) or not math.isfinite(value):
        return str(value)
    size = abs(value)
    if decimals is None:
        if not 1 <= size < 1e15:
            return f"{value:.6g}"
        decimals = max(0, 5 - math.floor(math.log10(size)))
    elif decimals == 4 and 0 < size < 1e-4:  # an error of a magnitude is never 0
        return f"{value:.1g}"
    text = f"{value:.{decimals}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text == "-0" else text


def position_columns(names: Sequence[str]) -> tuple[str, str] | None:
    """Return which of a table's columns ``names`` have its pixel positions, or ``None`` if there are none."""
    return next(((x, y) for x, y in POSITION_COLUMNS if x in names and y in names), None)


def origin_note(table: Any, origin: int = 0) -> str:
    """Return where the pixel positions of ``table`` count from, in words; ``""`` when it has none."""
    if not any(name in table.colnames for pair in POSITION_COLUMNS for name in pair):
        return ""
    return f"pixel positions count from {origin}" + (" (IRAF/DS9)" if origin else " (add 1 for IRAF/DS9)")


def moved_positions(table: Any, offset: float) -> Any:
    """Return a copy of ``table`` with ``offset`` added to its pixel position columns.

    Columns moved: each pair in ``POSITION_COLUMNS`` present in the table,
    e.g. ``offset=1`` turns MYRaf's 0-based positions into IRAF/DS9's 1-based ones.
    """
    moved = table.copy()
    for pair in POSITION_COLUMNS:
        for name in pair:
            if name in moved.colnames:
                unit = getattr(moved[name], "unit", None)
                moved[name] = moved[name] + (offset * unit if unit is not None else offset)
    return moved


def timing_table(labels: Sequence[str], values: Sequence[Timing], iraf_keys: bool = False) -> QTable:
    """Return ``values`` as a table: ``image``, a column per header key ``set_timing`` writes, and ``altitude``."""
    from astropy.table import QTable

    keys = IRAF_TIMING_KEYS if iraf_keys else TIMING_KEYS
    table = QTable({"image": list(labels)})
    for name in ("jd", "hjd", "bjd", "airmass"):
        table[keys[name]] = [getattr(value, name) for value in values]
    table["altitude"] = [value.altitude for value in values]  # not written to the header
    return table
