"""Stars that a cosmic ray hit keep their brightness: ``cosmic_clean`` fills them from their profiles (issue #241)."""

import warnings
from collections.abc import Callable
from typing import Any, NamedTuple

import numpy as np
import pytest
from astropy.nddata import CCDData
from scipy import ndimage

from myraflib import Fits

SIDE, SKY, NOISE = 300, 300.0, 5.0  # pixels, and electrons
OPTIONS: dict[str, Any] = {"gain": 1.0, "readnoise": NOISE}
rows, columns = np.mgrid[:SIDE, :SIDE]


class Field(NamedTuple):
    """Stars, and perhaps other sources; all or some of them were hit by a cosmic ray."""

    clean: np.ndarray  # before that
    hit: np.ndarray
    rays: np.ndarray  # the number of the star whose ray is in a pixel, from 1; 0 without a ray
    light: np.ndarray  # of each star, in all pixels

    def off(self, cleaned: np.ndarray, radius: float = 6) -> np.ndarray:
        """Return by how many per cent each star is too bright."""
        off = []
        for light in self.light:
            y, x = peak(light)
            near = np.hypot(rows - y, columns - x) < radius
            off.append(100 * (cleaned - self.clean)[near].sum() / light[near].sum())
        return np.array(off)

    def left(self, cleaned: np.ndarray) -> int:
        """Return how many of the rays are still there."""
        stands_out = (cleaned - self.clean) / np.sqrt(self.clean + NOISE ** 2) > 6
        return len(np.unique(self.rays[stands_out & (self.rays > 0)]))


def star(x: float, y: float, width: float = 3.5, beta: float | None = None, length: float = 1.0) -> np.ndarray:
    """Return a star with 1 in its centre: a Gaussian or a Moffat, ``length`` times longer than its ``width`` (FWHM)."""
    along, across = (columns - x) * 0.8 + (rows - y) * 0.6, (rows - y) * 0.8 - (columns - x) * 0.6
    ellipse = 4 * ((along / length) ** 2 + across ** 2) / width ** 2
    return np.exp2(-ellipse) if beta is None else (1 + (2 ** (1 / beta) - 1) * ellipse) ** -beta


def galaxy(x: float, y: float, random: np.random.Generator) -> np.ndarray:
    """Return a disk, seen from any side, with 1 in its centre."""
    half, ratio, angle = random.uniform(3, 12), random.uniform(0.25, 1), random.uniform(0, 3.1)
    along = (columns - x) * np.cos(angle) + (rows - y) * np.sin(angle)
    across = (rows - y) * np.cos(angle) - (columns - x) * np.sin(angle)
    return np.exp(-1.68 * np.hypot(along, across / ratio) / half)


def trail(x: float, y: float, random: np.random.Generator) -> np.ndarray:
    """Return what moved by 8 pixels during the exposure."""
    angle = random.uniform(0, 3.1)
    return sum(star(x + step * np.cos(angle), y + step * np.sin(angle), 3) for step in range(-4, 5)) / 3


def places(random: np.random.Generator) -> list[tuple[float, float]]:
    """Return x and y of 49 stars, at least 22 pixels from each other."""
    y, x = (np.mgrid[:7, :7].reshape(2, -1) + 0.5) * SIDE / 7 + random.uniform(-10, 10, (2, 49))
    return list(zip(x, y))


def peak(light: np.ndarray) -> tuple[int, int]:
    """Return the row and the column of the brightest pixel."""
    row, column = np.unravel_index(light.argmax(), light.shape)
    return int(row), int(column)


def exposed(light: np.ndarray, random: np.random.Generator) -> np.ndarray:
    """Return an image with this light and the sky, and with noise."""
    return (random.poisson(SKY + light) + random.normal(0, NOISE, light.shape)).astype(np.float32)


def field(seed: int = 0, **shape: Any) -> Field:
    """Return 49 stars of one shape, whose peaks are 400 to 30,000 electrons above the sky."""
    random = np.random.default_rng(seed)
    centres = places(random)
    light = np.stack([10 ** random.uniform(2.6, 4.5) * star(*centre, **shape) for centre in centres])
    clean = exposed(light.sum(0), random)
    rays, hit = np.zeros(clean.shape, int), clean.copy()
    for number, (x, y) in enumerate(centres, start=1):  # 1 to 4 pixels in a row, up to one width from the centre
        angle, direction = random.uniform(0, 2 * np.pi), random.integers(-1, 2, 2)
        away = random.uniform(0, shape.get("width", 3.5)) * np.array([np.sin(angle), np.cos(angle)])
        for step in range(random.integers(1, 5)):
            pixel = tuple(np.round((y, x) + away).astype(int) + step * direction)
            if not rays[pixel]:
                rays[pixel] = number
                hit[pixel] += random.uniform(1000, 6000)
    return Field(clean, hit, rays, light)


def cleaned(pixels: np.ndarray, **options: Any) -> np.ndarray:
    return Fits.from_data_header(pixels).cosmic_clean(**OPTIONS | options).data()


@pytest.mark.parametrize("shape", [
    {}, {"width": 2.5}, {"width": 7.0}, {"beta": 2.5}, {"beta": 4.0, "length": 1.5},
], ids=["round", "sharp", "wide", "with wings", "long"])
def test_stars_that_were_hit_keep_their_brightness(shape: dict[str, float]) -> None:
    """L.A.Cosmic alone leaves rays in bright stars, and fills the others with what is beside their centres."""
    sky = field(**shape)
    alone, filled = cleaned(sky.hit, stars=False), cleaned(sky.hit)
    off = np.abs(sky.off(filled, radius := max(6, 1.5 * shape.get("width", 0))))
    assert np.median(off) < 0.5 and np.quantile(off, 0.9) < 2.5
    assert np.median(off) < np.median(np.abs(sky.off(alone, radius))) / 5
    assert sky.left(filled) <= 2  # of 49


@pytest.mark.parametrize("width, seed", [(2.3, 0), (2.3, 1), (2.3, 2), (2.8, 1), (2.8, 2), (2.8, 8)])
def test_sharp_stars_are_not_taken_for_a_part_of_a_ray(width: float, seed: int) -> None:
    """L.A.Cosmic fills them as a whole. Then only their rim is left, or nothing, or they are found twice."""
    sky = field(seed, width=width)
    assert np.sum(sky.off(cleaned(sky.hit, stars=False)) < -50) > 5
    assert np.abs(sky.off(cleaned(sky.hit))).max() < 4


def test_a_ray_that_hides_in_a_bright_star_is_found() -> None:
    sky = field(1)
    light = sky.light[np.argmax(sky.light.max((1, 2)))]
    y, x = peak(light)
    core = np.s_[y, x - 1:x + 2]
    hit = sky.clean.copy()
    hit[core] += 0.3 * light[y, x]
    assert np.array_equal(cleaned(hit, stars=False)[core], hit[core])
    np.testing.assert_allclose(cleaned(hit)[core], sky.clean[core], rtol=0.03)


def test_the_rest_of_a_long_ray_is_not_taken_for_a_star() -> None:
    """In the wing of a star it fits a profile, but only on a sky that is far below that of the image."""
    random = np.random.default_rng(20)
    centres = places(random)
    clean = exposed(sum(10 ** random.uniform(3.5, 4.8) * star(*centre, beta=3) for centre in centres), random)
    hit, ray = clean.copy(), np.zeros(clean.shape, bool)
    for x, y in np.repeat(centres, 3, axis=0):
        angle, away = random.uniform(0, 6.3), random.uniform(3, 9)
        for step in np.arange(-8, 8, 0.5):
            row = round(y + away * np.sin(angle) + step * np.cos(angle))
            column = round(x + away * np.cos(angle) - step * np.sin(angle))
            if 0 <= row < SIDE and 0 <= column < SIDE and not ray[row, column]:
                ray[row, column] = True
                hit[row, column] += random.uniform(1000, 3500)
    off = np.abs(cleaned(hit) - clean) / np.sqrt(clean + NOISE ** 2)
    assert np.count_nonzero(ray) > 2000 and off.max() < 15


# ----- other sources -----------------------------------------------------------------------------


def mixed(other: Callable[..., np.ndarray], seed: int, first: int) -> Field:
    """Return 25 stars and 24 others, every second of them: the stars are hit if ``first`` is 0, the others if 1."""
    random = np.random.default_rng(seed)
    centres = places(random)
    stars = [10 ** random.uniform(3, 4.5) * star(*centre) for centre in centres[::2]]
    light = np.stack(stars + [10 ** random.uniform(2.8, 4) * other(*centre, random) for centre in centres[1::2]])
    clean = exposed(light.sum(0), random)
    hit, rays = clean.copy(), np.zeros(clean.shape, int)
    for number, (x, y) in enumerate(centres[first::2], start=1 + first * len(stars)):
        angle, away = random.uniform(0, 6.3), random.uniform(0, 7)
        row, column = round(y + away * np.sin(angle)), round(x + away * np.cos(angle))
        hit[row, column:column + 2] += random.uniform(1000, 5000)
        rays[row, column:column + 2] = number
    return Field(clean, hit, rays, light)


@pytest.mark.parametrize("other, seed", [(galaxy, 5), (galaxy, 8), (trail, 0), (trail, 1)])
def test_stars_beside_other_sources_keep_their_brightness(other: Callable[..., np.ndarray], seed: int) -> None:
    """Nothing is learned from what is no star."""
    sky = mixed(other, seed, first=0)
    filled = cleaned(sky.hit)
    assert np.median(np.abs(sky.off(filled)[:25])) < 0.2
    assert sky.left(filled) <= 1 and sky.left(cleaned(sky.hit, stars=False)) > 10  # of 25


@pytest.mark.parametrize("seed", [0, 6])
def test_light_that_belongs_to_no_profile_stays(seed: int) -> None:
    """A profile may fit one end of a trail. It is not used where the pixels around do not agree with it."""
    sky = mixed(trail, seed, first=1)
    beside = ~ndimage.binary_dilation(sky.rays > 0, np.ones((3, 3)))
    assert np.count_nonzero((cleaned(sky.hit) != sky.hit)[beside]) < 20


# ----- what was not hit --------------------------------------------------------------------------


def test_close_pairs_stay_as_they_are() -> None:
    """The profile of one star does not fit them. L.A.Cosmic alone takes some for cosmic rays, too."""
    random, sky = np.random.default_rng(3), field(3)
    light = sky.light.sum(0)
    for one in sky.light:
        (y, x), angle, away = peak(one), random.uniform(0, 2 * np.pi), random.uniform(2, 8)
        light += one.max() * random.uniform(0.05, 1) * star(x + away * np.cos(angle), y + away * np.sin(angle))
    image = exposed(light, random)
    changed = [np.count_nonzero(cleaned(image, stars=stars) != image) for stars in (False, True)]
    assert changed[1] <= changed[0] + 2 and changed[1] < 15  # of 90,000 pixels: what the noise does


def tail(x: float, y: float) -> np.ndarray:
    return sum(share * star(x + right, y + up, 2.8, 3) for share, right, up in (
        (0.5, 0, 0), (0.25, 1.5, 0.5), (0.15, 3, 1), (0.1, -0.5, 1.8)))


def halo(x: float, y: float) -> np.ndarray:
    return star(x, y, 3) + 0.03 * star(x, y, 16)


@pytest.mark.parametrize("shape, seed", [(tail, 0), (halo, 2)])
def test_very_bright_stars_stay_as_they_are(shape: Callable[[float, float], np.ndarray], seed: int) -> None:
    """A profile that is wrong by 1 % is wrong by far more than the noise there, and ends where light is left."""
    random = np.random.default_rng(seed)
    centres = places(random)
    image = exposed(sum(most * shape(*centre) for most, centre in zip(10 ** random.uniform(4, 6, 49), centres)), random)
    assert np.count_nonzero(cleaned(image, satlevel=1e9) != image) < 10


def test_a_star_far_brighter_than_the_others_stays_as_it_is() -> None:
    """Its shape is a bit different, and the others cannot tell by how much the profiles are wrong."""
    random = np.random.default_rng(2)
    bright, *others = places(random)[:41]
    light = sum(10 ** random.uniform(3, 3.6) * star(*centre, beta=3) for centre in others)
    image = exposed(light + 3e6 * star(*bright, width=3.85, beta=3.3), random)
    assert np.count_nonzero(cleaned(image, satlevel=1e9) != image) < 5


def spectrum() -> np.ndarray:
    lines = sum(900 * np.exp2(-4 * (columns - x) ** 2 / 9) for x in range(20, SIDE, 37))
    return lines + sum(5000 * np.exp2(-4 * (rows - y - 0.02 * columns) ** 2 / 12) for y in range(25, SIDE, 50))


def trails() -> np.ndarray:
    return sum(peak * star(x + 0.8 * along, y + 0.6 * along, 3)
               for peak, x, y in ((900, 60, 50), (3000, 200, 70), (500, 120, 180), (1500, 230, 220), (800, 50, 250))
               for along in range(-8, 9))


def rings() -> np.ndarray:
    """Stars far out of focus, in a telescope with a second mirror."""
    return sum(peak * np.exp2(-4 * (np.hypot(columns - x, rows - y) - 7) ** 2 / 9)
               for peak, x, y in ((900, 60, 50), (3000, 200, 70), (500, 120, 180), (1500, 230, 220), (800, 50, 250)))


def nebula(width: float, light: float, seed: int) -> np.ndarray:
    """Return clouds with knots, which are about as wide as each other, but not as alike as stars."""
    random = np.random.default_rng(seed)
    clouds, knots = (ndimage.gaussian_filter(random.normal(0, 1, (SIDE, SIDE)), size) * size for size in (6, width))
    return light * np.clip(2.3 * clouds + 2.7 * knots, 0, None)


@pytest.mark.parametrize("light", [
    spectrum, trails, rings, lambda: nebula(1.5, 1500, 1), lambda: nebula(2.5, 1500, 21), lambda: nebula(4, 300, 0),
    lambda: np.zeros((SIDE, SIDE)), lambda: np.zeros((1, 1)), lambda: np.zeros((4, 90)),
], ids=["spectrum", "trails", "rings", "small knots", "knots", "large knots", "sky", "one pixel", "four lines"])
def test_an_image_without_stars_is_cleaned_by_lacosmic_alone(light: Callable[[], np.ndarray]) -> None:
    random = np.random.default_rng(4)
    image = exposed(light(), random)
    for y, x in random.integers(0, image.shape, (30, 2)):
        image[y, x:x + 2] += 3000
    alone = cleaned(image, stars=False)
    assert np.array_equal(cleaned(image), alone)
    assert image.size == 1 or np.any(alone != image)
    empty = np.full_like(image, np.nan)
    assert np.array_equal(cleaned(empty), empty, equal_nan=True)


@pytest.mark.parametrize("most", [9000, 1e9], ids=["cut off", "whole"])
def test_saturated_stars_are_left_to_lacosmic(most: float) -> None:
    """No profile fits them. ``satlevel`` is in electrons, and the image is not."""
    sky, gain = field(5), 2.0
    image = np.minimum(sky.hit, most) / gain
    options = {"gain": gain, "gain_apply": False, "satlevel": 9000}
    alone, filled = (cleaned(image, stars=stars, **options) * gain for stars in (False, True))
    bright = sky.light.max((1, 2))
    full = ndimage.binary_dilation(SKY + sky.light[bright > 9500].sum(0) > 3000, iterations=3)
    assert np.count_nonzero(full) > 800 and np.array_equal(filled[full], alone[full])
    off = np.abs(sky.off(filled)[bright < 8000])
    assert np.median(off) < 0.5 and np.quantile(off, 0.9) < 2.5


# ----- masks, units and warnings -----------------------------------------------------------------


@pytest.mark.parametrize("stars", [True, False])
@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_pixels_without_a_value_stay_alone(value: float, stars: bool) -> None:
    """Pixels beside them got no value, too, and thousands around were taken for cosmic rays."""
    sky = field(6)
    holes = np.random.default_rng(6).random(sky.hit.shape) < 0.003
    image = np.where(holes, np.float32(value), sky.hit)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        filled = cleaned(image, stars=stars)
    assert np.array_equal(filled[holes], image[holes], equal_nan=True) and np.all(np.isfinite(filled[~holes]))
    changed = [np.count_nonzero(after != before) for after, before in (
        (filled[~holes], image[~holes]), (cleaned(sky.hit, stars=stars), sky.hit))]
    assert changed[0] == pytest.approx(changed[1], rel=0.1)


def test_masked_pixels_are_neither_used_nor_changed() -> None:
    """So many are masked that photutils has no map of the sky; then the sky is one value."""
    sky = field(7)
    mask = columns % 64 < 8
    image = np.where(mask, 1e5, sky.hit)
    ccd = Fits(ccd=CCDData(image, unit="electron", mask=mask)).cosmic_clean(**OPTIONS).ccd()
    assert np.array_equal(ccd.mask, mask) and np.all(ccd.data[mask] == 1e5)
    seen = [not mask[np.hypot(rows - y, columns - x) < 9].any() for y, x in map(peak, sky.light)]
    off = np.abs(sky.off(np.where(mask, sky.clean, ccd.data))[seen])
    assert len(off) > 20 and np.median(off) < 0.5 and np.quantile(off, 0.9) < 2.5


def test_the_gain() -> None:
    sky, gain = field(8), 1.7
    adu = cleaned(sky.hit / gain, gain=gain, gain_apply=False)
    electrons = cleaned(sky.hit / gain, gain=gain)
    np.testing.assert_allclose(electrons, adu * gain, rtol=1e-6)
    assert np.median(np.abs(sky.off(electrons))) < 0.5


def test_ccdproc_warns_only_once() -> None:
    image = Fits(ccd=CCDData(field(9).hit, unit="electron"))
    with pytest.warns(UserWarning, match="gain value is not 1") as told:
        image.cosmic_clean(gain=2.0)
    assert len(told) == 1
