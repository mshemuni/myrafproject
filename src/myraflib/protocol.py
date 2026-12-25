"""``ImageOps``: the methods ``Fits`` and ``FitsArray`` share, declared once.

mypy checks that both classes satisfy it (see the end of this module), so the
two can never drift apart. The CLI's parity test reads its method list from
:data:`METHODS`.

Operations that make images return ``Self`` (a ``Fits`` for ``Fits``, a
``FitsArray`` for ``FitsArray``); tables are ``QTable`` for both (``FitsArray``
stacks them, one block per image). Methods whose ``Fits`` result is one value
(``data``, ``ccd``, ``pure_header``, ``background``, ``timing``) are typed
``Any``: ``FitsArray`` returns one per image. ``value`` and ``history`` are
also ``Any``: ``FitsArray`` returns a ``QTable`` for them.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol, Self

import numpy.typing as npt
from astropy.table import QTable

from myraflib import _timing

if TYPE_CHECKING:
    from myraflib.fits import Fits
    from myraflib.fitsarray import FitsArray


class ImageOps(Protocol):
    """The shared methods of ``Fits`` and ``FitsArray``."""

    # ----- reading ------------------------------------------------------

    def data(self) -> Any: ...

    def ccd(self) -> Any: ...

    def pure_header(self) -> Any: ...

    def header(self) -> QTable: ...

    def hselect(self, keys: str | Sequence[str]) -> QTable: ...

    def history(self, myraf_only: bool = True) -> Any: ...

    def value(self, x: npt.ArrayLike, y: npt.ArrayLike) -> Any: ...

    def imstat(self) -> QTable: ...

    # ----- header and arithmetic ----------------------------------------

    def hedit(self, keys: str | Sequence[str], values: Any = None, comments: str | Sequence[str] | None = None,
              delete: bool = False, value_is_key: bool = False, save_to: str | Path | None = None) -> Self: ...

    def imarith(self, other: Any, operator: str, reverse: bool = False, save_to: str | Path | None = None) -> Self: ...

    # ----- geometry -----------------------------------------------------

    def crop(self, x: int, y: int, width: int, height: int, save_to: str | Path | None = None) -> Self: ...

    def bin(self, factor: int | tuple[int, int], method: str = "average",
            save_to: str | Path | None = None) -> Self: ...

    def shift(self, x_shift: float = 0.0, y_shift: float = 0.0, interpolant: str = "linear", boundary: str = "nearest",
              constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> Self: ...

    def rotate(self, angle: float, interpolant: str = "linear", boundary: str = "nearest",
               constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> Self: ...

    def align(self, reference: Fits, method: str = "stars", interpolant: str = "linear", boundary: str = "nearest",
              constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> Self: ...

    # ----- calibration --------------------------------------------------

    def zero_correction(self, zero: Fits, force: bool = False, save_to: str | Path | None = None) -> Self: ...

    def dark_correction(self, dark: Fits, exposure: str | None = "auto", force: bool = False,
                        save_to: str | Path | None = None) -> Self: ...

    def flat_correction(self, flat: Fits, force: bool = False, save_to: str | Path | None = None) -> Self: ...

    def ccdproc(self, zero: Fits | None = None, dark: Fits | None = None, flat: Fits | None = None,
                exposure: str | None = "auto", force: bool = False, save_to: str | Path | None = None) -> Self: ...

    def cosmic_clean(
        self, sigclip: float = 4.5, sigfrac: float = 0.3, objlim: float = 5.0, gain: float = 1.0,
        readnoise: float = 6.5, satlevel: float = 65535.0, niter: int = 4,
        sepmed: bool = True, cleantype: str = "meanmask", fsmode: str = "median", psfmodel: str = "gauss",
        psffwhm: float = 2.5, psfsize: int = 7, psfk: npt.ArrayLike | None = None, psfbeta: float = 4.765,
        gain_apply: bool = True, save_to: str | Path | None = None,
    ) -> Self: ...

    # ----- detection and photometry -------------------------------------

    def background(self, box_size: int = 64, filter_size: int = 3) -> Any: ...

    def background_level(self, box_size: int = 64, filter_size: int = 3) -> QTable: ...

    def background_map(self, save_to: str | Path, box_size: int = 64, filter_size: int = 3,
                       rms: bool = False) -> Self: ...

    def extract(self, threshold: float = 1.5, n_pixels: int = 5, deblend: bool = True, n_levels: int = 32,
                contrast: float = 0.005, box_size: int = 64, filter_size: int = 3) -> QTable: ...

    def daofind(self, fwhm: float = 2.5, threshold: float = 4.0, sigma: float | None = None, ratio: float = 1.0,
                theta: float = 0.0, sigma_radius: float = 1.5, sharpness: tuple[float, float] = (0.2, 1.0),
                roundness: tuple[float, float] = (-1.0, 1.0), exclude_border: bool = False) -> QTable: ...

    def photometry(
        self, xs: Any, ys: npt.ArrayLike | None = None, apertures: float | Sequence[float] = 3.0, annulus: float = 10.0,
        dannulus: float = 10.0, zmag: float = 25.0, itime: float | str = 1.0, epadu: float | str = 1.0,
        readnoise: float = 0.0, calgorithm: str = "none", cbox: float = 5.0, salgorithm: str = "mode",
        headers: Sequence[str] | None = None, fwhm_gauss: bool = False,
    ) -> QTable: ...

    # ----- astrometry ---------------------------------------------------

    def pixels_to_skys(self, xs: Any, ys: npt.ArrayLike | None = None) -> QTable: ...

    def skys_to_pixels(self, skys: Any = None, ra: Any = None, dec: Any = None) -> QTable: ...

    def map_to_sky(self, server: str | None = None) -> QTable: ...

    def solve_field(self, api_key: str | None = None, timeout: int = 120,
                    force_image_upload: bool = False, save_to: str | Path | None = None) -> Self: ...

    # ----- display ------------------------------------------------------

    def show(self, scale: bool = True, sources: Any = None, output: str | Path | None = None) -> Path | None: ...

    def coordinate_picker(self, scale: bool = True) -> QTable: ...

    # ----- timing -------------------------------------------------------

    def shift_time(self, amount: Any, unit: str | None = None, key: str = "DATE-OBS",
                   output_key: str = _timing.KEYS["time"], save_to: str | Path | None = None) -> Self: ...

    def timing(self, target: Any = None, location: Any = None, time: str = "mid",
               exposure: float | str | None = "EXPTIME", west_longitude: bool = False,
               airmass: str = "effective", scale: float | None = _timing.IRAF_SCALE) -> Any: ...

    def set_timing(self, target: Any = None, location: Any = None, time: str = "mid",
                   exposure: float | str | None = "EXPTIME", west_longitude: bool = False,
                   airmass: str = "effective", scale: float | None = _timing.IRAF_SCALE,
                   iraf_keys: bool = False, values: Any = None, save_to: str | Path | None = None) -> Self: ...


METHODS: tuple[str, ...] = tuple(
    name for name, value in vars(ImageOps).items() if callable(value) and not name.startswith("_")
)
"""The shared method names, in declaration order."""


# ----- job control ----------------------------------------------------------


class Progress(Protocol):
    """What a ``FitsArray`` takes as ``progress``, besides ``True`` and ``False``: an object with these three methods.

    They are called in the process, and on the thread, that runs the operation. MYRaf's
    window gives an object that draws the progress in its status bar.
    """

    def start(self, desc: str, sizes: Sequence[int]) -> None:
        """An operation named ``desc`` begins; ``sizes`` has the number of images for each worker, or for all."""

    def advance(self, segment: int) -> None:
        """One more image of the worker number ``segment``, from 0, is finished."""

    def close(self) -> None:
        """The operation is over: it is done, has failed or was cancelled."""


class CancelEvent(Protocol):
    """What a ``FitsArray`` takes as ``cancel``, such as a :class:`threading.Event`."""

    def is_set(self) -> bool:
        """Return whether to stop; it is asked again and again while an operation runs."""


if TYPE_CHECKING:
    def _both_satisfy_the_protocol(image: Fits, images: FitsArray) -> tuple[ImageOps, ImageOps]:
        """Not run: mypy fails here if ``Fits`` or ``FitsArray`` stops matching ``ImageOps``."""
        return image, images
