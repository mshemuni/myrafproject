"""What an operation did, in the numbers that one would check: a line on the logger ``myraflib.summary``.

:func:`corrected`, :func:`cleaned` and :func:`fixed` measure one image, :class:`Combining` many that become one, and all
of them only when somebody listens to that logger. The numbers of an image wait in ``_log``, also when they come from a
worker, until the operation is over. Then the classes here put them into words::

    object-00.fits: zero, 0.5 x dark, flat: median 1435 -> 427.8 adu, corners/middle 0.942 -> 0.999
    25 images: 52 to 71 cosmic rays, 0.19 to 0.25 % of the pixels, 0 to 3 stars hit, filled from their profiles

The numbers are for a look, not for more work with them: they come from some of the pixels of a large image.
"""

from __future__ import annotations

import logging
import math
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
import numpy.typing as npt
from astropy.nddata import CCDData
from scipy import ndimage

from myraflib import _log

logger = _log.logger(_log.SUMMARY)

MOST = 2 ** 18  # pixels of an image that its median and its noise are taken from: all of one with 512 x 512
EACH = 2 ** 15  # the same for each of many that are combined, whose lines have to wait in the memory
GAP = 3  # pixels from one to the next that are compared for the noise: neighbours are alike after an interpolation
AROUND = 12  # pixels on every side of one that are the sky around it
STAR = 5  # times the noise above the sky: a pixel as bright as this is part of a star
CLIMB = 3  # pixels on every side, of which the brightest is the next on the way to the peak of a star
RAYS = 10_000  # the brightest ones, which are looked at; with more of them the options are wrong
SHOWN = 3  # places of stars in a line

Lines = npt.NDArray[np.float32]
Places = npt.NDArray[np.intp]
Peaks = tuple[tuple[int, int], ...]  # x and y of stars


def wanted() -> bool:
    """Return whether somebody listens: else there is nothing to measure."""
    return logger.isEnabledFor(logging.INFO)


# ----- measuring -------------------------------------------------------------------------------------


def _lines(image: CCDData, step: int) -> Lines:
    """Return every ``step``-th line of an image, with NaN for the masked pixels."""
    lines = np.asarray(image.data[::step], dtype=np.float32)
    return lines if image.mask is None else np.where(np.asarray(image.mask, bool)[::step], np.float32(np.nan), lines)


def _step(pixels: int, most: int) -> int:
    """Return which lines to take of an image with so many ``pixels``: at ``most`` so many of them."""
    return max(1, math.ceil(pixels / most))


def _median(pixels: Lines) -> float:
    there = pixels[np.isfinite(pixels)]
    return float(np.median(there)) if there.size else math.nan


def _noise(lines: Lines) -> float:
    """Return the noise from one pixel to the next. A slope does not count, and neither do stars.

    It comes from how far a pixel is from the middle between two others, which is 0 on a slope without noise.
    """
    with np.errstate(invalid="ignore"):  # inf - inf
        bends = lines[:, :-2 * GAP] - 2 * lines[:, GAP:-GAP] + lines[:, 2 * GAP:]
    bends = bends[np.isfinite(bends)]
    if not bends.size:
        return math.nan
    spread = 1.4826 * float(np.median(np.abs(bends))) or float(bends.std())
    for _ in range(3):
        spread = float(bends[np.abs(bends) <= 4 * spread].std())
    return spread / math.sqrt(6)


def _corners(image: CCDData) -> float:
    """Return how bright the corners are against the middle: 1 when the image is flat, NaN when the middle is dark."""
    (height, width), pixels = image.data.shape, _lines(image, 1)
    y, x = max(1, height // 8), max(1, width // 8)
    corners = [pixels[rows, columns].ravel() for rows in (slice(y), slice(height - y, None))
               for columns in (slice(x), slice(width - x, None))]
    middle = _median(pixels[max(0, height // 2 - y):height // 2 + y, max(0, width // 2 - x):width // 2 + x])
    return _median(np.concatenate(corners)) / middle if middle > 0 else math.nan


def _near(image: Lines, rows: Places, columns: Places, reach: int, step: int = 1) -> Lines:
    """Return the pixels up to ``reach`` from each place, a line for each, with the last one again beyond the border."""
    near = np.arange(-reach, reach + 1, step)
    pixels = image[np.clip(rows[:, None] + near, 0, image.shape[0] - 1)[:, :, None],
                   np.clip(columns[:, None] + near, 0, image.shape[1] - 1)[:, None, :]]
    return pixels.reshape(len(rows), near.size ** 2)


def _peaks(image: Lines, rows: Places, columns: Places) -> list[tuple[int, int]]:
    """Return the peaks of the stars that these places are on, as x and y, each once."""
    while len(rows):
        near = _near(image, rows, columns, CLIMB)
        down, right = np.divmod(np.nanargmax(near, axis=1), 2 * CLIMB + 1)
        next_rows = np.clip(rows + down - CLIMB, 0, image.shape[0] - 1)
        next_columns = np.clip(columns + right - CLIMB, 0, image.shape[1] - 1)
        higher = image[next_rows, next_columns] > image[rows, columns]
        if not higher.any():
            break
        rows, columns = np.where(higher, next_rows, rows), np.where(higher, next_columns, columns)
    return list(dict.fromkeys(zip(columns.tolist(), rows.tolist(), strict=True)))


def _rays(clean: Lines, hit: npt.NDArray[np.bool_]) -> tuple[int, list[tuple[int, int]]]:
    """Return how many cosmic rays there were, and the x and y of the stars that were hit, the brightest hit first.

    Pixels that touch each other were hit by one ray. It was on a star when the brightest of them, as it was filled, is
    still brighter than the sky around.
    """
    labels, rays = ndimage.label(hit, np.ones((3, 3)))
    if not rays:
        return 0, []
    rows, columns = np.nonzero(hit & np.isfinite(clean))
    values, ray = clean[rows, columns], labels[rows, columns]
    order = np.lexsort((values, ray))
    brightest = order[np.flatnonzero(np.diff(ray[order], append=0))]  # the last one of each ray
    brightest = brightest[np.argsort(-values[brightest], kind="stable")][:RAYS]
    rows, columns, values = rows[brightest], columns[brightest], values[brightest]
    around = _near(clean, rows, columns, AROUND, step=2)
    around[~np.isfinite(around)] = np.nan
    sky = np.nanmedian(around, axis=1)
    noise = 1.4826 * np.nanmedian(np.abs(around - sky[:, None]), axis=1)
    on_star = values > sky + STAR * noise
    return rays, _peaks(clean, rows[on_star], columns[on_star])


# ----- in words --------------------------------------------------------------------------------------


def _number(value: float, digits: int = 4) -> str:
    """Return a number with so many digits, and with all of those before the point."""
    if 10 ** (digits - 1) <= abs(value) < 1e6:
        return f"{value:.0f}"
    return f"{value + 0.0:.{digits}g}"  # + 0.0: never -0


def _span(values: Iterable[float], show: Callable[[float], str] = _number) -> str:
    """Return the lowest and the highest value, or the only one."""
    there = [value for value in values if math.isfinite(value)] or [math.nan]
    return " to ".join(dict.fromkeys(show(end) for end in (min(there), max(there))))


def _change(pairs: Iterable[tuple[float, float]], show: Callable[[float], str] = _number) -> str:
    """Return what the values were before, and what they are now."""
    return " -> ".join(_span(values, show) for values in zip(*pairs, strict=True))


def _unit(images: Iterable[str]) -> str:
    """Return the unit of all images, to put after a number."""
    units = set(images)
    return f" {units.pop()}".rstrip() if len(units) == 1 else ""


def _many(count: str, what: str) -> str:
    return f"{count} {what}" + ("" if count == "1" else "s")


class Corrected(NamedTuple):
    """What the zero, dark and flat did to an image."""

    masters: tuple[str, ...]
    scale: float  # of the dark
    median: tuple[float, float]  # before and after
    corners: tuple[float, float]
    unit: str

    @staticmethod
    def text(images: Sequence[Corrected]) -> str:
        """Return in words what was done to one image, or to several."""
        scale = _span((image.scale for image in images), lambda value: f"{value:.4g}")
        masters = ", ".join(f"{scale} x dark" if name == "dark" else name for name in images[0].masters)
        text = (f"{masters}: median {_change(image.median for image in images)}"
                f"{_unit(image.unit for image in images)}")
        if any(math.isfinite(after) for _, after in (image.corners for image in images)):
            text += f", corners/middle {_change((image.corners for image in images), lambda value: f'{value:.3f}')}"
        return text


class Cleaned(NamedTuple):
    """What cosmic rays an image had."""

    rays: int
    pixels: int
    percent: float
    stars: Peaks  # those that were hit and filled from their own profile, the brightest hit first
    others: Peaks  # those that were hit and filled from the pixels around

    @staticmethod
    def text(images: Sequence[Cleaned]) -> str:
        """Return in words what was done to one image, or to several."""
        image, several = images[0], len(images) > 1
        if not several and not image.rays:
            return "no cosmic rays"
        percent = _span((image.percent for image in images), lambda value: f"{value:.2g}")
        text = _many(_span((image.rays for image in images), str), "cosmic ray")
        text += f", {percent} % of the pixels" if several else f", {_many(str(image.pixels), 'pixel')} ({percent} %)"
        hit = _span((len(image.stars) + len(image.others) for image in images), str)
        filled, others = _span((len(image.stars) for image in images), str), any(image.others for image in images)
        if hit == "0":
            return f"{text}, no star hit"
        text += f", {_many(hit, 'star')} hit"
        if filled != "0":
            text += (f", {filled + ' ' if others else ''}filled from "
                     f"{'its profile' if filled == '1' else 'their profiles'}")
        if several:
            return text
        if image.stars:
            text += f": {_places(image.stars)}" + (f", {len(image.others)} from the pixels around" if others else "")
        return f"{text}: {_places(image.others)}" if others else text


class Fixed(NamedTuple):
    """What a constant did to the sky of an image."""

    words: str  # the level that it was brought to
    median: tuple[float, float]  # before and after
    unit: str

    @staticmethod
    def text(images: Sequence[Fixed]) -> str:
        """Return in words what was done to one image, or to several."""
        return (f"sky brought to {images[0].words}: median {_change(image.median for image in images)}"
                f"{_unit(image.unit for image in images)}")


def _places(stars: Peaks) -> str:
    return ", ".join(f"({x}, {y})" for x, y in stars[:SHOWN]) + (", ..." if len(stars) > SHOWN else "")


# ----- what the operations call ----------------------------------------------------------------------


def corrected(label: str, before: CCDData, after: CCDData, masters: Sequence[str], scale: float) -> None:
    """Measure what correcting the image ``label`` with ``masters`` did; the dark was multiplied by ``scale``."""
    if not wanted():
        return
    step = _step(before.data.size, MOST)
    corners = (_corners(before), _corners(after)) if "flat" in masters else (math.nan, math.nan)
    _log.done(label, Corrected(tuple(masters), scale, (_median(_lines(before, step)), _median(_lines(after, step))),
                               corners, str(after.unit)))


def cleaned(label: str, clean: CCDData, hit: npt.NDArray[np.bool_], near: npt.NDArray[np.bool_]) -> None:
    """Measure what cosmic rays the image ``label`` had.

    ``hit`` says which pixels of ``clean`` were filled, and ``near`` which ones belong to a star whose profile is known.
    """
    if wanted():
        rays, stars = _rays(clean.data, hit)
        pixels = int(np.count_nonzero(hit))
        _log.done(label, Cleaned(rays, pixels, 100 * pixels / hit.size,
                                 *(tuple((x, y) for x, y in stars if near[y, x] == known) for known in (True, False))))


def fixed(label: str, before: CCDData, after: CCDData, words: str) -> None:
    """Measure what bringing the sky of the image ``label`` to another level did; ``words`` say to which one."""
    if wanted():
        step = _step(before.data.size, MOST)
        _log.done(label, Fixed(words, (_median(_lines(before, step)), _median(_lines(after, step))), str(after.unit)))


class Combining:
    """What images become one, gathered while they are read, some of their lines at a time."""

    def __init__(self, pixels: int) -> None:
        self.wanted, self.step = wanted(), _step(pixels, EACH)
        self.parts: list[list[Lines]] = []  # some lines of every image, for each part that was read
        self.used = self.there = 0  # values
        self.fewest, self.full, self.pixels = math.inf, 0, 0  # images at a pixel, and pixels that all images have

    def read(self, images: Sequence[CCDData]) -> None:
        """Look at the images, or at the next lines of all of them."""
        if self.wanted:
            self.parts.append([_lines(image, self.step) for image in images])

    def count(self, used: npt.NDArray[Any], there: npt.NDArray[Any]) -> None:
        """Take how many images have a value at each pixel, and how many of these were used."""
        if self.wanted:
            self.used, self.there = self.used + int(used.sum()), self.there + int(there.sum())
            self.fewest = min(self.fewest, int(there.min()))
            self.full += int(np.count_nonzero(there == len(self.parts[0])))
            self.pixels += there.size

    def say(self, file: str | Path, result: CCDData, method: str, reject: str, scale: str, sky: str) -> None:
        """Say what became of them, when ``result`` is in its ``file``; ``sky`` is what their sky was brought to."""
        if not self.wanted:
            return
        images = [np.concatenate(parts) for parts in zip(*self.parts, strict=True)]
        lines = _lines(result, _step(result.data.size, MOST))
        pixels = _lines(result, 1)
        text = f"{method} of {_many(str(len(images)), 'image')}"
        if self.fewest < len(images):
            share = math.floor(1000 * self.full / self.pixels) / 10  # 100 would say that it is all of them
            text += f" (at least {self.fewest} at each pixel, all at {share:g} %)"
        if scale != "none":
            text += f" scaled by {scale}"
        if sky:
            text += f"{' and' if scale != 'none' else ''} brought to {sky}"
        if reject != "none":
            text += f", {reject} left out {100 * (1 - self.used / self.there if self.there else 0):.2g} %"
        median, noise = _span(map(_median, images)), _span(map(_noise, images), _rough)
        logger.info("%s: %s: median %s -> %s%s, noise %s -> %s, values %s to %s", file, text,
                    median, _number(_median(lines)), _unit([str(result.unit)]), noise, _rough(_noise(lines)),
                    _number(float(np.fmin.reduce(pixels, axis=None))),
                    _number(float(np.fmax.reduce(pixels, axis=None))))


def _rough(value: float) -> str:
    return _number(value, 3)
