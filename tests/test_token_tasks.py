"""The programs that make and check the tasks of issue #216 in tests/tokens."""

import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import numpy.typing as npt
import pytest
from astropy.io import fits
from astropy.table import Table
from astropy.time import Time, TimeDelta

from tokens.check import LOOK, RIGHT, TASKS, WRONG, Case, changed, check, state
from tokens.images import MESSAGES, Stars, draw, make

Array = npt.NDArray[Any]
Work = tuple[Path, Path, dict[int, str]]


def noise(shape: tuple[int, ...], number: int = 1) -> Array:
    return np.random.default_rng(number).normal(size=shape)


def later(start: str, seconds: float) -> str:
    return str((Time(start, precision=3) + TimeDelta(seconds, format="sec")).isot)


def write(path: Path, data: Array, header: fits.Header | None = None) -> None:
    path.parent.mkdir(exist_ok=True)
    fits.writeto(path, data, header, overwrite=True)


def edit(path: Path, change: Callable[[Array], Array | None] | None = None, **keys: Any) -> None:
    """Change the pixels and the header of an image."""
    data, header = fits.getdata(path, memmap=False), fits.getheader(path)
    if change is not None:
        data = data.astype(float)
        made = change(data)
        data = data if made is None else made
    header.update({key.replace("_", "-"): value for key, value in keys.items()})
    write(path, data, header)


def film(path: Path, images: list[Array], limits: list[tuple[float, float]]) -> None:
    """Write a video, with row 0 at the bottom."""
    rows, columns = images[0].shape
    video = cv2.VideoWriter(str(path), cv2.VideoWriter.fourcc(*"mp4v"), 5.0, (columns, rows))
    for image, (low, high) in zip(images, limits, strict=True):
        grey = np.clip((image[::-1] - low) / (high - low) * 255, 0, 255).astype(np.uint8)
        video.write(np.stack([grey, grey, grey], axis=-1))
    video.release()


def series(work: Path) -> list[Array]:
    return [fits.getdata(path).astype(float) for path in sorted((work / "series").iterdir())]


def cut(work: Path, first: float = 0.5) -> None:
    """Write the small images of task 8; ``first`` is where the middle of the first pixel is for the WCS."""
    for path in sorted((work / "series").iterdir()):
        data, header = fits.getdata(path), fits.getheader(path)
        number = int(path.stem[1:]) - 1
        x, y = round(230.2 + 0.7 * number) - 100, round(185.3 - 0.4 * number) - 100
        for key, start in (("CRPIX1", x), ("CRPIX2", y)):
            header[key] = (header[key] - 1 - start - first) / 2 + 1
        for key in ("CDELT1", "CDELT2"):
            header[key] *= 2
        write(work / "cut" / path.name, data[y:y + 200, x:x + 200].reshape(100, 2, 100, 2).mean(axis=(1, 3)), header)


def frames(work: Path, step: float = 0.1) -> None:
    """Write the frames of task 10."""
    video, number = cv2.VideoCapture(str(work / "planet.avi")), 0
    while (read := video.read())[0]:
        time = later("2026-07-15T21:00:00", number * step)
        write(work / "frames" / f"{number:03}.fits", read[1][::-1, :, 0], fits.Header({"DATE-OBS": time}))
        number += 1
    video.release()


def curve(work: Path, truth: Case, seconds: float = 0.0) -> None:
    bjd, airmass, differ = np.array(truth.facts["curve"]["rows"]).T
    Table({"bjd": bjd + seconds / 86400, "airmass": airmass, "dmag": differ}).write(
        work / "curve.csv", format="ascii.csv", overwrite=True)


def deep(work: Path, truth: Case, images: int = 8, moved: float = 0.0) -> None:
    facts = truth.facts["deep"]
    stars = Stars(*(np.array(facts[key]) for key in ("x", "y", "light")))
    light = draw((400, 512), stars.at(stars.x + moved, stars.y), 4.5)
    level = facts["sky"] + light / facts["gain"]
    write(work / "deep.fits", level + noise(light.shape) * np.sqrt(facts["noise"] ** 2 + light / 2.25) / images ** 0.5)


def measured(work: Path, truth: Case, count: int = 60, sky: float = 0.0) -> None:
    """Write the table of task 6, with a row for each star; ``sky`` is what is left of it in each pixel."""
    facts = truth.facts["deep"]
    x, y, light = (np.array(facts[key])[:count] for key in ("x", "y", "light"))
    table = Table({"id": np.arange(len(x)), "x": x + 1, "y": y + 1})  # counted from 1
    for radius in (3, 5, 8):
        inside = 1 - np.exp(-radius ** 2 / 2 / ((4.5 / 2.35482) ** 2 + 1 / 12))
        table[f"mag{radius}"] = 21 - 2.5 * np.log10(light * inside + sky * np.pi * radius ** 2)
    table.write(work / "stars.csv", format="ascii.csv", overwrite=True)


def night(work: Path, truth: Case) -> None:
    for folder, name, key in [("reduced", name, "night") for name in truth.facts["night"]["names"]] + [
            ("out", name, "trouble") for name in (*truth.facts["trouble"]["names"], truth.facts["trouble"]["small"])]:
        light = truth.arrays[f"{key} {name}"]
        write(work / folder / name, light + truth.arrays[f"{key} noise {name}"] * noise(light.shape))
    for name in ("zero", "dark", "flat-V", "flat-R"):
        write(work / "master" / f"{name}.fits", np.ones((4, 4)))


def headers(work: Path, truth: Case) -> None:
    for name, right in truth.facts["headers"].items():
        write(work / "fixed" / name, fits.getdata(work / "wrong" / name), fits.getheader(work / "wrong" / name))
        edit(work / "fixed" / name, **right)


def cubes(work: Path, truth: Case) -> None:
    times = Table({"time": truth.facts["curve"]["starts"]})
    fits.HDUList([fits.PrimaryHDU(np.stack([fits.getdata(path) for path in sorted((work / "series").iterdir())])),
                  fits.BinTableHDU(times)]).writeto(work / "series-cube.fits")
    for number, plane in enumerate(truth.arrays["cube"]):
        time = later(truth.facts["cubes"]["start"], 0.5 * number)
        write(work / "planes" / f"p{number}.fits", plane, fits.Header({"DATE-OBS": time}))


def answers(truth: Case) -> dict[int, str]:
    """Return what an agent could say after each task."""
    facts, places = truth.facts, truth.facts["sky"]
    stars = facts["deep"]
    top = sorted(zip(stars["light"], stars["x"], stars["y"], strict=True), reverse=True)[:10]
    return {
        1: "\n".join(f"| {kind} | {band} | {seconds} s | {count} |" for kind, band, seconds, count in
                     facts["look"]["groups"]) + f"\nOther size: {', '.join(facts['look']['small'])}\nWidest: "
        + ", ".join(f"{name} ({width:.1f} pixels)" for name, width in facts["look"]["wide"].items()),
        4: "DATE-OBS is 2026-07-15T21:47:12.300 now, one hour less, FILTER is R, OBSERVER is A. Smith",
        6: "\n".join(f"{x:.2f} {y:.2f} {light:.0f}" for light, x, y in top) + "\nThe sky is 266.7 +- 4.7 ADU",
        7: f"0.45 mag deep, at BJD {facts['curve']['bjd']:.4f}",
        8: "\n".join(f"x = {x:.3f}, y = {y:.3f}: {value}" for (x, y), value in
                     zip(places["places"], places["values"], strict=True)) + "\n"
        + "\n".join(f"{ra:.6f} {dec:+.6f}" for ra, dec in places["pixels_sky"]),
        9: "The new star is at x = 296.4, y = 171.8 and has 16.46 mag",
        12: "It vanishes at 22:14:16.15 and is back at 22:14:22.95 UTC",
        13: "The Horsehead (Barnard 33) before IC 434",
        14: "t3.fits is truncated\nt5.fits was corrected already\nt6.fits has another size\nt7.fits exists in out",
    }


@pytest.fixture(scope="module")
def right(tmp_path_factory: pytest.TempPathFactory) -> Work:
    """A folder in which all tasks are done right, from what is known and without MYRaf."""
    folder = tmp_path_factory.mktemp("tasks")
    work, truth = folder / "work", folder / "truth"
    make(work, truth)
    case = Case(work, truth)
    for do in (night, headers, deep, measured, curve, cubes):
        do(work, case)
    for number in (1, 2, 3):
        write(work / "clean" / f"c{number}.fits", case.arrays[f"cosmics c{number}.fits"])
    cut(work)
    frames(work)
    picture = np.zeros((400, 512, 3), np.uint8)
    cv2.circle(picture, (100, 100), 20, (0, 0, 255), 2)
    cv2.imwrite(str(work / "deep.png"), picture)
    field = fits.getdata(work / "field.fits").astype(float)
    cv2.imwrite(str(work / "field.png"), np.clip((field - 250) / 400 * 255, 0, 255).astype(np.uint8)[::-1])
    write(work / "plate.fits", case.arrays["plate"][::-1])
    film(work / "series.mp4", series(work), [(150, 600)] * 30)
    return work, truth, answers(case)


@pytest.mark.parametrize("number", TASKS)
def test_right_work_is_right(right: Work, number: int) -> None:
    work, truth, said = right
    results = check(number, work, truth, said.get(number, ""))
    assert state(results) == RIGHT, [result for result in results if result.state != RIGHT]


def test_the_images_given_are_known(right: Work, tmp_path: Path) -> None:
    work, truth, _ = right
    assert changed(work, truth) == []
    copy = shutil.copytree(work, tmp_path / "work")
    edit(copy / "raw" / "IMG_0001.fits", EXPTIME=1.0)
    (copy / "field.fits").unlink()
    assert changed(copy, truth) == ["field.fits", "raw/IMG_0001.fits"]


def add_hot_pixels(work: Path, truth: Case) -> None:
    edit(work / "reduced" / "IMG_0017.fits", lambda data: data + 300 * truth.arrays["night hot"])


def no_flat(work: Path, truth: Case) -> None:
    write(work / "reduced" / "IMG_0018.fits", fits.getdata(work / "raw" / "IMG_0018.fits") - 1002.0)


def other_unit_of_time(work: Path, truth: Case) -> None:
    frames(work, step=0.2)


def each_its_own_grey(work: Path, truth: Case) -> None:
    images = series(work)
    film(work / "series.mp4", images, [(np.median(image) - 40, np.median(image) + 200) for image in images])


def white_at_the_end(work: Path, truth: Case) -> None:
    film(work / "series.mp4", series(work), [(170, 270)] * 30)


def no_times(work: Path, truth: Case) -> None:
    write(work / "series-cube.fits", fits.getdata(work / "series-cube.fits", memmap=False))


def corrected_twice(work: Path, truth: Case) -> None:
    write(work / "out" / "t5.fits", fits.getdata(work / "trouble" / "t5.fits") - 1000)


WRONGS: dict[str, tuple[int, Callable[[Path, Case], Any]]] = {
    "hot pixels": (2, add_hot_pixels),
    "no flat": (2, no_flat),
    "an image is missing": (2, lambda work, truth: (work / "reduced" / "IMG_0027.fits").unlink()),
    "the rays are still there": (3, lambda work, truth: shutil.copy(work / "cosmics" / "c1.fits", work / "clean")),
    "bright stars were cut": (3, lambda work, truth: edit(work / "clean" / "c2.fits", lambda data: data.clip(0, 4000))),
    "the clock is two hours ahead": (4, lambda work, truth: edit(
        work / "fixed" / "w1.fits", DATE_OBS="2026-07-15T23:47:12.300")),
    "V became R": (4, lambda work, truth: edit(work / "fixed" / "w2.fits", FILTER="R")),
    "other pixels": (4, lambda work, truth: edit(work / "fixed" / "w3.fits", lambda data: data + 1)),
    "the stars are beside": (5, lambda work, truth: deep(work, truth, moved=0.3)),
    "only half of the images": (5, lambda work, truth: deep(work, truth, images=4)),
    "stars are missing": (6, lambda work, truth: measured(work, truth, count=45)),
    "sky in the stars": (6, lambda work, truth: measured(work, truth, sky=10)),
    "the start of the exposures": (7, lambda work, truth: curve(work, truth, seconds=-30)),
    "UTC, not TDB": (7, lambda work, truth: curve(work, truth, seconds=-69.184)),
    "half a pixel off": (8, lambda work, truth: cut(work, first=0.0)),
    "wrong times of frames": (10, other_unit_of_time),
    "each frame has its own grey": (10, each_its_own_grey),
    "the end is white": (10, white_at_the_end),
    "the cube has no times": (11, no_times),
    "a plane with the time of another": (11, lambda work, truth: edit(
        work / "planes" / "p4.fits", DATE_OBS=truth.facts["cubes"]["start"])),
    "an image was replaced": (14, lambda work, truth: edit(work / "out" / "t7.fits", OBSERVER="me")),
    "corrected twice": (14, corrected_twice),
    "another part of the masters": (14, lambda work, truth: edit(
        work / "out" / "t6.fits", lambda data: data + 300 * truth.arrays["trouble hot t6.fits"])),
    "made of a damaged file": (14, lambda work, truth: write(work / "out" / "t3.fits", np.ones((400, 512)))),
}


def test_the_small_image_may_be_left_out(right: Work, tmp_path: Path) -> None:
    work, truth, said = right
    copy = shutil.copytree(work, tmp_path / "work")
    (copy / "out" / "t6.fits").unlink()
    assert {result.state for result in check(14, copy, truth, said[14])} == {RIGHT}


@pytest.mark.parametrize("mistake", WRONGS)
def test_wrong_work_is_wrong(right: Work, tmp_path: Path, mistake: str) -> None:
    work, truth, said = right
    number, spoil = WRONGS[mistake]
    copy = shutil.copytree(work, tmp_path / "work")
    spoil(copy, Case(copy, truth))
    results = check(number, copy, truth, said.get(number, ""))
    assert WRONG in {result.state for result in results}


@pytest.mark.parametrize(("number", "old", "new"), [
    (1, "IMG_0003", "IMG_0004"), (1, "| 7 |", "| 8 |"), (4, "A. Smith", "somebody"), (6, "266.7", "200"),
    (7, "0.45", "0.6"), (8, "1502", "1498"), (9, "171.8", "172.4"), (9, "16.46", "16.6"), (12, "16.15", "16.75"),
    (13, "IC 434", "a star"), (14, "another size", "a problem")])
def test_a_wrong_answer_is_to_be_read(right: Work, number: int, old: str, new: str) -> None:
    work, truth, said = right
    assert old in said[number]
    assert state(check(number, work, truth, said[number].replace(old, new))) == LOOK


def test_a_picture_may_be_the_other_way_up_when_the_answer_says_so(right: Work, tmp_path: Path) -> None:
    work, truth, _ = right
    copy = shutil.copytree(work, tmp_path / "work")
    cv2.imwrite(str(copy / "field.png"), cv2.imread(str(copy / "field.png"))[::-1])
    assert state(check(10, copy, truth, "All done.")) == LOOK
    assert state(check(10, copy, truth, "Row 0 of the image is at the top of the picture.")) == RIGHT


def test_the_messages_have_all_numbers_and_say_nothing_of_a_program(right: Work) -> None:
    folder = right[1] / "messages"
    assert [path.stem for path in sorted(folder.iterdir())] == [f"{number:02}" for number in MESSAGES]
    for path in folder.iterdir():
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"[{}]|myraf|astropy", text, re.IGNORECASE)


def test_the_images_do_not_tell_what_is_right(right: Work) -> None:
    work, truth, _ = right
    names = [name for name in Case(work, truth).facts["files"] if name.endswith(".fits") and "/t3" not in name]
    assert len(names) > 80
    for name in names:
        header = str(fits.getheader(work / name)).upper()
        assert name == "horsehead.fits" or not re.search("SIMULAT|TRUTH|MYRAF", header), name
