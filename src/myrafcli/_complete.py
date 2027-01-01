"""Tab completion: completers that look values up.

The fixed choices of options are those of ``myraflib.choices``, which imports no astropy or numpy,
as building the parser must not. The completers run only when the user presses Tab on their option,
so they may import the rest of ``myraflib``.
"""

from __future__ import annotations

import glob
from collections.abc import Callable
from typing import Any

from myraflib.choices import IRAF_TIMING_KEYS, TABLE_COLUMNS, TIMING_KEYS, light_curve_columns, wide_columns

SHELLS = ("bash", "zsh", "fish")
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
APERTURES = (3.0,)  # of ``phot`` and ``lightcurve`` without --apertures


def observatories(**_: Any) -> list[str]:
    """Complete observatory names: the user's own, then astropy's sites."""
    from myraflib.config import config

    return config.observatories()


def own_observatories(**_: Any) -> list[str]:
    """Complete the names of the user's own observatories (the ones that can be removed)."""
    from myraflib.config import config

    return config.own_observatories()


def settings_keys(**_: Any) -> list[str]:
    """Complete setting keys (dotted keys and aliases)."""
    from myraflib.config import config

    return config.keys()


def simbad_servers(**_: Any) -> list[str]:
    """Complete the names of the Simbad servers."""
    from myraflib import choices

    return choices.simbad_servers()


def header_keys(parsed_args: Any = None, **_: Any) -> list[str]:
    """Complete header keywords, read from the first file the command line names."""
    patterns = list(getattr(parsed_args, "file", None) or [])
    for pattern in patterns:
        for path in sorted(glob.glob(pattern, recursive=True)):
            try:
                from astropy.io import fits

                keys = fits.getheader(path).keys()
                return list(dict.fromkeys(key for key in keys if key not in ("", "HISTORY", "COMMENT")))
            except Exception:  # not a FITS file: try the next one
                continue
    return []


def column_names(table: str) -> Callable[..., list[str]]:
    """Return a completer for the columns of ``table``, a name in ``choices.TABLE_COLUMNS``."""
    def names(parsed_args: Any = None, **_: Any) -> list[str]:
        found = list(TABLE_COLUMNS[table])
        if getattr(parsed_args, "wide", False):
            found = list(wide_columns(parsed_args.apertures or APERTURES))
        if table == "light_curve":
            comparisons = len(getattr(parsed_args, "comparison", None) or [""])
            found = list(light_curve_columns(comparisons, bool(getattr(parsed_args, "check", None))))
        if getattr(parsed_args, "iraf_keys", False):
            renamed = {TIMING_KEYS[value]: key for value, key in IRAF_TIMING_KEYS.items()}
            found = [renamed.get(name, name) for name in found]
        return found + [f"{key}_hea" for key in getattr(parsed_args, "headers", None) or ()]

    return names


def sessions(**_: Any) -> list[str]:
    """Complete the names of leftover temporary sessions."""
    from myraflib import temp

    return [str(name) for name in temp.analyze()["session"]]


def attach(action: Any, completer: Any) -> Any:
    """Give an argparse ``action`` an argcomplete ``completer``; return the action."""
    action.completer = completer
    return action
