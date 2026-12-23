"""``FitsArray``: many images, with the same methods as ``Fits`` applied to each.

Every per-image method goes through one helper, :meth:`FitsArray._each`, which
calls the ``Fits`` method of that name on every image (with optional progress
reporting and a cancel event). Results are gathered by kind: images become a new
``FitsArray``, tables are stacked into one ``QTable`` with ``image`` first, and
anything else is a list with one item per image. Operations never change a
``FitsArray`` in place; only :meth:`FitsArray.merge` does.
"""

from __future__ import annotations

import glob
import logging
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any, overload

import numpy as np
import numpy.typing as npt
from astropy.table import QTable, vstack

from myraflib import (
    _astrometry, _calibration, _geometry, _header, _photometry, _plotting, _readers, _timing, _worker, temp,
)
from myraflib.errors import (
    Cancelled, FileFormatError, HeaderKeyError, OverCorrectionError, OverwriteError, ShapeMismatchError,
)
from myraflib.fits import Fits
from myraflib.protocol import CancelEvent, Progress
from myraflib.utils import Checker

logger = logging.getLogger(__name__)


def _stem(path: Path) -> str:
    """Return a file's name without its extensions (``a.fits.gz`` gives ``a``, ``m.mp4`` gives ``m``)."""
    name = path.name
    for suffix in (".gz", ".bz2", ".fz"):
        name = name.removesuffix(suffix)
    return name.rsplit(".", 1)[0] if "." in name else name


def _frame_name(stem: str, index: int) -> str:
    return f"{stem}_{index:05d}.fits"


def frame_names(path: str | Path, count: int) -> list[str]:
    """Return the file names of the first ``count`` frames or planes of ``path``: ``<name>_00000.fits``, ..."""
    return [_frame_name(_stem(Path(path)), index) for index in range(count)]


def picture_names(paths: Sequence[str | Path]) -> list[str]:
    """Return the file names of the FITS images made from pictures: ``<name>.fits``."""
    return [f"{_stem(Path(path))}.fits" for path in paths]


def _file_name(image: Fits) -> str:
    """Return the name an image is saved under: its file's name, or ``memory_N.fits``."""
    return image.path.name if image.path is not None else f"{image.label}.fits"


class FitsArray:
    """Many astronomical images, handled together.

    Create it with :meth:`from_paths` or :meth:`from_pattern`, or from a list
    of ``Fits``. ``progress=True`` shows a progress bar for each operation;
    a :class:`~myraflib.protocol.Progress` object receives the progress
    instead (the GUI's). ``workers`` is how many worker processes a batch may
    use (``None``: the ``workers`` setting, by default half the CPUs; ``1``:
    this process only). ``cancel`` (such as ``threading.Event``) stops a batch
    when set, as Ctrl+C does: the finished frames are kept, and
    :class:`~myraflib.errors.Cancelled` is raised.
    """

    def __init__(self, images: Sequence[Fits], progress: bool | Progress = False,
                 names: Sequence[str] | None = None, workers: int | None = None,
                 cancel: CancelEvent | None = None) -> None:
        self._images = list(images)
        for image in self._images:
            if not isinstance(image, Fits):
                raise TypeError(f"a FitsArray holds Fits images, got {type(image).__name__}")
        self._names = list(names) if names is not None else [_file_name(image) for image in self._images]
        Checker.length("names", self._names, len(self._images))
        self.progress = progress
        self.workers = workers
        self.cancel = cancel

    def _new(self, images: Sequence[Fits], names: Sequence[str] | None = None) -> FitsArray:
        """Return a ``FitsArray`` of ``images`` with this one's settings."""
        return FitsArray(images, self.progress, names, self.workers, self.cancel)

    # ----- constructors -------------------------------------------------

    @classmethod
    def from_paths(cls, paths: Sequence[str | Path], hdu: int | str | None = None,
                   progress: bool | Progress = False, workers: int | None = None,
                   cancel: CancelEvent | None = None) -> FitsArray:
        """Return the images in ``paths`` (each read when first needed)."""
        return cls([Fits.from_path(path, hdu=hdu) for path in paths], progress=progress, workers=workers,
                   cancel=cancel)

    @classmethod
    def restore(cls, session: str, batch: int | None = None, progress: bool | Progress = False,
                workers: int | None = None, cancel: CancelEvent | None = None, save_to: str | Path | None = None,
                overwrite: bool = False) -> FitsArray:
        """Return the finished frames of a leftover temporary ``session`` (a name from ``temp.analyze()``).

        Only frames that finished are reopened; unfinished ones are not rerun.
        The last batch is used unless ``batch`` says otherwise
        (``temp.batches`` lists them). With ``save_to`` (a folder) the frames
        are written there. Without it they stay in the session folder: save
        them (``save(directory)``) before ``temp.clean`` deletes it.
        """
        files = temp.finished_frames(session, batch)
        if not files:
            raise ValueError(f"session {session!r} has no finished frames in "
                             + ("its last batch" if batch is None else f"batch {batch}"))
        names = [temp.output_name(file) for file in files]
        if save_to is not None:
            return cls._read_images((Fits.from_path(file) for file in files), names, 0, "restore", progress, workers,
                                    cancel, save_to, overwrite)
        return cls([Fits.from_path(file) for file in files], progress=progress, names=names, workers=workers,
                   cancel=cancel)

    @classmethod
    def from_images(cls, paths: Sequence[str | Path], progress: bool | Progress = False, workers: int | None = None,
                    cancel: CancelEvent | None = None, save_to: str | Path | None = None,
                    overwrite: bool = False) -> FitsArray:
        """Return one grey image per picture (PNG, JPEG, TIFF...; see ``Fits.from_image``).

        They are named ``<picture name>.fits`` for :meth:`save`. With
        ``save_to`` (a folder) each is written there as soon as it is read;
        without it they spill to temporary files over the memory budget.
        """
        files = [Path(path) for path in paths]
        if not files:
            raise ValueError("give at least one picture")
        estimate = 0
        if save_to is None:  # guessed from the first picture
            first = Fits.from_image(files[0])
            estimate = first._pixel_count() * first._bytes_per_pixel() * len(files)
        return cls._read_images((Fits.from_image(file) for file in files), picture_names(files), estimate,
                                "from_images", progress, workers, cancel, save_to, overwrite)

    @classmethod
    def from_video(cls, path: str | Path, start_time: Any = None, progress: bool | Progress = False,
                   workers: int | None = None, cancel: CancelEvent | None = None,
                   save_to: str | Path | None = None, overwrite: bool = False) -> FitsArray:
        """Return one grey image per frame of a video (read with OpenCV), with generated headers.

        Each frame gets ``DATE-OBS`` (and ``EXPTIME`` = 1 / frame rate when the
        rate is known). Frame N is at start + N / frame rate, or start + N days
        without a frame rate. The start is ``start_time`` (a ``Time``, an ISO
        date or a JD) if given, else the creation date stored in the file
        (MP4/QuickTime), else the file's modification time. Frames are named
        ``<video name>_00000.fits``, ... for :meth:`save`. With ``save_to`` (a
        folder) each is written there as soon as it is read; without it they
        spill to temporary files over the memory budget.
        """
        file = Path(path)
        count, fps, width, height = _readers.video_info(file)
        start = _readers.parse_start(start_time)
        if start is None:
            start, source = _readers.video_start(file)
            logger.info("%s: frame times start at %s (%s)", file.name, _readers.date_obs(start), source)
        if fps is None:
            logger.warning("%s states no frame rate: frames are one day apart", file.name)
        frames = ((frame, _readers.video_header(file, index, start, fps, start_time))
                  for index, frame in enumerate(_readers.video_frames(file)))
        return cls._from_planes(frames, _stem(file), count, count * width * height, "from_video", progress, workers,
                                cancel, save_to, overwrite)

    @classmethod
    def from_cube(cls, path: str | Path, hdu: int | str | None = None, progress: bool | Progress = False,
                  workers: int | None = None, cancel: CancelEvent | None = None,
                  save_to: str | Path | None = None, overwrite: bool = False) -> FitsArray:
        """Return one image per plane of a FITS cube (the first 3-D image, or ``hdu``).

        Each plane keeps the cube's header without its third axis, and a
        history entry naming the plane. Planes are named ``<cube name>_00000.fits``,
        ... for :meth:`save`. With ``save_to`` (a folder) each is written there
        as soon as it is read; without it they spill to temporary files over
        the memory budget.
        """
        file = Path(path)
        planes, pixels, size = _readers.cube_info(file, hdu) if file.is_file() else (0, 0, 0)
        return cls._from_planes(_readers.cube_planes(file, hdu), _stem(file), planes, planes * pixels * size,
                                "from_cube", progress, workers, cancel, save_to, overwrite)

    @classmethod
    def _from_planes(cls, planes: Iterator[tuple[npt.NDArray[Any], Any]], stem: str, count: int, estimate: int,
                     operation: str, progress: bool | Progress, workers: int | None,
                     cancel: CancelEvent | None, save_to: str | Path | None = None,
                     overwrite: bool = False) -> FitsArray:
        """Return a ``FitsArray`` of ``(pixels, header)`` items, about ``count`` of them (see :meth:`_read_images`)."""
        names = [_frame_name(stem, index) for index in range(count)]
        return cls._read_images((Fits.from_data_header(pixels, header) for pixels, header in planes), names, estimate,
                                operation, progress, workers, cancel, save_to, overwrite, stem)

    @classmethod
    def _read_images(cls, read: Iterator[Fits], names: list[str], estimate: int, operation: str,
                     progress: bool | Progress, workers: int | None, cancel: CancelEvent | None,
                     save_to: str | Path | None, overwrite: bool, stem: str = "") -> FitsArray:
        """Return a ``FitsArray`` of the images ``read`` gives, each written as it comes.

        They go to the folder ``save_to``, where files with the same names are
        refused before anything is read unless ``overwrite``; without it, to
        temporary files when ``estimate`` (bytes) is over the memory budget,
        else they stay in memory. Images after the last of ``names`` are
        named after ``stem``.
        """
        output = None
        if save_to is not None:
            Checker.unique("output file names", names)
            folder = Path(save_to)
            taken = next((folder / name for name in names if (folder / name).exists()), None)
            if taken is not None and not overwrite:
                raise OverwriteError(f"{taken} exists; pass overwrite=True to replace it")
            folder.mkdir(parents=True, exist_ok=True)
            output = _Output(names, directory=folder, overwrite=overwrite)
        elif not temp.fits_in_memory(estimate):
            session = temp.session()
            output = _Output(names, session=session, batch=session.start_batch(operation, names))
        images = []
        bar = _worker.open_progress(progress, operation, [len(names)])
        try:
            for index, image in enumerate(read):
                _worker.check_cancel(cancel)
                if index >= len(names):
                    names.append(_frame_name(stem, index))
                    if output is not None:
                        output.names.append(names[-1])
                images.append(output.keep(index, image) if output is not None else image)
                if bar is not None:
                    bar.advance(0)
        except (KeyboardInterrupt, Cancelled):
            if output is not None:
                output.cancelled()
            raise
        finally:
            if bar is not None:
                bar.close()
        if not images:
            raise FileFormatError(f"{stem}: no frames could be read")  # pictures raise their own errors
        return cls(images, progress=progress, names=names[:len(images)], workers=workers, cancel=cancel)

    @classmethod
    def from_pattern(cls, pattern: str | Path, hdu: int | str | None = None, progress: bool | Progress = False,
                     workers: int | None = None, cancel: CancelEvent | None = None) -> FitsArray:
        """Return the images whose paths match ``pattern`` (``*``, ``?``, ``[...]``, ``**``), sorted by path."""
        paths = sorted(Path(path) for path in glob.glob(str(Path(pattern).expanduser()), recursive=True)
                       if Path(path).is_file())
        if not paths:
            raise FileNotFoundError(f"no file matches {str(pattern)!r}")
        return cls.from_paths(paths, hdu=hdu, progress=progress, workers=workers, cancel=cancel)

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
        return self._new([self._images[i] for i in positions], [self._names[i] for i in positions])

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
        return self._new([*self._images, image], [*self._names, _file_name(image)])

    # ----- applying a method to every image -----------------------------

    def _each(self, method: str, *args: Any, desc: str | None = None,
              each: dict[str, Sequence[Any]] | None = None, output: _Output | None = None,
              parallel: bool = False, **kwargs: Any) -> list[Any]:
        """Return ``image.<method>(*args, **kwargs)`` for every image, in order.

        - ``each``: keyword arguments with one value per image (e.g. the other
          image when two ``FitsArray``s are combined one to one).
        - ``output``: where image results are written as soon as they are made
          (``save_to`` or temporary files), so they need not all be in memory.
        - ``parallel``: spread the images over worker processes (see
          ``_worker``) when there are at least two and :attr:`workers` allows.

        In this process, an image read from its file for this call is dropped
        from memory afterwards, so a batch over many files stays flat.
        """
        per_image = each or {}
        for name, values in per_image.items():
            Checker.length(name, values, len(self))
        extras = [{name: values[index] for name, values in per_image.items()} for index in range(len(self))]
        workers = min(_worker.worker_count(self.workers), len(self)) if parallel and len(self) > 1 else 1
        if workers > 1:
            return self._in_workers(method, args, kwargs, extras, output, workers, desc)
        results = []
        bar = _worker.open_progress(self.progress, desc or method, [len(self)])
        try:
            for index, image in enumerate(self._images):
                _worker.check_cancel(self.cancel)
                was_loaded = image._is_loaded()
                result = getattr(image, method)(*args, **kwargs, **extras[index])
                if not was_loaded:
                    image._unload()
                results.append(output.keep(index, result) if output is not None else result)
                if bar is not None:
                    bar.advance(0)
        except (KeyboardInterrupt, Cancelled):
            if output is not None:
                output.cancelled()
            raise
        finally:
            if bar is not None:
                bar.close()
        return results

    def _in_workers(self, method: str, args: Sequence[Any], kwargs: dict[str, Any], extras: list[dict[str, Any]],
                    output: _Output | None, workers: int, desc: str | None) -> list[Any]:
        """Run ``method`` on every image in ``workers`` worker processes (see :meth:`_each`)."""
        def answer(kind: str, index: int, payload: Any) -> Any:
            if kind == "self":  # changed in place in the worker: take over its file state or pixels
                image = self._images[index]
                image._path, image._hdu, image._ccd = payload._path, payload._hdu, payload._ccd
                return image
            if kind == "path":
                assert output is not None
                return output.adopt(index, Path(payload))
            if kind == "ccd":
                return Fits(ccd=payload)  # labelled here, so memory_N labels never clash
            return payload

        targets = [output.target(index) if output is not None else None for index in range(len(self))]
        return _worker.run(method, self._images, args, kwargs, extras, targets, workers, answer,
                           progress=self.progress, on_cancel=output.cancelled if output is not None else None,
                           desc=desc, cancel=self.cancel)

    def _in_process(self, method: str, reason: str) -> None:
        """Log at INFO that ``method`` runs in this process although workers are allowed, and why."""
        if len(self) > 1 and _worker.worker_count(self.workers) > 1:
            logger.info("%s runs in this process, without workers: %s", method, reason)

    def _images_of(self, method: str, save_to: str | Path | None, *args: Any, **kwargs: Any) -> FitsArray:
        """Run the image operation ``method`` on every image: in place without ``save_to``, else as copies.

        Without ``save_to`` every image changes in place (``Fits.<method>``;
        in workers too) and this ``FitsArray`` is returned; the same file or
        image twice is refused. With ``save_to`` the copies (``Fits._<method>``)
        are written there and returned as a new ``FitsArray``.
        """
        if save_to is not None:
            return self._copies_of(f"_{method}", save_to, *args, **kwargs)
        Checker.unique("images changed in place", [image.path or id(image) for image in self._images])
        self._each(method, *args, parallel=True, **kwargs)
        return self

    @staticmethod
    def _identity(image: Fits) -> Path | int:
        """Return what two ``Fits`` of the same image share: the file, however its path is written, or the object."""
        return id(image) if image.path is None else image.path.resolve()

    def _unchanged(self, other: Fits, save_to: str | Path | None) -> Fits:
        """Return ``other`` for a batch to use, or a copy taken now when it is one of the images changed in place."""
        if save_to is not None or self._identity(other) not in map(self._identity, self._images):
            return other
        snapshot = Fits(ccd=other.ccd())
        snapshot._label = other.label  # the history names the image, not the copy
        return snapshot

    def _copies_of(self, method: str, save_to: str | Path | None, *args: Any, overwrite: bool = False,
                   **kwargs: Any) -> FitsArray:
        """Return the new images ``method`` makes from each image, keeping each one's output name.

        With ``save_to`` each result is written there under its output name
        (replacing a file there only with ``overwrite``).
        Otherwise results stay in memory if they fit the memory budget, and
        spill to temporary files if they do not.
        """
        output = None
        if save_to is not None:
            Checker.unique("output file names", self._names)
            target = Path(save_to)
            target.mkdir(parents=True, exist_ok=True)
            output = _Output(self._names, directory=target, overwrite=overwrite)
        elif self._images and not temp.fits_in_memory(self._batch_bytes()):
            session = temp.session()
            output = _Output(self._names, session=session,
                             batch=session.start_batch(method.lstrip("_"), self.labels()))
        return self._new(self._each(method, *args, output=output, parallel=True, **kwargs), self._names)

    def _batch_bytes(self) -> int:
        """Return :meth:`estimate_bytes`, plus the images that exist only in memory when workers will copy them."""
        estimate = self.estimate_bytes()
        if len(self) > 1 and _worker.worker_count(self.workers) > 1:
            estimate += sum(image._pixel_count() * image._bytes_per_pixel() for image in self._images
                            if image.path is None)
        return estimate

    def estimate_bytes(self) -> int:
        """Return about how many bytes this array's images take as results (float32 or wider).

        Pixels are not read: images not yet loaded are measured from their file's header.
        """
        return sum(image._pixel_count() * max(image._bytes_per_pixel(), 4) for image in self._images)

    def _table_of(self, method: str, *args: Any, parallel: bool = True, **kwargs: Any) -> QTable:
        """Return the tables ``method`` gives for each image, stacked, with ``image`` first."""
        tables = []
        for image, table in zip(self._images, self._each(method, *args, parallel=parallel, **kwargs), strict=True):
            if "image" not in table.colnames:
                labels = np.array([image.label] * len(table), dtype=str)  # text also when there are no rows
                table.add_column(labels, name="image", index=0)
            tables.append(table)
        return _stack(tables)

    # ----- reading ------------------------------------------------------

    def data(self) -> list[npt.NDArray[Any]]:
        """Return each image's pixels (read-only arrays)."""
        self._in_process("data", "it hands back the pixels themselves")
        return self._each("data")

    def ccd(self) -> list[Any]:
        """Return a copy of each image as ``CCDData``."""
        self._in_process("ccd", "it hands back the images themselves")
        return self._each("ccd")

    def pure_header(self) -> list[Any]:
        """Return each image's header (``astropy.io.fits.Header``)."""
        return self._each("pure_header", parallel=True)

    def header(self) -> QTable:
        """Return every image's header as one ``QTable`` of ``image, key, value, comment``, one row per card."""
        return self._table_of("header")

    def history(self, myraf_only: bool = True) -> QTable:
        """Return the history as a ``QTable`` of ``image`` and ``history``, one row per entry."""
        histories = self._each("history", myraf_only, parallel=True)
        rows = [(image.label, entry) for image, entries in zip(self._images, histories) for entry in entries]
        return QTable(rows=rows, names=("image", "history"), dtype=(str, str))

    def value(self, x: npt.ArrayLike, y: npt.ArrayLike) -> QTable:
        """Return the pixel values at column ``x``, row ``y`` (0-based) as a ``QTable`` of ``image, x, y, value``.

        ``x`` and ``y`` are one position or lists of them; there is one row per
        image and position, in the images' order.
        """
        xs, ys = np.broadcast_arrays(np.atleast_1d(x), np.atleast_1d(y))
        self._in_process("value", "it reads a few pixels, so workers would cost more than they save")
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
        """Return the header keywords ``keys`` of every image as one ``QTable`` of ``image, key, value, comment``.

        One row per image and keyword; a keyword an image lacks keeps its row
        with ``value`` and ``comment`` masked (see ``Fits.hselect``).
        """
        return self._table_of("hselect", keys)

    def group_by(self, keys: str | Sequence[str]) -> dict[tuple[Any, ...], FitsArray]:
        """Return the images grouped by the values of ``keys``: ``{values: FitsArray}``.

        ``values`` is the tuple of values the group's images share, in key
        order (``None`` for a missing keyword); groups keep the order they
        first appear in, and images their order in this array. E.g. combine
        flats per filter: ``for (band,), flats in array.group_by("FILTER").items(): ...``.
        """
        count = 1 if isinstance(keys, str) else len(keys)
        return {values: self._subset(positions)
                for values, positions in _header.group_by(self.hselect(keys), count).items()}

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
        return self._new(saved)

    # ----- header and arithmetic ----------------------------------------

    def hedit(self, keys: str | Sequence[str], values: Any = None, comments: str | Sequence[str] | None = None,
              delete: bool = False, value_is_key: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Set or remove header keywords of every image (see ``Fits.hedit``).

        Without ``save_to`` every image is edited in place (its file's header,
        or the image itself if it has no file) and this ``FitsArray`` is
        returned. With ``save_to`` edited copies are written to that folder and
        returned as a new ``FitsArray``; these images are unchanged.
        """
        if save_to is None:
            self._in_process("hedit", "without save_to the edits must reach these images")
            self._each("hedit", keys, values, comments, delete, value_is_key)
            return self
        return self._copies_of("_hedit", save_to, keys, values, comments, delete, value_is_key)

    def imarith(self, other: Any, operator: str, reverse: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return ``image <operator> other`` for every image.

        ``other`` is a number, an array, a ``Fits``, or a ``FitsArray`` of the
        same length (images paired one to one). A ``Fits`` that is one of these
        images is used as it was before the batch. A ``FitsArray`` holding one
        of them at another position is refused in place, as it would be read
        before or after it changed.
        """
        if isinstance(other, FitsArray):
            mine = [self._identity(image) for image in self._images]
            theirs = [self._identity(image) for image in other._images]
            if save_to is None and any(image in mine and mine.index(image) != row for row, image in enumerate(theirs)):
                raise ValueError("an image cannot be changed in place and be the other image of another one: "
                                 "write copies with save_to")
            return self._images_of("imarith", save_to, operator=operator, reverse=reverse,
                                   each={"other": other._images})
        if isinstance(other, Fits):
            other = self._unchanged(other, save_to)
        return self._images_of("imarith", save_to, other, operator, reverse)

    def _operator(self, other: Any, operator: str, reverse: bool = False) -> FitsArray:
        """Return ``image <operator> other`` for every image as new images (operators never work in place)."""
        if isinstance(other, FitsArray):
            return self._copies_of("_imarith", None, operator=operator, reverse=reverse,
                                   each={"other": other._images})
        return self._copies_of("_imarith", None, other, operator, reverse)

    def __add__(self, other: Any) -> FitsArray:
        return self._operator(other, "+")

    def __radd__(self, other: Any) -> FitsArray:
        return self._operator(other, "+", reverse=True)

    def __sub__(self, other: Any) -> FitsArray:
        return self._operator(other, "-")

    def __rsub__(self, other: Any) -> FitsArray:
        return self._operator(other, "-", reverse=True)

    def __mul__(self, other: Any) -> FitsArray:
        return self._operator(other, "*")

    def __rmul__(self, other: Any) -> FitsArray:
        return self._operator(other, "*", reverse=True)

    def __truediv__(self, other: Any) -> FitsArray:
        return self._operator(other, "/")

    def __rtruediv__(self, other: Any) -> FitsArray:
        return self._operator(other, "/", reverse=True)

    def __pow__(self, other: Any) -> FitsArray:
        return self._operator(other, "**")

    # ----- geometry -----------------------------------------------------

    def crop(self, x: int, y: int, width: int, height: int, save_to: str | Path | None = None) -> FitsArray:
        """Return every image cropped (see ``Fits.crop``).

        An image the part does not fit on is refused before any image has changed.
        """
        for image in self._images:
            try:
                _geometry.check_crop(image._shape(), x, y, width, height)
            except ValueError as exc:
                raise ValueError(f"{image.label}: {exc}") from None
        return self._images_of("crop", save_to, x, y, width, height)

    def bin(self, factor: int | tuple[int, int], method: str = "average",
            save_to: str | Path | None = None) -> FitsArray:
        """Return every image binned (see ``Fits.bin``)."""
        return self._images_of("bin", save_to, factor, method)

    def shift(self, x_shift: float = 0.0, y_shift: float = 0.0, interpolant: str = "linear", boundary: str = "nearest",
              constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image shifted by the same amount (see ``Fits.shift``)."""
        return self._images_of("shift", save_to, x_shift, y_shift, interpolant, boundary, constant, match_iraf)

    def rotate(self, angle: float, interpolant: str = "linear", boundary: str = "nearest",
               constant: float = 0.0, match_iraf: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image turned ``angle`` degrees counter-clockwise about its centre (see ``Fits.rotate``)."""
        return self._images_of("rotate", save_to, angle, interpolant, boundary, constant, match_iraf)

    def align(self, reference: int | Fits = 0, method: str = "stars", interpolant: str = "linear",
              boundary: str = "nearest", constant: float = 0.0, match_iraf: bool = False,
              save_to: str | Path | None = None) -> FitsArray:
        """Resample every image onto ``reference``'s pixel grid (see ``Fits.align``).

        ``reference`` is a position in this ``FitsArray`` (default 0, the first
        image) or any ``Fits``. When it is one of these images and they change
        in place, they are aligned onto a copy of it taken before the batch, so
        every image is aligned onto the same, unchanged reference.
        """
        if isinstance(reference, Fits):
            chosen = reference
        else:
            Checker.index("reference", reference, len(self))
            chosen = self._images[int(reference)]
        return self._images_of("align", save_to, self._unchanged(chosen, save_to), method, interpolant, boundary,
                               constant, match_iraf)

    # ----- calibration --------------------------------------------------

    def _check_masters(self, save_to: str | Path | None, zero: Fits | None = None, dark: Fits | None = None,
                       flat: Fits | None = None, exposure: str | None = None, force: bool = False) -> None:
        """Refuse before any image has changed when a correction would fail on one of them.

        In place, a master that is one of the images is refused too: corrected
        with itself, it would be lost.
        """
        masters = {name: master for name, master in (("zero", zero), ("dark", dark), ("flat", flat))
                   if master is not None}
        if save_to is None:
            images = {self._identity(image) for image in self._images}
            for master in masters.values():
                if self._identity(master) in images:
                    raise ValueError(f"{master.label} is one of the images: in place it would be corrected with itself "
                                     "and lost; leave it out, or write copies with save_to")
        outlines = {name: (master.pure_header(), master._shape()) for name, master in masters.items()}
        for image in self._images:
            try:
                _calibration.check_masters((image.pure_header(), image._shape()), outlines, exposure, force)
            except (OverCorrectionError, ShapeMismatchError, HeaderKeyError) as exc:
                raise type(exc)(f"{image.label}: {exc.args[0]}") from None

    def zero_correction(self, zero: Fits, force: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image minus the master zero (see ``Fits.zero_correction``)."""
        self._check_masters(save_to, zero=zero, force=force)
        return self._images_of("zero_correction", save_to, zero, force)

    def dark_correction(self, dark: Fits, exposure: str | None = "auto", force: bool = False,
                        save_to: str | Path | None = None) -> FitsArray:
        """Return every image minus the scaled master dark (see ``Fits.dark_correction``)."""
        self._check_masters(save_to, dark=dark, exposure=exposure, force=force)
        return self._images_of("dark_correction", save_to, dark, exposure, force)

    def flat_correction(self, flat: Fits, force: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image divided by the normalised master flat (see ``Fits.flat_correction``)."""
        self._check_masters(save_to, flat=flat, force=force)
        return self._images_of("flat_correction", save_to, flat, force)

    def ccdproc(self, zero: Fits | None = None, dark: Fits | None = None, flat: Fits | None = None,
                exposure: str | None = "auto", force: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image with zero, dark and flat corrections applied (see ``Fits.ccdproc``).

        Every image is checked first, from its header: when one has another
        size, was corrected before or lacks the exposure keyword, none changes.
        """
        self._check_masters(save_to, zero, dark, flat, exposure, force)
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

    def combine(self, save_to: str | Path, method: str = "average", reject: str = "none", scale: str = "none",
                nlow: int = 1, nhigh: int = 1, nkeep: int = 1, lsigma: float = 3.0, hsigma: float = 3.0,
                blank: float = 0.0, exposure: str = "EXPTIME", overwrite: bool = False) -> Fits:
        """Combine the images pixel by pixel into one, as IRAF ``combine`` (see ``_calibration.combine``).

        Many images make one, so this cannot work in place: the result is
        written to the file ``save_to`` (an existing file is refused unless
        ``overwrite``) and returned read from it.
        """
        return self._combine("combine", save_to, overwrite, {
            "method": method, "reject": reject, "scale": scale, "nlow": nlow, "nhigh": nhigh, "nkeep": nkeep,
            "lsigma": lsigma, "hsigma": hsigma, "blank": blank, "exposure": exposure,
        })

    def zero_combine(self, save_to: str | Path, overwrite: bool = False, **options: Any) -> Fits:
        """Return the master zero, as IRAF ``zerocombine``: average, minmax rejection of the highest value.

        ``options`` override the preset (any :meth:`combine` parameter). The
        master is written to the file ``save_to`` (see :meth:`combine`).
        """
        return self._combine("zero_combine", save_to, overwrite, self._preset("zero", options))

    def dark_combine(self, save_to: str | Path, overwrite: bool = False, **options: Any) -> Fits:
        """Return the master dark, as IRAF ``darkcombine``: average, minmax rejection of the highest value,
        scaled by exposure.

        ``options`` override the preset (any :meth:`combine` parameter). The
        master is written to the file ``save_to`` (see :meth:`combine`).
        """
        return self._combine("dark_combine", save_to, overwrite, self._preset("dark", options))

    def flat_combine(self, save_to: str | Path, overwrite: bool = False, **options: Any) -> Fits:
        """Return the master flat, as IRAF ``flatcombine``: average, avsigclip rejection, scaled by the mode,
        ``blank`` 1.

        ``options`` override the preset (any :meth:`combine` parameter). The
        master is written to the file ``save_to`` (see :meth:`combine`).
        """
        return self._combine("flat_combine", save_to, overwrite, self._preset("flat", options))

    @staticmethod
    def _preset(kind: str, options: dict[str, Any]) -> dict[str, Any]:
        defaults = {"method": "average", "reject": "none", "scale": "none", "nlow": 1, "nhigh": 1, "nkeep": 1,
                    "lsigma": 3.0, "hsigma": 3.0, "blank": 0.0, "exposure": "EXPTIME"}
        unknown = sorted(set(options) - set(defaults))
        if unknown:
            raise TypeError(f"unknown combine option(s): {', '.join(unknown)}")
        return {**defaults, **_calibration.PRESETS[kind], **options}

    def _combine(self, name: str, save_to: str | Path, overwrite: bool, params: dict[str, Any]) -> Fits:
        if not self._images:
            raise ValueError("nothing to combine")
        target = Path(save_to)
        if target.exists() and not overwrite:  # before the work, not after it
            raise OverwriteError(f"{target} exists; pass overwrite=True to replace it")
        ccds = self._each("_loaded", desc=name)
        result = _calibration.combine(ccds, **params)
        return self._images[0]._derived(result, name, {"images": self.labels(), **params}).save(target, overwrite)

    # ----- detection and photometry -------------------------------------

    def background(self, box_size: int = 64, filter_size: int = 3) -> list[Any]:
        """Return each image's 2-D background (photutils ``Background2D``)."""
        self._in_process("background", "it hands back the background maps themselves")
        return self._each("background", box_size, filter_size)

    def background_level(self, box_size: int = 64, filter_size: int = 3) -> QTable:
        """Return the sky's level and noise of every image, one row each (see ``Fits.background_level``)."""
        return self._table_of("background_level", box_size, filter_size)

    def background_map(self, save_to: str | Path, box_size: int = 64, filter_size: int = 3, rms: bool = False,
                       overwrite: bool = False) -> FitsArray:
        """Return every image's 2-D background, written to the folder ``save_to`` (see ``Fits.background_map``).

        ``overwrite`` replaces files that are there, but never one of these images.
        """
        targets = {(Path(save_to) / name).resolve() for name in self._names}
        if targets & {self._identity(image) for image in self._images}:
            raise ValueError(f"the maps would replace the images themselves: choose another folder than {save_to}")
        return self._copies_of("_background_map", save_to, box_size, filter_size, rms, overwrite=overwrite)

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
        self, xs: Any = None, ys: npt.ArrayLike | None = None, apertures: float | Sequence[float] = 3.0,
        annulus: float = 10.0, dannulus: float = 10.0, zmag: float = 25.0, itime: float | str = 1.0,
        epadu: float | str = 1.0, readnoise: float = 0.0, calgorithm: str | None = None, cbox: float = 5.0,
        salgorithm: str = "mode", headers: Sequence[str] | None = None, fwhm_gauss: bool = False,
        track: bool = False, reference: int | Fits = 0,
    ) -> QTable:
        """Return the photometry of every image, one table (see ``Fits.photometry``).

        ``order`` is the image's position in this array, from 1.

        Without ``track``, the same positions are measured on every image (sky
        positions are placed with each image's own WCS); ``calgorithm``
        defaults to ``"none"``, as in IRAF.

        With ``track=True``, positions are given once, on ``reference`` (a
        position in this array, or any ``Fits``); without ``xs``, the
        reference's clean sources are tracked, ``id`` numbered from the
        brightest. Every frame is matched against the reference and the
        positions carried through that match, then centred (``calgorithm``
        defaults to ``"centroid"``), so frames need not be aligned. A frame that
        cannot be matched falls back to its WCS, then to an unmatched
        measurement (``id`` empty, flagged "frame not matched"); a frame where
        no star can be measured is skipped. ``table.meta["tracking"]`` says,
        per image, ``"match"``, ``"wcs"``, ``"none"`` or ``"skipped"``.
        """
        options: dict[str, Any] = {
            "apertures": apertures, "annulus": annulus, "dannulus": dannulus, "zmag": zmag, "itime": itime,
            "epadu": epadu, "readnoise": readnoise, "cbox": cbox, "salgorithm": salgorithm, "headers": headers,
            "fwhm_gauss": fwhm_gauss,
        }
        if not track:
            if xs is None:
                raise ValueError("give the positions to measure (xs), or track=True to track the reference's stars")
            tables = self._each("photometry", xs, ys, calgorithm=calgorithm or "none", parallel=True, **options)
            for order, table in enumerate(tables, start=1):
                table["order"] = order
            return _stack(tables)
        return self._tracked(xs, ys, reference, calgorithm or "centroid", options)

    def _tracked(self, xs: Any, ys: Any, reference: int | Fits, calgorithm: str,
                 options: dict[str, Any]) -> QTable:
        """Return the tracked photometry (see :meth:`photometry`)."""
        if isinstance(reference, Fits):
            chosen = reference
        else:
            Checker.index("reference", reference, len(self))
            chosen = self._images[int(reference)]
        was_loaded = chosen._is_loaded()
        try:
            ccd = chosen._loaded()
            sources = _photometry.source_positions(ccd)
            if xs is None:
                if not len(sources):
                    raise ValueError("the reference has no clean sources to track; give the positions (xs)")
                points = sources
            else:
                points = np.column_stack(chosen._pixels(xs, ys))
            wcs = ccd.wcs
        finally:
            if not was_loaded:
                chosen._unload()
        results = self._each("_tracked_photometry", points, sources, wcs, calgorithm=calgorithm,
                             desc="photometry", parallel=True, **options)
        tables, tracking = [], {}
        for order, (image, (table, how)) in enumerate(zip(self._images, results, strict=True), start=1):
            tracking[image.label] = how
            if table is not None:
                table["order"] = order
                tables.append(table)
        if not tables:
            raise ValueError("no frame could be measured: every star was off the image or not centred")
        stacked = _stack(tables)
        stacked.meta["tracking"] = tracking
        return stacked

    # ----- astrometry ---------------------------------------------------

    def pixels_to_skys(self, xs: Any, ys: npt.ArrayLike | None = None) -> QTable:
        """Return ``image, x, y, sky`` for the same pixel positions on every image."""
        return self._table_of("pixels_to_skys", xs, ys)

    def skys_to_pixels(self, skys: Any = None, ra: Any = None, dec: Any = None) -> QTable:
        """Return ``image, x, y, sky`` for the same sky positions on every image."""
        return self._table_of("skys_to_pixels", skys, ra, dec)

    def map_to_sky(self, server: str | None = None) -> QTable:
        """Return the Simbad objects inside every image (see ``Fits.map_to_sky``); all from one ``server``."""
        return self._table_of("map_to_sky", _astrometry.simbad_server(server))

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
        self._in_process("coordinate_picker", "the clicks happen in this window")
        return self._table_of("coordinate_picker", scale, parallel=False)

    # ----- timing -------------------------------------------------------

    def shift_time(self, amount: Any, unit: str | None = None, key: str = "DATE-OBS",
                   output_key: str = _timing.KEYS["time"], save_to: str | Path | None = None) -> FitsArray:
        """Return every image with its time moved (see ``Fits.shift_time``)."""
        return self._images_of("shift_time", save_to, amount, unit, key, output_key)

    def timing(self, target: Any = None, location: Any = None, time: str = "mid",
               exposure: float | str | None = "EXPTIME", west_longitude: bool = False,
               airmass: str = "effective", scale: float | None = _timing.IRAF_SCALE) -> list[_timing.Timing]:
        """Return JD, HJD, BJD, airmass and altitude of every image (see ``Fits.timing``)."""
        return self._each("timing", target, location, time, exposure, west_longitude, airmass, scale, parallel=True)

    def set_timing(self, target: Any = None, location: Any = None, time: str = "mid",
                   exposure: float | str | None = "EXPTIME", west_longitude: bool = False,
                   airmass: str = "effective", scale: float | None = _timing.IRAF_SCALE,
                   iraf_keys: bool = False, save_to: str | Path | None = None) -> FitsArray:
        """Return every image with JD, HJD, BJD and airmass in its header (see ``Fits.set_timing``)."""
        return self._images_of("set_timing", save_to, target, location, time, exposure, west_longitude, airmass, scale,
                               iraf_keys)


class _Output:
    """Where a batch's image results are written: ``save_to`` (a folder) or a temporary-session batch."""

    def __init__(self, names: Sequence[str], directory: Path | None = None, session: temp.Session | None = None,
                 batch: int = 0, overwrite: bool = False) -> None:
        self.names, self.directory, self.session, self.batch = list(names), directory, session, batch
        self.overwrite = overwrite

    def target(self, index: int) -> tuple[Path, bool]:
        """Return where frame ``index`` goes, and whether an existing file there may be replaced."""
        if self.directory is not None:
            return self.directory / self.names[index], self.overwrite  # the user's files: only when asked to
        assert self.session is not None
        return self.session.frame_path(self.batch, index, self.names[index]), True

    def keep(self, index: int, image: Fits) -> Fits:
        """Write ``image`` (made in this process) and return it as a lazily loaded ``Fits``."""
        path, overwrite = self.target(index)
        image.save(path, overwrite=overwrite)
        return self.adopt(index, path)

    def adopt(self, index: int, path: Path) -> Fits:
        """Return the frame written to ``path`` (by this process or a worker) as a lazily loaded ``Fits``."""
        if self.session is not None:
            return self.session.finished(self.batch, index, path)
        return Fits.from_path(path)

    def cancelled(self) -> None:
        """Keep a cancelled batch's temporary files at exit when ``temp.auto_clean`` is off."""
        from myraflib.config import config

        if self.session is not None and not config.get("temp.auto_clean"):
            self.session.keep_on_exit()
            logger.warning("finished frames kept in %s (temp.auto_clean is off)", self.session.path)


def _stack(tables: Sequence[QTable]) -> QTable:
    """Return ``tables`` stacked into one (columns missing from some tables are masked).

    Tables without rows do not count when others have some, and neither do
    columns with only ``None`` (``sky_centroid`` of an image without a WCS):
    their types would not fit the others'.
    """
    tables = [table for table in tables if len(table)] or list(tables)
    if not tables:
        return QTable()
    if len(tables) == 1:
        return tables[0]
    blank = [{name for name in table.colnames if _blank(table[name])} for table in tables]
    everywhere = set.intersection(*blank)
    parts = [table[[name for name in table.colnames if name not in none or name in everywhere]]
             for table, none in zip(tables, blank, strict=True)]
    stacked = vstack(parts, join_type="outer", metadata_conflicts="silent")
    return stacked[list(dict.fromkeys(name for table in tables for name in table.colnames))]


def _blank(column: Any) -> bool:
    """Return whether a table column has rows, all of them ``None``."""
    return getattr(column, "dtype", None) == object and len(column) > 0 and all(value is None for value in column)
