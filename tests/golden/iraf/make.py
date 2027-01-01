"""Make the inputs of the reference set, run IRAF on them, and save its outputs beside this file.

Needs IRAF (``irafcl``) with ``noao``; the tests do not. The geometry outputs were made earlier, see the README.

    python make.py

The inputs are saved too, so the tests do not depend on numpy's random numbers. All stars and skies are made up.
"""

import csv
import os
import subprocess
import tempfile
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
from astropy.io import fits

HERE = Path(__file__).parent
EXPOSURES = (10.0, 12.0, 9.0, 15.0, 8.0, 10.5, 14.0)
DARKTIMES = (10.2, 12.2, 9.3, 15.1, 8.2, 10.9, 14.3)

TIMES = [  # DATE-OBS, EXPTIME, RA, DEC
    ("2014-07-24T20:36:03.59", 5.0, "20:20:00.458", "+04:37:56.50"),
    ("1999-12-31T23:55:00.00", 1200.0, "05:41:00.00", "-02:27:00.0"),
    ("2005-04-02T01:10:30.25", 300.0, "11:03:52.20", "+61:45:03.7"),
    ("2010-09-15T19:00:00.00", 3600.0, "18:36:56.34", "-23:54:17.0"),
    ("2024-02-29T18:20:15.50", 60.0, "02:31:49.09", "+89:15:50.8"),
    ("2026-12-26T03:30:00.00", 900.0, "12:30:49.42", "+12:23:28.0"),
]

SKIES = (-35, 20, 60, 0, -50, 45, 10, 80, -15, 30, -60, 5)  # what the images with stars have more, and for how long
SKY_EXPOSURES = (10.0, 10.4, 9.7, 10.2, 9.8, 10.1, 10.6, 9.9, 10.0, 10.3, 9.6, 10.2)
STARS = [(20.0, 4.0, 900.0), (62.5, 4.5, 4000.0), (100.0, 3.0, 2000.0), (131.0, 5.0, 6000.0)]  # x, y, brightest pixel

# Counted from 0: 5 and 3 pixels from the first and second star, the middle of the sixth, in the ring of the fourth.
BAD_PIXELS = [(25, 19), (49, 20), (55, 53), (33, 46)]


def write(folder: Path, name: str, data: Any, **cards: Any) -> None:
    """Write ``data`` to ``name``.fits in ``folder``, with ``cards`` in the header (``_`` for ``-``)."""
    header = fits.Header([(key.replace("_", "-"), value) for key, value in cards.items()])
    fits.PrimaryHDU(data, header).writeto(folder / f"{name}.fits")


def iraf(folder: Path, script: str) -> None:
    """Run ``script`` in ``folder``, with a home of its own so that no setting of the user is used."""
    env = {key: value for key, value in os.environ.items() if key not in ("DISPLAY", "IRAFARCH")}
    env.update(HOME=str(folder), TERM="dumb")
    subprocess.run(["mkiraf", "--init"], cwd=folder, env=env, check=True, capture_output=True)
    done = subprocess.run(["irafcl", "-f", str(HERE / script)], cwd=folder, env=env, check=True, capture_output=True,
                          text=True)
    print(f"{script}: {(done.stdout + done.stderr).strip()[-600:]}")


def keep(folder: Path, target: Path, names: list[str]) -> None:
    """Save the pixels of the images ``names`` as float32 arrays in ``target``."""
    for name in names:
        np.save(target / f"{name}.npy", fits.getdata(folder / f"{name}.fits").astype(np.float32))


def cases() -> list[tuple[Any, ...]]:
    """The runs of ``combine``: name, images, reject, scale, method, masks, nlow, nhigh, nkeep, lsigma, hsigma,
    blank, zero."""
    rows: list[tuple[Any, ...]] = []
    for images, reject, scale, method in product(("real", "short"), ("none", "minmax", "avsigclip"),
                                                 ("none", "mode", "median", "mean", "exposure"), ("average", "median")):
        rows.append((f"{images}_{reject}_{scale}_{method}", images, reject, scale, method, "none", 1, 1, 1, 3.0, 3.0,
                     0.0))
    for reject, scale, method in product(("none", "minmax", "avsigclip"), ("none", "mode"), ("average", "median")):
        rows.append((f"masked_{reject}_{scale}_{method}", "real", reject, scale, method, "goodvalue", 1, 1, 1, 3.0, 3.0,
                     -7.0))
    for images, reject in product(("real", "short"), ("none", "minmax", "avsigclip")):
        rows.append((f"{images}_{reject}_none_sum", images, reject, "none", "sum", "none", 1, 1, 1, 3.0, 3.0, 0.0))
    for method in ("average", "median"):
        rows += [
            (f"minmax_2_1_{method}", "real", "minmax", "none", method, "none", 2, 1, 1, 3.0, 3.0, 0.0),
            (f"minmax_0_3_{method}", "real", "minmax", "mode", method, "none", 0, 3, 1, 3.0, 3.0, 0.0),
            (f"clip_tight_{method}", "real", "avsigclip", "mode", method, "none", 1, 1, 1, 1.5, 1.0, 0.0),
            (f"clip_keep5_{method}", "real", "avsigclip", "mode", method, "none", 1, 1, 5, 1.5, 1.0, 0.0),
            (f"clip_reject2_{method}", "real", "avsigclip", "none", method, "none", 1, 1, -2, 1.5, 1.0, 0.0),
            (f"clip_three_{method}", "three", "avsigclip", "none", method, "none", 1, 1, 1, 1.0, 1.0, 0.0),
            (f"clip_two_{method}", "two", "avsigclip", "mode", method, "none", 1, 1, 1, 1.0, 1.0, 0.0),
        ]
    for method in ("average", "median"):
        rows += [
            (f"stars_{method}", "stars", "avsigclip", "none", method, "none", 1, 1, 1, 3.0, 3.0, 0.0),
            (f"stars_keep5_{method}", "stars", "avsigclip", "none", method, "none", 1, 1, 5, 1.5, 1.0, 0.0),
            (f"stars_masked_{method}", "stars", "avsigclip", "none", method, "goodvalue", 1, 1, 1, 3.0, 3.0, -7.0),
        ]
    rows = [(*row, "none") for row in rows]
    for images, reject, method in product(("real", "whole"), ("none", "minmax", "avsigclip"), ("average", "median")):
        rows.append((f"{images}_{reject}_zero_{method}", images, reject, "none", method, "none", 1, 1, 1, 3.0, 3.0, 0.0,
                     "median"))
    for images, reject, (scale, zero) in product(("real", "whole"), ("none", "avsigclip"), (
            ("mode", "mean"), ("exposure", "median"), ("median", "mode"))):
        rows.append((f"{images}_{reject}_{scale}_zero_{zero}", images, reject, scale, "average", "none", 1, 1, 1, 3.0,
                     3.0, 0.0, zero))
    for method in ("average", "median"):
        rows += [
            (f"sky_{method}", "sky", "avsigclip", "none", method, "none", 1, 1, 1, 3.0, 3.0, 0.0, "median"),
            (f"sky_masked_{method}", "sky", "avsigclip", "none", method, "goodvalue", 1, 1, 1, 3.0, 3.0, -7.0,
             "median"),
            (f"sky_exposure_{method}", "sky", "avsigclip", "exposure", method, "goodvalue", 1, 1, 1, 3.0, 3.0, -7.0,
             "median"),
            (f"sky_keep5_{method}", "sky", "avsigclip", "exposure", method, "none", 1, 1, 5, 1.5, 1.0, 0.0, "mode"),
        ]
    return rows


def aligned_stars() -> tuple[Any, Any]:
    """Return twelve images with stars that are not quite at the same place, and what lies beyond the border of each.

    At the edge of a star the values of a pixel lie far apart, and clipping leaves out more low ones than it keeps.
    """
    rng = np.random.default_rng(303)
    rows, columns = np.indices((9, 150))
    images, beyond = [], []
    for _ in range(12):
        dx, dy = rng.normal(0, 0.4, 2)
        light = sum(peak * np.exp(-((columns - x - dx) ** 2 + (rows - y - dy) ** 2) / 4.5) for x, y, peak in STARS)
        images.append(rng.normal(rng.uniform(190, 210) + light, np.sqrt(200 + light)))
        left, top = rng.integers(0, 5, 2)
        beyond.append((columns < left) | (rows >= 9 - top))
    return np.array(images, np.float32), np.array(beyond)


def combine(folder: Path) -> None:
    target, rng = HERE / "combine", np.random.default_rng(158)
    shape = (7, 24, 32)
    outliers = np.where(rng.random(shape) < 0.04, rng.uniform(200, 5000, shape), 0)
    outliers -= np.where(rng.random(shape) < 0.02, rng.uniform(150, 700, shape), 0)
    ramp = 1 + 0.1 * np.arange(32) / 32
    levels = np.array([1000, 1080, 930, 1240, 870, 1010, 1150])[:, None, None]  # scales more than 10% from 1
    near = np.array([1000, 1020, 990, 1040, 975, 1010, 1030])[:, None, None]  # and within 10%
    real = (rng.normal(levels * ramp, np.sqrt(levels) / 1.3) + outliers).astype(np.float32)
    short = np.round(rng.normal(near * ramp, np.sqrt(near) / 1.3) + outliers).astype(np.int16)
    masks = rng.random(shape) < 0.2
    masks[:, 3, 5] = True  # a pixel without any value
    masks[1:, 10, 20] = True  # and one with a single value
    np.save(target / "input_real.npy", real)
    np.save(target / "input_short.npy", short)
    np.save(target / "input_masks.npy", masks)
    for k in range(7):
        cards: dict[str, Any] = {"EXPTIME": EXPOSURES[k], "DARKTIME": DARKTIMES[k]}
        write(folder, f"m{k + 1}", masks[k].astype(np.int16))
        write(folder, f"r{k + 1}", real[k], **cards, BPM=f"m{k + 1}.pl")
        write(folder, f"s{k + 1}", short[k], **cards, BPM=f"m{k + 1}.pl")
        write(folder, f"w{k + 1}", short[k].astype(np.float32), **cards, BPM=f"m{k + 1}.pl")
    stars, borders = aligned_stars()
    np.save(target / "input_stars.npy", stars)
    np.save(target / "input_borders.npy", borders)
    for k in range(12):
        write(folder, f"b{k + 1}", borders[k].astype(np.int16))
        write(folder, f"a{k + 1}", stars[k], EXPTIME=10.0, BPM=f"b{k + 1}.pl")
        write(folder, f"c{k + 1}", stars[k] + np.float32(SKIES[k]), EXPTIME=SKY_EXPOSURES[k], BPM=f"b{k + 1}.pl")
    for name, prefix, count in (("real", "r", 7), ("short", "s", 7), ("whole", "w", 7), ("three", "r", 3),
                                ("two", "r", 2), ("stars", "a", 12), ("sky", "c", 12)):
        (folder / f"{name}.lis").write_text("".join(f"{prefix}{k + 1}.fits\n" for k in range(count)))
    text = "".join(" ".join(map(str, row)) + "\n" for row in cases())
    (folder / "cases.txt").write_text(text)
    (target / "cases.txt").write_text(text)
    iraf(folder, "combine.cl")
    presets = [f"{task}_{images}" for task in ("zerocombine", "darkcombine", "flatcombine")
               for images in ("real", "short")]
    keep(folder, target, [row[0] for row in cases()] + presets)
    with open(target / "headers.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow(["name", "ncombine", "exptime", "darktime"])
        for name in presets + ["real_minmax_mode_average", "real_none_exposure_median"]:
            header = fits.getheader(folder / f"{name}.fits")
            table.writerow([name, header["NCOMBINE"], header["EXPTIME"], header["DARKTIME"]])


def ccdproc(folder: Path) -> None:
    target, rng = HERE / "ccdproc", np.random.default_rng(159)
    shape = (24, 32)
    zero = rng.normal(300, 3, shape).astype(np.float32)
    dark = rng.gamma(4, 5, shape).astype(np.float32)
    flat = (20000 * (1 - 0.3 * np.hypot(*(np.indices(shape) - np.array([12, 16])[:, None, None])) / 20)
            * rng.normal(1, 0.02, shape)).astype(np.float32)
    science = rng.poisson(300 + 2500 * flat / flat.mean()).astype(np.uint16)
    science[5, 5:9] = 60000  # above 32767: unsigned pixels
    for name, data in (("science", science), ("zero", zero), ("dark", dark), ("flat", flat)):
        np.save(target / f"{name}.npy", data)
    write(folder, "science", science, IMAGETYP="object", EXPTIME=60.0, DARKTIME=61.0)
    write(folder, "exposed", science, IMAGETYP="object", EXPTIME=60.0)
    write(folder, "zero", zero, IMAGETYP="zero", EXPTIME=0.0)
    write(folder, "dark", dark, IMAGETYP="dark", EXPTIME=90.0, DARKTIME=91.5, ZEROCOR="done")
    write(folder, "dark2", dark, IMAGETYP="dark", EXPTIME=90.0, ZEROCOR="done")
    write(folder, "flat", flat, IMAGETYP="flat", EXPTIME=2.0, ZEROCOR="done", DARKCOR="done")
    iraf(folder, "ccdproc.cl")
    keep(folder, target, ["zero_only", "dark_only", "dark_exptime", "dark_mixed", "flat_only", "all"])


def flats(folder: Path) -> None:
    """Flats with a dead column, two rows without light and a pixel that is always 0; the zero is ``ccdproc``'s."""
    target, rng = HERE / "flats", np.random.default_rng(157)
    zero = np.load(HERE / "ccdproc" / "zero.npy")
    rows, cols = np.indices(zero.shape)
    light = 1 - 0.3 * np.hypot(rows - 12, cols - 16) / 20
    light[:, 7] = light[:2] = 0
    levels = np.array([9000, 9900, 8300, 11000, 9400])[:, None, None]
    raw = rng.poisson(levels * light) + np.round(rng.normal(zero, 3, (5, *zero.shape)))
    raw[:, 15, 20] = 0
    raw[2, 18, 25] = 60000  # a cosmic ray
    raw = raw.astype(np.uint16)
    corrected = raw.astype(np.float64) - zero
    normalised = (corrected / corrected.mean(axis=(1, 2), keepdims=True)).astype(np.float32)
    np.save(target / "input_raw.npy", raw)
    np.save(target / "input_normalised.npy", normalised)
    write(folder, "zero", zero, IMAGETYP="zero", EXPTIME=0.0)
    for prefix, images in (("a", raw), ("b", raw), ("n", normalised)):
        for k, image in enumerate(images, 1):
            write(folder, f"{prefix}{k}", image, IMAGETYP="flat", EXPTIME=5.0)
        (folder / f"{prefix}.lis").write_text("".join(f"{prefix}{k}.fits\n" for k in range(1, 6)))
    iraf(folder, "flats.cl")
    keep(folder, target, ["minreplace_1", "minreplace_400", "normalised"])


def phot(folder: Path) -> None:
    target, rng = HERE / "phot", np.random.default_rng(160)
    height, width = 70, 90
    stars = [  # x, y counted from 0, electrons, and how far off the given position is
        (20.30, 18.70, 90000, 0.0, 0.0), (45.85, 20.15, 30000, 0.4, -0.3), (70.50, 22.50, 9000, -0.5, 0.5),
        (22.10, 45.60, 4000, 0.2, 0.1), (47.00, 47.00, 250000, 0.6, 0.6), (55.40, 52.80, 20000, 0.0, 0.0),
        (74.60, 48.20, 60000, 1.4, 0.9), (84.70, 60.30, 40000, 0.1, 0.0), (3.20, 64.90, 40000, 0.0, 0.2),
        (33.00, 33.00, -6000, 0.0, 0.0), (120.0, 30.0, 0, 0.0, 0.0), (60.30, 36.20, 50000, 0.8, -0.8),
    ]
    rows, cols = np.indices((height, width))
    light = np.full((height, width), 400.0) + 0.3 * cols
    for x, y, total, _, _ in stars:
        light += total / (2 * np.pi * 1.5 ** 2) * np.exp(-((cols - x) ** 2 + (rows - y) ** 2) / (2 * 1.5 ** 2))
    image = ((rng.poisson(np.clip(light, 0, None)) + rng.normal(0, 5, light.shape)) / 2).astype(np.float32)
    np.save(target / "input.npy", image)
    given = np.array([(x + dx, y + dy) for x, y, _, dx, dy in stars])
    np.savetxt(target / "positions.csv", given, fmt="%.2f", delimiter=",", header="x,y", comments="")
    write(folder, "stars", image)
    np.savetxt(folder / "stars.coo", given + 1, fmt="%.2f")
    bad = image.copy()
    for x, y in BAD_PIXELS:
        bad[y, x] = 60000
    write(folder, "bad", bad)
    iraf(folder, "phot.cl")
    with open(target / "phot.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow("calgorithm salgorithm id xcenter ycenter cier msky stdev nsky sier rapert sum area flux mag "
                       "merr pier".split())
        for calgorithm, salgorithm in product(("none", "centroid"), ("mode", "median", "mean", "centroid")):
            for line in (folder / f"{calgorithm}_{salgorithm}.txt").read_text().splitlines():
                star, found = line.split()[:8], line.split()[8:]
                for k in range(3):  # txdump gives the three apertures of each quantity one after the other
                    table.writerow([calgorithm, salgorithm, *star, *found[k::3]])
    with open(target / "bad_pixels.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow("id msky nsky rapert sum area flux mag merr pier".split())
        for line in (folder / "bad.txt").read_text().splitlines():
            star, found = line.split()[:3], line.split()[3:]
            for k in range(3):
                table.writerow([*star, *found[k::3]])
    rows = [line.split() for line in (folder / "first.txt").read_text().splitlines()]
    (target / "centroid_sky.csv").write_text(
        "\n".join(",".join(row) for row in [["id", "msky", "stdev", "nsky", "sier"], *rows]) + "\n")


def widths(folder: Path) -> None:
    target, rng = HERE / "widths", np.random.default_rng(162)
    target.mkdir(exist_ok=True)
    rows, cols = np.indices((104, 156))
    light, given = np.full(rows.shape, 300.0), []
    for number, (moffat, width) in enumerate(product((False, True), (2.0, 3.0, 5.0))):
        x, y = 26 + 52 * (number % 3) + rng.uniform(-0.5, 0.5), 26 + 52 * (number // 3) + rng.uniform(-0.5, 0.5)
        far = ((cols - x) ** 2 + (rows - y) ** 2) / (width / 2) ** 2  # 1 at half of the width
        light += 12000 * ((1 + far * (2 ** (1 / 2.5) - 1)) ** -2.5 if moffat else 2 ** -far)
        given.append((x, y, width))
    image = np.rint(rng.poisson(light) + rng.normal(0, 5, light.shape)).astype(np.int16)
    np.save(target / "input.npy", image)
    write(folder, "stars", image)
    marks = [f"{x + 1:.2f} {y + 1:.2f} 101" for x, y, _ in given]
    (folder / "stars.cur").write_text("".join(f"{mark} m\n" for mark in marks) + f"{marks[0]} q\n")
    (folder / "quit.cur").write_text("1 1 1 q\n")
    iraf(folder, "widths.cl")
    found = [line.replace("stars.fits", "").split() for line in (folder / "stars.log").read_text().splitlines()]
    stars = [[float(word) for word in line[:4]] for line in found if len(line) >= 6 and line[0][0].isdigit()]
    with open(target / "widths.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow("x y width xcenter ycenter fwhm".split())
        for x, y, width in given:
            xcenter, ycenter, _, fwhm = min(stars, key=lambda star: np.hypot(star[0] - 1 - x, star[1] - 1 - y))
            table.writerow([f"{x:.2f}", f"{y:.2f}", width, xcenter, ycenter, fwhm])


def arith(folder: Path) -> None:
    target, rng = HERE / "arith", np.random.default_rng(161)
    shape = (12, 16)
    data = {"ra": rng.normal(500, 200, shape).astype(np.float32), "rb": rng.uniform(0.5, 90, shape).astype(np.float32),
            "sa": rng.integers(-32000, 32000, shape, np.int16), "sb": rng.integers(1, 32000, shape, np.int16)}
    for name, pixels in data.items():
        np.save(target / f"{name}.npy", pixels)
        write(folder, name, pixels)
    iraf(folder, "arith.cl")
    keep(folder, target, [f"{kind}_{name}" for kind in ("real", "short", "number", "reverse")
                          for name in ("add", "subtract", "multiply", "divide")])
    lines = [line.replace(".fits", "").split() for line in (folder / "imstat.txt").read_text().splitlines()]
    (target / "imstat.csv").write_text("image,npix,mean,stddev,min,max\n" + "".join(",".join(f) + "\n" for f in lines))


def times(folder: Path) -> None:
    for k, (date, exposure, ra, dec) in enumerate(TIMES, 1):
        write(folder, f"t{k}", np.zeros((1, 1), np.float32), DATE_OBS=date, UT=date.split("T")[1], EXPTIME=exposure,
              RA=ra, DEC=dec, EPOCH=2000.0)
    (folder / "t.lis").write_text("".join(f"t{k}.fits\n" for k in range(1, len(TIMES) + 1)))
    (folder / "st.cmd").write_text("st = mst (@'date-obs', ut, -30.3355542)\n")
    iraf(folder, "times.cl")
    with open(HERE / "times" / "times.csv", "w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow("date_obs exptime ra dec jd hjd effective beginning middle end".split())
        for k, row in enumerate(TIMES, 1):
            header = fits.getheader(folder / f"t{k}.fits")
            table.writerow([*row, *(header[key] for key in ("JD", "HJD", "AIREFF", "AIRBEG", "AIRMID", "AIREND"))])


if __name__ == "__main__":
    for part in (combine, ccdproc, flats, phot, widths, arith, times):
        with tempfile.TemporaryDirectory(prefix="iraf-") as made:
            part(Path(made))
