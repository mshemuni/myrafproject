"""The loggers of ``myraflib``, which say the same warning once for all images of a batch.

Every module has ``logger = _log.logger(__name__)``. It is a logger as any other, but inside
:func:`batch` a warning about an image (:func:`image` says which one it is) waits for the end, and is then said
once, with the number of images::

    the target is below the horizon: it has no airmass (12 of 12 images, the first is obj-00.fits)

Two warnings are the same when they differ only in numbers and in the name of the image. A value in quotes, such as a
unit that cannot be read, is a cause of its own. With the level ``DEBUG`` nothing waits: each image has its own line.

A worker process says nothing itself: :func:`sending` sends it to the main process, which goes on with
:func:`received`, as if it had been said there. All of this is about one thread, as batches in others have their own
warnings.
"""

from __future__ import annotations

import logging
import re
import threading
import warnings
from collections.abc import Callable, Iterable, Iterator, MutableMapping
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from typing import Any, cast

PACKAGE = "myraflib"
NAMED = 3  # up to so many images are all named
# What may differ in the same warning: the name of a FITS file, and a number; but not a value in quotes, which is kept.
DETAIL = re.compile(r"((?<!\w)'[^']*')|\S+\.(?:fits|fit|fts)(?:\.\w+)?(?:\[\w+\])?|[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?")

type Sender = Callable[[str, int, str, str], None]
"""Called in a worker with the name of the logger, the level, the text and the label of the image."""


class _Batch:
    """The warnings about the images of a batch, those that are the same together."""

    def __init__(self, labels: Iterable[str]) -> None:
        self.places = {label: place for place, label in enumerate(dict.fromkeys(labels))}
        self.found: dict[tuple[str, int, str], dict[str, str]] = {}  # the text for each image

    def add(self, name: str, level: int, text: str, label: str) -> None:
        cause = DETAIL.sub(lambda found: found[1] or "", text.replace(label, "").replace(_short(label), ""))
        self.found.setdefault((name, level, cause), {}).setdefault(label, text)

    def say(self) -> None:
        for (name, level, _), texts in self.found.items():
            logging.getLogger(name).log(level, "%s", self._line(texts))

    def _line(self, texts: dict[str, str]) -> str:
        """Return the text of the first image, and how many images it is about."""
        labels = sorted(texts, key=lambda label: self.places.get(label, len(self.places)))
        text, names, inside = texts[labels[0]], [_short(label) for label in labels], set(labels) <= self.places.keys()
        if len(names) == 1 and (names[0] in text or inside and len(self.places) == 1):
            return text  # it says itself which image it is, or there is only one
        if len(names) == 1 and not inside:
            return f"{text} ({names[0]})"
        count = (f"{len(names)} of {len(self.places)}" if inside else f"{len(names)}") + " images"
        which = f": {', '.join(names)}" if len(names) <= NAMED else f", the first is {names[0]}"
        return f"{text} ({count}{which})"


class _Here(threading.local):
    """What this thread is working on."""

    batch: _Batch | None = None
    label: str = ""
    send: Sender | None = None


_here = _Here()


class Logger(logging.LoggerAdapter[logging.Logger]):
    """A logger whose warnings about the images of a batch are said once."""

    def process(self, msg: Any, kwargs: MutableMapping[str, Any]) -> tuple[Any, MutableMapping[str, Any]]:
        return msg, kwargs

    def log(self, level: int, msg: object, *args: object, **kwargs: Any) -> None:
        if not self.isEnabledFor(level):
            return
        if _here.send is None and (_here.batch is None or not _here.label or level < logging.WARNING):
            super().log(level, msg, *args, **{**kwargs, "stacklevel": kwargs.get("stacklevel", 1) + 1})
            return
        text = str(msg) % args if args else str(msg)
        if _here.send is not None:
            _here.send(self.logger.name, level, text, _here.label)
        else:
            received(self.logger.name, level, text, _here.label)


def logger(name: str) -> Logger:
    """Return the logger of the module ``name``."""
    return Logger(logging.getLogger(name))


def _short(label: str) -> str:
    return Path(label).name


def level() -> int:
    """Return the level from which a worker process sends what it says: warnings, or all with ``DEBUG``."""
    now = logging.getLogger(PACKAGE).getEffectiveLevel()
    return now if now <= logging.DEBUG else max(now, logging.WARNING)


@contextmanager
def batch(labels: Iterable[str]) -> Iterator[None]:
    """Say the same warnings about images once, at the end, also after an error. ``labels`` are those of the images.

    An operation may do several things with its images, one after another: a batch in a batch is part of it.
    """
    if _here.batch is not None:
        yield
        return
    _here.batch = found = _Batch(labels)
    try:
        yield
    finally:
        _here.batch = None
        found.say()


def one_batch[Method: Callable[..., Any]](method: Method) -> Method:
    """Mark a method of ``FitsArray`` whose steps are one :func:`batch`."""
    @wraps(method)
    def operation(self: Any, *args: Any, **kwargs: Any) -> Any:
        with batch(self.labels()):
            return method(self, *args, **kwargs)

    return cast(Method, operation)


@contextmanager
def image(label: str) -> Iterator[None]:
    """Say which image the work is about."""
    before, _here.label = _here.label, label
    try:
        yield
    finally:
        _here.label = before


def received(name: str, level: int, text: str, label: str, process: int | None = None) -> None:
    """Take a warning about the image ``label``, from here or from the worker ``process``: it waits, or is said."""
    if _here.batch is not None and level >= logging.WARNING and not logging.getLogger(PACKAGE).isEnabledFor(
            logging.DEBUG):
        _here.batch.add(name, level, text, label)
        return
    if label and _short(label) not in text:
        text = f"{_short(label)}: {text}"
    logging.getLogger(name).log(level, "%s", text if process is None else f"worker {process}: {text}")


@contextmanager
def sending(send: Sender) -> Iterator[Callable[[int], None]]:
    """Send all that this thread, the one of a worker, has to say, and the warnings of other packages.

    Gives a function that sets the level from which on it is sent.
    """
    def show(message: Warning | str, category: type[Warning], *_: Any, **__: Any) -> None:
        send("py.warnings", logging.WARNING, f"{category.__name__}: {message}", _here.label)

    package = logging.getLogger(PACKAGE)
    before, shown = package.level, warnings.showwarning
    _here.send, warnings.showwarning = send, show
    try:
        yield package.setLevel
    finally:
        _here.send, warnings.showwarning = None, shown
        package.setLevel(before)
