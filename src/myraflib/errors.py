"""The errors MYRaf raises. Each is also of the built-in kind it is closest to, such as ``ValueError``."""


class MYRafError(Exception):
    """The kind all the others are of: ``except MYRafError`` catches every one of them."""


class FileFormatError(MYRafError, ValueError):
    """A file does not hold an image MYRaf can read, or is of a kind that cannot be changed in place."""


class OverwriteError(MYRafError, FileExistsError):
    """A file is there already: only ``overwrite=True`` replaces it."""


class ShapeMismatchError(MYRafError, ValueError):
    """Two images, or an image and an array, do not have the same size."""


class UnitMismatchError(MYRafError, ValueError):
    """Two images to add, subtract or combine do not have the same unit."""


class OperatorError(MYRafError, ValueError):
    """The operator is none of ``+ - * / **``, or ``**`` got something else than a number."""


class OverCorrectionError(MYRafError, ValueError):
    """The image has this correction already; ``force=True`` applies it again."""


class HeaderKeyError(MYRafError, KeyError):
    """The header lacks a keyword that is needed, or its value cannot be used."""


class MatchError(MYRafError, RuntimeError):
    """Two images could not be matched by their stars: too few of them, or no pattern in common."""


class CoordinateError(MYRafError, ValueError):
    """A sky position cannot be read, or an object's name was not found."""


class NotSolvedError(MYRafError, ValueError):
    """The image has no WCS; ``solve_field`` finds it."""


class SolveError(MYRafError, RuntimeError):
    """astrometry.net could not solve the image, or did not do so in time."""


class SimbadError(MYRafError, RuntimeError):
    """Simbad did not answer, or refused the question."""


class ApiKeyError(MYRafError, ValueError):
    """There is no astrometry.net API key, neither given nor in the settings."""


class DisplayError(MYRafError, RuntimeError):
    """No window can be opened to show an image: there is no display, or neither Qt nor Tk."""


class ConfigError(MYRafError, ValueError):
    """A setting or an observatory does not exist, or cannot take this value."""


class Cancelled(MYRafError, RuntimeError):
    """The work was stopped through its cancel event; the images that were finished are kept."""
