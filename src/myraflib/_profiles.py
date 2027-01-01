"""The profiles of the stars of an image, to see and to fill what cosmic rays did to them.

L.A.Cosmic finds what is sharper than a star, and fills it from the pixels around it. On a star both go wrong:
a ray hides in the light of a bright star, and the pixels around the centre of a star are fainter than the
centre. So the light of the stars is taken off first, as the paper does with the objects of a spectrum (van
Dokkum 2001, PASP 113, 1420), and a pixel of a star that was hit gets the light that its profile has there.

Profiles are made as IRAF's ``daophot`` makes them (Stetson 1987, PASP 99, 191): a function, and a table of
how the bright stars of the image differ from it, which may change over the image. The function is an elliptical
Moffat. Every star has its own shape, and the fainter it is, the nearer that stays to the usual one. Pixels that
stand out are left out of the fits. How wrong the profiles are is measured in the pixels that are fainter than
their profile, as cosmic rays only add light.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
import numpy.typing as npt
from scipy import ndimage
from scipy.spatial import cKDTree

Floats = npt.NDArray[np.float64]
Flags = npt.NDArray[np.bool_]
Places = npt.NDArray[np.intp]

FAINT, BRIGHT = 3, 40  # times the noise: what may be a star, and from where on it hides cosmic rays
SAMPLE = 150  # stars that tell the usual shape
FEW, MANY = 5, 30  # bright stars that the table needs, and that it needs to change over the image
RADIUS, TABLE = 2, 1.6  # of the pixels that belong to a star, and of the table, in widths (FWHM) of a star
STEPS = 2  # places of the table for each pixel
CLIP = 4  # sigma: pixels that stand out further are left out of a fit; 3 times as far if they are too faint
MISFIT, WIDTH = 2.5, 1.5  # of stars at most: how badly a profile fits, and how much wider or narrower than usual it is
WRONG, LEAST = 0.05, 0.005  # error of a profile: as long as it is not measured, and at least
MOST = 0.15  # error of a profile at most: it is less than 0.1 for stars, and more than 0.2 for the knots of a nebula
ALIKE = 0.75  # of all sources at least have the usual shape, where too few are bright to measure that error
START, TURNS = 3, 3  # how many times the heights are corrected first, and all stars are fitted
MOVED = 3  # pixels from where a star was found: the first look may have left only its rim
TWICE = 0.6  # widths between two that are one star, found twice
LOWER = 3, 0.1  # how far below the image's the sky of a star may be: times the noise, and times its light, together
RIM = 5  # sigma: the light around pixels that were hit, where a star may be
OTHER = 3  # sigma: the good pixels around are less far above the profile, or another source is there
UNSEEN = 2  # times the limit: what a pixel needs to be a hit where L.A.Cosmic alone sees none
REACH = 3  # pixels around a place that L.A.Cosmic's filters look at
WORK = 2 ** 15  # pixels that are fitted at a time; more of them take more memory, and longer

LIGHT, X, Y, SKY, SHAPE = 0, 1, 2, 3, slice(4, 8)  # columns of the values of stars; SHAPE is a, b, c and 1 / beta
EVERY = np.ones((3, 3), dtype=bool)  # a pixel and its 8 neighbours


class Exposure(NamedTuple):
    """An image, and what is known of it before its stars are measured."""

    data: Floats
    clean: Floats  # after a first look for cosmic rays
    hit: Flags  # what was filled then: a first guess, as sharp stars beside a ray are taken for a part of it
    usable: Flags  # not where a pixel has no value, or is masked
    sky: Floats
    noise: Floats
    gain: float  # electrons in one unit of the data


class Stars(NamedTuple):
    """What the stars of an image look like without cosmic rays."""

    light: Floats
    sky: Floats
    sigma: Floats  # how far a good pixel may be from light + sky
    near: Flags  # the pixels that belong to a star
    edge: Flags  # those around them, where some of its light is left


def stars(image: Exposure) -> Stars | None:
    """Return what the stars of ``image`` look like, or ``None`` if nothing in it has the profile of a star.

    The stars are those that are bright, and those near a pixel that was hit: on the others L.A.Cosmic finds the
    cosmic rays by itself.
    """
    above = np.where(image.usable, image.clean - image.sky, 0.0)
    x, y = _peaks(above, image.noise)
    x, y = x[image.usable[y, x]], y[image.usable[y, x]]
    bright = above[y, x] > BRIGHT * image.noise[y, x]
    away = cKDTree(np.argwhere(image.hit)).query(np.column_stack([y, x]))[0]  # pixels from the nearest hit
    alone = _alone(x, y, 10)
    good = alone & bright & (away > 1.5)
    sample = _spread(np.flatnonzero(good if np.count_nonzero(good) >= FEW else alone), SAMPLE)
    if not len(sample):
        return None
    width = _width(above, x[sample], y[sample])
    usual = _Fits(image, x[sample], y[sample], width).usual_shape()
    if usual is None:
        return None
    near, gone = bright | (away < width), _gone(image, above, x, y, RADIUS * width)
    x, y, near = np.append(x, gone[0]), np.append(y, gone[1]), np.append(near, np.ones(len(gone[0]), dtype=bool))
    which = near & _alone(x, y, 0.9 * width)
    fits = _Fits(image, x[which], y[which], width, *usual[:2])
    for turn in range(TURNS):
        fits.fit_stars(turn)
        if not len(fits.x) or fits.error > MOST or (not fits.measured and usual[2] < ALIKE):
            return None
    return fits.stars()


def hits(image: Exposure, stars: Stars, hit: Flags, limit: float, lowest: float) -> tuple[Flags, Flags]:
    """Return which pixels cosmic rays hit, and in which the profiles tell what is there without them.

    ``hit`` is what L.A.Cosmic found after the light of ``stars`` was taken off. A pixel of a star must stand out of
    its profile, too: by ``limit`` sigma, or by ``lowest`` beside one that does. The profiles are not used where the
    good pixels around do not agree with them, as another source is there, such as a galaxy.
    """
    height = (np.where(image.usable, image.data, 0.0) - stars.sky - stars.light) / stars.sigma
    near, good = stars.near.copy(), image.usable & ~image.hit
    y, x = np.nonzero(near & ndimage.binary_dilation(hit, EVERY))
    rows, columns, inside = _around(near.shape, x, y, 2)
    around = np.where(inside & good[rows, columns], height[rows, columns], np.nan)
    around[np.isnan(around).all(1)] = 0
    near[y, x] = np.nanmedian(around, axis=1) < OTHER
    edge = stars.edge | (stars.near & ~near)
    seen = ndimage.binary_dilation(image.hit, EVERY)
    high = image.usable & near & (height > lowest)
    found = hit & (high | ~near)
    sure = found & np.where(near, height > np.where(seen, limit, UNSEEN * limit), seen | ~edge)
    return np.asarray(ndimage.binary_propagation(sure, EVERY, mask=found)
                      | (high & ndimage.binary_dilation(sure & near, EVERY))), near


def _peaks(above: Floats, noise: Floats) -> tuple[Places, Places]:
    """Return x and y of the highest pixel of everything that may be a star, the brightest first."""
    smooth = ndimage.gaussian_filter(above, 0.85)
    y, x = np.nonzero((smooth == ndimage.maximum_filter(smooth, 3)) & (smooth > FAINT * noise))
    order = np.argsort(-smooth[y, x], kind="stable")
    return x[order], y[order]


def _gone(image: Exposure, above: Floats, x: Places, y: Places, free: float) -> tuple[Places, Places]:
    """Return x and y of what may be a star that the first look filled as a whole, as it does with sharp ones.

    It is in the middle of pixels that were hit, has light around them, and no peak within ``free`` pixels.
    """
    groups, count = ndimage.label(image.hit, EVERY)
    rim = np.where(image.hit | ~image.usable, 0, ndimage.maximum_filter(groups, 3)).ravel()  # beside which group
    light = np.bincount(rim, (above / image.noise).ravel(), count + 1)[1:]
    which = 1 + np.flatnonzero(light > RIM * np.sqrt(np.bincount(rim, minlength=count + 1)[1:]))
    places = np.reshape(ndimage.center_of_mass(image.hit, groups, which), (-1, 2))
    places = places[cKDTree(np.column_stack([y, x])).query(places)[0] > free]
    rows, columns = np.round(places).astype(np.intp).T
    return columns[image.usable[rows, columns]], rows[image.usable[rows, columns]]


def _alone(x: Places | Floats, y: Places | Floats, radius: float) -> Flags:
    """Return which peaks have no brighter one near them: a saturated star has many, a wide one some."""
    alone = np.ones(len(x), dtype=bool)
    alone[cKDTree(np.column_stack([y, x])).query_pairs(radius, output_type="ndarray")[:, 1]] = False
    return alone


def _spread(which: Places, most: int) -> Places:
    """Return at most ``most`` of them, evenly from the first to the last: the brightest may all be saturated."""
    return which[np.unique(np.linspace(0, len(which) - 1, min(most, len(which))).astype(np.intp))]


def _width(above: Floats, x: Places, y: Places) -> float:
    """Return the usual width of stars, from how many of the pixels around their peaks have half of its light."""
    rows, columns, _ = _around(above.shape, x, y, 14)
    halves = np.count_nonzero(above[rows, columns] > above[y, x][:, None] / 2, axis=1)
    return float(np.clip(2 * math.sqrt(math.exp(_usual(np.log(np.maximum(halves, 1)), 0.25)) / math.pi), 1.6, 20))


def _usual(values: Floats, within: float) -> float:
    """Return the value that the most others are near to: many stars may be saturated, or no stars."""
    near = np.abs(values[:, None] - values) < within
    return float(np.median(values[near[np.argmax(near.sum(1))]]))


def _around(shape: tuple[int, ...], x: Places, y: Places, radius: int) -> tuple[Places, Places, Flags]:
    """Return rows and columns of the pixels around each place, and which of them are in the image."""
    down, right = np.mgrid[-radius:radius + 1, -radius:radius + 1]
    circle = np.hypot(down, right) <= radius
    rows, columns = y[:, None] + down[circle], x[:, None] + right[circle]
    inside = (rows >= 0) & (rows < shape[0]) & (columns >= 0) & (columns < shape[1])
    return np.clip(rows, 0, shape[0] - 1), np.clip(columns, 0, shape[1] - 1), inside


def _moffat(shape: Floats, right: Floats, down: Floats) -> Floats:
    """Return the function at these distances from the centre, where it is 1; it is 1/2 where the ellipse is 1."""
    a, b, c, power = (shape[:, i, None] for i in range(4))
    ellipse = a * right ** 2 + b * down ** 2 + 2 * c * right * down
    return np.asarray(np.exp(-np.log1p((np.exp2(power) - 1) * ellipse) / power))


def _moffat_slopes(shape: Floats, right: Floats, down: Floats) -> tuple[Floats, list[Floats]]:
    """Return the function, and how much it changes with x, y and the four values of its shape."""
    a, b, c, power = (shape[:, i, None] for i in range(4))
    ellipse = a * right ** 2 + b * down ** 2 + 2 * c * right * down
    two = np.exp2(power)
    log = np.log1p((two - 1) * ellipse)
    value = np.exp(-log / power)
    slope = -value * (two - 1) / (power * (1 + (two - 1) * ellipse))  # with the ellipse
    return value, [-2 * slope * (a * right + c * down), -2 * slope * (b * down + c * right),
                   slope * right ** 2, slope * down ** 2, 2 * slope * right * down,
                   value * log / power ** 2 + slope * ellipse * two * math.log(2) / (two - 1)]


def _log_width(values: Floats) -> Floats:
    """Return the logarithm of the width (FWHM) of stars, as far as all have the same constant less."""
    return np.asarray(-np.log(values[:, 4] * values[:, 5] - values[:, 6] ** 2) / 4)


def _possible(values: Floats) -> Floats:
    """Return the values of stars, kept where those of a star can be."""
    values[:, LIGHT] = np.maximum(values[:, LIGHT], np.finfo(np.float64).tiny)
    values[:, 4:6] = np.clip(values[:, 4:6], 0.003, 4)
    most = 0.9 * np.sqrt(values[:, 4] * values[:, 5])
    values[:, 6] = np.clip(values[:, 6], -most, most)
    values[:, 7] = np.clip(values[:, 7], 0.02, 0.6)
    return values


class _Fits:
    """Profiles that are fitted to stars: a row for each star, a column for each of the pixels around it."""

    def __init__(self, image: Exposure, x: Places, y: Places, width: float, shape: Floats | None = None,
                 spread: Floats | None = None) -> None:
        """``shape`` is the usual one, and ``spread`` how much it differs; without them stars are about round."""
        if shape is None or spread is None:
            round_ = 4 / width ** 2
            shape, spread = np.array([round_, round_, 0, 0.3]), np.array([round_ / 2, round_ / 2, round_ / 3, 0.3])
        self.image, self.width, self.radius = image, width, max(math.ceil(RADIUS * width), 5)
        self.x, self.y, self.sky, self.noise = x, y, image.sky[y, x], image.noise[y, x]
        self.rows, self.columns, inside = _around(image.data.shape, x, y, self.radius)
        self.use = inside & image.usable[self.rows, self.columns]
        self.data = np.where(self.use, image.data[self.rows, self.columns], 0.0)
        self.hit = image.hit[self.rows, self.columns]
        self.light, self.left = np.zeros_like(self.data), np.zeros_like(self.data)  # of the profile, and beside it
        self.usual = np.column_stack([np.ones(len(x)), x, y, self.sky, np.tile(shape, (len(x), 1))])
        height = image.data[y, x] - self.sky
        profile = _moffat(self.usual[:, SHAPE], *self._offsets(self.usual, slice(None)))
        for _ in range(START):  # without the light of the others, which are not known better yet
            self.light = np.maximum(height - self._beside()[:, self.data.shape[1] // 2], self.noise)[:, None] * profile
        self.values = self.usual.copy()
        self.values[:, LIGHT] = self.light[:, self.data.shape[1] // 2]
        self.hold = np.array([0, 1, 1, 0, *spread ** -2.0])  # 1 / sigma² of the usual values: light and sky are free
        size = np.array(image.data.shape[::-1]) / 2
        self.position = np.column_stack([np.ones(len(x)), x / size[0] - 1, y / size[1] - 1])
        self.half = int(TABLE * width * STEPS)  # the table's middle
        self.table = np.zeros((3, 2 * self.half + 1, 2 * self.half + 1))  # times the position: that of a star
        self.error, self.measured = WRONG, False

    def _keep(self, which: Places) -> None:
        """Go on with these stars only."""
        for name in ("x", "y", "sky", "noise", "position", "rows", "columns", "use", "data", "hit", "light", "left",
                     "usual", "values"):
            setattr(self, name, getattr(self, name)[which])

    def usual_shape(self) -> tuple[Floats, Floats, float] | None:
        """Return the shape that most have, how much it differs, and what part of all have it; ``None`` if none fits.

        The rest of a ray that the first look left is not counted: a fit without the pixels around it finds no light.
        """
        self._fit(8, first=True)
        width, good = _log_width(self.values), self._fitting(self._misfits(WRONG), 2)
        if not good.any():
            return None
        width, shapes = width[good], self.values[good, SHAPE]
        alike = np.abs(width - _usual(width, 0.1)) < 0.2
        shape = np.median(shapes[alike], axis=0)
        spread = 1.4826 * np.median(np.abs(shapes[alike] - shape), axis=0)
        return (shape, np.maximum(spread, 0.03 * np.array([shape[0], shape[1], (shape[0] + shape[1]) / 2, 1])),
                np.count_nonzero(alike) / np.count_nonzero(self.values[:, LIGHT] > FAINT * self.noise))

    def fit_stars(self, turn: int) -> None:
        """Fit the stars without the light of the others, and learn from the bright ones but in the last turn.

        What no profile fits is left out: hot pixels, trails and saturated stars. Galaxies keep one of their own, but
        nothing is learned from them.
        """
        last = turn == TURNS - 1
        self._fit(3 if turn else 6, first=not turn)
        misfits = self._misfits(WRONG)
        # A faint one that does not fit is the rest of a ray; a bright one may be two stars.
        most = np.where(last & (self.values[:, LIGHT] < BRIGHT * self.noise), MISFIT, 3 * MISFIT)
        kept = np.flatnonzero(self._fitting(misfits, most))
        if not last:  # one that was found twice shares its light; from the next turn on one has all of it
            kept = kept[np.argsort(-self.values[kept, LIGHT], kind="stable")]
            kept = kept[_alone(self.values[kept, X], self.values[kept, Y], TWICE * self.width)]
        self._keep(kept)
        wider = np.abs(_log_width(self.values) - _log_width(self.usual))
        bright = np.flatnonzero((self.values[:, LIGHT] > 30 * self.noise) & (misfits[kept] < MISFIT)
                                & (wider < math.log(WIDTH)))
        bright = bright[np.argsort(-self.values[bright, LIGHT], kind="stable")][:2 * SAMPLE]
        if len(bright) >= FEW:
            self._measure(bright)
            if not last:
                self._learn(bright)

    def _fitting(self, misfits: Floats, most: Floats | float) -> Flags:
        """Return which stars have a profile that fits, and is where the star was found."""
        moved = np.hypot(self.values[:, X] - self.x, self.values[:, Y] - self.y)
        return np.asarray((misfits < most) & (moved < max(0.6 * self.width, MOVED))
                          & (self.values[:, LIGHT] > FAINT * self.noise))

    def _offsets(self, values: Floats, part: slice | Places) -> tuple[Floats, Floats]:
        """Return how far right of and above its star each pixel is."""
        return self.columns[part] - values[:, X, None], self.rows[part] - values[:, Y, None]

    def _variance(self, values: Floats, light: Floats, part: slice | Places, error: float) -> tuple[Floats, Floats]:
        """Return the squares of the noise of the pixels, and of what ``error`` of their profile makes there.

        A profile is never further off than half a pixel's step of it, so it is the highest value within that.
        """
        right, down = (np.maximum(np.abs(offset) - 0.5, 0) * np.sign(offset) for offset in self._offsets(values, part))
        highest = values[:, LIGHT, None] * _moffat(values[:, SHAPE], right, down)
        return self.noise[part, None] ** 2 + np.maximum(light, 0) / self.image.gain, (error * highest) ** 2

    def _misfits(self, error: float) -> Floats:
        """Return how far off the pixels in the middle of each star are; 1 is what noise and ``error`` make."""
        every = slice(None)
        variance = np.add(*self._variance(self.values, self.light, every, error))
        ray = self.hit & (self.left > CLIP * np.sqrt(variance))
        middle = self.use & ~ray & (np.hypot(*self._offsets(self.values, every)) < max(0.8 * self.width, 1.5))
        squares = np.where(middle, self.left ** 2 / variance, np.nan)
        squares[~middle.any(1)] = np.inf
        return np.asarray(1.4826 * np.sqrt(np.nanmedian(squares, axis=1)))

    # ----- fitting --------------------------------------------------------------------

    def _fit(self, rounds: int, first: bool) -> None:
        """Fit every star for itself; the ``first`` time begins without the pixels that were hit."""
        beside = self._beside()
        step = max(WORK // self.data.shape[1], 1)
        for start in range(0, len(self.x), step):
            part = slice(start, start + step)
            self._fit_part(part, self.data[part] - beside[part], rounds, first)

    def _beside(self) -> Floats:
        """Return the light of the other stars in the pixels of each star."""
        return np.asarray(self._paint(self.light)[self.rows, self.columns] - self.light)

    def _fit_part(self, part: slice, data: Floats, rounds: int, first: bool) -> None:
        """Fit some of the stars with damped least squares (Levenberg-Marquardt)."""
        tables = (self.position[part][:, :, None, None] * self.table).sum(1)
        which = np.broadcast_to(np.arange(len(data))[:, None], data.shape)
        every = np.arange(8)

        def look(values: Floats) -> tuple[Floats, Floats, Floats]:
            """Return the light of the profiles, what is left beside it, and how the light changes with the values."""
            right, down = self._offsets(values, part)
            profile, slopes = _moffat_slopes(values[:, SHAPE], right, down)
            profile = profile + ndimage.map_coordinates(
                tables, [which, down * STEPS + self.half, right * STEPS + self.half], order=1)
            height = values[:, LIGHT, None]
            return height * profile, data - height * profile - values[:, SKY, None], np.stack(
                [profile, height * slopes[0], height * slopes[1], np.ones_like(profile),
                 *(height * slope for slope in slopes[2:])], axis=1)

        def misfit(values: Floats, left: Floats) -> Floats:
            return np.asarray((weight * left ** 2).sum(1) + (self.hold * (values - usual) ** 2).sum(1))

        values, usual, damping = self.values[part], self.usual[part], np.full(len(data), 1e-3)
        light, left, slopes = look(values)
        for turn in range(rounds):
            variance = np.add(*self._variance(values, light, part, self.error))
            sigma = np.sqrt(variance)
            use = self.use[part] & ~self.hit[part] if first and turn < 2 else self.use[part]
            if turn or not first:
                use = use & (left < CLIP * sigma) & (left > -3 * CLIP * sigma)
            weight = use / variance
            matrix = (slopes * weight[:, None]) @ slopes.transpose(0, 2, 1)
            matrix[:, every, every] = ((matrix[:, every, every] + self.hold) * (1 + damping[:, None])
                                       + np.finfo(np.float64).tiny)
            pull = (slopes @ (weight * left)[..., None])[..., 0] - self.hold * (values - usual)
            steps = np.linalg.solve(matrix, pull[..., None])[..., 0]
            steps[:, X:SKY] = np.clip(steps[:, X:SKY], -0.7, 0.7)
            new = _possible(values + steps)  # what is left of a ray fits as a star only with a sky that is too low
            lowest = self.sky[part] - LOWER[0] * self.noise[part] - LOWER[1] * new[:, LIGHT]
            new[:, SKY] = np.maximum(new[:, SKY], lowest)
            new_light, new_left, new_slopes = look(new)
            better = misfit(new, new_left) <= misfit(values, left)
            damping = np.clip(np.where(better, damping / 5, damping * 10), 1e-7, 1e6)
            values[better], light[better], left[better], slopes[better] = (
                new[better], new_light[better], new_left[better], new_slopes[better])
        self.values[part], self.light[part], self.left[part] = values, light, left

    # ----- learning from the bright stars ---------------------------------------------

    def _measure(self, which: Places) -> None:
        """Measure how wrong the profiles of these stars are, where they are brighter than the star."""
        values, left = self.values[which], self.left[which]
        noise, highest = self._variance(values, self.light[which], which, 1)
        use = self.use[which] & (left < 0) & (highest > (0.2 * values[:, LIGHT, None]) ** 2)
        if use.any():
            squares = np.maximum(left[use] ** 2 - 4 * noise[use], 0) / (4 * highest[use])
            self.error, self.measured = max(LEAST, math.sqrt(np.quantile(squares, 0.95))), True

    def _learn(self, which: Places) -> None:
        """Add to the table what is left beside the profiles of these stars, as a plane over the image in each place."""
        values, left, side = self.values[which], self.left[which], len(self.table[0])
        sigma = np.sqrt(np.add(*self._variance(values, self.light[which], which, self.error)))
        right, down = self._offsets(values, which)
        column, row = right * STEPS + self.half, down * STEPS + self.half
        use = (self.use[which] & (np.abs(left) < 5 * sigma) & (np.minimum(column, row) >= 0)
               & (np.maximum(column, row) < side - 1))
        planes = self.position[which][np.nonzero(use)[0], :3 if len(which) >= MANY else 1]
        weight, left = (values[:, LIGHT, None] / sigma)[use] ** 2, (left / values[:, LIGHT, None])[use]
        weight /= np.median(weight)
        column, row = column[use], row[use]
        columns, rows = np.floor(column).astype(np.intp), np.floor(row).astype(np.intp)
        beside, below = column - columns, row - rows
        cells = np.concatenate([(rows + j) * side + columns + i for j in (0, 1) for i in (0, 1)])
        shares = np.concatenate([weight * np.abs(1 - j - below) * np.abs(1 - i - beside)
                                 for j in (0, 1) for i in (0, 1)])
        planes, left = np.tile(planes.T, 4), np.tile(left, 4)

        def total(values: Floats) -> Floats:
            """Return the sum of ``values`` in each place of the table."""
            return np.asarray(np.bincount(cells, shares * values, side * side))

        matrix = np.array([[total(one * other) for other in planes] for one in planes]).transpose(2, 0, 1)
        matrix += np.diag([0.5, 2, 2][:len(planes)])  # a place that few stars tell about stays near 0
        table = np.linalg.solve(matrix, np.array([total(left * plane) for plane in planes]).T[..., None])[..., 0].T
        away = np.hypot(*(np.mgrid[:side, :side] - self.half)) / (STEPS * self.width)
        self.table[:len(planes)] += table.reshape(-1, side, side) * np.clip((TABLE - away) / 0.4, 0, 1)

    # ----- the result -----------------------------------------------------------------

    def _paint(self, pixels: Floats) -> Floats:
        """Return an image of the sum of what the stars have in each pixel."""
        height, width = self.image.data.shape
        places = (self.rows * width + self.columns)[self.use]
        return np.bincount(places, pixels[self.use], height * width).reshape(height, width)

    def stars(self) -> Stars:
        """Return the images of all stars together; the light of each fades out at the edge of its pixels."""
        every = slice(None)
        fade = np.clip((1 - np.hypot(*self._offsets(self.values, every)) / self.radius) * 4, 0, 1)
        fade = fade ** 2 * (3 - 2 * fade)
        noise, wrong = self._variance(self.values, self.light, every, self.error)
        worse = np.maximum(self._misfits(self.error), 1)[:, None] ** 2  # a star that its profile does not fit as well
        light, share = self._paint(self.light * fade), self._paint(fade)
        variance = self._paint(worse * (noise + wrong) - noise + ((1 - fade) * self.light) ** 2)
        sky = self._paint((self.values[:, SKY] - self.sky)[:, None] * fade) / np.maximum(share, 1)
        sigma = np.sqrt(self.image.noise ** 2 + np.maximum(light, 0) / self.image.gain + variance)
        near, touched = share > 0.5, self._paint(np.ones_like(fade)) > 0
        return Stars(light, self.image.sky + sky, sigma, near, ndimage.binary_dilation(touched, EVERY, REACH) & ~near)
