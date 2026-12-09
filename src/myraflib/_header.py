"""Header helpers: the header table and MYRaf's ``HISTORY`` entries.

A MYRaf history entry is one Python line after the ``MYRaf:`` prefix: the exact
call with every parameter, then a ``#`` comment with the MYRaf version and the
UTC time, e.g.::

    HISTORY MYRaf: imarith(other=2.0, operator='+', reverse=False) # 4.0.0 2026-12-09T14:02:11Z

Entries longer than one card continue on further ``MYRaf:`` cards; they are
joined again before parsing.
"""

from __future__ import annotations

import io
import re
import tokenize
from datetime import UTC, datetime
from typing import Any

import numpy as np
import pandas as pd
from astropy.io import fits

from myraflib._version import __version__

PREFIX = "MYRaf: "
CARD_TEXT_LENGTH = 72
_CHUNK = CARD_TEXT_LENGTH - len(PREFIX)
_END = re.compile(r"# \S+ \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
_MULTI_VALUE_KEYWORDS = ("HISTORY", "COMMENT")


def format_value(value: Any) -> str:
    """Return the text a value is written as in a history entry."""
    label = getattr(value, "label", None)
    if label is not None and type(value).__name__ == "Fits":
        return f"Fits({label!r})"
    if isinstance(value, np.ndarray):
        return f"array(shape={value.shape}, dtype={value.dtype.name!r})"
    if isinstance(value, (list, tuple)):
        inner = ", ".join(format_value(item) for item in value)
        return f"[{inner}]" if isinstance(value, list) else f"({inner}{',' if len(value) == 1 else ''})"
    return repr(value)


def make_entry(method: str, params: dict[str, Any], now: datetime | None = None) -> str:
    """Return the history entry for a call of ``method`` with ``params``."""
    when = (now or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ")
    args = ", ".join(f"{name}={format_value(value)}" for name, value in params.items())
    return f"{method}({args}) # {__version__} {when}"


def add_entry(header: fits.Header, entry: str) -> None:
    """Append ``entry`` to ``header`` as one or more ``MYRaf:`` history cards."""
    start = 0
    while start < len(entry):
        end = min(start + _CHUNK, len(entry))
        # FITS drops trailing spaces of a card, so never split next to a space.
        while start + 1 < end < len(entry) and (entry[end - 1] == " " or entry[end] == " "):
            end -= 1
        header.add_history(PREFIX + entry[start:end])
        start = end


def _is_complete(text: str) -> bool:
    """Return True if ``text`` is a whole entry: a balanced call followed by the version/time comment."""
    if not _END.search(text):
        return False
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError):
        return False
    return any(token.type == tokenize.COMMENT and _END.search(token.string) for token in tokens)


def history_cards(header: fits.Header) -> list[str]:
    """Return the text of every ``HISTORY`` card in ``header``."""
    return [str(value) for value in header.get("HISTORY", [])]


def myraf_entries(header: fits.Header) -> list[str]:
    """Return MYRaf's history entries, with continued cards joined."""
    entries: list[str] = []
    current = ""
    for card in history_cards(header):
        if not card.startswith(PREFIX):
            continue
        current += card[len(PREFIX):]
        if _is_complete(current):
            entries.append(current)
            current = ""
    if current:
        entries.append(current)
    return entries


def split_entry(entry: str) -> tuple[str, str]:
    """Split an entry into its command and its comment, using Python's tokenizer."""
    for token in tokenize.generate_tokens(io.StringIO(entry).readline):
        if token.type == tokenize.COMMENT:
            column = token.start[1]
            return entry[:column].rstrip(), token.string[1:].strip()
    return entry.strip(), ""


def header_table(header: fits.Header, label: str) -> pd.DataFrame:
    """Return the header as a one-row table indexed by ``label``.

    ``HISTORY`` and ``COMMENT`` cards are joined with newlines into one column each.
    """
    row: dict[str, Any] = {}
    for keyword in header:
        if not keyword or keyword in row:
            continue
        if keyword in _MULTI_VALUE_KEYWORDS:
            row[keyword] = "\n".join(str(value) for value in header[keyword])
        else:
            row[keyword] = header[keyword]
    return pd.DataFrame([row], index=pd.Index([label], name="image"))
