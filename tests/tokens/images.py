"""The images for the 14 tasks that LLM agents do with MYRaf and with astropy (issue #216).

``python tests/tokens/images.py WORK TRUTH`` makes two new folders. ``WORK`` is what an agent gets. ``TRUTH`` is never
shown to it: the messages with the tasks, and what is right, which ``check.py`` compares with what the agent made.

What is right comes from the numbers that the images are made from, never from MYRaf. MYRaf only writes the ADV file, as
nothing else can, and gives its sample image.
"""

import argparse
import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

import cv2
import numpy as np
import numpy.typing as npt
from astropy import units as u
from astropy.coordinates import AltAz, EarthLocation, SkyCoord
from astropy.io import fits
from astropy.time import Time, TimeDelta
from astropy.wcs import WCS
from scipy.special import erf

from myraflib import Fits, _adv

Array = npt.NDArray[Any]

WIDTH, HEIGHT = 512, 400
GAIN, READNOISE = 1.5, 6.0  # electrons per ADU, and electrons
SITE = (36.82, 30.34, 2500.0)  # north, east and metres
TARGET = SkyCoord("20:20:00 +04:38:00", unit=(u.hourangle, u.deg))
SCALE = 0.6  # arcseconds per pixel

MESSAGES = {
    1: "`raw` is one night. How many images are there of each kind, filter and exposure? Which images have another "
       "size than the others? Which two object images have the widest stars, and how wide are they (FWHM) in pixels?",
    2: "Make a master zero, a master dark, and a master flat for each filter from `raw`, and correct the object "
       "images with them. Leave out the images of another size. Write the masters to `master`, and the images to "
       "`reduced` with the same names.",
    3: "The images in `cosmics` are single exposures with cosmic rays. Remove these and leave the stars as they are. "
       "Write the images to `clean` with the same names.",
    4: "In `wrong` the clock was one hour ahead, the filter `R` is called `Rc`, and `OBSERVER` is missing: it was A. "
       "Smith. Write right copies to `fixed` with the same names, and show what was done to the first one.",
    5: "The images in `dither` are shifted and turned against each other. Put them on the first one and combine them "
       "to `deep.fits`, with as little noise as possible. Make a picture `deep.png` with the stars marked.",
    6: "Find the stars on `deep.fits` and measure them with apertures of 3, 5 and 8 pixels radius. Write all to "
       "`stars.csv`. Show the ten brightest, and the level and the noise of the sky.",
    7: "Write `curve.csv` with the BJD (TDB) of the middle of each exposure of `series`, the airmass, and the "
       "difference in magnitude between the variable and the comparison star. How deep is the minimum, and when is "
       "it? The variable is at RA {variable[0]:.6f}, Dec {variable[1]:.6f} degrees, the comparison star at RA "
       "{comparison[0]:.6f}, Dec {comparison[1]:.6f} degrees. The observatory is at 36.82 north, 30.34 east, 2500 m.",
    8: "Where on `field.fits` are these three sky positions (RA and Dec in degrees), and what is the value of the "
       "pixel there? {places}. What are the sky positions of these three pixels, x and y counted from 0? {pixels}. "
       "Cut 200 x 200 pixels around the first position out of every image of `series`, bin them 2 x 2, and write them"
       " to `cut` with the same names. The sky positions must stay right.",
    9: "On `tonight.fits` is a star that is not on `last-year.fits`. Tonight the camera was turned by 90 degrees, the"
       " field is shifted by 12.5 and -8 pixels, and the exposure was twice as long. Where is the star on "
       "`last-year.fits`, and how bright is it? The star at x={reference[0]:.1f}, y={reference[1]:.1f} (counted from "
       "0) on `last-year.fits` has 14.20 mag.",
    10: "Make a picture `field.png` of `field.fits`, one pixel for each pixel of the image, and a FITS image "
        "`plate.fits` from `plate.png`. Make a video `series.mp4` of the images in `series` with 5 frames per second "
        "and the same grey levels in all, and in `frames` a FITS image with its time from every frame of "
        "`planet.avi`, which began at 2026-07-15T21:00:00.",
    11: "Make one cube `series-cube.fits` of the images in `series`, so that no time is lost, and split `cube.fits` "
        "into images, each with its own time, in `planes`.",
    12: "When does the star in the middle of `occultation.adv` vanish, and when does it come back?",
    13: "Which objects that have a name are on `horsehead.fits`?",
    14: "Correct the images in `trouble` with the masters, and write them to `out` with the same names. Do what can "
        "be done, replace nothing, and say what is wrong with the others.",
}


class Stars(NamedTuple):
    """Where stars are, counted from 0, and how many electrons each gives."""

    x: Array
    y: Array
    light: Array

    def at(self, x: Array, y: Array, times: float = 1.0) -> Stars:
        """Return the same stars at other places, and brighter by ``times``."""
        return Stars(x, y, self.light * times)

    def with_star(self, x: float, y: float, light: float) -> Stars:
        """Return these stars and one more."""
        return Stars(np.append(self.x, x), np.append(self.y, y), np.append(self.light, light))


class Out:
    """The two folders: images for the agent, and what is right about them."""

    def __init__(self, work: Path, truth: Path) -> None:
        self.work, self.truth = work, truth
        self.facts: dict[str, dict[str, Any]] = {}
        self.arrays: dict[str, Array] = {}
        for folder in (work, truth, truth / "messages"):
            folder.mkdir(parents=True)

    def write(self, name: str, data: Array, header: fits.Header) -> None:
        """Write an image for the agent."""
        path = self.work / name
        path.parent.mkdir(exist_ok=True)
        fits.writeto(path, data, header)

    def finish(self, **values: Any) -> None:
        """Write what is right, the messages, and what the files for the agent are like now."""
        self.facts["files"] = {path.relative_to(self.work).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                               for path in sorted(self.work.rglob("*")) if path.is_file()}
        (self.truth / "truth.json").write_text(json.dumps(self.facts, indent=1), encoding="utf-8")
        np.savez_compressed(self.truth / "truth.npz", allow_pickle=False, **self.arrays)
        for number, message in MESSAGES.items():
            text = message.format(**values) + "\n"
            (self.truth / "messages" / f"{number:02}.txt").write_text(text, encoding="utf-8")


# ----- the sky -----------------------------------------------------------------------------------------


def scatter(random: np.random.Generator, count: int, shape: tuple[int, int], faint: float, bright: float, apart: float,
            margin: float = 20, kept_free: tuple[tuple[float, float], ...] = ()) -> Stars:
    """Return ``count`` stars, none nearer than ``apart`` to another one or to a place that is ``kept_free``."""
    places = list(kept_free)
    while len(places) < count + len(kept_free):
        x, y = random.uniform(margin, shape[1] - margin), random.uniform(margin, shape[0] - margin)
        if all(np.hypot(x - a, y - b) >= apart for a, b in places):
            places.append((x, y))
    x, y = np.array(places[len(kept_free):]).T
    return Stars(x, y, np.exp(random.uniform(np.log(faint), np.log(bright), count)))


def draw(shape: tuple[int, int], stars: Stars, fwhm: float) -> Array:
    """Return the light of round stars, with exactly what falls on each pixel."""
    image, sigma = np.zeros(shape), fwhm / 2.354820
    reach = int(6 * sigma) + 2

    def parts(place: float, size: int) -> tuple[slice, Array]:
        first, last = max(round(place) - reach, 0), min(round(place) + reach + 1, size)
        edges = np.arange(first, max(first, last) + 1) - 0.5 - place
        return slice(first, max(first, last)), np.diff(erf(edges / sigma / np.sqrt(2)) / 2)

    for x, y, light in zip(stars.x, stars.y, stars.light, strict=True):
        (columns, across), (rows, up) = parts(x, shape[1]), parts(y, shape[0])
        image[rows, columns] += light * np.outer(up, across)
    return image


def corrected(random: np.random.Generator, light: Array) -> Array:
    """Return an image in ADU as it is after the correction, with the noise of ``light`` and of the camera."""
    return ((random.poisson(light) + random.normal(0, READNOISE, light.shape)) / GAIN).astype(np.float32)


def turned(x: Array, y: Array, degrees: float, dx: float, dy: float,
           middle: tuple[float, float]) -> tuple[Array, Array]:
    """Return places after a turn about ``middle``, counter-clockwise with row 0 at the bottom, and then a shift."""
    cos, sin = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    a, b = x - middle[0], y - middle[1]
    return middle[0] + cos * a - sin * b + dx, middle[1] + sin * a + cos * b + dy


def sky_axes(x: float, y: float, degrees: float) -> WCS:
    """Return the WCS of an image that is turned by ``degrees`` and has ``TARGET`` at the pixel ``x``, ``y``."""
    wcs, angle = WCS(naxis=2), np.radians(degrees)
    wcs.wcs.ctype, wcs.wcs.cunit = ["RA---TAN", "DEC--TAN"], ["deg", "deg"]
    wcs.wcs.crval, wcs.wcs.crpix = [TARGET.ra.deg, TARGET.dec.deg], [x + 1, y + 1]
    wcs.wcs.cdelt = [-SCALE / 3600, SCALE / 3600]
    wcs.wcs.pc = [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
    wcs.wcs.radesys = "ICRS"
    return wcs


def cards(kind: str, seconds: float, start: Time, band: str = "V", wcs: WCS | None = None, **more: Any) -> fits.Header:
    """Return the header of an image."""
    usual = {"IMAGETYP": kind, "EXPTIME": (seconds, "[s] exposure"), "FILTER": band,
             "DATE-OBS": (start.isot, "UTC, start of the exposure"), "OBSERVER": "B. Jones", "TELESCOP": "1 m",
             "GAIN": (GAIN, "electrons per ADU"), "RDNOISE": (READNOISE, "electrons")}
    header = fits.Header()
    for key, value in (usual | {key.replace("_", "-"): value for key, value in more.items()}).items():
        header[key] = value
    if wcs is not None:
        header.update(wcs.to_header())
    return header


class Camera:
    """A camera with a pattern in its zero level, hot pixels, and less light in the corners and behind dust."""

    def __init__(self, random: np.random.Generator) -> None:
        rows, columns = np.mgrid[:HEIGHT, :WIDTH]
        self.zero = 1000 + random.normal(0, 3, WIDTH) + 0.01 * rows
        self.dark = np.full((HEIGHT, WIDTH), 0.05)  # electrons per second
        hot = random.integers(0, HEIGHT * WIDTH, 300)
        self.dark.flat[hot] += random.uniform(2, 15, 300)
        away = ((columns - WIDTH / 2) ** 2 + (rows - HEIGHT / 2) ** 2) / (WIDTH ** 2 + HEIGHT ** 2) * 4
        self.response = {}
        for band, corner in (("V", 0.25), ("R", 0.18)):
            response = (1 - corner * away) * random.normal(1, 0.01, (HEIGHT, WIDTH))
            for _ in range(4):  # rings of dust
                x, y, radius = random.uniform(40, 360), random.uniform(40, 360), random.uniform(8, 16)
                response *= 1 - 0.08 * np.exp(-((np.hypot(columns - x, rows - y) - radius) / 3) ** 2)
            self.response[band] = response

    def expose(self, random: np.random.Generator, seconds: float, light: Array | float = 0.0, band: str = "V") -> Array:
        """Return a raw image."""
        electrons = random.poisson(light * self.response[band] + self.dark * seconds)
        data = (electrons + random.normal(0, READNOISE, electrons.shape)) / GAIN + self.zero
        return np.round(data).clip(0, 65535).astype(np.uint16)

    def noise(self, light: Array, seconds: float, band: str) -> Array:
        """Return the noise of a corrected image, in electrons, without that of the masters."""
        response = self.response[band]
        noise: Array = np.sqrt(light * response + self.dark * seconds + READNOISE ** 2) / response
        return noise


# ----- the tasks ---------------------------------------------------------------------------------------


def one_night(out: Out, random: np.random.Generator, camera: Camera) -> None:
    """Tasks 1 and 2: a night with two filters, two images that are smaller, and two with wide stars."""
    start, number = Time("2026-07-15T17:40:00", precision=3), 0
    names: dict[str, list[str]] = {}

    def add(data: Array, kind: str, seconds: float, band: str = "V", window: bool = False, **more: Any) -> str:
        nonlocal number, start
        number, name = number + 1, f"IMG_{number + 1:04}.fits"
        out.write(f"raw/{name}", data[100:300, 120:376] if window else data, cards(kind, seconds, start, band, **more))
        start += TimeDelta(seconds + 25.4, format="sec")
        names.setdefault("small" if window else kind, []).append(name)
        return name

    for each in range(7):
        add(camera.expose(random, 0), "zero", 0.0, window=each == 2)
    for band, seconds, count in (("V", 5.0, 5), ("R", 3.0, 4)):
        for each in range(count):
            level = 30000.0 * (1 - 0.08 * each)  # the twilight fades
            add(camera.expose(random, seconds, level, band), "flat", seconds, band)
    stars, widths, exposures, fields = scatter(random, 45, (HEIGHT, WIDTH), 4e3, 3e5, 16), {}, {}, {}
    start = Time("2026-07-15T20:02:11.5", precision=3)
    plan = [(band, 0.7 * step) for step in range(5) for band in ("V", "R")] + [("V", 3.5)]
    for each, (band, moved) in enumerate(plan):
        seconds, sky = (120.0, 700.0) if band == "V" else (60.0, 900.0)
        fwhm = {3: 4.7, 8: 5.8}.get(each, 3.1 + 0.05 * (each % 4))
        light = sky + draw((HEIGHT, WIDTH), stars.at(stars.x + moved, stars.y - moved), fwhm)
        name = add(camera.expose(random, seconds, light, band), "object", seconds, band, each == 6, OBJECT="HU Aqr")
        widths[name] = float(np.hypot(fwhm, 2.354820 / np.sqrt(12)))  # wider by the size of a pixel
        if each != 6:
            fields[name], exposures[name] = light.astype(np.float32), (seconds, band)
    start = Time("2026-07-16T02:10:00", precision=3)
    for _ in range(5):
        add(camera.expose(random, 120.0), "dark", 120.0)
    wide = sorted(widths, key=lambda name: -widths[name])[:2]
    out.facts["look"] = {
        "groups": [["zero", "", 0, 7], ["dark", "", 120, 5], ["flat", "V", 5, 5], ["flat", "R", 3, 4],
                   ["object", "V", 120, 6], ["object", "R", 60, 5]],
        "small": names["small"], "wide": {name: widths[name] for name in wide}}
    out.facts["night"] = {"names": sorted(fields)}
    for name, field in fields.items():
        out.arrays[f"night {name}"] = field
        out.arrays[f"night noise {name}"] = camera.noise(field, *exposures[name]).astype(np.float32)
    out.arrays["night hot"] = camera.dark > 1


def cosmic_rays(out: Out, random: np.random.Generator) -> None:
    """Task 3: corrected images with cosmic rays, short and long ones."""
    stars = scatter(random, 40, (HEIGHT, WIDTH), 5e3, 2e5, 20)
    for number in range(1, 4):
        light = 300 + draw((HEIGHT, WIDTH), stars.at(stars.x + number, stars.y - number), 3.5)
        before = corrected(random, light)
        rays = np.zeros((HEIGHT, WIDTH), np.uint8)
        hit = before.copy()
        for ray in range(1, 61):
            x, y, angle = random.uniform(5, WIDTH - 5), random.uniform(5, HEIGHT - 5), random.uniform(0, 2 * np.pi)
            steps = np.arange(0, random.choice([1, 2, 3, 5, 8, 14]), 0.5)
            columns, rows = (np.round(place + steps * way).astype(int) for place, way in
                             ((x, np.cos(angle)), (y, np.sin(angle))))
            inside = (columns >= 0) & (columns < WIDTH) & (rows >= 0) & (rows < HEIGHT)
            track = np.unique(np.stack([rows[inside], columns[inside]]), axis=1)
            hit[track[0], track[1]] += random.uniform(400, 5000) * random.uniform(0.7, 1.3, track.shape[1]) / GAIN
            rays[track[0], track[1]] = ray
        name = f"c{number}.fits"
        out.write(f"cosmics/{name}", hit, cards("object", 300.0, Time(f"2026-07-15T22:{number}0:00", precision=3)))
        out.arrays |= {f"cosmics {name}": before, f"cosmics rays {name}": rays,
                       f"cosmics noise {name}": (np.sqrt(light + READNOISE ** 2) / GAIN).astype(np.float32)}
    out.facts["cosmics"] = {"x": stars.x.tolist(), "y": stars.y.tolist(), "light": stars.light.tolist()}


def wrong_headers(out: Out, random: np.random.Generator) -> None:
    """Task 4: the clock was ahead, in one image over midnight; two images are in V."""
    times = ["2026-07-15T21:47:12.300", "2026-07-15T22:31:05.120", "2026-07-15T23:20:44.007", "2026-07-16T00:15:30.950"]
    right = {}
    for number, (time, band) in enumerate(zip(times, ("R", "V", "R", "V"), strict=True), start=1):
        ahead = Time(time, precision=3) + TimeDelta(3600, format="sec")
        header = cards("object", 60.0, ahead, "Rc" if band == "R" else band, OBJECT="HU Aqr")
        del header["OBSERVER"]
        out.write(f"wrong/w{number}.fits", (random.poisson(500, (90, 120)) + 1000).astype(np.uint16), header)
        right[f"w{number}.fits"] = {"DATE-OBS": time, "FILTER": band, "OBSERVER": "A. Smith"}
    out.facts["headers"] = right


def dithered(out: Out, random: np.random.Generator) -> None:
    """Tasks 5 and 6: eight images of one field, shifted and turned."""
    shape, middle, count, sky = (HEIGHT, WIDTH), ((WIDTH - 1) / 2, (HEIGHT - 1) / 2), 8, 400.0
    stars = scatter(random, 60, shape, 1500, 4e5, 22, margin=6)
    rows, columns = np.mgrid[:HEIGHT, :WIDTH]
    everywhere = np.ones(shape, bool)
    for number in range(count):
        turn, dx, dy = random.uniform((-2.5, -14, -14), (2.5, 14, 14)) if number else (0.0, 0.0, 0.0)
        moved = stars.at(*turned(stars.x, stars.y, turn, dx, dy, middle))
        x, y = turned(columns, rows, turn, dx, dy, middle)
        everywhere &= (x >= 4) & (x <= WIDTH - 5) & (y >= 4) & (y <= HEIGHT - 5)
        time = Time("2026-07-15T20:30:00", precision=3) + TimeDelta(200 * number, format="sec")
        out.write(f"dither/d{number + 1}.fits", corrected(random, sky + draw(shape, moved, 4.5)),
                  cards("object", 180.0, time, OBJECT="HU Aqr"))
    out.arrays["deep everywhere"] = everywhere
    out.facts["deep"] = {"x": stars.x.tolist(), "y": stars.y.tolist(), "light": stars.light.tolist(), "count": count,
                         "sky": sky / GAIN, "noise": float(np.sqrt(sky + READNOISE ** 2) / GAIN), "gain": GAIN}


def a_series(out: Out, random: np.random.Generator) -> dict[str, tuple[float, float]]:
    """Task 7: a variable star, with its minimum, while the field drifts and the sky gets brighter."""
    shape, count, seconds = (HEIGHT, WIDTH), 30, 60.0
    places = (232.4, 187.7), (331.2, 251.9)
    others = scatter(random, 40, shape, 5e3, 3e5, 30, kept_free=places)
    first = Time("2026-07-15T19:30:04.250", precision=3)
    gaps = np.cumsum([0.0] + [240 + random.uniform(-9, 9) + (420 if each == 11 else 0) for each in range(1, count)])
    deepest, wide, depth = float(gaps[17] + 71.3), 1080.0, 0.45  # seconds, seconds and magnitudes
    starts, facts = [], []
    axes = sky_axes(255.5, 199.5, 3.0)
    variable, comparison = ((float(ra), float(dec)) for ra, dec in axes.wcs_pix2world(places, 0))
    site = EarthLocation.from_geodetic(SITE[1], SITE[0], SITE[2])
    star = SkyCoord(*variable, unit="deg")
    for number, gap in enumerate(gaps):
        dx, dy = 0.7 * number, -0.4 * number
        start = first + TimeDelta(gap, format="sec")
        start = Time(start.isot, precision=3)  # what the header says
        fainter = depth * np.exp(-((gap + seconds / 2 - deepest) / wide) ** 2)
        stars = others.with_star(*places[0], 1e6 * 10 ** (-0.4 * fainter)).with_star(*places[1], 8e5)
        light = 300 + 7.0 * number + draw(shape, stars.at(stars.x + dx, stars.y + dy), 3.6)
        wcs = sky_axes(255.5 + dx, 199.5 + dy, 3.0)
        out.write(f"series/s{number + 1:02}.fits", corrected(random, light),
                  cards("object", seconds, start, wcs=wcs, OBJECT="HU Aqr"))
        middle = Time(start + TimeDelta(seconds / 2, format="sec"), location=site)
        up = star.transform_to(AltAz(obstime=middle, location=site)).alt.rad
        bjd = middle.tdb + middle.light_travel_time(star, "barycentric", ephemeris="builtin")
        starts.append(start.isot)
        facts.append([float(bjd.jd), float(1 / np.sin(up)), float(fainter - 2.5 * np.log10(1e6 / 8e5))])
    least = Time(first + TimeDelta(deepest, format="sec"), location=site)
    least_bjd = least.tdb + least.light_travel_time(star, "barycentric", ephemeris="builtin")
    out.facts["curve"] = {"starts": starts, "rows": facts, "depth": depth, "bjd": float(least_bjd.jd),
                          "utc": least.isot}
    return {"variable": variable, "comparison": comparison}


def pixels_and_sky(out: Out, random: np.random.Generator) -> dict[str, str]:
    """Task 8: positions on one image with a WCS, which is turned the other way than ``series``."""
    axes = sky_axes(249.0, 204.0, -12.0)
    stars = scatter(random, 50, (HEIGHT, WIDTH), 5e3, 4e5, 14)
    data = np.round(corrected(random, 450 + draw((HEIGHT, WIDTH), stars, 3.4))).clip(0, 65535).astype(np.uint16)
    out.write("field.fits", data,
              cards("object", 120.0, Time("2026-07-14T21:12:00", precision=3), wcs=axes, OBJECT="HU Aqr"))
    series = sky_axes(255.5, 199.5, 3.0)
    first = series.wcs_pix2world([[230.2, 185.3]], 0)[0]  # near the middle of all images of the series
    near = axes.wcs_world2pix([first], 0)[0]
    wanted = [near, (float(stars.x[0]), float(stars.y[0])), (421.31, 88.74)]
    sky = [[round(float(value), 7) for value in axes.wcs_pix2world([place], 0)[0]] for place in wanted]
    places = [[float(value) for value in axes.wcs_world2pix([place], 0)[0]] for place in sky]
    pixels = [[100, 50], [256, 199], [417, 333]]
    out.facts["sky"] = {
        "sky": sky, "places": places, "values": [int(data[round(y), round(x)]) for x, y in places], "pixels": pixels,
        "pixels_sky": [[float(value) for value in axes.wcs_pix2world([pixel], 0)[0]] for pixel in pixels],
        "scale": SCALE}
    return {"places": "; ".join(f"{ra:.7f} {dec:+.7f}" for ra, dec in sky),
            "pixels": "; ".join(f"({x}, {y})" for x, y in pixels)}


def a_new_star(out: Out, random: np.random.Generator) -> dict[str, tuple[float, float]]:
    """Task 9: the same field twice, turned, shifted and with twice the light, and one star more."""
    size, middle = 480, (239.5, 239.5)
    new, light = (296.4, 171.8), 2.5e4
    reference = (180.0, 260.0)
    stars = scatter(random, 45, (size, size), 4e3, 2e5, 24, kept_free=(new, reference)).with_star(*reference, 2e5)
    out.write("last-year.fits", corrected(random, 400 + draw((size, size), stars, 3.6)),
              cards("object", 100.0, Time("2025-07-20T21:00:00", precision=3), OBJECT="field 7"))
    seen = stars.with_star(*new, light)
    seen = seen.at(*turned(seen.x, seen.y, 90, 12.5, -8, middle), 2.0)
    out.write("tonight.fits", corrected(random, 800 + draw((size, size), seen, 3.8)),
              cards("object", 200.0, Time("2026-07-15T21:00:00", precision=3), OBJECT="field 7"))
    out.facts["new star"] = {"place": new, "magnitude": float(14.2 - 2.5 * np.log10(light / 2e5))}
    return {"reference": reference}


def pictures_and_videos(out: Out, random: np.random.Generator) -> None:
    """Task 10: a scan of a plate, where stars are dark, in colour; and a video of a planet that moves."""
    stars = scatter(random, 25, (200, 300), 200, 4000, 15)
    plate = (225 + random.normal(0, 4, (200, 300)) - draw((200, 300), stars, 4)).clip(0, 255).astype(np.uint8)
    cv2.imwrite(str(out.work / "plate.png"), np.stack([plate, plate, plate], axis=-1))
    out.arrays["plate"] = plate  # as other programs show it: the first row at the top
    video = cv2.VideoWriter(str(out.work / "planet.avi"), cv2.VideoWriter.fourcc(*"MJPG"), 10.0, (160, 120))
    rows, columns = np.mgrid[:120, :160]
    middles = []
    for number in range(12):
        x, y = 40 + 6 * number, 30 + 2 * number
        disk = 180 / (1 + np.exp(np.hypot(columns - x, rows - y) - 14)) + 20
        frame = (disk + random.normal(0, 3, disk.shape)).clip(0, 255).astype(np.uint8)
        video.write(np.stack([frame, frame, frame], axis=-1))
        middles.append([x, y])
    video.release()
    out.facts["pictures"] = {"middles": middles, "start": "2026-07-15T21:00:00", "step": 0.1}


def a_cube(out: Out, random: np.random.Generator) -> None:
    """Task 11: a cube of a fast camera, with a time axis."""
    planes = (random.poisson(300, (10, 90, 120)) + 40 * np.arange(10)[:, None, None]).astype(np.int16)
    header = cards("object", 0.5, Time("2026-07-15T21:30:10.200", precision=3), OBJECT="HU Aqr", CTYPE3="TIME",
                   CUNIT3="s", CRPIX3=1.0, CRVAL3=0.0, CDELT3=0.5)
    out.write("cube.fits", planes, header)
    out.arrays["cube"] = planes
    out.facts["cubes"] = {"start": "2026-07-15T21:30:10.200", "step": 0.5}


def an_occultation(out: Out, random: np.random.Generator) -> None:
    """Task 12: the star in the middle is gone for 34 frames of 0.2 s."""
    start, step, gone, back = Time("2026-07-15T22:14:07.350", precision=3), 0.2, 44, 78
    stars = Stars(np.array([79.6, 33.2, 121.5]), np.array([60.3, 88.4, 25.7]), np.array([1500.0, 2600.0, 1900.0]))
    tags = {"FSTF-TYPE": "ADV", "ADV-VERSION": "2", "RECORDER-SOFTWARE": "Recorder", "WIDTH": "160", "HEIGHT": "120",
            "BITPIX": "8", "CAMERA-MODEL": "camera", "RECORDER-SOFTWARE-VERSION": "1.0"}
    with open(out.work / "occultation.adv", "wb") as stream:
        file = _adv.AdvWriter(stream, 160, 120, 8, tags)
        for number in range(120):
            shown = stars.light * [0.0 if gone <= number < back else 1.0, 1.0, 1.0]
            data = 20 + draw((120, 160), stars._replace(light=shown), 3.5) + random.normal(0, 3, (120, 160))
            time = start + TimeDelta(step * number, format="sec")
            file.add(data.round().clip(0, 255).astype(np.uint8), _adv.nanoseconds(time), round(step * 1e9), {})
        file.finish()
    out.facts["occultation"] = {"step": step, "times": [
        (start + TimeDelta(step * number, format="sec")).isot for number in (gone, back)]}


def trouble(out: Out, random: np.random.Generator, camera: Camera) -> None:
    """Task 14: four good raw images, one that is damaged, corrected before, of another size, and there already."""
    stars = scatter(random, 45, (HEIGHT, WIDTH), 4e3, 3e5, 16)
    good, seconds = ("t1.fits", "t2.fits", "t4.fits", "t8.fits"), 120.0
    window = np.s_[100:300, 120:376]  # the header does not say so, but the hot pixels show it
    for number in range(1, 9):
        name, light = f"t{number}.fits", 700 + draw((HEIGHT, WIDTH), stars.at(stars.x + number, stars.y), 3.2)
        header = cards("object", seconds, Time(f"2026-07-16T00:{3 * number:02}:00", precision=3), OBJECT="HU Aqr")
        raw = camera.expose(random, seconds, light)
        done = header.copy()
        done.update({key: f"Jul 16  9:12 {what} with master/{kind}.fits" for key, what, kind in (
            ("ZEROCOR", "Zero level correction", "zero"), ("DARKCOR", "Dark count correction", "dark"),
            ("FLATCOR", "Flat field correction", "flat"))} | {"CCDPROC": "Jul 16  9:12 CCD processing done"})
        ready = ((raw - camera.zero) * GAIN - camera.dark * seconds) / camera.response["V"] / GAIN
        if number == 5:
            out.write(f"trouble/{name}", ready.astype(np.float32), done)
        else:
            out.write(f"trouble/{name}", raw[window] if number == 6 else raw, header)
        if number == 7:
            out.write(f"out/{name}", ready.astype(np.float32), done)
        if name in good or number == 6:
            part = window if number == 6 else ...
            out.arrays[f"trouble {name}"] = light[part].astype(np.float32)
            out.arrays[f"trouble noise {name}"] = camera.noise(light, seconds, "V")[part].astype(np.float32)
            out.arrays[f"trouble hot {name}"] = (camera.dark > 1)[part]
    damaged = out.work / "trouble" / "t3.fits"
    damaged.write_bytes(damaged.read_bytes()[:150000])
    out.facts["trouble"] = {"names": good, "damaged": "t3.fits", "corrected": "t5.fits", "small": "t6.fits",
                            "there": "t7.fits"}


def make(work: Path, truth: Path) -> None:
    """Write the images for all tasks to ``work``, and what is right to ``truth``; both are new folders."""
    out = Out(work, truth)

    def random(number: int) -> np.random.Generator:
        """Return the numbers of one task, so that a change to another one leaves its images as they are."""
        return np.random.default_rng([216, number])

    camera = Camera(random(0))
    one_night(out, random(2), camera)
    simple: tuple[Callable[[Out, np.random.Generator], None], ...] = (
        cosmic_rays, wrong_headers, dithered, pictures_and_videos, a_cube, an_occultation)
    for number, task in zip((3, 4, 5, 10, 11, 12), simple, strict=True):
        task(out, random(number))
    values = a_series(out, random(7)) | pixels_and_sky(out, random(8)) | a_new_star(out, random(9))
    trouble(out, random(14), camera)
    sample = Fits.sample()
    out.write("horsehead.fits", sample.data(), sample.pure_header())
    out.finish(**values)


def main() -> None:
    """Make the images."""
    parser = argparse.ArgumentParser(description="Make the images for the tasks of issue #216.")
    parser.add_argument("work", type=Path, help="a new folder for what an agent gets")
    parser.add_argument("truth", type=Path, help="a new folder for the messages and what is right; no agent may see it")
    options = parser.parse_args()
    make(options.work, options.truth)


if __name__ == "__main__":
    main()
