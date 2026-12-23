"""Exceptions raised by MYRaf."""


class MYRafError(Exception):
    """Base class of every MYRaf error."""


class FileFormatError(MYRafError, ValueError):
    """A file cannot be read as an image (no image data, unknown format)."""


class OverwriteError(MYRafError, FileExistsError):
    """``save()`` was asked to write over an existing file without ``overwrite=True``."""


class ShapeMismatchError(MYRafError, ValueError):
    """Two images (or an image and an array) do not have the same shape."""


class UnitMismatchError(MYRafError, ValueError):
    """An operation needs equal units but got different ones."""


class OperatorError(MYRafError, ValueError):
    """An arithmetic operator is not supported."""


class OverCorrectionError(MYRafError, ValueError):
    """The image already had this correction; pass ``force=True`` to apply it again."""


class HeaderKeyError(MYRafError, KeyError):
    """A header keyword the operation needs is missing or unusable."""


class MatchError(MYRafError, RuntimeError):
    """Two star lists could not be matched (too few stars, or no transform found)."""


class CoordinateError(MYRafError, ValueError):
    """Sky coordinates could not be read."""


class NotSolvedError(MYRafError, ValueError):
    """The image has no celestial WCS (it is not plate solved)."""


class SolveError(MYRafError, RuntimeError):
    """astrometry.net could not solve the image (or timed out)."""


class SimbadError(MYRafError, RuntimeError):
    """Simbad did not answer, or refused the query."""


class ApiKeyError(MYRafError, ValueError):
    """No astrometry.net API key was given or set."""


class DisplayError(MYRafError, RuntimeError):
    """No window can be opened to show an image (headless system or no GUI toolkit)."""


class ConfigError(MYRafError, ValueError):
    """A setting or an observatory cannot be read, set or removed."""


class Cancelled(MYRafError, RuntimeError):
    """A batch was stopped through its cancel event; the frames that finished were kept."""
