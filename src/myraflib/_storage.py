"""Reading and writing images: FITS file <-> ``CCDData``.

Rules (see the v4 plan, Core design):
- The unit comes from ``BUNIT``, otherwise ADU.
- Pixels keep the file's own type in memory.
- The header is kept whole. The WCS object is the source of truth for the WCS
  keywords; :func:`full_header` writes them back so they are never lost.
- ``MASK`` and ``UNCERT`` extensions are read and written when present, and so
  are lookup-table distortions (``CPDIS``/``D2IM`` keywords with their
  ``WCSDVARR``/``D2IMARR`` table extensions).
- On save, whole-number pixels use the smallest integer type that fits;
  pixels with fractions use float32; ``dtype=`` overrides.
- A file gets its name when it is whole (see ``_writing``).
"""

from __future__ import annotations

import gzip
import logging
import math
import os
import re
import zlib
from collections.abc import Callable, Iterator
from contextlib import contextmanager, nullcontext, suppress
from typing import Any
from pathlib import Path

import numpy as np
import numpy.typing as npt
from astropy import units as u
from astropy.io import fits
from astropy.nddata import (
    CCDData,
    InverseVariance,
    NDUncertainty,
    StdDevUncertainty,
    VarianceUncertainty,
)
from astropy.wcs import WCS, FITSFixedWarning

from myraflib import _header, _writing
from myraflib.errors import FileFormatError, MYRafError
from myraflib.utils import Checker

logger = logging.getLogger(__name__)

DEFAULT_UNIT = u.adu
MASK_EXTENSION = "MASK"
UNCERTAINTY_EXTENSION = "UNCERT"

_UNCERTAINTY_TYPES: dict[str, type[NDUncertainty]] = {
    "StdDevUncertainty": StdDevUncertainty,
    "VarianceUncertainty": VarianceUncertainty,
    "InverseVariance": InverseVariance,
}

# Keywords that describe the stored array or the file structure, not the image;
# astropy writes them again on save.
_STORAGE_KEYWORDS = (
    "SIMPLE", "XTENSION", "BITPIX", "NAXIS", "NAXIS1", "NAXIS2", "NAXIS3", "EXTEND",
    "PCOUNT", "GCOUNT", "EXTNAME", "EXTVER", "BZERO", "BSCALE", "BLANK", "CHECKSUM", "DATASUM",
)

STORAGE_KEYWORDS = _STORAGE_KEYWORDS  # public name, for hedit's refusal

# Keywords that describe a WCS (with an optional alternate-WCS letter).
_WCS_KEYWORD = re.compile(
    r"^(WCSAXES|CTYPE\d+|CUNIT\d+|CRPIX\d+|CRVAL\d+|CDELT\d+|CROTA\d+|CD\d+_\d+|PC\d+_\d+|PV\d+_\d+|PS\d+_\d+"
    r"|LONPOLE|LATPOLE|RADESYS|EQUINOX|EPOCH|WCSNAME|CRDER\d+|CSYER\d+"
    r"|A_ORDER|B_ORDER|AP_ORDER|BP_ORDER|A_DMAX|B_DMAX|A_\d+_\d+|B_\d+_\d+|AP_\d+_\d+|BP_\d+_\d+)[A-Z]?$"
)

# Lookup-table distortion keywords; their tables live in WCSDVARR / D2IMARR extensions.
_LOOKUP_KEYWORD = re.compile(r"^(CPDIS\d|CPERR\d|DP\d\..+|D2IMDIS\d|D2IMERR\d|D2IM\d\..+|D2IMEXT)$")
LOOKUP_TABLES = ("cpdis1", "cpdis2", "det2im1", "det2im2")  # WCS attributes; (x, y) pairs by the axis they correct

# Digitized Sky Survey plate-solution keywords (astropy builds the WCS from them when present).
_DSS_KEYWORD = re.compile(r"^(AMDX\d+|AMDY\d+|PLTRA[HMS]|PLTDEC(SN|D|M|S)|PLTSCALE|[XY]PIXELSZ|PPO\d+|CNPIX\d)$")
_DSS_REQUIRED = (
    "PLTRAH", "PLTRAM", "PLTRAS", "PLTDECSN", "PLTDECD", "PLTDECM", "PLTDECS", "PLTSCALE",
    "XPIXELSZ", "YPIXELSZ", "CNPIX1", "CNPIX2", "PPO3", "PPO6",
    *(f"AMDX{i}" for i in range(1, 14)), *(f"AMDY{i}" for i in range(1, 14)),
)

# Integer types FITS can store, smallest first (uint16/uint32 via BZERO).
INTEGER_TYPES = (np.uint8, np.int16, np.uint16, np.int32, np.uint32, np.int64)


class _Gzip(gzip.GzipFile):
    """A ``.gz`` file that knows whether it is damaged: astropy takes a wrong checksum for the end of the file."""

    problem: Exception | None = None  # the first one there was

    def read(self, size: int | None = -1) -> bytes:
        try:
            return super().read(size)
        except (OSError, EOFError, zlib.error) as exc:
            self.problem = self.problem or exc
            raise

    def check(self) -> None:
        """Read what is left, to the checksum at the end. If the content is not what was packed, raise the error."""
        with suppress(OSError, EOFError, zlib.error):
            while self.problem is None and self.read(2 ** 20):
                pass
        if self.problem is not None and not str(self.problem).startswith("Not a gzipped file"):  # it may follow the end
            raise self.problem


def _is_gzip(path: Path) -> bool:
    with open(path, "rb") as file:
        return file.read(2) == b"\x1f\x8b"


@contextmanager
def opened(path: Path, whole: bool = False, **how: Any) -> Iterator[fits.HDUList]:
    """Open a FITS file to read it. Whatever is wrong with the file raises a ``FileFormatError`` that names it.

    astropy has no error of its own for a damaged file: each kind of damage, and of compression, raises another one.
    With ``whole``, for reading the pixels, a ``.gz`` file is read to its end and compared with its checksum.
    """
    try:
        with (_Gzip(path) if whole and _is_gzip(path) else nullcontext(path)) as source, \
                fits.open(source, **how) as hdul:
            yield hdul
            if isinstance(source, _Gzip):
                source.check()
    except (MYRafError, MemoryError):
        raise
    except Exception as exc:
        reason = getattr(exc, "strerror", None) or str(exc).partition(". ")[0]  # the other sentences are about its use
        raise FileFormatError(f"{path}: cannot be read as FITS ({reason})") from exc


def hdus(hdul: fits.HDUList) -> Iterator[Any]:
    """Yield the HDUs of an open file, as the file itself does, but stop at a header that is not valid.

    astropy does not know the size of such an HDU. It goes on somewhere else in the file, and in a compressed one
    it begins again at the start, for ever.
    """
    for number, item in enumerate(hdul):
        if not hasattr(item, "fileinfo"):  # only astropy's classes for such HDUs are without it
            raise FileFormatError(f"{hdul.filename()}: cannot be read as FITS (HDU {number} has no valid header)")
        yield item


def hdu_index(hdul: fits.HDUList, hdu: int | str) -> int:
    """Return the index of the HDU that was asked for, by its number or its name."""
    try:
        index: int = hdul.index_of(hdu)
        hdul[index]
    except (KeyError, IndexError) as exc:
        raise FileFormatError(f"{hdul.filename()}: HDU {hdu!r} not found") from exc
    return index


def _image_hdu_index(hdul: fits.HDUList, hdu: int | str | None) -> int:
    """Return the index of the HDU to read: the one asked for, or the first with an image of two or more axes.

    When none has two, the first with one axis (a spectrum) is taken.
    """
    if hdu is not None:
        return hdu_index(hdul, hdu)
    line = None
    for index, item in enumerate(hdus(hdul)):
        if _is_image(item) and item.name not in (MASK_EXTENSION, UNCERTAINTY_EXTENSION):
            if item.header["NAXIS"] > 1:
                return index
            line = index if line is None else line
    if line is None:
        raise FileFormatError(f"{hdul.filename()}: the file has no image data")
    return line


def _image_hdu(hdul: fits.HDUList, hdu: int | str | None) -> Any:
    """Return the HDU to read (see :func:`_image_hdu_index`); refuse one that is not an image with two axes."""
    item = hdul[_image_hdu_index(hdul, hdu)]
    if not _is_image(item):  # only one that was asked for
        raise FileFormatError(f"{hdul.filename()}: HDU {hdu!r} has no image data")
    if (naxis := item.header["NAXIS"]) != 2:
        hint = "; read a cube with FitsArray.from_cube" if naxis == 3 else ""
        raise FileFormatError(f"{hdul.filename()}: an image needs 2-D data, got {naxis}-D{hint}")
    return item


def _is_image(item: Any) -> bool:
    """Return True if an HDU is an image with pixels; it is decided from the header, so none are read."""
    return isinstance(item, (fits.PrimaryHDU, fits.ImageHDU, fits.CompImageHDU)) and _has_pixels(item.header)


def _has_pixels(header: fits.Header) -> bool:
    """Return True if an HDU with ``header`` holds pixel data (``NAXIS`` > 0 and no axis of length 0)."""
    naxis = int(header.get("NAXIS", 0))
    return naxis > 0 and all(int(header.get(f"NAXIS{axis}", 0)) > 0 for axis in range(1, naxis + 1))


def read_header(path: Path, hdu: int | str | None = None) -> fits.Header:
    """Return the header ``full_header(load(path, hdu))`` gives, reading the header only, not the pixels."""
    with opened(path, lazy_load_hdus=True) as hdul:
        header = _image_hdu(hdul, hdu).header.copy()
        wcs = _wcs_from_header(header, hdul if _lookup_keywords(header) else None)
    for keyword in _STORAGE_KEYWORDS:
        header.remove(keyword, ignore_missing=True)
    return _header_with(header, wcs, _unit_from_header(header))


def update_header(path: Path, hdu: int | str | None, change: Callable[[fits.Header], fits.Header]) -> None:
    """Replace the image header in ``path`` with ``change(header)``, in the file itself; the pixels are untouched.

    The image is the one :func:`load` reads. Keywords ``change`` removed are
    removed, others set; ``HISTORY`` and ``COMMENT`` cards it added are
    appended, and ``COMMENT`` cards it removed are removed.
    Plain, gzip and fpack files are updated; bzip2 files cannot be.

    A header that takes as much room as before is written over the old one. Otherwise the
    file is written anew, and takes the place of the old one when it is whole.
    """
    if path.suffix.lower() == ".bz2":
        raise FileFormatError(f"{path.name}: a bzip2 file cannot be edited in place; write a copy (save_to=...)")
    Checker.writable([path])
    with opened(path, whole=True) as hdul:  # a damaged .gz file would get a checksum that is right
        item = hdul[_image_hdu_index(hdul, hdu)]
        header, place, packed = item.header.copy(), item.fileinfo(), isinstance(item, fits.CompImageHDU)
    edited = change(header.copy())
    _take_cards(header, edited)
    if not packed and not _is_gzip(path) and len(str(header)) == place["datLoc"] - place["hdrLoc"]:
        _writing.remove_leftovers(path.parent)
        with fits.open(path, mode="update") as hdul:
            _take_cards(hdul[_image_hdu_index(hdul, hdu)].header, edited)
        return
    with _writing.replacing(path) as new:
        with fits.open(path, memmap=False) as hdul:  # an error would keep a map of the file, and Windows the file
            header = hdul[_image_hdu_index(hdul, hdu)].header
            _take_cards(header, edited)
            hdul.writeto(new, checksum="CHECKSUM" in header)  # it would keep the old one, which is wrong now
        _writing.keep_access(path, new)


def _take_cards(header: fits.Header, edited: fits.Header) -> None:
    """Give ``header`` the cards of ``edited``, except those that describe the stored array (see `update_header`)."""
    fixed = set(_STORAGE_KEYWORDS) | {"HISTORY", "COMMENT", "XTENSION", "PCOUNT", "GCOUNT", "EXTNAME"}
    wanted: dict[str, list[fits.Card]] = {}
    for card in edited.cards:
        if card.keyword and card.keyword not in fixed:
            wanted.setdefault(card.keyword, []).append(card)
    for key in [key for key in dict.fromkeys(header) if key and key not in wanted and key not in fixed]:
        header.remove(key, remove_all=True)
    # A keyword may appear more than once: the n-th card replaces the n-th card, never the first one again.
    for key, cards in wanted.items():
        count = header.count(key) if key in header else 0
        for number, card in enumerate(cards):
            if number < count:
                header[(key, number)] = (card.value, card.comment)
            else:
                header.append((key, card.value, card.comment), end=True)
        for number in range(count - 1, len(cards) - 1, -1):  # extra copies the edit dropped
            del header[(key, number)]
    for value in list(edited.get("HISTORY", []))[len(header.get("HISTORY", [])):]:
        header.add_history(str(value))
    old, new = ([str(value) for value in cards.get("COMMENT", [])] for cards in (header, edited))
    if new[:len(old)] != old:  # not only added at the end: write them all again
        header.remove("COMMENT", remove_all=True)
        old = []
    for value in new[len(old):]:
        header.add_comment(value)


def same_pixels(old: CCDData, new: CCDData) -> bool:
    """Return True if ``new`` has the same pixels, mask and uncertainty as ``old`` (so only the header changed)."""
    def same(a: Any, b: Any) -> bool:
        if a is None or b is None:
            return a is None and b is None
        a, b = np.asarray(a), np.asarray(b)
        return bool(a.shape == b.shape and a.dtype == b.dtype and np.array_equal(a, b, equal_nan=a.dtype.kind == "f"))

    return (same(old.data, new.data) and same(old.mask, new.mask)
            and same(None if old.uncertainty is None else old.uncertainty.array,
                     None if new.uncertainty is None else new.uncertainty.array))


_OWN_EXTENSIONS = (MASK_EXTENSION, UNCERTAINTY_EXTENSION, "WCSDVARR", "D2IMARR")


def rewrite(ccd: CCDData, path: Path, hdu: int | str | None = None) -> None:
    """Replace the file ``path`` with ``ccd``; it keeps its permissions.

    A file that is write-protected is refused, and so is one holding other extensions
    than MYRaf's own (mask, uncertainty, WCS lookup tables): they would be lost.
    ``.gz`` and ``.bz2`` stay compressed and ``.fz`` is written as a lossless fpack
    file (see :func:`save`).
    """
    Checker.writable([path])
    with opened(path, lazy_load_hdus=True) as hdul:
        index = _image_hdu_index(hdul, hdu)
        others = [item.name or str(number) for number, item in enumerate(hdus(hdul))
                  if number != index and not (number == 0 and not _has_pixels(item.header))
                  and item.name not in _OWN_EXTENSIONS]
    if others:
        raise FileFormatError(f"{path.name}: has other extensions ({', '.join(others)}) that would be lost; "
                              "write a copy (save_to=...)")
    image = _hdus(ccd, path)
    with _writing.replacing(path) as new:
        image.writeto(new)
        _writing.keep_access(path, new)
    logger.debug("rewrote %s", path)


def stored_shape(path: Path, hdu: int | str | None = None) -> tuple[tuple[int, ...], int]:
    """Return ``(shape, bytes per pixel)`` of the image :func:`load` reads from ``path`` (rows first).

    Only headers are read, no pixels.
    """
    with opened(path, lazy_load_hdus=True) as hdul:
        header = _image_hdu(hdul, hdu).header
        return (int(header["NAXIS2"]), int(header["NAXIS1"])), abs(int(header["BITPIX"])) // 8


def stored_size(path: Path, hdu: int | str | None = None) -> tuple[int, int]:
    """Return ``(pixels, bytes per pixel)`` of the image in ``path`` (see :func:`stored_shape`)."""
    shape, size = stored_shape(path, hdu)
    return math.prod(shape), size


def _safe_wcs_header(header: fits.Header) -> fits.Header:
    """Return ``header`` without DSS plate keywords unless the full set is there.

    An incomplete DSS plate solution (e.g. a lone ``AMDX1``) makes astropy's
    wcslib corrupt memory and crash the process, so it is never passed on.
    """
    if all(keyword in header for keyword in _DSS_REQUIRED):
        return header
    present = [key for key in header if _DSS_KEYWORD.match(key)]
    if not present:
        return header
    logger.warning("incomplete DSS plate solution in header; ignoring its keywords for the WCS")
    safe = header.copy()
    for keyword in present:
        safe.remove(keyword, ignore_missing=True, remove_all=True)
    return safe


def is_wcs_keyword(key: str) -> bool:
    """Return True if ``key`` belongs to a WCS: standard, SIP, DSS plate solution or lookup-table distortion."""
    return bool(_WCS_KEYWORD.match(key) or _DSS_KEYWORD.match(key) or _LOOKUP_KEYWORD.match(key))


def has_lookup_tables(wcs: WCS | None) -> bool:
    """Return True if ``wcs`` has lookup-table distortions (``CPDIS`` / ``D2IM``)."""
    return wcs is not None and any(getattr(wcs, name) is not None for name in LOOKUP_TABLES)


def _lookup_keywords(header: fits.Header) -> list[str]:
    return [key for key in header if _LOOKUP_KEYWORD.match(key)]


def _without_lookup(header: fits.Header) -> fits.Header:
    stripped = header.copy()
    for keyword in _lookup_keywords(header):
        stripped.remove(keyword, ignore_missing=True, remove_all=True)
    return stripped


def _wcs_from_header(header: fits.Header, hdul: fits.HDUList | None = None, warn: bool = True) -> WCS | None:
    """Return the celestial WCS described by ``header``, or ``None``.

    Lookup-table distortions are read from ``hdul``, the open file the header
    came from. Without it (a header on its own) the WCS is built without them,
    with a warning unless ``warn`` is False.
    """
    import warnings

    safe = _safe_wcs_header(header)
    if _lookup_keywords(safe) and hdul is None:
        if warn:
            logger.warning("header names lookup-table distortions (CPDIS/D2IM) but not their tables; "
                           "using the WCS without them")
        safe = _without_lookup(safe)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FITSFixedWarning)
        try:
            wcs = WCS(safe, hdul) if hdul is not None else WCS(safe)
        except (ValueError, MemoryError, KeyError) as exc:  # wcslib errors subclass ValueError
            logger.warning("WCS in header cannot be used (%s); continuing without WCS", exc)
            return None
    return wcs if wcs.has_celestial else None


def read_pixels(path: Path, hdu: Any, lines: slice | None = None) -> npt.NDArray[Any]:
    """Return the pixels of ``hdu``, or only its ``lines``; it belongs to the file ``path``, open with :func:`opened`.

    A file that ends too early (a broken download, a full disk) opens with a
    warning only, and fails here. The error says so, and how many bytes there are.
    """
    try:
        return np.asarray(hdu.data if lines is None else hdu.section[lines])
    except Exception as exc:
        place = hdu.fileinfo()
        place["file"].seek(0, os.SEEK_END)
        size, needed = place["file"].tell(), place["datLoc"] + place["datSpan"]
        if size < needed:
            raise FileFormatError(f"{path}: the file is incomplete: {size} of {needed} bytes") from exc
        raise


def load(path: Path, hdu: int | str | None = None, lines: slice | None = None) -> CCDData:
    """Read an image from ``path`` (plain, ``.gz``, ``.bz2`` or fpack ``.fz``).

    With ``lines`` only these of the pixels and the mask are read, and no uncertainty. The header and the
    WCS are those of the whole image.
    """
    with opened(path, whole=True, memmap=False) as hdul:
        image = _image_hdu(hdul, hdu)
        # Keep the file's pixel type, in the machine's byte order (FITS stores big-endian).
        data = read_pixels(path, image, lines)
        data = data.astype(data.dtype.newbyteorder("="), copy=False)
        header = image.header.copy()
        wcs = _wcs_from_header(header, hdul if _lookup_keywords(header) else None)
        mask = None
        if (mask_hdu := _extension_of(hdul, image, MASK_EXTENSION)) is not None:
            mask = read_pixels(path, mask_hdu, lines).astype(bool)
        uncertainty = None
        if lines is None and (unc_hdu := _extension_of(hdul, image, UNCERTAINTY_EXTENSION)) is not None:
            kind = _UNCERTAINTY_TYPES.get(unc_hdu.header.get("UTYPE", ""), StdDevUncertainty)
            uncertainty = kind(read_pixels(path, unc_hdu))
        for keyword in _STORAGE_KEYWORDS:
            header.remove(keyword, ignore_missing=True)
        unit = _unit_from_header(header)
        logger.debug("loaded %s (HDU %d, dtype %s, unit %s)", path, hdul.index(image), data.dtype, unit)
        return CCDData(data, unit=unit, meta=header, wcs=wcs, mask=mask, uncertainty=uncertainty)


def lines_of(ccd: CCDData, lines: slice) -> CCDData:
    """Return some lines of an image as :func:`load` gives them: with the header and the WCS of the whole image."""
    return CCDData(ccd.data[lines], unit=ccd.unit, meta=ccd.meta, wcs=ccd.wcs,
                   mask=None if ccd.mask is None else ccd.mask[lines])


def _extension_of(hdul: fits.HDUList, image: Any, name: str) -> Any:
    """Return the extension ``name`` (a mask or an uncertainty) of the HDU ``image``, or ``None``.

    The only image of a file takes the first one. Where there are several images, it is the one with the
    ``EXTVER`` of ``image``. When these numbers do not tell them apart, none is taken: a mask of another
    image would leave out the wrong pixels without a word.
    """
    items = list(hdus(hdul))
    found = [item for item in items if item.name == name]
    if not found or image.name in (MASK_EXTENSION, UNCERTAINTY_EXTENSION):
        return None
    others = [item for item in items if item is not image and _is_image(item) and item.name not in _OWN_EXTENSIONS]
    if not others:
        return found[0]
    versions = [item.ver for item in found]
    if len(set(versions)) < len(versions) or image.ver in [item.ver for item in others]:
        logger.warning("%s: which image each %s extension belongs to is not clear from EXTVER; it is left out",
                       hdul.filename(), name)
        return None
    return next((item for item in found if item.ver == image.ver), None)


def _unit_from_header(header: fits.Header) -> u.UnitBase:
    """Return the unit in ``BUNIT``, or ADU when it is missing or unreadable."""
    bunit = header.get("BUNIT")
    if not bunit:
        return DEFAULT_UNIT
    try:
        return u.Unit(str(bunit).strip(), parse_strict="raise")
    except ValueError:
        logger.warning("unreadable BUNIT %r, using ADU", bunit)
        return DEFAULT_UNIT


def full_header(ccd: CCDData) -> fits.Header:
    """Return the image header with the current WCS and unit written back into it."""
    return _header_with(_header.copied(ccd.meta), ccd.wcs, ccd.unit)


def _header_with(header: fits.Header, wcs: WCS | None, unit: u.UnitBase) -> fits.Header:
    """Write ``wcs`` and ``unit`` into ``header`` (changed in place) and return it (see :func:`full_header`)."""
    if wcs is not None and not _same_wcs(wcs, _wcs_from_header(header, warn=False)):
        # The WCS was changed by a transform: replace every old WCS keyword
        # (CD and PC forms, SIP terms, DSS plate solution, ...). Leaving old
        # keywords next to new ones crashes astropy's wcslib on reading.
        for keyword in [key for key in header if _WCS_KEYWORD.match(key) or _DSS_KEYWORD.match(key)]:
            header.remove(keyword, ignore_missing=True, remove_all=True)
        header.update(wcs.to_header(relax=True))
    # Lookup-table keywords always follow the WCS object (to_header leaves them out).
    for keyword in _lookup_keywords(header):
        header.remove(keyword, ignore_missing=True, remove_all=True)
    if wcs is not None and has_lookup_tables(wcs):
        for card in wcs.to_fits(relax=True)[0].header.cards:
            if _LOOKUP_KEYWORD.match(card.keyword):
                header.append(card)
    try:
        header["BUNIT"] = unit.to_string("fits")
    except ValueError:  # not a FITS standard unit (e.g. electron, from cosmic_clean): astropy's own name
        header["BUNIT"] = unit.to_string()
    return header


def _same_wcs(new: WCS, old: WCS | None) -> bool:
    """Return True if ``new`` describes the same WCS as ``old`` (so the header can stay as it is)."""
    if old is None:
        return False
    return dict(new.to_header(relax=True)) == dict(old.to_header(relax=True))


def smallest_dtype(data: npt.NDArray[np.generic]) -> np.dtype[np.generic]:
    """Return the smallest type that stores ``data`` without loss.

    Whole numbers get the smallest FITS integer type that fits; anything with
    fractions, NaN or infinity gets float32.
    """
    if data.dtype == np.bool_:
        return np.dtype(np.uint8)
    if data.size == 0:
        return np.dtype(np.float32) if data.dtype.kind == "f" else data.dtype
    if data.dtype.kind == "f":
        if not np.all(np.isfinite(data)) or not np.array_equal(data, np.round(data)):
            return np.dtype(np.float32)
    lo, hi = int(data.min()), int(data.max())
    for candidate in INTEGER_TYPES:
        info = np.iinfo(candidate)
        if lo >= info.min and hi <= info.max:
            return np.dtype(candidate)
    return np.dtype(np.float64)


def _whole_numbers(data: npt.NDArray[Any], target: np.dtype[Any], path: Path) -> npt.NDArray[Any]:
    """Return ``data`` in the integer type ``target``, for the file ``path``.

    Decimals are cut off, as IRAF does. A value that does not fit becomes the
    nearest limit of the type, and the log says how many did: a plain
    ``astype`` (and IRAF) would make 4464 of 70000. NaN is refused.
    """
    name = path.name
    if data.dtype.kind == "f" and (missing := int(np.count_nonzero(np.isnan(data)))):
        raise ValueError(f"{name}: {missing} of {data.size} pixels are NaN, which {target} cannot hold: "
                         "choose a type like float32")
    limits = np.iinfo(target)
    whole = np.trunc(data) if data.dtype.kind == "f" else data
    # The highest number is 2**n - 1, which a float may not hold exactly; 2**n it always does.
    high = whole >= float(limits.max + 1) if data.dtype.kind == "f" else whole > limits.max
    low = whole < limits.min
    with np.errstate(invalid="ignore"):
        result = data.astype(target)
    result[high], result[low] = limits.max, limits.min
    if count := int(np.count_nonzero(high) + np.count_nonzero(low)):
        logger.warning("%s: %d of %d pixels do not fit %s (%d to %d) and were cut to these limits",
                       name, count, data.size, target, limits.min, limits.max)
    return result


def save(ccd: CCDData, path: Path, overwrite: bool = False, dtype: npt.DTypeLike | None = None) -> None:
    """Write ``ccd`` to ``path`` with its header, WCS, mask and uncertainty.

    ``dtype`` is the type of the pixels, and of the uncertainty too unless it is
    an integer type: like the sigma images of IRAF, an uncertainty is never
    stored as whole numbers.
    """
    Checker.overwrite([path], overwrite)
    image = _hdus(ccd, path, dtype)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _writing.replacing(path) as new:
        image.writeto(new)
        Checker.overwrite([path], overwrite)  # one that came in the meantime
    logger.debug("saved %s", path)


def _hdus(ccd: CCDData, path: Path, dtype: npt.DTypeLike | None = None) -> fits.HDUList:
    """Return what :func:`save` writes to ``path``; the name tells how the image is compressed."""
    data = np.asarray(ccd.data)
    target = np.dtype(dtype) if dtype is not None else smallest_dtype(data)
    # The smallest type is chosen so that everything fits.
    pixels = _whole_numbers(data, target, path) if dtype is not None and target.kind in "iu" else data.astype(target)
    header = full_header(ccd)
    for keyword in _STORAGE_KEYWORDS:
        header.remove(keyword, ignore_missing=True)
    hdus: list[Any]
    if path.name.lower().endswith(".fz"):  # fpack: lossless (floats are never quantised)
        hdus = [fits.PrimaryHDU(), fits.CompImageHDU(data=pixels, header=header,
                                                     compression_type="GZIP_2", quantize_level=0.0)]
    else:
        hdus = [fits.PrimaryHDU(data=pixels, header=header)]
    if ccd.mask is not None:
        hdus.append(fits.ImageHDU(data=np.asarray(ccd.mask).astype(np.uint8), name=MASK_EXTENSION))
    if ccd.uncertainty is not None:
        unc_dtype = target if dtype is not None and target.kind == "f" else np.dtype(np.float32)
        unc = fits.ImageHDU(data=np.asarray(ccd.uncertainty.array).astype(unc_dtype), name=UNCERTAINTY_EXTENSION)
        unc.header["UTYPE"] = type(ccd.uncertainty).__name__
        hdus.append(unc)
    if has_lookup_tables(ccd.wcs):
        hdus.extend(hdu for hdu in ccd.wcs.to_fits(relax=True)[1:] if isinstance(hdu, fits.ImageHDU))
    logger.debug("%s: the pixels are written as %s", path, target)
    return fits.HDUList(hdus)
