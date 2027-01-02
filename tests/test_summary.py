"""What combining, the corrections and cleaning say that they did, in numbers (issue #217)."""

import json
import logging
import math
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.io import fits
from astropy.nddata import CCDData

from myraflib import Fits, FitsArray, _calibration, _log, _summary, temp
from myraflib.config import config
from myraflib.errors import MYRafError
from myrafcli import main

SHAPE = (120, 160)
ZERO, DARK, SKY, NOISE = 1000.0, 10.0, 400.0, 4.0  # the dark is that of 120 seconds
STARS = ((40, 30, 9000.0), (120, 45, 6000.0), (90, 90, 3000.0))  # x, y and the brightest pixel
CLEAN: dict[str, Any] = {"gain": 1.0, "readnoise": NOISE, "gain_apply": False}

rows, columns = np.mgrid[-1:1:SHAPE[0] * 1j, -1:1:SHAPE[1] * 1j]
LIGHT = 1 - 0.15 * (rows ** 2 + columns ** 2)  # of a lens: 1 in the middle, 0.7 in the corners


@pytest.fixture
def night(tmp_path: Path) -> Path:
    """Five zeros, darks, flats and images of an even sky, with a lens that is darker in the corners."""
    random = np.random.default_rng(217)
    for kind, seconds, level in (("zero", 0, ZERO), ("dark", 120, ZERO + DARK), ("flat", 5, ZERO + 20000 * LIGHT),
                                 ("sky", 60, ZERO + DARK / 2 + SKY * LIGHT)):
        for number in range(5):
            write(tmp_path / f"{kind}{number}.fits", random.normal(level, NOISE, SHAPE), EXPTIME=seconds)
    for kind, level in (("zero", ZERO), ("dark", DARK), ("flat", 20000 * LIGHT)):
        write(tmp_path / f"master-{kind}.fits", np.broadcast_to(level, SHAPE), EXPTIME=120)
    return tmp_path


def write(path: Path, pixels: np.ndarray, **header: Any) -> Path:
    fits.PrimaryHDU(np.asarray(pixels, np.float32), fits.Header({"BUNIT": "adu", **header})).writeto(path)
    return path


def masters(night: Path) -> dict[str, Fits]:
    return {kind: Fits.from_path(night / f"master-{kind}.fits") for kind in ("zero", "dark", "flat")}


def images(night: Path, kind: str, count: int = 5, **options: Any) -> FitsArray:
    return FitsArray.from_paths([night / f"{kind}{number}.fits" for number in range(count)], **options)


@pytest.fixture
def heard(caplog: pytest.LogCaptureFixture) -> Callable[[], list[str]]:
    """Listen to what is worth knowing; return what was said since the last time."""
    caplog.set_level(logging.INFO, logger=_log.SUMMARY)

    def said() -> list[str]:
        messages = [record.getMessage() for record in caplog.records if record.name == _log.SUMMARY]
        caplog.clear()
        return messages

    return said


def numbers(text: str) -> list[float]:
    return [float(number) for number in re.findall(r"-?\d+(?:\.\d+)?", text)]


# ----- the numbers are right --------------------------------------------------------------------------


def test_a_correction(night: Path, heard: Callable[[], list[str]]) -> None:
    raw = Fits.from_path(night / "sky0.fits")
    done = raw.ccdproc(**masters(night), save_to=night / "done")
    line, = heard()
    shape = r"sky0\.fits: zero, 0\.5 x dark, flat: median \S+ -> \S+ adu, corners/middle \S+ -> \S+"
    assert re.fullmatch(shape, line), line
    before, after, dim, even = numbers(line)[2:]
    assert before == round(float(np.median(raw.data()))) and after == pytest.approx(np.median(done.data()), abs=0.05)
    assert after == pytest.approx(SKY * LIGHT.mean(), abs=1)  # a flat has a mean of 1
    corner, middle = LIGHT[:15, :20].mean(), LIGHT[45:75, 60:100].mean()
    assert dim == pytest.approx((ZERO + DARK / 2 + SKY * corner) / (ZERO + DARK / 2 + SKY * middle), abs=0.002)
    assert even == pytest.approx(1, abs=0.003)


def test_a_wrong_flat_shows(night: Path, heard: Callable[[], list[str]]) -> None:
    other = Fits.from_path(write(night / "other.fits", 20000 * LIGHT ** 2))
    images(night, "sky").ccdproc(zero=masters(night)["zero"], flat=other, save_to=night / "done")
    line, = heard()
    assert line.startswith("5 images: zero, flat: median ") and numbers(line)[-1] > 1.2


@pytest.mark.parametrize("name, options, said", [
    ("zero_correction", {"zero"}, "sky0.fits: zero: median 1366 -> 366.3 adu"),
    ("dark_correction", {"dark"}, "sky0.fits: 0.5 x dark: median 1366 -> 1361 adu"),
    ("dark_correction", {"dark", "exposure"}, "sky0.fits: 1 x dark: median 1366 -> 1356 adu"),
    ("flat_correction", {"flat"}, "sky0.fits: flat: median 1366 -> 1359 adu, corners/middle 0.935 -> 1.2"),
    ("ccdproc", {"dark", "zero"}, "sky0.fits: zero, 0.5 x dark: median 1366 -> 361.3 adu"),
])
def test_every_correction(name: str, options: set[str], said: str, night: Path,
                          heard: Callable[[], list[str]]) -> None:
    given: dict[str, Any] = {**masters(night), "exposure": None}
    getattr(Fits.from_path(night / "sky0.fits"), name)(**{key: given[key] for key in options}, save_to=night / "done")
    line, = heard()
    assert line.startswith(said), line


def test_combining(night: Path, heard: Callable[[], list[str]]) -> None:
    zeros = images(night, "zero")
    pixels = zeros.zero_combine(night / "made.fits").data()
    line, = heard()
    told = re.fullmatch(rf"{re.escape(str(night / 'made.fits'))}: average of 5 images, minmax left out 20 %: median "
                        r"(\S+)(?: to (\S+))? -> (\S+) adu, noise (\S+) to (\S+) -> (\S+), values (\S+) to (\S+)", line)
    assert told, line
    first, last, level, low_noise, high_noise, noise, lowest, highest = (float(number or told[1])
                                                                         for number in told.groups())
    medians = [np.median(zero.data()) for zero in zeros]
    assert (first, last) == pytest.approx((min(medians), max(medians)), abs=0.5)
    assert low_noise == pytest.approx(NOISE, rel=0.03) and high_noise == pytest.approx(NOISE, rel=0.03)
    assert level == pytest.approx(np.median(pixels), abs=0.5) and noise == pytest.approx(pixels.std(), rel=0.03)
    assert (lowest, highest) == pytest.approx((pixels.min(), pixels.max()), abs=0.5)


def test_combining_without_noise(night: Path, heard: Callable[[], list[str]]) -> None:
    pixels = np.full(SHAPE, 1000)
    pixels[7, 9] = 1500  # one pixel is hot, which only the values show
    FitsArray.from_paths([write(night / "a.fits", pixels), write(night / "b.fits", pixels + 20)]).combine(
        night / "sum.fits", method="sum")
    assert heard() == [f"{night / 'sum.fits'}: sum of 2 images brought to one mean: median 1000 to 1020 -> 2020 adu, "
                       "noise 0 -> 0, values 2020 to 3020"]


def test_the_noise_is_that_of_the_pixels() -> None:
    """Slopes, stars, whole numbers and missing pixels do not change it, or not much."""
    random = np.random.default_rng(1)
    even, slope = random.normal(500, 3, SHAPE), random.normal(500 * LIGHT, 3, SHAPE)
    assert _summary._noise(even) == pytest.approx(3, rel=0.03)
    assert _summary._noise(slope) == pytest.approx(3, rel=0.03)
    assert _summary._noise(np.round(slope)) == pytest.approx(math.sqrt(3 ** 2 + 1 / 12), rel=0.03)
    assert _summary._noise(np.round(random.normal(500, 0.4, SHAPE))) == pytest.approx(
        math.sqrt(0.4 ** 2 + 1 / 12), rel=0.1)
    slope[::9, ::9] += 5000
    assert _summary._noise(slope) == pytest.approx(3, rel=0.05)
    slope[:, :100] = np.nan
    assert _summary._noise(slope) == pytest.approx(3, rel=0.1)


@pytest.mark.parametrize("pixels", [np.full((5, 9), np.nan), np.full((5, 9), np.inf), np.ones((9, 1)), np.ones((9, 6))])
def test_no_noise_without_pixels_to_compare(pixels: np.ndarray) -> None:
    assert math.isnan(_summary._noise(pixels))


@pytest.mark.parametrize("reject", ["sigclip", "avsigclip"])
@pytest.mark.parametrize("masked", [False, True])
def test_how_much_was_left_out(reject: Any, masked: bool, night: Path, heard: Callable[[], list[str]]) -> None:
    """One of 17 images has cosmic rays in two of five lines. A masked value is not there, so it is not left out."""
    random = np.random.default_rng(8)
    ccds = [CCDData(random.uniform(995, 1005, SHAPE).astype(np.float32), unit="adu") for _ in range(17)]
    hit = np.arange(SHAPE[0]) % 5 < 2
    ccds[3].data[hit] += 5000
    left_out, there = SHAPE[1] * np.count_nonzero(hit), 17 * ccds[0].size
    if masked:
        ccds[3].mask = np.zeros(SHAPE, bool)
        ccds[3].mask[:SHAPE[0] // 2] = True
        left_out, there = left_out // 2, there - ccds[0].size // 2
    fewer = " (at least 16 at each pixel, all at 50 %)" if masked else ""
    images = FitsArray([Fits(ccd=ccd).save(night / f"in{number}.fits") for number, ccd in enumerate(ccds)])
    images.combine(night / "out.fits", reject=reject, lsigma=3.5, hsigma=3.5, zero=None)  # the rays change the mean
    line, = heard()
    assert f": average of 17 images{fewer}, {reject} left out {100 * left_out / there:.2g} %: median " in line
    assert 995 < numbers(line)[-2] < numbers(line)[-1] < 1005  # the lowest and the highest value


def test_what_counts_as_left_out() -> None:
    """As in IRAF, ``minmax`` leaves out less where values are masked: of three values none here."""
    told: list[tuple[int, int, int]] = []
    ccds = [CCDData(np.full((4, 5), value, np.float32), unit="adu") for value in (1, 2, 3, 4)]
    ccds[0].mask = np.arange(20).reshape(4, 5) < 10
    for options in ({}, {"reject": "minmax", "nlow": 0, "nhigh": 1}, {"method": "median"}):
        _calibration.combine(ccds, **options, count=lambda used, there: told.append(  # type: ignore
            (used.sum(), there.sum(), there.min())))
    assert told == [(70, 70, 3), (60, 70, 3), (70, 70, 3)]


def test_how_many_images_a_pixel_has(night: Path, heard: Callable[[], list[str]],
                                     monkeypatch: pytest.MonkeyPatch) -> None:
    """Aligned images do not all cover the same part: in the border are fewer of them, and more noise."""
    rows, columns = np.indices(SHAPE)
    images = FitsArray([Fits(ccd=CCDData(np.full(SHAPE, value, np.float32), unit="adu", mask=beyond))
                        for value, beyond in ((100, None), (110, columns < 1), (120, (columns < 2) | (rows < 1)))])
    images.combine(night / "out.fits", zero=None)
    images.combine(night / "out.fits", scale="median", overwrite=True)
    monkeypatch.setattr(_calibration, "WORK", 1)  # the same when some lines are read after the others
    images.combine(night / "out.fits", zero=150.0, reject="minmax", nlow=1, nhigh=0, overwrite=True)
    share = np.floor(1000 * (1 - 2 / SHAPE[1]) * (1 - 1 / SHAPE[0])) / 10
    covered = f"average of 3 images (at least 1 at each pixel, all at {share:g} %)"
    plain, both, parts = heard()
    assert f": {covered}: median " in plain
    assert f": {covered} scaled by median and brought to one mean: median " in both
    assert f": {covered} brought to 150, minmax left out " in parts


def test_nearly_all_are_not_said_to_be_all(night: Path, heard: Callable[[], list[str]]) -> None:
    beyond = np.zeros((100, 100), bool)
    beyond[0, 0] = True
    FitsArray([Fits(ccd=CCDData(np.ones((100, 100)), unit="adu", mask=mask)) for mask in (beyond, beyond, None)]
              ).combine(night / "out.fits")
    assert "(at least 1 at each pixel, all at 99.9 %)" in heard()[0]


# ----- cosmic rays ------------------------------------------------------------------------------------


def field(rays: list[tuple[int, int]], seed: int = 5) -> np.ndarray:
    """Return a sky with stars and cosmic rays, each of three pixels in a row that begin at x and y."""
    random, (y, x) = np.random.default_rng(seed), np.mgrid[:SHAPE[0], :SHAPE[1]]
    pixels = np.full(SHAPE, 100.0)
    for at_x, at_y, peak in STARS:
        pixels += peak * np.exp(-((x - at_x) ** 2 + (y - at_y) ** 2) / 8)
    pixels = random.poisson(pixels) + random.normal(0, NOISE, SHAPE)
    for at_x, at_y in rays:
        pixels[at_y, at_x:at_x + 3] += 9000
    return pixels


def clean(night: Path, fields: dict[int, list[tuple[int, int]]]) -> None:
    """Clean images with these cosmic rays, each with noise of its own: the seed is their number."""
    paths = [write(night / f"field{seed}.fits", field(rays, seed)) for seed, rays in fields.items()]
    FitsArray.from_paths(paths).cosmic_clean(**CLEAN, save_to=night / "clean")


def test_cosmic_rays_and_the_star_they_hit(night: Path, heard: Callable[[], list[str]]) -> None:
    clean(night, {0: [(20, 100), (60, 70), (140, 10), (0, 0), (157, 119), (91, 91)]})
    line, = heard()
    before, after = fits.getdata(night / "field0.fits"), fits.getdata(night / "clean" / "field0.fits")
    pixels = np.count_nonzero(before != after)
    told = re.fullmatch(rf"field0\.fits: 6 cosmic rays, {pixels} pixels \({100 * pixels / before.size:.2g} %\), "
                        r"1 star hit, filled from its profile: \((\d+), (\d+)\)", line)
    assert told, line
    assert np.hypot(int(told[1]) - STARS[2][0], int(told[2]) - STARS[2][1]) < 2


def test_no_star_and_no_ray(night: Path, heard: Callable[[], list[str]]) -> None:
    clean(night, {0: [(20, 100)], 3: []})
    first, second = heard()
    assert re.fullmatch(r"field0\.fits: 1 cosmic ray, \d+ pixels \(0\.0\d+ %\), no star hit", first), first
    assert second == "field3.fits: no cosmic rays"


def test_cosmic_rays_of_many_images(night: Path, heard: Callable[[], list[str]]) -> None:
    clean(night, {0: [(20, 100)], 3: [(20, 100), (60, 70)], 5: [(20, 100), (91, 91)],
                  6: [(60, 20), (20, 70), (20, 100)]})
    line, = heard()
    share = [100 * np.count_nonzero(fits.getdata(path) != fits.getdata(night / "clean" / path.name)) / math.prod(SHAPE)
             for path in night.glob("field*.fits")]
    assert line == (f"4 images: 1 to 3 cosmic rays, {min(share):.2g} to {max(share):.2g} % of the pixels, "
                    "0 to 1 stars hit, filled from their profiles")


def test_the_stars_that_were_hit() -> None:
    """A star is named once, by its peak, also when two rays hit it. The brightest hit comes first."""
    pixels = field([]).astype(np.float32)
    hit = np.zeros(SHAPE, bool)
    for x, y in ((44, 30), (37, 33), (118, 47), (91, 87), (70, 60), (10, 10)):
        hit[y, x] = True
    rays, stars = _summary._rays(pixels, hit)
    assert rays == 6 and np.allclose(sorted(stars), sorted(star[:2] for star in STARS), atol=1)
    assert np.allclose(stars[0], STARS[1][:2], atol=1)  # its pixel that was hit is the brightest one
    assert _summary._rays(pixels, np.zeros(SHAPE, bool)) == (0, [])


def test_stars_without_a_peak_or_pixels() -> None:
    """The place is somewhere on the flat top of a saturated star. Pixels that are not numbers are no star."""
    pixels = field([]).astype(np.float32)
    pixels[25:36, 35:46] = 5000
    hit = np.zeros(SHAPE, bool)
    hit[30, 44] = hit[60, 70] = True
    pixels[:, 100:] = np.nan
    hit[50, 98:103] = hit[70, 150] = True
    rays, stars = _summary._rays(pixels, hit)
    (x, y), = stars
    assert rays == 4 and 35 <= x <= 45 and 25 <= y <= 35


@pytest.mark.parametrize("stars, others, told", [
    (0, 0, "no star hit"),
    (1, 0, "1 star hit, filled from its profile: (0, 7)"),
    (5, 0, "5 stars hit, filled from their profiles: (0, 7), (1, 7), (2, 7), ..."),
    (0, 1, "1 star hit: (0, 9)"),
    (0, 4, "4 stars hit: (0, 9), (1, 9), (2, 9), ..."),
    (1, 1, "2 stars hit, 1 filled from its profile: (0, 7), 1 from the pixels around: (0, 9)"),
    (2, 4, "6 stars hit, 2 filled from their profiles: (0, 7), (1, 7), 4 from the pixels around: (0, 9), (1, 9), "
           "(2, 9), ..."),
])
def test_how_the_stars_were_filled(stars: int, others: int, told: str) -> None:
    hit = [tuple((number, y) for number in range(count)) for count, y in ((stars, 7), (others, 9))]
    assert _summary.Cleaned.text([_summary.Cleaned(9, 20, 0.123, *hit)]) == f"9 cosmic rays, 20 pixels (0.12 %), {told}"
    assert _summary.Cleaned.text([_summary.Cleaned(1, 1, 0.0001, *hit)]) == f"1 cosmic ray, 1 pixel (0.0001 %), {told}"


@pytest.mark.parametrize("images, told", [
    ([(0, 0), (0, 0)], "no star hit"),
    ([(1, 0), (1, 0)], "1 star hit, filled from its profile"),
    ([(0, 0), (2, 0)], "0 to 2 stars hit, filled from their profiles"),
    ([(0, 1), (0, 3)], "1 to 3 stars hit"),
    ([(1, 0), (2, 1)], "1 to 3 stars hit, 1 to 2 filled from their profiles"),
])
def test_how_the_stars_of_many_images_were_filled(images: list[tuple[int, int]], told: str) -> None:
    cleaned = [_summary.Cleaned(4, 9, 0.5, ((1, 1),) * stars, ((2, 2),) * others) for stars, others in images]
    assert _summary.Cleaned.text(cleaned) == f"4 cosmic rays, 0.5 % of the pixels, {told}"


# ----- in words ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("value, text", [
    (0, "0"), (-0.0, "0"), (0.00123456, "0.001235"), (1.5, "1.5"), (427.77, "427.8"), (-12.345, "-12.35"),
    (999.96, "1000"), (1435.4, "1435"), (65535, "65535"), (123456.7, "123457"), (3.29e8, "3.29e+08"),
    (-1.8e8, "-1.8e+08"), (float("nan"), "nan"),
])
def test_a_number(value: float, text: str) -> None:
    assert _summary._number(value) == text


def test_the_lowest_and_the_highest() -> None:
    assert _summary._span([3.0]) == _summary._span([3.0, 3.00001]) == "3"
    assert _summary._span([3.0, float("nan"), 1.0, 2.0]) == "1 to 3"
    assert _summary._span([float("nan")]) == "nan"


def test_units_that_differ_are_left_out() -> None:
    one = _summary.Corrected(("zero",), 1.0, (5.0, 4.0), (float("nan"), float("nan")), "adu")
    assert one.text([one, one]) == "zero: median 5 -> 4 adu"
    assert one.text([one, one._replace(unit="electron")]) == "zero: median 5 -> 4"
    assert one.text([one._replace(unit="")]) == "zero: median 5 -> 4"


# ----- which lines there are --------------------------------------------------------------------------


@pytest.mark.parametrize("workers", [1, 2])
@pytest.mark.parametrize("count", [1, 3, 5])
def test_a_line_for_each_of_a_few_images_and_one_for_many(count: int, workers: int, night: Path,
                                                          heard: Callable[[], list[str]]) -> None:
    images(night, "sky", count, workers=workers).ccdproc(**masters(night), save_to=night / "done")
    said = heard()
    if count > 3:
        text = r"5 images: zero, 0\.5 x dark, flat: median 1366 -> 359\.\d to 359\.\d adu, corners/middle 0\.935 -> .+"
        assert len(said) == 1 and re.fullmatch(text, said[0]), said
    else:
        assert [line.partition(":")[0] for line in said] == [f"sky{number}.fits" for number in range(count)]


@pytest.mark.parametrize("workers", [1, 2])
def test_in_place(workers: int, night: Path, heard: Callable[[], list[str]]) -> None:
    images(night, "sky", 2, workers=workers).zero_correction(masters(night)["zero"])
    assert heard() == ["sky0.fits: zero: median 1366 -> 366.3 adu", "sky1.fits: zero: median 1366 -> 366.2 adu"]
    whole = fits.HDUList([fits.PrimaryHDU(), *(fits.ImageHDU(np.full(SHAPE, 1000 + 10 * number, np.float32))
                                               for number in range(2))])
    whole.writeto(night / "mosaic.fits")
    FitsArray.from_paths([night / "mosaic.fits"], workers=workers).zero_correction(masters(night)["zero"])
    assert heard() == ["mosaic.fits[1]: zero: median 1000 -> 0 adu", "mosaic.fits[2]: zero: median 1010 -> 10 adu"]


@pytest.mark.parametrize("workers", [1, 2])
def test_an_operation_of_several_steps_says_it_in_its_own_words(workers: int, night: Path,
                                                                heard: Callable[[], list[str]]) -> None:
    """As ``reduce`` does: some steps are quiet, and what was done is said for each group of images."""
    some, zero = images(night, "sky", 4, workers=workers), masters(night)["zero"]
    labels = some.labels()
    groups = [("R", labels[:1]), ("V", labels[1:]), ("B", ["nothing was done to it.fits"])]
    with _log.batch(labels):
        with _log.quiet():
            some.zero_correction(zero, save_to=night / "quiet")
            _log.say_groups(groups)
            assert not _log.listening() and not heard()
        some.zero_correction(zero, save_to=night / "said")
        _log.say_groups(groups)
        assert [line.partition(": ")[0] for line in heard()] == ["R", "V"]
    _log.say_groups(groups)  # there is no batch any more
    assert _log.listening() and not heard()


def test_each_image_with_debug(night: Path, heard: Callable[[], list[str]], caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger=_log.SUMMARY)
    images(night, "sky").zero_correction(masters(night)["zero"], save_to=night / "done")
    assert [line.partition(":")[0] for line in heard()] == [f"sky{number}.fits" for number in range(5)]


def test_images_that_are_read_in_parts(night: Path, heard: Callable[[], list[str]],
                                       monkeypatch: pytest.MonkeyPatch) -> None:
    flats = images(night, "flat")
    flats.flat_combine(night / "flat.fits")
    monkeypatch.setattr(_calibration, "WORK", 1)
    monkeypatch.setattr(temp, "budget_bytes", lambda: SHAPE[0] * SHAPE[1] * 3)
    assert len(flats._parts()) > 5
    flats.flat_combine(night / "flat.fits", overwrite=True)
    whole, parts = heard()
    assert whole == parts and "average of 5 images scaled by median, avsigclip left out " in whole


def test_nothing_is_measured_when_nobody_listens(night: Path, monkeypatch: pytest.MonkeyPatch,
                                                 caplog: pytest.LogCaptureFixture) -> None:
    def never(*_: Any) -> Any:
        raise AssertionError("measured")

    for name in ("_lines", "_median", "_noise", "_rays", "_corners"):
        monkeypatch.setattr(_summary, name, never)
    images(night, "sky", workers=1).ccdproc(**masters(night), save_to=night / "done").cosmic_clean(**CLEAN)
    images(night, "zero").zero_combine(night / "zero.fits")
    assert not caplog.records and _log.levels()[_log.SUMMARY] == logging.WARNING
    with caplog.at_level(logging.INFO, logger="myraflib"):
        assert _log.levels() == {"myraflib": logging.WARNING, _log.SUMMARY: logging.INFO}  # for the workers
        with pytest.raises(AssertionError, match="measured"):
            images(night, "zero").zero_combine(night / "other.fits")


# ----- when ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("workers", [1, 2])
def test_nothing_is_said_after_an_error(workers: int, night: Path, heard: Callable[[], list[str]]) -> None:
    (night / "sky2.fits").write_bytes((night / "sky2.fits").read_bytes()[:4000])
    with pytest.raises(MYRafError, match="sky2"):
        images(night, "sky", workers=workers).zero_correction(masters(night)["zero"], save_to=night / "done")
    assert heard() == []
    images(night, "sky", 2).zero_correction(masters(night)["zero"], save_to=night / "more")
    assert len(heard()) == 2  # and those before the error are forgotten
    with pytest.raises(MYRafError, match="exists"):
        Fits.from_path(night / "sky0.fits").zero_correction(masters(night)["zero"], save_to=night / "more")
    with pytest.raises(MYRafError, match="exists"):
        images(night, "zero").zero_combine(night / "zero0.fits")
    assert heard() == []


def test_the_files_are_there_when_it_is_said(night: Path) -> None:
    class Look(logging.Handler):
        there: list[bool] = []

        def emit(self, record: logging.LogRecord) -> None:
            self.there.append((night / record.getMessage().partition(":")[0]).exists())

    logger, look = logging.getLogger(_log.SUMMARY), Look()
    logger.addHandler(look)
    logger.setLevel(logging.INFO)
    try:
        (night / "sky").mkdir()
        for name in ("sky0.fits", "sky1.fits"):
            write(night / "sky" / f"new-{name}", fits.getdata(night / name))
        FitsArray.from_paths(sorted((night / "sky").iterdir())).zero_correction(masters(night)["zero"], save_to=night)
        Fits.from_path(write(night / "sky" / "one.fits", fits.getdata(night / "sky3.fits"))).zero_correction(
            masters(night)["zero"], save_to=night)
    finally:
        logger.removeHandler(look)
        logger.setLevel(logging.NOTSET)
    assert look.there == [True] * 3


# ----- the command line -------------------------------------------------------------------------------


def run(capsys: pytest.CaptureFixture[str], *words: str) -> tuple[str, list[str]]:
    assert main(list(words)) == 0
    shown = capsys.readouterr()
    return shown.out, shown.err.splitlines()


def test_the_commands_say_it_themselves(night: Path, capsys: pytest.CaptureFixture[str],
                                        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(night)
    config.set("workers", 1)
    out, (line,) = run(capsys, "combine", "zero?.fits", "--kind", "zero", "--output", "made/zero.fits")
    assert not out and line.startswith(f"wrote {Path('made/zero.fits')}: average of 5 images, minmax left out 20 %: ")
    _, lines = run(capsys, "ccdproc", "sky[01].fits", "--zero", "master-zero.fits", "-o", "done")
    assert [line.partition(":")[0] for line in lines] == ["sky0.fits", "sky1.fits", "wrote 2 image(s) to done"]
    _, lines = run(capsys, "ccdproc", "done/*.fits", "--dark", "master-dark.fits")
    assert [line.partition(":")[0] for line in lines] == ["sky0.fits", "sky1.fits", "changed 2 image(s) in place"]
    _, lines = run(capsys, "clean", "sky?.fits", "-o", "clean", "--overwrite")
    assert lines == ["5 images: 0 cosmic rays, 0 % of the pixels, no star hit", "wrote 5 image(s) to clean"]


def test_quiet(night: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(night)
    monkeypatch.setattr(_summary, "_lines", None)  # not measured at all
    assert run(capsys, "combine", "zero?.fits", "--output", "a.fits", "-q") == ("", [])
    assert run(capsys, "ccdproc", "sky0.fits", "--zero", "zero0.fits", "-o", "done", "-q") == ("", [])
    out, lines = run(capsys, "combine", "zero?.fits", "--output", "b.fits", "-q", "-f", "json")
    assert list(json.loads(out)) == ["files", "in_place", "warnings"] and not lines


def test_json(night: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(night)
    out, lines = run(capsys, "ccdproc", "sky0.fits", "--zero", "master-zero.fits", "-o", "done", "-f", "json")
    assert json.loads(out)["summary"] == ["sky0.fits: zero: median 1366 -> 366.3 adu"]
    assert list(json.loads(out)) == ["files", "in_place", "summary", "warnings"]
    assert lines == ["wrote 1 image(s) to done"]  # the rest is in the JSON
    out, lines = run(capsys, "combine", "zero?.fits", "--output", "mean.fits", "-f", "json")
    assert json.loads(out)["summary"][0].startswith("mean.fits: average of 5 images brought to one mean: ")
    assert lines == ["wrote mean.fits"]


def test_the_log_does_not_say_it_again(night: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
                                       caplog: pytest.LogCaptureFixture) -> None:
    """The line is printed with the note, so a command with ``--log-level INFO`` does not log it as well."""
    monkeypatch.chdir(night)
    logger = logging.getLogger(_log.SUMMARY)
    with caplog.at_level(logging.INFO):
        _, lines = run(capsys, "--log-level", "INFO", "combine", "zero?.fits", "--output", "a.fits")
        assert len(lines) == 1 and not [record for record in caplog.records if record.name == logger.name]
        assert run(capsys, "--log-level", "INFO", "combine", "zero?.fits", "--output", "b.fits", "-q")[1] == []
        assert [record.name for record in caplog.records] == [logger.name]  # asked for with the level
    assert (logger.level, logger.propagate, logger.handlers) == (logging.NOTSET, True, [])
