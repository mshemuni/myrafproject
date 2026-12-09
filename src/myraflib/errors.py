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
