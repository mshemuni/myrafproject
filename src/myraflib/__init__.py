"""MYRaf: astronomical image reduction and photometry, built on astropy."""

from myraflib._version import RELEASE_NAME, __version__

__all__ = ["RELEASE_NAME", "__version__", "version_string"]


def version_string() -> str:
    """Return the version with the release name, e.g. ``4.0.0 "Arf"``."""
    return f'{__version__} "{RELEASE_NAME}"'
