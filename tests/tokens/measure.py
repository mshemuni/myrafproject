"""What an LLM writes and reads for the same work, with MYRaf and with astropy (issue #208).

``python tests/tokens/measure.py`` prints the comparison, and ``--night FOLDER`` only makes the images, to let an LLM
do the tasks (see ``README.md``). ``tests/test_tokens.py`` holds the limits.
"""

import argparse
import os
import subprocess
import sys
import tempfile
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from astropy.io import fits

import myraflib

HERE = Path(__file__).parent
TASKS = ("calibration", "stars", "curve")  # in this order: each needs the files of the one before
SIDES = ("myraf", "astropy")
WRITTEN = 5  # a character that is written costs as much as so many that are read
STARS = [(30, 30, 9e4), (75, 28, 5e4), (118, 36, 7e4), (36, 74, 3e4), (80, 82, 2e5), (120, 78, 4e4), (28, 120, 6e4),
         (70, 122, 2.5e4), (117, 115, 1.2e5)]  # x, y, electrons in the first image
VARIABLE = 1  # the place in STARS of the star that `dip` makes fainter


def make_night(folder: Path, objects: int = 12, dip: float = 0.0) -> None:
    """Write raw images: 3 zeros, 3 darks, 3 flats, and a field that moves, one every 3 minutes.

    One star is fainter by the part ``dip`` in the middle of the series.
    """
    random, size = np.random.default_rng(3), 150
    rows, columns = np.mgrid[:size, :size]
    response = 1 - 0.25 * ((columns - 75) ** 2 + (rows - 75) ** 2) / 75 ** 2 / 2

    def expose(name: str, kind: str, exposure: float, light: float | np.ndarray, minute: int = 0) -> None:
        data = random.poisson(light * response + 0.1 * exposure) + 1000 + random.normal(0, 4, (size, size))
        header = fits.Header({"IMAGETYP": kind, "EXPTIME": exposure, "FILTER": "V", "GAIN": 1.0,
                              "DATE-OBS": f"2026-07-15T{21 + minute // 60}:{minute % 60:02}:00"})
        fits.writeto(folder / name, data.clip(0, 65535).astype(np.uint16), header)

    folder.mkdir()
    for number in range(3):
        expose(f"zero-{number}.fits", "zero", 0.0, 0.0)
        expose(f"dark-{number}.fits", "dark", 120.0, 0.0)
        expose(f"flat-{number}.fits", "flat", 5.0, 20000.0)
    for number in range(objects):
        light = np.full((size, size), 300.0)
        for place, (x, y, electrons) in enumerate(STARS):
            if place == VARIABLE:
                electrons *= 1 - dip * np.exp(-((number - (objects - 1) / 2) / 2) ** 2)
            distance = (columns - x - 0.7 * number) ** 2 + (rows - y + 0.4 * number) ** 2
            light += electrons / (8 * np.pi) * np.exp(-distance / 8)
        expose(f"object-{number:02}.fits", "object", 120.0, light, 3 * number)


@dataclass
class Spent:
    """The characters of one task: the script, what it prints, and the warnings."""

    script: str
    shown: str
    warned: str

    def cost(self, *, warnings: bool) -> int:
        """Return the characters read, and those written as often as they are worth."""
        return WRITTEN * len(self.script) + len(self.shown) + warnings * len(self.warned)


def do_tasks(side: str, folder: Path, environment: Mapping[str, str]) -> dict[str, Spent]:
    """Run the scripts of ``side`` in ``folder``, each as a program of its own, and return what they cost."""
    spent = {}
    for task in TASKS:
        script = HERE / f"{task}_{side}.py"
        done = subprocess.run([sys.executable, str(script)], cwd=folder, env=dict(environment), capture_output=True,
                              text=True, encoding="utf-8")
        if done.returncode:
            raise RuntimeError(f"{script.name} failed:\n{done.stderr}")
        spent[task] = Spent(script.read_text(encoding="utf-8"), done.stdout, done.stderr)
    return spent


def compare(folder: Path) -> dict[str, dict[str, Spent]]:
    """Do all tasks both ways, in ``folder/myraf`` and ``folder/astropy``, away from the user's settings."""
    home = folder / "home"
    (home / ".astropy" / "config").mkdir(parents=True)
    (home / ".astropy" / "config" / "astropy.cfg").write_text("[utils.iers.iers]\nauto_download = False\n")
    environment = os.environ | {"HOME": str(home), "USERPROFILE": str(home), "PYTHONIOENCODING": "utf-8"}
    for name in ("MYRAF_FORMAT", "XDG_CONFIG_HOME", "ASTROPY_CONFIG_DIR", "PYTHONWARNINGS"):
        environment.pop(name, None)
    for side in SIDES:
        (folder / side).mkdir()
        make_night(folder / side / "night", dip=0.4)
    with ThreadPoolExecutor(len(SIDES)) as pool:
        spent = pool.map(lambda side: do_tasks(side, folder / side, environment), SIDES)
        return dict(zip(SIDES, spent, strict=True))


def total(spent: Mapping[str, Mapping[str, Spent]], side: str) -> int:
    """Return what all tasks in one session cost: with MYRaf also the guide and the warnings."""
    ours = side == "myraf"
    return sum(task.cost(warnings=ours) for task in spent[side].values()) + ours * len(myraflib.guide())


def report(spent: Mapping[str, Mapping[str, Spent]]) -> str:
    """Return the comparison as a table."""
    lines = [f"{'characters':22}{'written':>9}{'shown':>9}{'warnings':>10}{'cost':>9}"]
    for task in TASKS:
        for side in SIDES:
            one = spent[side][task]
            lines.append(f"{task + ', ' + side:22}{len(one.script):9}{len(one.shown):9}{len(one.warned):10}"
                         f"{one.cost(warnings=side == 'myraf'):9}")
    ours, theirs = (total(spent, side) for side in SIDES)
    lines += [f"{'the guide':22}{'':9}{len(myraflib.guide()):9}{'':10}{len(myraflib.guide()):9}",
              f"All tasks: {ours} with MYRaf, {theirs} with astropy: {ours / theirs:.0%}",
              f"A character written counts as {WRITTEN} read. The warnings of astropy's side do not count."]
    return "\n".join(lines)


def main() -> None:
    """Print the comparison, or make the images."""
    parser = argparse.ArgumentParser(description="Measure what an LLM writes and reads with MYRaf and with astropy.")
    parser.add_argument("--night", metavar="FOLDER", type=Path, help="only make the raw images, in this new folder")
    options = parser.parse_args()
    if options.night:
        make_night(options.night, dip=0.4)
        return
    with tempfile.TemporaryDirectory() as folder:
        print(report(compare(Path(folder))))


if __name__ == "__main__":
    main()
