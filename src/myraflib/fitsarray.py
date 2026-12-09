"""``FitsArray``: many images, with the same methods as ``Fits`` applied to each.

Every per-image method goes through one helper, :meth:`FitsArray._each`, which
calls the ``Fits`` method of that name on every image (with an optional tqdm
progress bar). Results are gathered by kind: images become a new
``FitsArray``, tables are stacked into one ``QTable`` with ``image`` first, and
anything else is a list with one item per image. Operations never change a
``FitsArray`` in place; only :meth:`FitsArray.merge` does.
"""

from __future__ import annotations

import glob
import logging
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any, overload

import numpy as np
import numpy.typing as npt
from astropy.table import QTable, vstack
from tqdm.auto import tqdm

from myraflib import _calibration, _header, _plotting, _timing, temp
from myraflib.fits import Fits
from myraflib.utils import Checker

logger = logging.getLogger(__name__)


def _file_name(image: Fits) -> str:
    """Return the name an image is saved under: its file's name, or ``memory_N.fits``."""
    return image.path.name if image.path is not None else f"{image.label}.fits"


class FitsArray:
    """Many astronomical images, handled together.

    Create it with :meth:`from_paths` or :meth:`from_pattern`, or from a list
    of ``Fits``. ``progress=True`` shows a progress bar for each operation.
    """

    def __init__(self, images: Sequence[Fits], progress: bool = False, names: Sequence[str] | None = None) -> None:
        self._images = list(images)
        for image in self._images:
            if not isinstance(image, Fits):
                raise TypeError(f"a FitsArray holds Fits images, got {type(image).__name__}")
        self._names = list(names) if names is not None else [_file_name(image) for image in self._images]
        Checker.length("names", self._names, len(self._images))
        self.progress = progress

    # ----- constructors -------------------------------------------------

    @classmethod
    def from_paths(cls, paths: Sequence[str | Path], hdu: int | str | None = None,
                   progress: bool = False) -> FitsArray:
        """Return the images in ``paths`` (each read when first needed)."""
        return cls([Fits.from_path(path, hdu=hdu) for path in paths], progress=progress)

    @classmethod
    def restore(cls, session: str, batch: int | None = None, progress: bool = False) -> FitsArray:
        """Return the finished frames of a leftover temporary ``session`` (a name from ``temp.analyze()``).

        Only frames that finished are reopened; unfinished ones are not rerun.
        The last batch is used unless ``batch`` says otherwise. The frames stay
        in the session folder: save them (``save(directory)``) before
        ``temp.clean`` deletes it.
        """
        files = temp.finished_frames(session, batch)
        names = [file.name.split("_", 1)[1] if "_" in file.name else file.name for file in files]
        return cls([Fits.from_path(file) for file in files], progress=progress, names=names)

    @classmethod
    def from_pattern(cls, pattern: str | Path, hdu: int | str | None = None, progress: bool = False) -> FitsArray:
        """Return the images whose paths match ``pattern`` (``*``, ``?``, ``[...]``, ``**``), sorted by path."""
        paths = sorted(Path(path) for path in glob.glob(str(Path(pattern).expanduser()), recursive=True)
                       if Path(path).is_file())
        if not paths:
            raise FileNotFoundError(f"no file matches {str(pattern)!r}")
        return cls.from_paths(paths, hdu=hdu, progress=progress)

    # ----- the list -----------------------------------------------------

    def __len__(self) -> int:
        return len(self._images)

    def __iter__(self) -> Iterator[Fits]:
        return iter(self._images)

    @overload
    def __getitem__(self, key: int) -> Fits: ...

    @overload
    def __getitem__(self, key: slice | Sequence[int] | Sequence[str]) -> FitsArray: ...

    def __getitem__(self, key: int | slice | Sequence[int] | Sequence[str]) -> Fits | FitsArray:
        """``array[2]`` is a ``Fits``; a slice, a list of positions or a list of labels is a ``FitsArray``."""
        if isinstance(key, (int, np.integer)):
            return self._images[key]
        if isinstance(key, slice):
            positions = list(range(len(self)))[key]
        elif isinstance(key, str):
            raise TypeError("use a list of labels, e.g. array[['memory_1']]")
        else:
            labels = [image.label for image in self._images]
            positions = []
            for item in key:
                if isinstance(item, str):
                    if item not in labels:
                        raise KeyError(f"no image labelled {item!r}")
                    positions.append(labels.index(item))
                else:
                    positions.append(int(item))
        return self._subset(positions)

    def __repr__(self) -> str:
        return f"FitsArray({len(self)} images)"

    def _subset(self, positions: Sequence[int]) -> FitsArray:
        return FitsArray([self._images[i] for i in positions], self.progress, [self._names[i] for i in positions])

    def files(self) -> list[Path | None]:
        """Return each image's file (``None`` for images not saved)."""
        return [image.path for image in self._images]

    def labels(self) -> list[str]:
        """Return each image's label, as in the ``image`` column of tables."""
        return [image.label for image in self._images]

    def merge(self, other: FitsArray) -> None:
        """Add ``other``'s images to the end of this ``FitsArray``, in place (``other`` is unchanged)."""
        self._images.extend(other._images)
        self._names.extend(other._names)

    def append(self, image: Fits) -> FitsArray:
        """Return a new ``FitsArray`` with ``image`` added at the end."""
        return FitsArray([*self._images, image], self.progress, [*self._names, _file_name(image)])

    # ----- applying a method to every image -----------------------------

    def _each(self, method: str, *args: Any, desc: str | None = None,
              each: dict[str, Sequence[Any]] | None = None,
              sink: Callable[[int, Any], Any] | None = None, **kwargs: Any) -> list[Any]:
        """Return ``image.<method>(*args, **kwargs)`` for every image, in order.

        ``each`` gives keyword arguments with one value per image (e.g. the
        other image when two ``FitsArray``s are combined one to one).
        ``sink(index, result)`` replaces each result as soon as it is made
        (e.g. by a saved copy), so results need not all be in memory at once.
        An image read from its file for this call is dropped from memory
        afterwards, so a batch over many files stays flat.
        """
        per_image = each or {}
        for name, values in per_image.items():
            Checker.length(name, values, len(self))
        results = []
        images = tqdm(self._images, desc=desc or method, unit="image", disable=not self.progress, leave=False)
        for index, image in enumerate(images):
            extra = {name: values[index] for name, values in per_image.items()}
            was_loaded = image._is_loaded()
            result = getattr(image, method)(*args, **kwargs, **extra)
            if not was_loaded:
                image._unload()
            results.append(sink(index, result) if sink is not None else result)
        return results

    def _images_of(self, method: str, save_to: str | Path | None, *args: Any, **kwargs: Any) -> FitsArray:
        """Return the images ``method`` makes from each image, keeping each one's output name.

        With ``save_to`` each result is written there under its output name.
        Otherwise results stay in memory if they fit the memory budget, and
        spill to temporary files if they do not.
        """
        sink: Callable[[int, Fits], Fits] | None = None
        if save_to is not None:
            Checker.unique("output file names", self._names)
            target = Path(save_to)
            target.mkdir(parents=True, exist_ok=True)

            def save(index: int, image: Fits) -> Fits:
                return image.save(target / self._names[index])
            sink = save
        elif self._images and not temp.fits_in_memory(self.estimate_bytes()):
            session = temp.session()
            batch = session.start_batch(method, self.labels())

            def spill(index: int, image: Fits) -> Fits:
                return session.spill(batch, index, self._names[index], image)
            sink = spill
        return FitsArray(self._each(method, *args, sink=sink, **kwargs), self.progress, self._names)

    def estimate_bytes(self) -> int:
        """Return about how many bytes this array's images take as results (float32 or wider).

        Pixels are not read: images not yet loaded are measured from their file's header.
        """
        return sum(image._pixel_count() * max(image._bytes_per_pixel(), 4) for image in self._images)

    def _table_of(self, method: str, *args: Any, **kwargs: Any) -> QTable:
        """Return the tables ``method`` gives for each image, stacked, with ``image`` first."""
        tables = []
        for image, table in zip(self._images, self._each(method, *args, **kwargs), strict=True):
            if "image" not in table.colnames:
                table.add_column([image.label] * len(table), name="image", index=0)
            tables.append(table)
        return _stack(tables)

    # ----- reading ------------------------------------------------------

    def data(self) -> list[npt.NDArray[Any]]:
        """Return each image's pixels (read-only arrays)."""
        return self._each("data")

    def ccd(self) -> list[Any]:
        """Return a copy of each image as ``CCDData``."""
        return self._each("ccd")

    def pure_header(self) -> list[Any]:
        """Return each image's header (``astropy.io.fits.Header``)."""
        return self._each("pure_header")

    def header(self) -> QTable:
        """Return the headers as one ``QTable``: ``image``, then a column per keyword (missing ones masked)."""
        return self._table_of("header")

    def history(self, myraf_only: bool = True) -> QTable:
        """Return the history as a ``QTable`` of ``image`` and ``history``, one row per entry."""
        rows = [(image.label, entry) for image, entries in zip(self._images, self._each("history", myraf_only))
                for entry in entries]
        return QTable(rows=rows, names=("image", "history"), dtype=(str, str))

    def value(self, x: npt.ArrayLike, y: npt.ArrayLike) -> QTable:
        """Return the pixel values at column ``x``, row ``y`` (0-based) as a ``QTable`` of ``image, x, y, value``.

        ``x`` and ``y`` are one position or lists of them; there is one row per
        image and position, in the images' order.
        """
        xs, ys = np.broadcast_arrays(np.atleast_1d(x), np.atleast_1d(y))
        values = self._each("value", xs, ys)
        count = xs.size
        return QTable({
            "image": [label for label in self.labels() for _ in range(count)],
            "x": np.tile(xs.ravel(), len(self)),
            "y": np.tile(ys.ravel(), len(self)),
            "value": np.concatenate([np.ravel(value) for value in values]) if values else np.array([]),
        })

    def imstat(self) -> QTable:
        """Return IRAF ``imstatistics``-style statistics, one row per image."""
        return self._table_of("imstat")

    def hselect(self, keys: str | Sequence[str]) -> QTable:
        """Return a ``QTable`` of ``image`` and the values of the header keywords ``keys`` (missing ones masked)."""
        return _header.hselect(self.pure_header(), self.labels(), keys)

    def group_by(self, keys: str | Sequence[str]) -> QTable:
        """Return :meth:`hselect`'s table grouped by the values of ``keys``.

        The table's ``groups`` (astropy) hold one group per distinct set of
        values, numbered in ``group`` by first appearance; ``array[list(group["image"])]``
        gives a group's images, e.g. to combine flats per filter.
        """
        return _header.group_by(self.pure_header(), self.labels(), keys)

    # ----- writing ------------------------------------------------------

    def save(self, directory: str | Path, overwrite: bool = False,
             dtype: npt.DTypeLike | None = None) -> FitsArray:
        """Write every image into ``directory`` and return a ``FitsArray`` of the written files.

        Each image keeps the name of the file it came from, through every
        operation; an image that never had a file is ``memory_N.fits``. Two
        images with the same name are refused. See ``Fits.save`` for ``dtype``.
        """
        Checker.unique("output file names", self._names)
        folder = Path(directory)
        folder.mkdir(parents=True, exist_ok=True)
        saved = [image.save(folder / name, overwrite=overwrite, dtype=dtype)
                 for image, name in zip(self._images, self._names, strict=True)]
        return FitsArray(saved, self.progress)

    # ----- header and arithmetic ----------------------------------------

    def hedit(self, keys: str | Sequence[str], values: Any = None, comments: str | Sequence[str] | None = None,
              delete: bool = False, value_is_key: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return the images with header keywords set or removed (see ``Fits.hedit``)."""
        return self._images_of("hedit", save_to, keys, values, comments, delete, value_is_key)

    def imarith(self, other: Any, operator: str, reverse: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return ``image <operator> other`` for every image.

        ``other`` is a number, an array, a ``Fits``, or a ``FitsArray`` of the
        same length (images paired one to one).
        """
        if isinstance(other, FitsArray):
            return self._images_of("imarith", save_to, operator=operator, reverse=reverse,
                                   each={"other": other._images})
        return self._images_of("imarith", save_to, other, operator, reverse)

    def __add__(self, other: Any) -> FitsArray:
        return self.imarith(other, "+")

    def __radd__(self, other: Any) -> FitsArray:
        return self.imarith(other, "+", reverse=True)

    def __sub__(self, other: Any) -> FitsArray:
        return self.imarith(other, "-")

    def __rsub__(self, other: Any) -> FitsArray:
        return self.imarith(other, "-", reverse=True)

    def __mul__(self, other: Any) -> FitsArray:
        return self.imarith(other, "*")

    def __rmul__(self, other: Any) -> FitsArray:
        return self.imarith(other, "*", reverse=True)

    def __truediv__(self, other: Any) -> FitsArray:
        return self.imarith(other, "/")

    def __rtruediv__(self, other: Any) -> FitsArray:
        return self.imarith(other, "/", reverse=True)

    def __pow__(self, other: Any) -> FitsArray:
        return self.imarith(other, "**")

    # ----- geometry -----------------------------------------------------

    def crop(self, x: int, y: int, width: int, height: int, save_to: str | Path | None = None) -> FitsArray:
        """Return every image cropped (see ``Fits.crop``)."""
        return self._images_of("crop", save_to, x, y, width, height)

    def bin(self, factor: int | tuple[int, int], method: str = "average",
            save_to: str | Path | None = None) -> FitsArray:
        """Return every image binned (see ``Fits.bin``)."""
        return self._images_of("bin", save_to, factor, method)

    def shift(self, x_shift: float, y_shift: float, interpolant: str = "linear", boundary: str = "nearest",
              constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image shifted by the same amount (see ``Fits.shift``)."""
        return self._images_of("shift", save_to, x_shift, y_shift, interpolant, boundary, constant, match_iraf)

    def rotate(self, angle: float, interpolant: str = "linear", boundary: str = "nearest",
               constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image turned ``angle`` degrees counter-clockwise about its centre (see ``Fits.rotate``)."""
        return self._images_of("rotate", save_to, angle, interpolant, boundary, constant, match_iraf)

    def align(self, reference: Fits, method: str = "stars", interpolant: str = "linear", boundary: str = "nearest",
              constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image resampled onto ``reference``'s pixel grid (see ``Fits.align``)."""
        return self._images_of("align", save_to, reference, method, interpolant, boundary, constant, match_iraf)

    # ----- calibration --------------------------------------------------

    def zero_correction(self, zero: Fits, force: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image minus the master zero (see ``Fits.zero_correction``)."""
        return self._images_of("zero_correction", save_to, zero, force)

    def dark_correction(self, dark: Fits, exposure: str | None = "auto", force: bool = False,
                        save_to: str | Path | None = None) -> FitsArray:
        """Return every image minus the scaled master dark (see ``Fits.dark_correction``)."""
        return self._images_of("dark_correction", save_to, dark, exposure, force)

    def flat_correction(self, flat: Fits, force: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image divided by the normalised master flat (see ``Fits.flat_correction``)."""
        return self._images_of("flat_correction", save_to, flat, force)

    def ccdproc(self, zero: Fits | None = None, dark: Fits | None = None, flat: Fits | None = None,
                exposure: str | None = "auto", force: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image with zero, dark and flat corrections applied (see ``Fits.ccdproc``)."""
        return self._images_of("ccdproc", save_to, zero, dark, flat, exposure, force)

    def cosmic_clean(
        self, sigclip: float = 4.5, sigfrac: float = 0.3, objlim: float = 5.0, gain: float = 1.0,
        readnoise: float = 6.5, satlevel: float = 65535.0, niter: int = 4,
        sepmed: bool = True, cleantype: str = "meanmask", fsmode: str = "median", psfmodel: str = "gauss",
        psffwhm: float = 2.5, psfsize: int = 7, psfk: npt.ArrayLike | None = None, psfbeta: float = 4.765,
        gain_apply: bool = True,
        save_to: str | Path | None = None,
    ) -> FitsArray:
        """Return every image with cosmic rays removed (see ``Fits.cosmic_clean``)."""
        return self._images_of(
            "cosmic_clean", save_to, sigclip=sigclip, sigfrac=sigfrac, objlim=objlim, gain=gain,
            readnoise=readnoise, satlevel=satlevel, niter=niter, sepmed=sepmed, cleantype=cleantype, fsmode=fsmode,
            psfmodel=psfmodel, psffwhm=psffwhm, psfsize=psfsize, psfk=psfk, psfbeta=psfbeta, gain_apply=gain_apply,
        )

    def combine(self, method: str = "average", reject: str = "none", scale: str = "none", nlow: int = 1,
                nhigh: int = 1, nkeep: int = 1, lsigma: float = 3.0, hsigma: float = 3.0, blank: float = 0.0,
                exposure: str = "EXPTIME") -> Fits:
        """Return the images combined pixel by pixel into one, as IRAF ``combine`` (see ``_calibration.combine``)."""
        return self._combine("combine", {
            "method": method, "reject": reject, "scale": scale, "nlow": nlow, "nhigh": nhigh, "nkeep": nkeep,
            "lsigma": lsigma, "hsigma": hsigma, "blank": blank, "exposure": exposure,
        })

    def zero_combine(self, **options: Any) -> Fits:
        """Return the master zero, as IRAF ``zerocombine``: average, minmax rejection of the highest value.

        ``options`` override the preset (any :meth:`combine` parameter).
        """
        return self._combine("zero_combine", self._preset("zero", options))

    def dark_combine(self, **options: Any) -> Fits:
        """Return the master dark, as IRAF ``darkcombine``: average, minmax rejection of the highest value,
        scaled by exposure.

        ``options`` override the preset (any :meth:`combine` parameter).
        """
        return self._combine("dark_combine", self._preset("dark", options))

    def flat_combine(self, **options: Any) -> Fits:
        """Return the master flat, as IRAF ``flatcombine``: average, avsigclip rejection, scaled by the mode,
        ``blank`` 1.

        ``options`` override the preset (any :meth:`combine` parameter).
        """
        return self._combine("flat_combine", self._preset("flat", options))

    @staticmethod
    def _preset(kind: str, options: dict[str, Any]) -> dict[str, Any]:
        defaults = {"method": "average", "reject": "none", "scale": "none", "nlow": 1, "nhigh": 1, "nkeep": 1,
                    "lsigma": 3.0, "hsigma": 3.0, "blank": 0.0, "exposure": "EXPTIME"}
        unknown = sorted(set(options) - set(defaults))
        if unknown:
            raise TypeError(f"unknown combine option(s): {', '.join(unknown)}")
        return {**defaults, **_calibration.PRESETS[kind], **options}

    def _combine(self, name: str, params: dict[str, Any]) -> Fits:
        if not self._images:
            raise ValueError("nothing to combine")
        ccds = self._each("_loaded", desc=name)
        result = _calibration.combine(ccds, **params)
        return self._images[0]._derived(result, name, {"images": self.labels(), **params})

    # ----- detection and photometry -------------------------------------

    def background(self, box_size: int = 64, filter_size: int = 3) -> list[Any]:
        """Return each image's 2-D background (photutils ``Background2D``)."""
        return self._each("background", box_size, filter_size)

    def extract(self, threshold: float = 1.5, n_pixels: int = 5, deblend: bool = True, n_levels: int = 32,
                contrast: float = 0.005, box_size: int = 64, filter_size: int = 3) -> QTable:
        """Return the sources of every image in one table (see ``Fits.extract``)."""
        return self._table_of("extract", threshold, n_pixels, deblend, n_levels, contrast, box_size, filter_size)

    def daofind(self, fwhm: float = 2.5, threshold: float = 4.0, sigma: float | None = None, ratio: float = 1.0,
                theta: float = 0.0, sigma_radius: float = 1.5, sharpness: tuple[float, float] = (0.2, 1.0),
                roundness: tuple[float, float] = (-1.0, 1.0), exclude_border: bool = False) -> QTable:
        """Return the DAOFIND stars of every image in one table (see ``Fits.daofind``)."""
        return self._table_of("daofind", fwhm, threshold, sigma, ratio, theta, sigma_radius, sharpness, roundness,
                              exclude_border)

    def photometry(
        self, xs: Any, ys: npt.ArrayLike | None = None, apertures: float | Sequence[float] = 3.0, annulus: float = 10.0,
        dannulus: float = 10.0, zmag: float = 25.0, itime: float | str = 1.0, epadu: float | str = 1.0,
        readnoise: float = 0.0, calgorithm: str = "none", cbox: float = 5.0, salgorithm: str = "mode",
        headers: Sequence[str] | None = None, fwhm_gauss: bool = False,
    ) -> QTable:
        """Return the photometry of the same positions on every image, one table (see ``Fits.photometry``).

        ``order`` is the image's position in this array, from 1. Sky positions
        are placed on each image with its own WCS.
        """
        tables = self._each(
            "photometry", xs, ys, apertures=apertures, annulus=annulus, dannulus=dannulus, zmag=zmag, itime=itime,
            epadu=epadu, readnoise=readnoise, calgorithm=calgorithm, cbox=cbox, salgorithm=salgorithm,
            headers=headers, fwhm_gauss=fwhm_gauss,
        )
        for order, table in enumerate(tables, start=1):
            table["order"] = order
        return _stack(tables)

    # ----- astrometry ---------------------------------------------------

    def pixels_to_skys(self, xs: Any, ys: npt.ArrayLike | None = None) -> QTable:
        """Return ``image, x, y, sky`` for the same pixel positions on every image."""
        return self._table_of("pixels_to_skys", xs, ys)

    def skys_to_pixels(self, skys: Any = None, ra: Any = None, dec: Any = None) -> QTable:
        """Return ``image, x, y, sky`` for the same sky positions on every image."""
        return self._table_of("skys_to_pixels", skys, ra, dec)

    def map_to_sky(self) -> QTable:
        """Return the Simbad objects inside every image (needs a network)."""
        return self._table_of("map_to_sky")

    def solve_field(self, api_key: str | None = None, timeout: int = 120,
                    force_image_upload: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image with a WCS from astrometry.net (see ``Fits.solve_field``)."""
        return self._images_of("solve_field", save_to, api_key, timeout, force_image_upload)

    # ----- display ------------------------------------------------------

    def show(self, scale: bool = True, sources: Any = None, output: str | Path | None = None,
             interval: int = 200) -> Path | None:
        """Play the images one after another, or write them as a GIF to ``output`` and return the path.

        Display limits come from the first image. ``sources`` (as for
        ``Fits.show``) is circled on every image; sky positions are placed with
        each image's WCS. ``interval`` is the time per image in milliseconds.
        """
        positions = None if sources is None else [image._pixels(sources) for image in self._images]
        return _plotting.animate(self.data(), titles=self.labels(), scale=scale, interval=interval, output=output,
                                 positions=positions)

    def coordinate_picker(self, scale: bool = True) -> QTable:
        """Show each image in turn and return the points clicked, as a table of ``image, x, y``."""
        return self._table_of("coordinate_picker", scale)

    # ----- timing -------------------------------------------------------

    def shift_time(self, amount: Any, unit: str | None = None, key: str = "DATE-OBS",
                   output_key: str = _timing.KEYS["time"], save_to: str | Path | None = None) -> FitsArray:
        """Return every image with its time moved (see ``Fits.shift_time``)."""
        return self._images_of("shift_time", save_to, amount, unit, key, output_key)

    def timing(self, target: Any = None, location: Any = None, time: str = "mid",
               exposure: float | str | None = "EXPTIME", west_longitude: bool = False,
               airmass: str = "effective", scale: float | None = _timing.IRAF_SCALE) -> list[_timing.Timing]:
        """Return JD, HJD, BJD, airmass and altitude of every image (see ``Fits.timing``)."""
        return self._each("timing", target, location, time, exposure, west_longitude, airmass, scale)

    def set_timing(self, target: Any = None, location: Any = None, time: str = "mid",
                   exposure: float | str | None = "EXPTIME", west_longitude: bool = False,
                   airmass: str = "effective", scale: float | None = _timing.IRAF_SCALE,
                   iraf_keys: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image with JD, HJD, BJD and airmass in its header (see ``Fits.set_timing``)."""
        return self._images_of("set_timing", save_to, target, location, time, exposure, west_longitude, airmass, scale,
                               iraf_keys)


def _stack(tables: Sequence[QTable]) -> QTable:
    """Return ``tables`` stacked into one (columns missing from some tables are masked)."""
    if not tables:
        return QTable()
    if len(tables) == 1:
        return tables[0]
    return vstack(list(tables), join_type="outer", metadata_conflicts="silent")
