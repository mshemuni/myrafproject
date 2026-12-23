"""``Fits``: one image, held in memory, loaded lazily and never changed in place.

Every method is a few lines that call a private helper module. Operations
return a new ``Fits`` and leave the original unchanged; only ``save()`` writes.
"""

from __future__ import annotations

import itertools
import logging
import threading
from importlib import resources
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.nddata import CCDData
from astropy.table import QTable
from photutils.background import Background2D

from myraflib import (
    _arith, _astrometry, _calibration, _detection, _geometry, _header, _photometry, _plotting, _storage, _timing,
)
from myraflib.errors import FileFormatError, HeaderKeyError, SolveError
from myraflib.utils import POSITION_COLUMNS, Fixer

logger = logging.getLogger(__name__)

_memory_counter = itertools.count(1)
_memory_lock = threading.Lock()


def _next_memory_label() -> str:
    """Return the next ``memory_N`` label (shared across the Python session)."""
    with _memory_lock:
        return f"memory_{next(_memory_counter)}"


class Fits:
    """One astronomical image.

    Create it with :meth:`from_path`, :meth:`from_data_header`, :meth:`from_image`
    or :meth:`sample`, not with ``Fits(...)`` directly.
    """

    def __init__(self, path: Path | None = None, ccd: CCDData | None = None, hdu: int | str | None = None) -> None:
        if path is None and ccd is None:
            raise ValueError("a Fits needs a path or data")
        self._path = Path(path).resolve() if path is not None else None
        self._ccd = ccd
        self._hdu = hdu
        self._label = str(self._path) if self._path is not None else _next_memory_label()

    def __getstate__(self) -> dict[str, Any]:
        """Pickle (to send to a worker) as the path when there is a file, else with the pixels."""
        return {"path": self._path, "hdu": self._hdu, "label": self._label,
                "ccd": self._ccd if self._path is None else None}

    def __setstate__(self, state: dict[str, Any]) -> None:
        self._path, self._hdu, self._label, self._ccd = state["path"], state["hdu"], state["label"], state["ccd"]

    # ----- constructors -------------------------------------------------

    @classmethod
    def from_path(cls, path: str | Path, hdu: int | str | None = None) -> Fits:
        """Return the image in ``path`` (read when first needed).

        ``.fits`` and ``.fit``, plain or compressed (``.gz``, ``.bz2``, fpack ``.fz``).
        For multi-extension files the first extension holding an image is used,
        or the one given by ``hdu``.
        """
        file = Path(path)
        if not file.is_file():
            raise FileNotFoundError(f"{file} does not exist")
        return cls(path=file, hdu=hdu)

    @classmethod
    def from_data_header(cls, data: npt.ArrayLike, header: fits.Header | None = None) -> Fits:
        """Return an unsaved image made from ``data`` and an optional ``header``."""
        array = np.asarray(data)
        if array.ndim != 2:
            raise FileFormatError(f"an image needs 2-D data, got {array.ndim}-D")
        new_header = fits.Header(header) if header is not None else fits.Header()
        ccd = CCDData(array, unit=_storage._unit_from_header(new_header), meta=new_header,
                      wcs=_storage._wcs_from_header(new_header))
        if header is None:
            _header.add_entry(ccd.meta, _header.make_entry("from_data_header", {"data": array, "header": None}))
        return cls(ccd=ccd)

    @classmethod
    def from_image(cls, path: str | Path) -> Fits:
        """Return an unsaved image read from a picture (PNG, JPEG, ...), converted to grey."""
        import cv2

        file = Path(path)
        if not file.is_file():
            raise FileNotFoundError(f"{file} does not exist")
        picture = cv2.imread(str(file), cv2.IMREAD_UNCHANGED)
        if picture is None:
            raise FileFormatError(f"{file} cannot be read as an image")
        if picture.ndim == 3:
            code = cv2.COLOR_BGRA2GRAY if picture.shape[2] == 4 else cv2.COLOR_BGR2GRAY
            picture = cv2.cvtColor(picture, code)
        header = fits.Header()
        _header.add_entry(header, _header.make_entry("from_image", {"path": str(file.resolve())}))
        return cls(ccd=CCDData(picture, unit=_storage.DEFAULT_UNIT, meta=header))

    @classmethod
    def sample(cls) -> Fits:
        """Return MYRaf's sample image in memory, labelled ``sample``: operations never change the installed file."""
        with resources.as_file(resources.files("myraflib") / "sample.fits") as sample:
            image = cls(ccd=_storage.load(sample))
        image._label = "sample"
        return image

    # ----- identity -----------------------------------------------------

    @property
    def path(self) -> Path | None:
        """The file this image was loaded from or saved to; ``None`` if unsaved."""
        return self._path

    @property
    def label(self) -> str:
        """The name used in tables: the path, or ``memory_N`` if unsaved."""
        return self._label

    def __repr__(self) -> str:
        return f"Fits({self._label!r})"

    # ----- reading ------------------------------------------------------

    def _loaded(self) -> CCDData:
        """Return the image, reading it from disk the first time."""
        if self._ccd is None:
            assert self._path is not None
            self._ccd = _storage.load(self._path, self._hdu)
        return self._ccd

    def _is_loaded(self) -> bool:
        """Return True if the pixels are in memory (always, for an image with no file)."""
        return self._ccd is not None or self._path is None

    def _unload(self) -> None:
        """Drop the pixels of an image that has a file; they are read again when next needed."""
        if self._path is not None:
            self._ccd = None

    def _pixel_count(self) -> int:
        """Return the number of pixels, from the header if the pixels are not loaded."""
        if self._ccd is not None:
            return int(self._ccd.data.size)
        assert self._path is not None
        return _storage.stored_size(self._path, self._hdu)[0]

    def _shape(self) -> tuple[int, ...]:
        """Return the image's shape (rows, columns), from the header if the pixels are not loaded."""
        if self._ccd is not None:
            return tuple(int(size) for size in self._ccd.data.shape)
        assert self._path is not None
        return _storage.stored_shape(self._path, self._hdu)[0]

    def _bytes_per_pixel(self) -> int:
        """Return the bytes per pixel as stored, from the header if the pixels are not loaded."""
        if self._ccd is not None:
            return int(self._ccd.data.itemsize)
        assert self._path is not None
        return _storage.stored_size(self._path, self._hdu)[1]

    def _pixels(self, xs: Any, ys: Any = None) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        """Return 0-based pixel positions on this image from pixels or sky positions.

        Sky positions (a ``SkyCoord``, or a table with a ``sky`` column and no
        pixel columns) are placed with this image's WCS; anything else goes to
        ``Fixer.positions``. Pixel columns win over ``sky``: pass ``table["sky"]``
        to use the sky positions (needed for positions from another image).
        """
        sky = xs if isinstance(xs, SkyCoord) else None
        columns = getattr(xs, "colnames", None) or []
        if sky is None and "sky" in columns and not any(x in columns and y in columns for x, y in POSITION_COLUMNS):
            sky = xs["sky"]
        if sky is None:
            return Fixer.positions(xs, ys)
        if ys is not None:
            raise ValueError("give sky positions alone, without ys")
        table = _astrometry.skys_to_pixels(self._loaded(), skys=sky)
        return np.asarray(table["x"].value, dtype=np.float64), np.asarray(table["y"].value, dtype=np.float64)

    def data(self) -> npt.NDArray[Any]:
        """Return the pixels as a read-only array, in the file's own type."""
        view = np.asarray(self._loaded().data).view()
        view.flags.writeable = False
        return view

    def ccd(self) -> CCDData:
        """Return a copy of the image as ``CCDData``."""
        return self._loaded().copy()

    def pure_header(self) -> fits.Header:
        """Return the header, with the current WCS and unit written in.

        An image whose pixels are not in memory has only its file's header
        read, so header tables of many large files are quick.
        """
        if self._ccd is None and self._path is not None:
            return _storage.read_header(self._path, self._hdu)
        return _storage.full_header(self._loaded())

    def header(self) -> QTable:
        """Return the header as a ``QTable`` of ``image, key, value, comment``, one row per card.

        ``HISTORY`` and ``COMMENT`` cards are left out (see :meth:`history`).
        """
        return _header.header_table(self.pure_header(), self._label)

    def hselect(self, keys: str | Sequence[str]) -> QTable:
        """Return the header keywords ``keys`` as a ``QTable`` of ``image, key, value, comment``, like IRAF ``hselect``.

        One row per keyword, in the order given; a keyword the header lacks keeps
        its row with ``value`` and ``comment`` masked.
        """
        return _header.header_table(self.pure_header(), self._label, keys)

    def history(self, myraf_only: bool = True) -> list[str]:
        """Return MYRaf's history entries, or every ``HISTORY`` card if ``myraf_only`` is False."""
        header = self.pure_header()
        if myraf_only:
            return _header.myraf_entries(header)
        return _header.history_cards(header)

    def value(self, x: npt.ArrayLike, y: npt.ArrayLike) -> Any:
        """Return the pixel value(s) at column ``x``, row ``y`` (0-based)."""
        xs, ys = np.asarray(x), np.asarray(y)
        if not (np.issubdtype(xs.dtype, np.integer) and np.issubdtype(ys.dtype, np.integer)):
            raise TypeError("x and y must be integer pixel positions")
        height, width = self._loaded().shape
        if np.any((xs < 0) | (xs >= width) | (ys < 0) | (ys >= height)):
            raise IndexError(f"pixel outside the image ({width} x {height})")
        return self._loaded().data[ys, xs]

    def imstat(self) -> QTable:
        """Return IRAF ``imstatistics``-style statistics as a one-row ``QTable``: image, npix, mean, stddev, min, max.

        Masked pixels are left out. ``stddev`` is the sample standard deviation.
        """
        ccd = self._loaded()
        pixels = np.asarray(ccd.data, dtype=np.float64)
        if ccd.mask is not None:
            pixels = pixels[~np.asarray(ccd.mask, bool)]
        pixels = pixels.ravel()
        row = {
            "image": self._label,
            "npix": pixels.size,
            "mean": float(pixels.mean()) if pixels.size else np.nan,
            "stddev": float(pixels.std(ddof=1)) if pixels.size > 1 else np.nan,
            "min": float(pixels.min()) if pixels.size else np.nan,
            "max": float(pixels.max()) if pixels.size else np.nan,
        }
        return QTable(rows=[row])

    # ----- writing ------------------------------------------------------

    def save(self, path: str | Path, overwrite: bool = False, dtype: npt.DTypeLike | None = None) -> Fits:
        """Write the image to ``path`` and return a ``Fits`` that points at it.

        Whole-number pixels are stored in the smallest integer type that fits,
        pixels with fractions as float32; ``dtype`` overrides the choice.
        Mask and uncertainty are written as ``MASK`` and ``UNCERT`` extensions.
        """
        file = Path(path)
        _storage.save(self._loaded(), file, overwrite=overwrite, dtype=dtype)
        return Fits.from_path(file)

    # ----- operations ---------------------------------------------------

    def hedit(self, keys: str | Sequence[str], values: Any = None, comments: str | Sequence[str] | None = None,
              delete: bool = False, value_is_key: bool = False, save_to: str | Path | None = None) -> Fits:
        """Set header keywords, or remove them with ``delete=True``, like IRAF ``hedit``.

        ``keys``, ``values`` and ``comments`` are one item or lists of the same
        length. ``value_is_key=True`` copies the value of the keyword named in
        ``values``. Keywords describing the stored array (``BITPIX``, ``NAXIS``,
        ...) are refused. Editing a WCS keyword rebuilds the WCS; ``BUNIT`` sets the unit.

        Without ``save_to`` the edit is made in place and this ``Fits`` is
        returned: an image from a file has only the header in its file
        updated (pixels untouched, history entry included); an image only in
        memory has its own header changed. With ``save_to`` (a folder) the
        edited image is written there under its file name (``memory_N.fits``
        if it has none; an existing file is refused) and returned, and this
        image is unchanged.
        """
        params = {"keys": keys, "values": values, "comments": comments, "delete": delete,
                  "value_is_key": value_is_key}
        if save_to is not None or self._path is None:
            return self._settle(self._hedit(**params), save_to)

        def change(header: fits.Header) -> fits.Header:
            edited = _header.hedit(header, keys, values, comments, delete, value_is_key, _storage.STORAGE_KEYWORDS)
            _header.add_entry(edited, _header.make_entry("hedit", params))
            return edited

        _storage.update_header(self._path, self._hdu, change)
        self._unload()  # read again, with the new header and WCS, when next needed
        return self

    def _hedit(self, keys: str | Sequence[str], values: Any = None, comments: str | Sequence[str] | None = None,
               delete: bool = False, value_is_key: bool = False) -> Fits:
        """Return a new unsaved ``Fits`` with the header edited (see :meth:`hedit`); this image is unchanged."""
        ccd = self._loaded()
        old = _storage.full_header(ccd)
        new = _header.hedit(old, keys, values, comments, delete, value_is_key, _storage.STORAGE_KEYWORDS)
        edited = {key for key in set(old) | set(new)
                  if (key in old) != (key in new) or (key in new and new[key] != old[key])}
        wcs = ccd.wcs
        if any(_storage.is_wcs_keyword(key) for key in edited):
            wcs = _storage._wcs_from_header(new)
        result = CCDData(ccd.data.copy(), unit=_storage._unit_from_header(new), meta=new, wcs=wcs,
                         mask=None if ccd.mask is None else ccd.mask.copy(),
                         uncertainty=None if ccd.uncertainty is None else ccd.uncertainty.copy())
        return self._derived(result, "hedit", {"keys": keys, "values": values, "comments": comments,
                                               "delete": delete, "value_is_key": value_is_key})

    def _settle(self, result: Fits, save_to: str | Path | None) -> Fits:
        """Finish an operation whose new image is ``result``: in place without ``save_to``, else a copy.

        - ``save_to`` (a folder): ``result`` is written there under this image's
          file name (``memory_N.fits`` if it has none; an existing file is
          refused) and returned read from there; this image is unchanged.
        - An image only in memory takes ``result``'s data and header.
        - An image from a file has its file rewritten: only the header when the
          pixels, mask and uncertainty are unchanged, else the whole file
          (see ``_storage.rewrite``). It is read again when next needed.
        """
        if save_to is not None:
            folder = Path(save_to)
            folder.mkdir(parents=True, exist_ok=True)
            name = self._path.name if self._path is not None else f"{self._label}.fits"
            return result.save(folder / name)
        new = result._loaded()
        if self._path is None:
            self._ccd = new
            return self
        if _storage.same_pixels(self._loaded(), new):
            header = _storage.full_header(new)
            _storage.update_header(self._path, self._hdu, lambda _: header)
        else:
            _storage.rewrite(new, self._path, self._hdu)
            self._hdu = None  # the file now holds this one image
        self._ccd = None
        return self

    def _derived(self, ccd: CCDData, method: str, params: dict[str, Any]) -> Fits:
        """Return a new unsaved ``Fits`` for ``ccd`` with a history entry for ``method``."""
        ccd.meta = fits.Header(ccd.meta) if ccd.meta else fits.Header()
        _header.add_entry(ccd.meta, _header.make_entry(method, params))
        return Fits(ccd=ccd)

    def imarith(self, other: float | int | npt.ArrayLike | Fits, operator: str, reverse: bool = False,
                save_to: str | Path | None = None) -> Fits:
        """Return ``self <operator> other`` (``other <operator> self`` if ``reverse``) as a new image.

        ``operator`` is one of ``+ - * / **``. The result is float32.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._imarith(other=other, operator=operator, reverse=reverse), save_to)

    def _imarith(self, other: float | int | npt.ArrayLike | Fits, operator: str, reverse: bool = False) -> Fits:
        """Return the result of :meth:`imarith` as a new image in memory; this image is unchanged."""
        operand = other._loaded() if isinstance(other, Fits) else np.asarray(other)
        result = _arith.imarith(self._loaded(), operand, operator, reverse=reverse)
        return self._derived(result, "imarith", {"other": other, "operator": operator, "reverse": reverse})

    def __add__(self, other: Any) -> Fits:
        return self._imarith(other, "+")

    def __radd__(self, other: Any) -> Fits:
        return self._imarith(other, "+", reverse=True)

    def __sub__(self, other: Any) -> Fits:
        return self._imarith(other, "-")

    def __rsub__(self, other: Any) -> Fits:
        return self._imarith(other, "-", reverse=True)

    def __mul__(self, other: Any) -> Fits:
        return self._imarith(other, "*")

    def __rmul__(self, other: Any) -> Fits:
        return self._imarith(other, "*", reverse=True)

    def __truediv__(self, other: Any) -> Fits:
        return self._imarith(other, "/")

    def __rtruediv__(self, other: Any) -> Fits:
        return self._imarith(other, "/", reverse=True)

    def __pow__(self, other: Any) -> Fits:
        return self._imarith(other, "**")

    # ----- geometry -----------------------------------------------------

    def crop(self, x: int, y: int, width: int, height: int, save_to: str | Path | None = None) -> Fits:
        """Return the ``width`` x ``height`` part whose first pixel is column ``x``, row ``y`` (0-based).

        Pixels are copied exactly; the WCS moves with them.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._crop(x=x, y=y, width=width, height=height), save_to)

    def _crop(self, x: int, y: int, width: int, height: int) -> Fits:
        """Return the result of :meth:`crop` as a new image in memory; this image is unchanged."""
        result = _geometry.crop(self._loaded(), x, y, width, height)
        return self._derived(result, "crop", {"x": x, "y": y, "width": width, "height": height})

    def bin(self, factor: int | tuple[int, int], method: str = "average", save_to: str | Path | None = None) -> Fits:
        """Return the image binned by ``factor`` (one number, or ``(x, y)``), like IRAF ``blkavg``.

        ``method`` is ``"average"`` or ``"sum"``. The result is float32; the WCS
        (including SIP terms) is rescaled exactly.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._bin(factor=factor, method=method), save_to)

    def _bin(self, factor: int | tuple[int, int], method: str = "average") -> Fits:
        """Return the result of :meth:`bin` as a new image in memory; this image is unchanged."""
        factor_x, factor_y = (factor, factor) if isinstance(factor, int) else factor
        result = _geometry.bin_image(self._loaded(), factor_x, factor_y, method)
        return self._derived(result, "bin", {"factor": factor, "method": method})

    def shift(self, x_shift: float = 0.0, y_shift: float = 0.0, interpolant: str = "linear", boundary: str = "nearest",
              constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> Fits:
        """Return the image moved by ``(x_shift, y_shift)`` pixels, like IRAF ``imshift``.

        Whole-pixel shifts copy pixels exactly; others interpolate (float32).
        ``boundary`` is ``nearest``, ``constant`` (filled with ``constant``),
        ``reflect`` or ``wrap``. The WCS moves with the pixels.
        ``match_iraf=True`` computes the pixels exactly as IRAF ``imshift`` does,
        with any IRAF interpolant (``poly3``, ``poly5``, ``sinc``, ``lsinc``,
        ``drizzle`` too).

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._shift(x_shift=x_shift, y_shift=y_shift, interpolant=interpolant, boundary=boundary,
                                        constant=constant, match_iraf=match_iraf), save_to)

    def _shift(self, x_shift: float = 0.0, y_shift: float = 0.0, interpolant: str = "linear", boundary: str = "nearest",
               constant: float = 0.0, match_iraf: bool = False) -> Fits:
        """Return the result of :meth:`shift` as a new image in memory; this image is unchanged."""
        result = _geometry.shift(self._loaded(), x_shift, y_shift, interpolant, boundary, constant, match_iraf)
        return self._derived(result, "shift", {
            "x_shift": x_shift, "y_shift": y_shift, "interpolant": interpolant, "boundary": boundary,
            "constant": constant, "match_iraf": match_iraf,
        })

    def rotate(self, angle: float, interpolant: str = "linear", boundary: str = "nearest",
               constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> Fits:
        """Return the image turned ``angle`` degrees counter-clockwise about its centre, like IRAF ``rotate``.

        The size stays the same. Options are as for :meth:`shift`; with
        ``match_iraf=True`` the pixels are computed exactly as IRAF ``rotate``
        (``geotran``) does. The WCS (including SIP terms) turns with the pixels.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._rotate(angle=angle, interpolant=interpolant, boundary=boundary, constant=constant,
                                         match_iraf=match_iraf), save_to)

    def _rotate(self, angle: float, interpolant: str = "linear", boundary: str = "nearest",
                constant: float = 0.0, match_iraf: bool = False) -> Fits:
        """Return the result of :meth:`rotate` as a new image in memory; this image is unchanged."""
        result = _geometry.rotate(self._loaded(), angle, interpolant, boundary, constant, match_iraf)
        return self._derived(result, "rotate", {
            "angle": angle, "interpolant": interpolant, "boundary": boundary,
            "constant": constant, "match_iraf": match_iraf,
        })

    def align(self, reference: Fits, method: str = "stars", interpolant: str = "linear", boundary: str = "nearest",
              constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> Fits:
        """Return the image resampled onto ``reference``'s pixel grid, so the same stars sit on the same pixels.

        ``method="stars"`` matches the star patterns of both images (shift,
        rotation and scale; the images need not be plate solved).
        ``method="wcs"`` maps every pixel through RA/Dec and needs both images
        plate solved. The result has the reference's size and WCS. Other
        options are as for :meth:`shift`; ``match_iraf=True`` interpolates as
        IRAF ``geotran`` does, on the transformation found here.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._align(reference=reference, method=method, interpolant=interpolant,
                                        boundary=boundary, constant=constant, match_iraf=match_iraf), save_to)

    def _align(self, reference: Fits, method: str = "stars", interpolant: str = "linear", boundary: str = "nearest",
               constant: float = 0.0, match_iraf: bool = False) -> Fits:
        """Return the result of :meth:`align` as a new image in memory; this image is unchanged."""
        result = _geometry.align(self._loaded(), reference._loaded(), method, interpolant, boundary, constant,
                                 match_iraf)
        return self._derived(result, "align", {
            "reference": reference, "method": method, "interpolant": interpolant, "boundary": boundary,
            "constant": constant, "match_iraf": match_iraf,
        })

    # ----- calibration --------------------------------------------------

    def zero_correction(self, zero: Fits, force: bool = False, save_to: str | Path | None = None) -> Fits:
        """Return the image minus the master zero (bias), like IRAF ``ccdproc``.

        Sets ``ZEROCOR``; an image that already has it is refused unless ``force=True``.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._zero_correction(zero=zero, force=force), save_to)

    def _zero_correction(self, zero: Fits, force: bool = False) -> Fits:
        """Return the result of :meth:`zero_correction` as a new image in memory; this image is unchanged."""
        result = _calibration.zero_correction(self._loaded(), zero._loaded(), zero.label, force)
        return self._derived(result, "zero_correction", {"zero": zero, "force": force})

    def dark_correction(self, dark: Fits, exposure: str | None = "auto", force: bool = False,
                        save_to: str | Path | None = None) -> Fits:
        """Return the image minus the master dark scaled by exposure, like IRAF ``ccdproc``.

        ``exposure="auto"`` scales by ``DARKTIME`` (else ``EXPTIME``) of the image
        over that of the dark; a keyword name uses that keyword; ``None`` does not
        scale. Sets ``DARKCOR``; refused again unless ``force=True``.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._dark_correction(dark=dark, exposure=exposure, force=force), save_to)

    def _dark_correction(self, dark: Fits, exposure: str | None = "auto", force: bool = False) -> Fits:
        """Return the result of :meth:`dark_correction` as a new image in memory; this image is unchanged."""
        result = _calibration.dark_correction(self._loaded(), dark._loaded(), dark.label, exposure, force)
        return self._derived(result, "dark_correction", {"dark": dark, "exposure": exposure, "force": force})

    def flat_correction(self, flat: Fits, force: bool = False, save_to: str | Path | None = None) -> Fits:
        """Return the image divided by the master flat normalised to its mean, like IRAF ``ccdproc``.

        Sets ``FLATCOR``; refused again unless ``force=True``.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._flat_correction(flat=flat, force=force), save_to)

    def _flat_correction(self, flat: Fits, force: bool = False) -> Fits:
        """Return the result of :meth:`flat_correction` as a new image in memory; this image is unchanged."""
        result = _calibration.flat_correction(self._loaded(), flat._loaded(), flat.label, force)
        return self._derived(result, "flat_correction", {"flat": flat, "force": force})

    def ccdproc(self, zero: Fits | None = None, dark: Fits | None = None, flat: Fits | None = None,
                exposure: str | None = "auto", force: bool = False, save_to: str | Path | None = None) -> Fits:
        """Return the image with the given corrections applied in IRAF's order: zero, dark, flat.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._ccdproc(zero=zero, dark=dark, flat=flat, exposure=exposure, force=force), save_to)

    def _ccdproc(self, zero: Fits | None = None, dark: Fits | None = None, flat: Fits | None = None,
                 exposure: str | None = "auto", force: bool = False) -> Fits:
        """Return the result of :meth:`ccdproc` as a new image in memory; this image is unchanged."""
        if zero is None and dark is None and flat is None:
            raise ValueError("give at least one of zero, dark or flat")
        ccd = self._loaded()
        if zero is not None:
            ccd = _calibration.zero_correction(ccd, zero._loaded(), zero.label, force)
        if dark is not None:
            ccd = _calibration.dark_correction(ccd, dark._loaded(), dark.label, exposure, force)
        if flat is not None:
            ccd = _calibration.flat_correction(ccd, flat._loaded(), flat.label, force)
        return self._derived(ccd, "ccdproc", {
            "zero": zero, "dark": dark, "flat": flat, "exposure": exposure, "force": force,
        })

    def cosmic_clean(
        self, sigclip: float = 4.5, sigfrac: float = 0.3, objlim: float = 5.0, gain: float = 1.0,
        readnoise: float = 6.5, satlevel: float = 65535.0, niter: int = 4,
        sepmed: bool = True, cleantype: str = "meanmask", fsmode: str = "median", psfmodel: str = "gauss",
        psffwhm: float = 2.5, psfsize: int = 7, psfk: npt.ArrayLike | None = None, psfbeta: float = 4.765,
        gain_apply: bool = True, save_to: str | Path | None = None,
    ) -> Fits:
        """Return the image with cosmic rays removed by L.A.Cosmic (astroscrappy via ccdproc).

        Parameters and defaults are those of ``ccdproc.cosmicray_lacosmic``. The
        cleaned pixels are added to the mask.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._cosmic_clean(sigclip=sigclip, sigfrac=sigfrac, objlim=objlim, gain=gain,
                                               readnoise=readnoise, satlevel=satlevel, niter=niter, sepmed=sepmed,
                                               cleantype=cleantype, fsmode=fsmode, psfmodel=psfmodel, psffwhm=psffwhm,
                                               psfsize=psfsize, psfk=psfk, psfbeta=psfbeta, gain_apply=gain_apply),
                            save_to)

    def _cosmic_clean(
        self, sigclip: float = 4.5, sigfrac: float = 0.3, objlim: float = 5.0, gain: float = 1.0,
        readnoise: float = 6.5, satlevel: float = 65535.0, niter: int = 4,
        sepmed: bool = True, cleantype: str = "meanmask", fsmode: str = "median", psfmodel: str = "gauss",
        psffwhm: float = 2.5, psfsize: int = 7, psfk: npt.ArrayLike | None = None, psfbeta: float = 4.765,
        gain_apply: bool = True,
    ) -> Fits:
        """Return the result of :meth:`cosmic_clean` as a new image in memory; this image is unchanged."""
        params: dict[str, Any] = {
            "sigclip": sigclip, "sigfrac": sigfrac, "objlim": objlim, "gain": gain, "readnoise": readnoise,
            "satlevel": satlevel, "niter": niter, "sepmed": sepmed, "cleantype": cleantype,
            "fsmode": fsmode, "psfmodel": psfmodel, "psffwhm": psffwhm, "psfsize": psfsize,
            "psfk": None if psfk is None else np.asarray(psfk, dtype=np.float32), "psfbeta": psfbeta,
            "gain_apply": gain_apply,
        }
        result = _calibration.cosmic_clean(self._loaded(), **params)
        return self._derived(result, "cosmic_clean", params)

    # ----- detection ----------------------------------------------------

    def background(self, box_size: int = 64, filter_size: int = 3) -> Background2D:
        """Return the 2-D background and its RMS (photutils ``Background2D``, SExtractor's defaults)."""
        return _detection.background(self._loaded(), box_size, filter_size)

    def background_level(self, box_size: int = 64, filter_size: int = 3) -> QTable:
        """Return the sky's level and noise, the medians of :meth:`background`: ``image, background, rms``."""
        table = _detection.background_level(self._loaded(), box_size, filter_size)
        table.add_column([self._label], name="image", index=0)
        return table

    def background_map(self, save_to: str | Path, box_size: int = 64, filter_size: int = 3, rms: bool = False) -> Fits:
        """Return the 2-D background (with ``rms`` its RMS) as an image, written to the folder ``save_to``.

        It is another image, not a change of this one, so ``save_to`` is required.
        """
        return self._settle(self._background_map(box_size, filter_size, rms), save_to)

    def _background_map(self, box_size: int = 64, filter_size: int = 3, rms: bool = False) -> Fits:
        """Return the result of :meth:`background_map` as a new image in memory."""
        return self._derived(_detection.background_map(self._loaded(), box_size, filter_size, rms), "background_map",
                             {"box_size": box_size, "filter_size": filter_size, "rms": rms})

    def extract(self, threshold: float = 1.5, n_pixels: int = 5, deblend: bool = True, n_levels: int = 32,
                contrast: float = 0.005, box_size: int = 64, filter_size: int = 3) -> QTable:
        """Return the sources in the image, SExtractor style, with photutils ``SourceCatalog``'s default columns.

        Defaults are SExtractor's: ``threshold`` 1.5 x background RMS on the
        filtered image, at least ``n_pixels`` 5 connected pixels, deblending with
        ``n_levels`` 32 and ``contrast`` 0.005.
        """
        return _detection.extract(self._loaded(), threshold, n_pixels, deblend, n_levels, contrast,
                                  box_size, filter_size)

    def daofind(self, fwhm: float = 2.5, threshold: float = 4.0, sigma: float | None = None, ratio: float = 1.0,
                theta: float = 0.0, sigma_radius: float = 1.5, sharpness: tuple[float, float] = (0.2, 1.0),
                roundness: tuple[float, float] = (-1.0, 1.0), exclude_border: bool = False) -> QTable:
        """Return the stars found by DAOFIND (photutils ``DAOStarFinder``) with IRAF's defaults.

        ``threshold`` is in units of ``sigma`` (the background noise; measured
        from the background map when not given).
        """
        return _detection.daofind(self._loaded(), fwhm, threshold, sigma, ratio, theta, sigma_radius,
                                  sharpness, roundness, exclude_border)

    # ----- photometry ---------------------------------------------------

    def photometry(
        self, xs: Any, ys: npt.ArrayLike | None = None, apertures: float | Sequence[float] = 3.0, annulus: float = 10.0,
        dannulus: float = 10.0, zmag: float = 25.0, itime: float | str = 1.0, epadu: float | str = 1.0,
        readnoise: float = 0.0, calgorithm: str = "none", cbox: float = 5.0, salgorithm: str = "mode",
        headers: Sequence[str] | None = None, fwhm_gauss: bool = False,
    ) -> QTable:
        """Return aperture photometry of the stars at ``(xs, ys)`` (0-based pixels), like IRAF ``phot``.

        ``xs`` alone may be a table of positions (from ``extract``, ``daofind``,
        ``coordinate_picker``...), (x, y) pairs, or sky positions: a ``SkyCoord``
        or a table with a ``sky`` column (placed with this image's WCS).

        Defaults are IRAF's. ``itime`` and ``epadu`` take a number or a header
        keyword (e.g. ``"EXPTIME"``). ``readnoise`` is recorded in ``table.meta``
        only: as in IRAF ``phot`` for stars, it does not change ``flux_error`` or
        ``mag_err``. ``headers`` adds header values as columns
        named ``<KEY>_hea``. ``fwhm_gauss=True`` also fits a 2-D Gaussian per
        star (slow). One row per star and aperture; see ``_photometry.COLUMNS``.
        """
        x_values, y_values = self._pixels(xs, ys)
        return _photometry.photometry(
            self._loaded(), x_values, y_values, apertures=apertures, annulus=annulus, dannulus=dannulus, zmag=zmag,
            itime=itime, epadu=epadu, readnoise=readnoise, calgorithm=calgorithm, cbox=cbox,
            salgorithm=salgorithm, headers=headers, fwhm_gauss=fwhm_gauss, file=self._label,
        )

    def _tracked_photometry(self, reference_xy: Any, reference_sources: Any, reference_wcs: Any,
                            **options: Any) -> tuple[QTable | None, str]:
        """Return this frame's photometry of the tracked stars, and how they were placed (for ``FitsArray``)."""
        return _photometry.track_frame(self._loaded(), reference_xy, reference_sources, reference_wcs,
                                       file=self._label, **options)

    # ----- astrometry ---------------------------------------------------

    def pixels_to_skys(self, xs: Any, ys: npt.ArrayLike | None = None) -> QTable:
        """Return ``image, x, y, sky`` for 0-based pixel positions, using the image's WCS.

        ``xs`` alone may be a table of positions (from ``extract``, ``daofind``,
        ``coordinate_picker``...) or (x, y) pairs; see ``Fixer.positions``.
        """
        x_values, y_values = Fixer.positions(xs, ys)
        return _astrometry.pixels_to_skys(self._loaded(), x_values, y_values, self._label)

    def skys_to_pixels(self, skys: Any = None, ra: Any = None, dec: Any = None) -> QTable:
        """Return ``image, x, y, sky`` (0-based pixels) for sky positions.

        Give ``skys`` (``SkyCoord``, or strings such as ``"05:41:00 -02:27:00"``)
        or ``ra`` and ``dec`` (degrees, or sexagesimal strings: RA in hours).
        """
        return _astrometry.skys_to_pixels(self._loaded(), skys, ra, dec, self._label)

    def map_to_sky(self, server: str | None = None) -> QTable:
        """Return the Simbad objects inside the image: ``image, name, x, y, sky`` (needs a network).

        ``server`` is the Simbad server to ask, a name of ``astroquery.simbad.conf.servers_list``;
        without it the one in the settings (``edit.wcs.simbad_server``, by default CDS's own).
        """
        return _astrometry.map_to_sky(self._loaded(), self._label, server)

    def solve_field(self, api_key: str | None = None, timeout: int = 120, force_image_upload: bool = False,
                    save_to: str | Path | None = None) -> Fits:
        """Return the image with a WCS from astrometry.net (needs a network and an API key).

        Uploads only the clean sources found by MYRaf (or the bzip2-compressed
        image when there are fewer than 10, or with ``force_image_upload``) and
        downloads only the WCS. Without ``api_key`` the key comes from the
        settings (``config.set("api_key", ...)``). It is never written to the history.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._solve_field(api_key=api_key, timeout=timeout,
                                              force_image_upload=force_image_upload), save_to)

    def _solve_field(self, api_key: str | None = None, timeout: int = 120, force_image_upload: bool = False) -> Fits:
        """Return the result of :meth:`solve_field` as a new image in memory; this image is unchanged."""
        from myraflib.config import config

        key = api_key or config.get("api_key")
        try:
            result, uploaded = _astrometry.solve_field(self._loaded(), key, timeout, force_image_upload)
        except SolveError as exc:
            raise SolveError(f"{self._label}: {exc}") from exc
        logger.info("%s solved from the uploaded %s", self._label, uploaded)
        return self._derived(result, "solve_field", {"timeout": timeout, "force_image_upload": force_image_upload})

    # ----- display ------------------------------------------------------

    def show(self, scale: bool = True, sources: Any = None, output: str | Path | None = None) -> Path | None:
        """Show the image (origin bottom left, IRAF zscale), or write it to ``output`` and return the path.

        ``sources`` marks positions: a table with ``x_centroid``/``y_centroid``
        (or ``x``/``y``) columns, such as ``extract()`` returns, (x, y) pairs, or
        sky positions (a ``SkyCoord`` or a table with a ``sky`` column).
        Writing a file needs no display; a window needs Qt (``myraf[gui]``) or Tk.
        """
        xs, ys = self._pixels(sources) if sources is not None else (None, None)
        return _plotting.show(self.data(), scale=scale, xs=xs, ys=ys, title=self._label, output=output)

    def coordinate_picker(self, scale: bool = True) -> QTable:
        """Show the image and return the points clicked on it, as a table of ``x, y`` (0-based pixels)."""
        return _plotting.coordinate_picker(self.data(), scale=scale, title=self._label)

    # ----- timing -------------------------------------------------------

    def shift_time(self, amount: Any, unit: str | None = None, key: str = "DATE-OBS",
                   output_key: str = _timing.KEYS["time"], save_to: str | Path | None = None) -> Fits:
        """Return the image with header ``key`` moved by ``amount`` written to ``output_key``.

        ``amount`` is a time ``Quantity`` (``30 * u.min``) or a number in
        ``unit``: an astropy time unit name (seconds when ``None``), or
        ``"month"``/``"year"`` for whole calendar steps. Give ``output_key=key``
        to replace the time.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._shift_time(amount=amount, unit=unit, key=key, output_key=output_key), save_to)

    def _shift_time(self, amount: Any, unit: str | None = None, key: str = "DATE-OBS",
                    output_key: str = _timing.KEYS["time"]) -> Fits:
        """Return the result of :meth:`shift_time` as a new image in memory; this image is unchanged."""
        ccd = self.ccd()
        ccd.meta = fits.Header(ccd.meta) if ccd.meta else fits.Header()
        moment = _timing.shift_time(_timing.header_time(ccd.meta, key), amount, unit)
        ccd.meta[output_key] = (moment.isot, _timing.COMMENTS["time"])
        return self._derived(ccd, "shift_time", {"amount": amount, "unit": unit, "key": key,
                                                 "output_key": output_key})

    def timing(self, target: Any = None, location: Any = None, time: str = "mid",
               exposure: float | str | None = "EXPTIME", west_longitude: bool = False,
               airmass: str = "effective", scale: float | None = _timing.IRAF_SCALE) -> _timing.Timing:
        """Return JD (UTC), HJD (UTC), BJD (TDB), airmass and altitude of the observation.

        ``target``: a ``SkyCoord``, a header keyword, a position string or an
        object name (looked up online); ``None`` reads RA/DEC or OBJECT from the
        header. ``location``: an ``EarthLocation``, ``(lat, lon, height_m)``, a
        header keyword or an astropy site name; ``None`` reads OBSGEO/SITELAT
        keywords, east-positive (``west_longitude=True`` reads ``SITELONG`` and
        ``LONG-OBS`` as west-positive, as DSS and IRAF-style headers write
        them). ``time="mid"`` uses mid-exposure (``exposure`` in seconds or a
        header keyword), otherwise the header keyword named by ``time``.

        The airmass is IRAF ``setairmass``'s over the exposure, which is
        centred on mid-exposure whatever ``time`` names: ``airmass`` is
        ``effective`` (start, middle and end weighted 1:4:1), ``beginning``,
        ``middle`` or ``end``; ``scale`` is IRAF's atmospheric scale height
        (750), ``None`` for plain sec z.
        """
        header = self.pure_header()
        moment = _timing.observation_time(header, time, exposure)
        seconds = _timing.exposure_seconds(header, exposure)
        try:
            middle = moment if time == "mid" else _timing.observation_time(header, "mid", seconds)
        except HeaderKeyError:
            middle = moment
        return _timing.timing(moment, _timing.resolve_target(target, header),
                              _timing.resolve_location(location, header, west_longitude), exposure=seconds,
                              airmass=airmass, scale=scale, middle=middle)

    def set_timing(self, target: Any = None, location: Any = None, time: str = "mid",
                   exposure: float | str | None = "EXPTIME", west_longitude: bool = False,
                   airmass: str = "effective", scale: float | None = _timing.IRAF_SCALE,
                   iraf_keys: bool = False, save_to: str | Path | None = None) -> Fits:
        """Return the image with JD, HJD, BJD and airmass written to the header (see ``timing``).

        Keys: ``MY-JD``, ``MY-HJD``, ``MY-BJD``, ``MY-ARMSS`` (``_timing.KEYS``),
        which never clash with the telescope's own keywords. ``iraf_keys=True``
        writes IRAF's ``JD``, ``HJD`` and ``AIRMASS`` instead (``_timing.IRAF_KEYS``;
        BJD stays ``MY-BJD``), replacing any values already there, as IRAF
        ``setjd``/``setairmass`` do. An airmass that is not defined (the target
        is below the horizon) is not written, with a warning.

        Without ``save_to`` this image changes in place and is returned; with
        ``save_to`` (a folder) the result is written there and returned, and this
        image is unchanged (see :meth:`_settle`).
        """
        return self._settle(self._set_timing(target=target, location=location, time=time, exposure=exposure,
                                             west_longitude=west_longitude, airmass=airmass, scale=scale,
                                             iraf_keys=iraf_keys), save_to)

    def _set_timing(self, target: Any = None, location: Any = None, time: str = "mid",
                    exposure: float | str | None = "EXPTIME", west_longitude: bool = False,
                    airmass: str = "effective", scale: float | None = _timing.IRAF_SCALE,
                    iraf_keys: bool = False) -> Fits:
        """Return the result of :meth:`set_timing` as a new image in memory; this image is unchanged."""
        values = self.timing(target, location, time, exposure, west_longitude, airmass, scale)
        ccd = self.ccd()
        ccd.meta = fits.Header(ccd.meta) if ccd.meta else fits.Header()
        keys = _timing.IRAF_KEYS if iraf_keys else _timing.KEYS
        comments = dict(_timing.COMMENTS, airmass=_timing.airmass_comment(airmass, scale))
        for name in ("jd", "hjd", "bjd", "airmass"):
            key = keys[name]
            if not np.isfinite(getattr(values, name)):  # FITS cannot hold NaN: a target below the horizon
                logger.warning("%s not written: the %s is not defined", key, name)
                continue
            if iraf_keys and key in ccd.meta:
                logger.info("replacing %s = %r with the computed value", key, ccd.meta[key])
            ccd.meta[key] = (getattr(values, name), comments[name])
        return self._derived(ccd, "set_timing", {"target": target, "location": location, "time": time,
                                                 "exposure": exposure, "west_longitude": west_longitude,
                                                 "airmass": airmass, "scale": scale, "iraf_keys": iraf_keys})
