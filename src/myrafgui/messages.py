"""What the window says about an error: the library's advice names the arguments and methods of Python."""

from __future__ import annotations

from myraflib.errors import Advice
from myraflib.utils import Fixer

WORDS = {  # the argument or the method an advice names, and the field, button or tool that does the same
    "api_key": "API key",
    "config.add_observatory": "Observatories",
    "delete": "Delete",
    "FitsArray.from_adv": "Import pictures, video or cube",
    "FitsArray.from_cube": "Import pictures, video or cube",
    "FitsArray.fix_sky": "Fix sky",
    "FitsArray.zero_combine": "Combine",
    "flat": "Flat",
    "force": "Correct again",
    "hedit": "Hedit",
    "location": "Observatory",
    "match_iraf": "As IRAF (exact pixels, slower)",
    "method": "WCS",
    "output": "Save picture…",
    "overwrite": "",  # a tool asks before it replaces a file
    "save_to": "Save to",
    "solve_field": "Astrometry",
    "target": "Target",
    "track": "Track the stars through the images",
    "xs": "Pick on image",
    "zero": "Zero",
}


def error_text(exc: BaseException) -> str:
    """Return what ``exc`` says, in the words of the window."""
    return Fixer.error_text(exc, _advice)


def _advice(advice: Advice) -> str:
    """Return the advice of an error for the window, or ``""`` if it is of no use there."""
    words = WORDS.get(advice.method or advice.option)
    if not words:
        return ""
    return advice.text.format(f"none in “{words}”" if advice.value is None else f"“{words}”")
