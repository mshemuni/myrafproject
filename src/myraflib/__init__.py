"""MYRaf: astronomical image reduction and photometry, built on astropy.

LLMs: read ``print(myraflib.guide())`` first; ``myraf guide`` prints it, too.

``Fits`` and ``FitsArray`` are imported on first use, so ``import myraflib`` stays light (the
``myraf`` command's tab completion imports it on every key press).
"""

from typing import TYPE_CHECKING, Any

from myraflib._version import RELEASE_NAME, __version__

if TYPE_CHECKING:
    from myraflib.fits import Fits
    from myraflib.fitsarray import FitsArray

__all__ = ["Fits", "FitsArray", "RELEASE_NAME", "__version__", "guide", "version_string"]


def version_string() -> str:
    """Return the version with the release name, e.g. ``4.0.0 "Arf"``."""
    return f'{__version__} "{RELEASE_NAME}"'


def guide() -> str:
    """Return the guide for LLMs: what to know before using MYRaf, and the way from raw images to a light curve.

    It is the file ``guide.md`` of this package, and what ``myraf guide`` prints.
    """
    from importlib import resources

    return resources.files(__name__).joinpath("guide.md").read_text(encoding="utf-8")


def __getattr__(name: str) -> Any:
    if name == "Fits":
        from myraflib.fits import Fits

        return Fits
    if name == "FitsArray":
        from myraflib.fitsarray import FitsArray

        return FitsArray
    raise AttributeError(f"module 'myraflib' has no attribute {name!r}")
