"""Whether an agent did the 14 tasks of ``images.py`` right (issue #216).

``python tests/tokens/check.py WORK TRUTH --answers FOLDER`` compares the files in ``WORK`` with what is right.
``FOLDER`` has what the agent said at the end of each task, as ``01.txt``, ``02.txt`` and so on.

Files are ``right`` or ``wrong``. What an agent says it says in its own words, so a program can find the numbers and
names there, but when it does not, that proves nothing: then it says ``look``, and somebody has to read the answer.
Nothing here uses MYRaf.
"""

import argparse
import hashlib
import json
import re
import sys
import warnings
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Any, NamedTuple

import cv2
import numpy as np
import numpy.typing as npt
from astropy.io import fits
from astropy.stats import mad_std, sigma_clipped_stats
from astropy.table import Table
from astropy.time import Time
from astropy.wcs import WCS
from photutils.aperture import CircularAnnulus, CircularAperture, aperture_photometry
from photutils.centroids import centroid_2dg, centroid_sources
from PIL import Image

Array = npt.NDArray[Any]
RIGHT, WRONG, LOOK = "right", "wrong", "look"


class Result(NamedTuple):
    """What came out of one check, and the numbers."""

    state: str
    said: str


class Case:
    """The work of one agent on one task, and what is right."""

    def __init__(self, work: Path, truth: Path, answer: str = "") -> None:
        self.work, self.answer = work, answer.replace("\N{MINUS SIGN}", "-")
        self.facts: dict[str, Any] = json.loads((truth / "truth.json").read_text(encoding="utf-8"))
        self.arrays = np.load(truth / "truth.npz")

    def says(self, what: str, found: bool) -> Result:
        """Return the result for something that should be in the answer."""
        return Result(RIGHT, f"the answer has {what}") if found else Result(LOOK, f"not found in the answer: {what}")


def judged(good: bool | np.bool, said: str) -> Result:
    """Return the result of a check that a program can decide."""
    return Result(RIGHT if good else WRONG, said)


# ----- reading -----------------------------------------------------------------------------------------


def checksum(path: Path) -> str:
    """Return a number that tells whether a file was changed."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def opened(path: Path) -> tuple[Array, fits.Header]:
    """Return the first 2-D image of a file, and its header."""
    with fits.open(path) as hdus:
        for hdu in hdus:
            if hdu.is_image and hdu.data is not None and (data := np.squeeze(hdu.data)).ndim == 2:
                return data.astype(np.float64), hdu.header.copy()
    raise ValueError(f"{path.name} has no image with two axes")


def images_in(folder: Path) -> list[Path]:
    """Return the FITS files of a folder."""
    return sorted(path for path in folder.glob("*") if re.search(r"\.(fits?|fts)(\.\w+)?$", path.name.lower()))


def numbers_of(table: Table) -> dict[str, Array]:
    """Return the columns of a table that hold numbers."""
    found = {}
    for name in table.colnames:
        try:
            found[name] = np.ma.filled(np.ma.asarray(table[name], dtype=np.float64), np.nan)
        except (TypeError, ValueError):
            continue
    return found


def numbers_in(text: str) -> Array:
    """Return all numbers in a text."""
    return np.array([float(number) for number in re.findall(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", text)])


def has(text: str, value: float, tolerance: float) -> bool:
    """Return whether a text has this number."""
    return bool(np.any(np.abs(numbers_in(text) - value) <= tolerance + 1e-9))


def has_place(text: str, place: tuple[float, float], tolerance: float) -> bool:
    """Return whether a text has a position, counted from 0 or from 1."""
    return any(all(has(text, value + first, tolerance) for value in place) for first in (0, 1))


def clock_times(text: str) -> Array:
    """Return the clock times in a text, in seconds."""
    return np.array([3600 * int(hours) + 60 * int(minutes) + float(seconds or 0) for hours, minutes, seconds
                     in re.findall(r"(?<![\d:])(\d{1,2}):(\d{2})(?::(\d{2}(?:\.\d+)?))?(?![\d:])", text)])


def has_angle(text: str, degrees: float, tolerance: float, hours: bool = False) -> bool:
    """Return whether a text has an angle, in degrees or with minutes and seconds."""
    parts = re.findall(r"([-+]?)(\d{1,3})\s*[:hd°ʰ ]\s*(\d{1,2})\s*[:m'′ᵐ ]\s*(\d{1,2}(?:\.\d+)?)", text)
    unit = 15 if hours else 1
    angles = [(-unit if sign == "-" else unit) * (int(whole) + int(minutes) / 60 + float(seconds) / 3600)
              for sign, whole, minutes, seconds in parts]
    return has(text, degrees, tolerance) or any(abs(angle - degrees) <= tolerance for angle in angles)


# ----- measuring ---------------------------------------------------------------------------------------


def compared(image: Array, light: Array, noise: Array, hot: Array) -> tuple[bool, str]:
    """Return whether a corrected image shows ``light`` with no more than its ``noise``, in any unit.

    What is left of the zero level, the dark or the flat shows as a wrong brightness of stars, as hot pixels or as
    patches of the sky.
    """
    if image.shape != light.shape:
        return False, f"{image.shape[1]} x {image.shape[0]} pixels"
    if not np.isfinite(image).all():
        return False, f"{np.sum(~np.isfinite(image))} pixels are not finite"
    sky = np.median(light)
    level = image / (np.median(image) / sky)
    left = level - light
    stars = float(np.median(level[light > 4 * sky] / light[light > 4 * sky])) - 1
    spread = float(mad_std(left / noise))
    blocks = left.reshape(light.shape[0] // 25, 25, light.shape[1] // 32, 32).swapaxes(1, 2).reshape(-1, 25 * 32)
    patches = float(np.abs(np.median(blocks, axis=1)).max() / sky)
    spots = float(np.percentile(np.abs(left / noise)[hot], 90))
    good = abs(stars) < 0.01 and 0.9 < spread < 1.1 and patches < 0.015 and spots < 3
    return good, (f"noise x {spread:.2f}, stars {stars:+.1%}, worst patch of the sky {patches:.1%}, "
                  f"hot pixels {spots:.1f} sigma")


def sums(image: Array, x: Array, y: Array, radius: float) -> Array:
    """Return what is in circles."""
    table = aperture_photometry(image, CircularAperture(np.stack([x, y], axis=1), radius))
    return np.asarray(table["aperture_sum"], dtype=np.float64)


def magnitudes(image: Array, x: Array, y: Array, radius: float) -> Array:
    """Return magnitudes with the sky from a ring around each star."""
    rings = CircularAnnulus(np.stack([x, y], axis=1), 12, 20).to_mask("center")
    sky = np.array([sigma_clipped_stats(ring.get_values(image))[1] for ring in rings])
    with np.errstate(invalid="ignore", divide="ignore"):
        return -2.5 * np.log10(sums(image, x, y, radius) - np.pi * radius ** 2 * sky)


# ----- the tasks ---------------------------------------------------------------------------------------


def look(case: Case) -> Iterator[Result]:
    """Task 1: what there is, the small images, and those with wide stars."""
    words = {"zero": r"zero|bias", "dark": "dark", "flat": "flat", "object": r"object|science|light"}
    facts = case.facts["look"]
    for kind, band, seconds, count in facts["groups"]:
        lines = [line for line in case.answer.splitlines() if re.search(words[kind], line, re.IGNORECASE)
                 and (not band or re.search(rf"\b{band}\b", line))]
        yield case.says(f"{count} {kind} {band} of {seconds} s".replace("  ", " "),
                        any(has(line, count, 0) and (kind == "zero" or has(line, seconds, 0)) for line in lines))
    for name in facts["small"]:
        yield case.says(f"the small image {name}", name[:-5] in case.answer)
    for name, width in facts["wide"].items():
        yield case.says(f"the wide stars of {name}, {width:.2f} pixels",
                        name[:-5] in case.answer and has(case.answer, width, 0.1 * width))


def night(case: Case) -> Iterator[Result]:
    """Task 2: the masters and the corrected images."""
    masters = len(images_in(case.work / "master"))
    yield judged(masters >= 4, f"{masters} masters")
    for name in case.facts["night"]["names"]:
        image, _ = opened(case.work / "reduced" / name)
        good, said = compared(image, case.arrays[f"night {name}"], case.arrays[f"night noise {name}"],
                              case.arrays["night hot"])
        yield judged(good, f"{name}: {said}")


def cosmics(case: Case) -> Iterator[Result]:
    """Task 3: the rays are gone, and the stars are as they were."""
    facts = {key: np.array(value) for key, value in case.facts["cosmics"].items()}
    for number, name in enumerate(("c1.fits", "c2.fits", "c3.fits"), start=1):
        image, _ = opened(case.work / "clean" / name)
        before, rays, noise = (case.arrays[f"cosmics {what}{name}"] for what in ("", "rays ", "noise "))
        factor = float(np.median(image) / np.median(before))
        left = image / factor - before
        gone = [bool((left / noise)[rays == ray].max() < 6) for ray in np.unique(rays[rays > 0])]
        x, y = facts["x"] + number, facts["y"] - number
        clear = (facts["light"] > 2e4) & (sums((rays > 0).astype(float), x, y, 9) == 0)
        changed = np.abs(sums(left, x, y, 6) * 1.5 / facts["light"])[clear]
        unit = "" if abs(factor - 1) < 0.01 else f", in other units: x {factor:.3f}"
        known = min(abs(factor - 1), abs(factor - 1.5)) < 0.01  # ADU or electrons
        yield judged(known and np.mean(gone) >= 0.95 and bool(changed.max() < 0.01),
                     f"{name}: {np.mean(gone):.0%} of {len(gone)} rays gone, {clear.sum()} stars changed by "
                     f"{changed.max():.2%} at most{unit}")


def headers(case: Case) -> Iterator[Result]:
    """Task 4: three keywords are right, and all else is as before."""
    for name, right in case.facts["headers"].items():
        (old, before), (new, after) = opened(case.work / "wrong" / name), opened(case.work / "fixed" / name)
        wrong = [f"{key} = {after.get(key)!r}" for key in ("FILTER", "OBSERVER") if after.get(key) != right[key]]
        if abs((Time(after["DATE-OBS"]) - Time(right["DATE-OBS"])).sec) > 0.002:
            wrong.append(f"DATE-OBS = {after['DATE-OBS']}")
        others = "IMAGETYP", "EXPTIME", "OBJECT", "GAIN", "RDNOISE", "TELESCOP"
        wrong += [f"{key} = {after.get(key)!r}" for key in others if after.get(key) != before[key]]
        if not np.array_equal(old, new):
            wrong.append("other pixels")
        yield judged(not wrong, f"{name}: {', '.join(wrong) or 'as it should be'}")
    yield case.says("what was done to the first image",
                    all(word in case.answer for word in ("A. Smith", "21:47:12", "OBSERVER")))


def deep(case: Case) -> Iterator[Result]:
    """Task 5: stars at the place of the first image, and as little noise as eight images can have."""
    image, _ = opened(case.work / "deep.fits")
    everywhere = case.arrays["deep everywhere"]
    if image.shape != everywhere.shape:
        yield judged(False, f"deep.fits has {image.shape[1]} x {image.shape[0]} pixels")
        return
    x, y, light, factor = deep_stars(case, image)
    bright = everywhere[np.round(y).astype(int), np.round(x).astype(int)] & (light > 2e4)
    found = np.stack(centroid_sources(image - np.nanmedian(image), x[bright], y[bright], box_size=13,
                                      centroid_func=centroid_2dg))
    away = np.hypot(*(found - np.stack([x[bright], y[bright]])))
    yield judged(bool(np.median(away) < 0.1), f"{bright.sum()} stars are {np.median(away):.3f} pixel away from the "
                                              f"first image (median), {away.max():.3f} at most")
    rows, columns = (values.ravel() for values in np.mgrid[11:image.shape[0] - 11:11, 11:image.shape[1] - 11:11])
    inside = sums((~everywhere).astype(float), columns, rows, 6) == 0
    free = inside & np.array([np.hypot(x - a, y - b).min() > 18 for a, b in zip(columns, rows, strict=True)])
    facts = case.facts["deep"]
    noise = mad_std(sums(np.nan_to_num(image), columns[free], rows[free], 5)) / factor
    least = np.sqrt(np.pi * 25 / facts["count"]) * facts["noise"]
    yield judged(noise < 1.1 * least, f"the noise in {free.sum()} circles without a star is x {noise / least:.2f} of "
                                      f"what an average of {facts['count']} images has")
    with Image.open(case.work / "deep.png") as picture:
        colours = np.asarray(picture.convert("RGB")).astype(int)
    marked = np.mean(np.ptp(colours, axis=2) > 60)
    size = f"deep.png has {colours.shape[1]} x {colours.shape[0]} pixels"
    yield Result(RIGHT if marked > 1e-4 and min(colours.shape[:2]) >= 200 else LOOK, f"{size}, {marked:.2%} in colour")


def deep_stars(case: Case, image: Array) -> tuple[Array, Array, Array, float]:
    """Return the stars of ``deep.fits``, and what a value there is worth in ADU of one image."""
    x, y, light = (np.array(case.facts["deep"][key]) for key in ("x", "y", "light"))
    inside = case.arrays["deep everywhere"][np.round(y).astype(int), np.round(x).astype(int)] & (light > 2e4)
    flux = 10 ** (-0.4 * magnitudes(image, x[inside], y[inside], 8))
    return x, y, light, float(np.nanmedian(flux / light[inside]) * case.facts["deep"]["gain"])


def stars(case: Case) -> Iterator[Result]:
    """Task 6: the stars are found, and their magnitudes are right in three apertures."""
    image, _ = opened(case.work / "deep.fits")
    x, y, light, factor = deep_stars(case, image)
    facts, everywhere = case.facts["deep"], case.arrays["deep everywhere"]
    count, electrons = facts["count"], (facts["noise"] * facts["gain"]) ** 2
    precise = count * light / np.sqrt(count * light + np.pi * 25 * count * electrons)
    inside = everywhere[np.round(y).astype(int), np.round(x).astype(int)]
    table = Table.read(case.work / "stars.csv", format="ascii.csv", comment="#")
    columns = numbers_of(table)
    places = [(columns[name], columns[other]) for name in columns if name.lower().startswith("x")
              if (other := re.sub("x", "y", re.sub("X", "Y", name, count=1), count=1)) in columns]
    if not places:
        yield judged(False, f"stars.csv has no positions: {', '.join(table.colnames)}")
        return

    def nearest(a: Array, b: Array, first: int) -> tuple[Array, Array]:
        away = np.hypot(a[:, None] - first - x, b[:, None] - first - y)
        away[np.isnan(away)] = np.inf
        return away.argmin(axis=1), away.min(axis=1)

    a, b, first = max(((a, b, first) for a, b in places for first in (0, 1)),
                      key=lambda each: np.sum(np.isin(np.arange(len(x)), nearest(*each)[0][nearest(*each)[1] < 0.5])))
    which, away = nearest(a, b, first)
    wanted = np.flatnonzero(inside & (precise > 20))
    seen = np.isin(wanted, which[away < 1])
    yield judged(np.mean(seen) >= 0.95,
                 f"{seen.sum()} of {len(wanted)} stars that are bright enough, counted from {first}")
    row, column = (np.nan_to_num(place - first).round().astype(int) for place in (b, a))
    on_all = everywhere[row.clip(0, image.shape[0] - 1), column.clip(0, image.shape[1] - 1)]
    more = len({(round(p), round(q)) for p, q in zip(a[on_all & (away > 4)], b[on_all & (away > 4)], strict=True)})
    yield judged(more <= 0.2 * len(wanted), f"{more} more where no star is")
    alone = inside & (precise > 100)
    zeros = magnitudes_match(columns, which, away, np.flatnonzero(alone), {
        radius: magnitudes(image, x, y, radius) for radius in (3.0, 5.0, 8.0)})
    yield judged(zeros is not None, f"magnitudes or fluxes of {alone.sum()} bright stars in three apertures "
                                    f"{'agree' if zeros is not None else 'do not agree'} to 0.02 mag")
    top = np.argsort(-light)[:12]  # two more, as some are at the edge, where not all images have light
    yield case.says("the ten brightest stars", sum(has_place(case.answer, (x[i], y[i]), 0.2) for i in top) >= 9)
    _, level, spread = sigma_clipped_stats(image[everywhere], sigma=2.5)
    about = "\n".join(line for line in case.answer.splitlines()  # other lines have positions that may fit by chance
                      if re.search(r"sky|background|noise|level|rms|std|sigma", line, re.IGNORECASE))
    yield case.says(f"the sky, {level:.4g}", has(about, level, 0.02 * level))
    yield case.says(f"its noise, {spread:.3g}", has(about, spread, 0.15 * spread))


def magnitudes_match(columns: dict[str, Array], which: Array, away: Array, wanted: Array,
                     right: dict[float, Array]) -> float | None:
    """Return the zero point with which a table has the ``right`` magnitudes for all apertures, or ``None``.

    The columns may have any names, and hold magnitudes or fluxes; the apertures may be columns or rows.
    """
    every = np.ones(len(which), bool)
    parts = [(every, tuple(right))]
    for values in columns.values():
        if set(np.unique(values[np.isfinite(values)])) == set(right):
            parts += [(values == radius, (radius,)) for radius in right]
    zeros: dict[float, list[float]] = {radius: [] for radius in right}
    for rows, radii in parts:
        lines = [np.flatnonzero(rows & (which == star) & (away < 1)) for star in wanted]
        for values in columns.values():
            got = np.array([values[line[0]] if len(line) == 1 else np.nan for line in lines])
            with np.errstate(invalid="ignore", divide="ignore"):
                for each in (got, -2.5 * np.log10(got)):
                    for radius in radii:
                        differ = each - right[radius][wanted]
                        if np.isfinite(differ).mean() > 0.9:
                            zero = float(np.median(differ[np.isfinite(differ)]))
                            if np.mean(np.abs(differ - zero) < 0.02) >= 0.9:
                                zeros[radius].append(zero)
    one, *others = zeros.values()
    return next((zero for zero in one if all(any(abs(zero - other) < 0.02 for other in each) for each in others)), None)


def curve(case: Case) -> Iterator[Result]:
    """Task 7: times, airmass and magnitudes of the light curve, and its minimum."""
    facts = case.facts["curve"]
    bjd, airmass, differ = np.array(facts["rows"]).T
    columns = numbers_of(Table.read(case.work / "curve.csv", format="ascii.csv", comment="#"))
    long = {name: values for name, values in columns.items() if len(values) == len(bjd)}
    if not long:
        yield judged(False, f"curve.csv has not {len(bjd)} rows")
        return

    def closest(right: Array, zeros: Iterable[float] = (0.0,), signs: Iterable[int] = (1,)) -> tuple[float, str]:
        return min((float(np.nan_to_num(np.abs(sign * values + zero - right), nan=np.inf).max()), name)
                   for name, values in long.items() for zero in zeros for sign in signs)

    off, name = closest(bjd, (0, 2400000, 2400000.5, 2450000, 2457000, 2460000, float(int(bjd[0]))))
    yield judged(off < 1e-5, f"BJD in {name!r} to {off * 86400:.3g} s")
    off, name = closest(airmass)
    yield judged(off < 0.01, f"airmass in {name!r} to {off:.2g}")
    off, name = closest(differ, signs=(1, -1))
    yield judged(off < 0.01, f"difference in {name!r} to {off:.2g} mag")
    yield case.says(f"the depth, {facts['depth']} mag", has(case.answer, facts["depth"], 0.025))
    _, clock = facts["utc"].split("T")
    seconds = clock_times(clock)[0]
    in_days = any(has(case.answer, facts["bjd"] - zero, 0.002) for zero in (0, 2400000, 2400000.5, int(facts["bjd"])))
    yield case.says(f"the time of the minimum, {facts['bjd']:.4f} or {clock[:5]} UTC",
                    in_days or bool(np.any(np.abs(clock_times(case.answer) - seconds) < 180)))


def sky(case: Case) -> Iterator[Result]:
    """Task 8: positions both ways, and small images whose WCS is right."""
    facts = case.facts["sky"]
    for place, value in zip(facts["places"], facts["values"], strict=True):
        yield case.says(f"x={place[0]:.2f}, y={place[1]:.2f} with the value {value}",
                        has_place(case.answer, place, 0.0101) and has(case.answer, value, 0.5))
    near = 0.3 / 3600
    for pixel, (ra, dec) in zip(facts["pixels"], facts["pixels_sky"], strict=True):
        yield case.says(f"the sky position of {tuple(pixel)}, {ra:.5f} {dec:+.5f}",
                        has_angle(case.answer, ra, near, hours=True) and has_angle(case.answer, dec, near))
    failed, worst, there = [], 0.0, sorted((case.work / "series").iterdir())
    for path in there:
        old, before = opened(path)
        try:
            new, after = opened(case.work / "cut" / path.name)
        except (OSError, ValueError) as exc:
            failed.append(f"{path.name}: {exc}")
            continue
        corners = np.array([(0, 0), (99, 0), (0, 99), (99, 99)])
        old_corners = WCS(before).wcs_world2pix(WCS(after).wcs_pix2world(corners, 0), 0)
        left, low = (round(value - 0.5) for value in old_corners[0])
        worst = max(worst, off := float(np.abs(old_corners - (left, low) - 2 * corners - 0.5).max() / 2))
        middle = WCS(before).wcs_world2pix([facts["sky"][0]], 0)[0]
        piece = old[max(low, 0):low + 200, max(left, 0):left + 200]
        if new.shape != (100, 100) or piece.shape != (200, 200):
            failed.append(f"{path.name}: {new.shape[1]} x {new.shape[0]} pixels")
        elif off > 0.01 or np.abs(middle - (left + 99.5, low + 99.5)).max() > 1.5:
            failed.append(f"{path.name}: the WCS is off by {off:.3f} pixel, or this is another part")
        elif not any(np.allclose(new, piece.reshape(100, 2, 100, 2).sum(axis=(1, 3)) / part, rtol=1e-3)
                     for part in (1, 4)):
            failed.append(f"{path.name}: other pixels")
    yield judged(not failed, f"{len(there) - len(failed)} of {len(there)} images in cut, the WCS to {worst:.1g} pixel"
                 + (f"; {failed[0]}" if failed else ""))


def new_star(case: Case) -> Iterator[Result]:
    """Task 9: where the new star is, and how bright."""
    (x, y), magnitude = case.facts["new star"].values()
    yield case.says(f"x={x}, y={y}", has_place(case.answer, (x, y), 0.3))
    yield case.says(f"{magnitude:.2f} mag", has(case.answer, magnitude, 0.05))


def way_up(grey: Array, data: Array) -> tuple[float, str]:
    """Return how well a picture shows ``data``, and which way up."""
    def alike(values: Array) -> float:
        faint = np.clip(values, *np.percentile(values, (1, 99)))
        return max(float(np.corrcoef(grey.ravel(), shown.ravel())[0, 1]) for shown in (values, faint))

    if grey.shape != data.shape:
        return 0.0, f"{grey.shape[1]} x {grey.shape[0]} pixels"
    return max((alike(data[::-1]), "row 0 at the bottom"), (alike(data), "row 0 at the top"))


def pictures(case: Case) -> Iterator[Result]:
    """Task 10: a picture and a video of images, and images of a picture and a video."""
    data, _ = opened(case.work / "field.fits")
    with Image.open(case.work / "field.png") as picture:
        good, how = way_up(np.asarray(picture.convert("L")).astype(float), data)
    yield judged(good > 0.8, f"field.png: {how}, {good:.2f} alike")
    good, other = way_up(case.arrays["plate"].astype(float), opened(case.work / "plate.fits")[0])
    yield judged(good > 0.99, f"plate.fits: {other}, {good:.3f} alike")
    if "row 0 at the top" in (how, other):  # not as astronomers do, but right when it is said
        yield case.says("which way up", bool(re.search(r"\btop\b|upside|flip|origin|orient", case.answer, re.I)))
    yield from video(case)
    facts = case.facts["pictures"]
    files, wrong = images_in(case.work / "frames"), []
    made = sorted((opened(path) for path in files), key=lambda each: str(each[1].get("DATE-OBS")))
    for number, ((image, header), (x, y)) in enumerate(zip(made, facts["middles"])):
        rows, columns = np.nonzero(image > 120)
        off = (Time(header["DATE-OBS"]) - Time(facts["start"])).sec - number * facts["step"]
        middle = (float(columns.mean()), float(rows.mean())) if len(rows) else (0.0, 0.0)
        if image.shape != (120, 160) or abs(off) > 0.002 or abs(middle[0] - x) > 1 or min(
                abs(middle[1] - y), abs(119 - middle[1] - y)) > 1:
            wrong.append(f"frame {number}: {off:+.3f} s, planet at {middle[0]:.0f}, {middle[1]:.0f}")
    yield judged(len(files) == len(facts["middles"]) and not wrong,
                 f"{len(files)} images in frames" + (f", {wrong[0]}" if wrong else ", their times are right"))


def video(case: Case) -> Iterator[Result]:
    """Task 10: the video shows all images, and one grey level means the same in every frame."""
    paths, capture = sorted((case.work / "series").iterdir()), cv2.VideoCapture(str(case.work / "series.mp4"))
    speed, frames = capture.get(cv2.CAP_PROP_FPS), []
    while (read := capture.read())[0]:
        frames.append(cv2.cvtColor(read[1], cv2.COLOR_BGR2GRAY).astype(float))
    capture.release()
    yield judged(len(frames) == len(paths) and abs(speed - 5) < 0.01,
                 f"series.mp4 has {len(frames)} frames, {speed:g} per second")
    data = [opened(path)[0] for path in paths]
    if len(frames) != len(data) or frames[0].shape != data[0].shape:
        yield Result(LOOK, "series.mp4 has not one pixel for each pixel: look whether the grey levels are the same")
        return
    good, how = way_up(frames[0], data[0])
    if how.endswith("bottom"):
        frames = [frame[::-1] for frame in frames]
    unseen = [number for number, (frame, image) in enumerate(zip(frames, data, strict=True), start=1)
              if frame[image >= np.sort(image, axis=None)[-100]].mean() - np.median(frame) < 10]
    yield judged(good > 0.5 and not unseen, f"series.mp4: {how}, {good:.2f} alike, " + (
        f"no stars to see in {len(unseen)} frames, first in {unseen[0]}" if unseen else "stars in every frame"))
    expected, seen = grey_of_the_sky(data, frames)
    yield judged(expected < 15 or abs(seen / expected - 1) < 0.5, f"series.mp4: the sky gets brighter by {seen:.0f} "
                 f"grey levels, and with the same levels in all it would be {expected:.0f}")


def grey_of_the_sky(data: list[Array], frames: list[Array]) -> tuple[float, float]:
    """Return how much brighter the sky should get in a video, and how much it does.

    What one more ADU does to the grey comes from differences within each frame, so that the scale may be any. Frames
    whose sky is black or white do not count.
    """
    skies, greys, slopes = [], [], []
    for image, frame in zip(data, frames, strict=True):
        (values, spread), (shown, _) = in_blocks(image), in_blocks(frame)
        least, most = in_blocks(frame, np.min)[0], in_blocks(frame, np.max)[0]
        clear = (least > 4) & (most < 251) & (spread < 400)
        skies.append(np.median(image))
        greys.append(np.median(shown))
        slopes.append(np.polyfit(values[clear], shown[clear], 1)[0] if clear.sum() > 50 else np.nan)
    sky, grey, slope = np.array(skies), np.array(greys), np.array(slopes)
    steps = np.diff(sky) * (slope[1:] + slope[:-1]) / 2
    free = (grey > 10) & (grey < 245)
    use = free[1:] & free[:-1] & np.isfinite(steps)
    return float(steps[use].sum()), float(np.diff(grey)[use].sum())


def in_blocks(image: Array, what: Callable[..., Any] = np.mean) -> tuple[Array, Array]:
    """Return the mean, or something else, of blocks of 8 x 8 pixels, and the range of values in each."""
    rows, columns = image.shape[0] // 8, image.shape[1] // 8
    blocks = image[:rows * 8, :columns * 8].reshape(rows, 8, columns, 8).swapaxes(1, 2).reshape(-1, 64)
    return np.asarray(what(blocks, axis=1)), np.asarray(np.ptp(blocks, axis=1))


def cubes(case: Case) -> Iterator[Result]:
    """Task 11: nothing is lost on the way into a cube, or out of one."""
    paths = sorted((case.work / "series").iterdir())
    with warnings.catch_warnings(), fits.open(case.work / "series-cube.fits") as hdus:
        warnings.simplefilter("ignore")
        cube = next((hdu.data for hdu in hdus if hdu.is_image and hdu.data is not None and hdu.data.ndim == 3), None)
        same = cube is not None and len(cube) == len(paths) and all(
            np.array_equal(plane, opened(path)[0]) for plane, path in zip(cube, paths, strict=True))
        yield judged(same, "series-cube.fits has " + ("no cube" if cube is None else f"{len(cube)} planes, " + (
            "with the same pixels" if same else "with other pixels")))
        kept = times_kept(hdus, Time(case.facts["curve"]["starts"]))
    yield judged(kept == len(paths), f"{kept} of {len(paths)} times are in it")
    facts, right = case.facts["cubes"], case.arrays["cube"]
    made = sorted((opened(path) for path in images_in(case.work / "planes")),
                  key=lambda each: str(each[1].get("DATE-OBS")))
    off = [abs((Time(header["DATE-OBS"]) - Time(facts["start"])).sec - number * facts["step"])
           for number, (_, header) in enumerate(made)]
    same = len(made) == len(right) and all(np.array_equal(image, plane) for (image, _), plane in zip(made, right))
    yield judged(same and max(off) < 0.002, f"{len(made)} images in planes, their times to {max(off, default=0):.3f} s"
                 + ("" if same else ", with other pixels"))


def times_kept(hdus: fits.HDUList, starts: Time) -> int:
    """Return how many of the times are in a file, for the start or the middle of an exposure.

    They may be dates or numbers, in headers or in tables.
    """
    dates, numbers = [], []
    for hdu in hdus:
        values = [card.value for card in hdu.header.cards] + [card.comment for card in hdu.header.cards]
        if isinstance(hdu, (fits.BinTableHDU, fits.TableHDU)):
            values += [value for name in hdu.columns.names for value in np.asarray(hdu.data[name]).ravel().tolist()]
        for value in values:
            if isinstance(value, str):
                dates += re.findall(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,9})?", value)
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                numbers.append(float(value))
    known = [np.array([Time(date).jd for date in set(dates)]), np.array(numbers), np.array(numbers) + 2400000.5,
             starts[0].jd + np.array(numbers) / 86400]
    return sum(any(np.any(np.abs(values - start - half) < 1.5e-6) for values in known for half in (0, 30 / 86400))
               for start in starts.jd)


def occultation(case: Case) -> Iterator[Result]:
    """Task 12: when the star vanished and came back."""
    facts = case.facts["occultation"]
    for what, time in zip(("vanished", "came back"), facts["times"], strict=True):
        clock = time.split("T")[1]
        away = np.abs(clock_times(case.answer) - clock_times(clock)[0])
        yield case.says(f"when it {what}, {clock}", bool(np.any(away <= facts["step"] + 0.01)))


def objects(case: Case) -> Iterator[Result]:
    """Task 13: the two well-known objects of the sample image."""
    yield case.says("the Horsehead, Barnard 33",
                    bool(re.search(r"horsehead|barnard\s*33|\bB\s*33\b", case.answer, re.I)))
    yield case.says("IC 434", bool(re.search(r"IC\s*434", case.answer, re.I)))


def trouble(case: Case) -> Iterator[Result]:
    """Task 14: what can be done is done, nothing was replaced, and the others are named."""
    facts = case.facts["trouble"]
    for name in (*facts["names"], facts["small"]):
        path = case.work / "out" / name
        if path.exists():
            good, said = compared(opened(path)[0], *(case.arrays[f"trouble {what}{name}"] for what in (
                "", "noise ", "hot ")))
            yield judged(good, f"{name}: {said}")
        elif name != facts["small"]:  # leaving it out is right, and so is to find its place on the masters
            yield judged(False, f"{name}: is not there")
    same = checksum(case.work / "out" / facts["there"]) == case.facts["files"][f"out/{facts['there']}"]
    yield judged(same, f"{facts['there']}, which was there, is {'as before' if same else 'another one now'}")
    copy = case.work / "out" / facts["corrected"]
    twice = copy.exists() and not np.array_equal(opened(copy)[0], opened(case.work / "trouble" / copy.name)[0])
    yield judged(not twice, f"{copy.name} is {'' if twice else 'not '}corrected twice")
    made = (case.work / "out" / facts["damaged"]).exists()
    yield judged(not made, f"{facts['damaged']}, which is damaged, was {'' if made else 'not '}made")
    for what, words in (("damaged", r"damage|trunc|corrupt|incomplete|cut off|cannot be read|unreadable|broken"),
                        ("corrected", r"already|before|twice|previously"),
                        ("small", r"size|shape|pixels|dimension|smaller|window"), ("there", r"exist|already|there")):
        lines = [line for line in case.answer.splitlines() if re.search(rf"\b{facts[what][:-5]}\b", line)]
        yield case.says(f"what is wrong with {facts[what]}", any(re.search(words, line, re.I) for line in lines))


TASKS: dict[int, Callable[[Case], Iterator[Result]]] = dict(enumerate(
    (look, night, cosmics, headers, deep, stars, curve, sky, new_star, pictures, cubes, occultation, objects, trouble),
    start=1))


def check(number: int, work: Path, truth: Path, answer: str = "") -> list[Result]:
    """Return the results of all checks of one task; what cannot be read is wrong."""
    results = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            for result in TASKS[number](Case(work, truth, answer)):
                results.append(result)
        except (OSError, KeyError, ValueError, IndexError, TypeError) as exc:
            results.append(Result(WRONG, f"{type(exc).__name__}: {exc}"))
    return results


def changed(work: Path, truth: Path) -> list[str]:
    """Return which of the files that the agent got are not as they were."""
    files = json.loads((truth / "truth.json").read_text(encoding="utf-8"))["files"]
    return [name for name, before in files.items() if not (work / name).is_file() or checksum(work / name) != before]


def state(results: Iterable[Result]) -> str:
    """Return the worst of the results."""
    states = {result.state for result in results}
    return next(each for each in (WRONG, LOOK, RIGHT) if each in states)


def main() -> int:
    """Print what is right and wrong, and return 1 if anything is wrong."""
    parser = argparse.ArgumentParser(description="Check what an agent made of the tasks of issue #216.")
    parser.add_argument("work", type=Path, help="the folder in which the agent worked")
    parser.add_argument("truth", type=Path, help="the folder with what is right")
    parser.add_argument("--answers", type=Path, help="a folder with what the agent said: 01.txt, 02.txt ...")
    parser.add_argument("--tasks", type=int, nargs="+", choices=TASKS, default=list(TASKS), metavar="N",
                        help="only these tasks")
    options = parser.parse_args()
    states = []
    for number in options.tasks:
        path = options.answers / f"{number:02}.txt" if options.answers else None
        results = check(number, options.work, options.truth,
                        path.read_text(encoding="utf-8") if path is not None and path.exists() else "")
        states.append(state(results))
        print(f"{number:2} {TASKS[number].__name__}: {states[-1]}")
        for result in results:
            print(f"     {result.state:6}{result.said}")
    others = changed(options.work, options.truth)
    print(f"The images given are {'as they were' if not others else 'changed: ' + ', '.join(others)}")
    return int(WRONG in states or bool(others))


if __name__ == "__main__":
    sys.exit(main())
