"""An LLM spends less with MYRaf than with astropy, and no command prints much (issue #208).

The tasks, the scripts for both ways and the counting are in ``tests/tokens``. What is counted is characters.
"""

import argparse
import shlex
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
from astropy.io import ascii as text_table
from astropy.io import fits
from astropy.table import Table
from astropy.wcs import WCS

import myraflib
from myraflib.config import config
from myrafcli import build_parser, main
from tokens.measure import STARS, TASKS, VARIABLE, Spent, compare, make_night, report, total

PART = 0.65  # of what the tasks cost with astropy
TABLE = 1600  # characters of a table in the compact format
NOTE = 200  # characters of what a command says that writes files
NIGHT = 400  # the same for ``reduce``, which does the work of several commands
INFO = 500  # characters of what one image is, with its stars (question 103)
MANY = 25  # images, more than the 20 rows of a compact table


# ----- the same work both ways ------------------------------------------------------------------------


@pytest.fixture(scope="module")
def work(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("work")


@pytest.fixture(scope="module")
def spent(work: Path) -> dict[str, dict[str, Spent]]:
    return compare(work)


def test_an_llm_spends_less_than_with_astropy(spent: dict[str, dict[str, Spent]]) -> None:
    assert total(spent, "myraf") <= PART * total(spent, "astropy"), "\n" + report(spent)
    assert [spent["myraf"][task].warned for task in TASKS] == [""] * len(TASKS)


def test_both_ways_give_the_same_images(spent: dict[str, dict[str, Spent]], work: Path) -> None:
    ours, theirs = (sorted((work / side / "reduced").glob("*.fits")) for side in ("myraf", "astropy"))
    assert [path.name for path in ours] == [path.name for path in theirs] and len(ours) == 12
    for one, other in zip(ours, theirs, strict=True):
        # Like IRAF's zerocombine, MYRaf leaves out the highest of the values, which makes the zero of three images
        # 1.7 lower than their mean: the sky (276) differs a little, and the stars do not.
        difference = fits.getdata(one) - fits.getdata(other)
        assert abs(np.median(difference)) < 3 and np.std(difference) < 2


def test_both_ways_give_the_same_stars(spent: dict[str, dict[str, Spent]]) -> None:
    ours = text_table.read(spent["myraf"]["stars"].shown, format="csv", comment="#")
    theirs = text_table.read(spent["astropy"]["stars"].shown, format="fixed_width_two_line", position_line=1)
    brightest = sorted(STARS, key=lambda star: -star[2])[:5]
    for table, x, y in ((ours, "x_centroid", "y_centroid"), (theirs, "x_center", "y_center")):
        assert np.allclose(np.transpose((table[x], table[y])), [star[:2] for star in brightest], atol=0.1)
    assert np.allclose(ours["mag"], theirs["mag"], atol=0.005)


def test_both_ways_give_the_same_light_curve(spent: dict[str, dict[str, Spent]], work: Path) -> None:
    ours, theirs = (Table.read(work / side / "curve.csv") for side in ("myraf", "astropy"))
    assert len(ours) == len(theirs) == 12
    assert np.allclose(ours["bjd"], theirs["bjd"], atol=1.1e-5, rtol=0)  # written with 5 decimals
    assert np.allclose(ours["dmag"], theirs["dmag"], atol=0.005)
    assert ours["dmag"][0] == pytest.approx(-2.5 * np.log10(STARS[VARIABLE][2] / 2e5), abs=0.01)
    assert 0.45 < np.ptp(ours["dmag"]) < 0.55  # 40 % fainter, seen by both


# ----- what the commands print ------------------------------------------------------------------------


# Every command that prints a table: {f} is the image or the images, {stars} a list of positions, and {own} has those of
# stars that are there.
PRINTING = {
    "header": "{f}", "hselect": "{f} -k OBJECT FILTER EXPTIME", "group": "{f} -k DATE-OBS", "history": "{f}",
    "hcalc timing": "{f} --target '20:20:00 +04:38:00' --site 36.82 30.34 2500 --exposure 60 --dry-run",
    "value": "{f} --xy 10 12", "info": "{f} --stars", "stat": "{f}", "background": "{f}", "extract": "{f}",
    "daofind": "{f} --fwhm 5 --threshold 10", "phot": "{f} -p {stars} -a 3 5 8", "p2s": "{f} --xy 10 12",
    "lightcurve": "{f} -p {own} --star 1 --comparison 2 3 --check 4 -a 5 --itime 60 --target '20:20:00 +04:38:00' "
                  "--site 36.82 30.34 2500",
    "s2p": "{f} --sky '05:41:00 -02:27:00'",
}
# Every command that writes files; {out} is a new name.
WRITING = {
    "hedit": "{f} -k OBSERVER -v me -o {out}", "hcalc shift": "{f} --amount 1 --unit h -o {out}",
    "arith": "{f} + 3 -o {out}", "show": "{f} --output {out}.gif", "bin": "{f} --factor 2 -o {out}",
    "crop": "{f} --x 0 --y 0 --width 50 --height 50 -o {out}", "rotate": "{f} --degrees 10 -o {out}",
    "shift": "{f} --dx 1 -o {out}", "align": "{f} -o {out}", "clean": "{f} -o {out}", "fix-sky": "{f} -o {out}",
    "ccdproc": "{f} --zero {zero} --dark {dark} --flat {flat} -o {out}", "combine": "{f} --output {out}.fits",
    "reduce": "{f} {zero} {dark} {flat} -o {out}",
    "convert": "{f} --to cube --output {out}.fits", "from-cube": "{cube} -o {out}",
}
# The others: they print one thing, need the internet or a file that MYRaf does not make, or are for people.
OTHERS = {
    "map2sky", "solve", "from-image", "from-video", "from-adv", "config show", "config get", "config set",
    "config reset", "config path", "observatory list", "observatory show", "observatory add", "observatory remove",
    "analyze", "completion", "guide", "gui",
}


def commands(parser: argparse.ArgumentParser, name: str = "") -> Iterator[str]:
    """Return the names of all commands, such as ``stat`` and ``hcalc timing``."""
    inner = [action for action in parser._actions if isinstance(action, argparse._SubParsersAction)]
    if not inner:
        yield name
    for action in inner:
        for word, part in action.choices.items():
            yield from commands(part, f"{name} {word}".strip())


def test_every_command_is_here() -> None:
    assert sorted(commands(build_parser())) == sorted([*PRINTING, *WRITING, *OTHERS])


@pytest.fixture(scope="module")
def images(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[str]]:
    """More images than a compact table shows, with a WCS; and a real one with many stars."""
    folder = tmp_path_factory.mktemp("images")
    make_night(folder / "night", objects=MANY)
    many = sorted((folder / "night").glob("object-*.fits"))
    place = WCS(naxis=2)
    place.wcs.ctype, place.wcs.crval, place.wcs.crpix = ["RA---TAN", "DEC--TAN"], [85.25, -2.45], [75, 75]
    place.wcs.cdelt = [-0.0003, 0.0003]
    cube = []
    for path in many:
        with fits.open(path, mode="update") as hdus:
            hdus[0].header.update(place.to_header())
            cube.append(hdus[0].data.copy())
    fits.writeto(folder / "cube.fits", np.array(cube))
    ys, xs = np.mgrid[20:140:15, 20:140:15]
    Table({"x": xs.ravel(), "y": ys.ravel()}).write(folder / "stars.csv")
    there = {"one": [(44, 80.5), (131.8, 8.2), (135.6, 23), (9.5, 133.2)], "many": [star[:2] for star in STARS]}
    for which, places in there.items():
        Table(rows=places, names=("x", "y"), dtype=(float, float)).write(folder / f"{which}.csv")
    return {**{f"{which}-own": [str(folder / f"{which}.csv")] for which in there},
            "one": [str(Path(myraflib.__file__).with_name("sample.fits"))], "many": [str(path) for path in many],
            "cube": [str(folder / "cube.fits")], "stars": [str(folder / "stars.csv")],
            **{kind: [str(folder / "night" / f"{kind}-0.fits")] for kind in ("zero", "dark", "flat")}}


def said(capsys: pytest.CaptureFixture[str], images: dict[str, list[str]], which: str, command: str, line: str,
         out: Path) -> str:
    """Run a command in this process, and return all that it prints, without the names of the folders."""
    config.set("workers", 1)
    names = images | {"f": images[which], "own": images.get(f"{which}-own", []), "out": [str(out / "new")]}
    words = [text for word in shlex.split(line) for text in
             (names[word[1:-1]] if word[1:-1] in names else [word.replace("{out}", str(out / "new"))])]
    code = main([*command.split(), *words])
    shown = capsys.readouterr()
    assert code == 0, shown.err
    text = shown.out + shown.err
    here = Path.cwd()
    for folder in (out, Path(images[which][0]).parent):  # their length is not MYRaf's
        text = text.replace(str(folder), "")
        if folder.is_relative_to(here):  # MYRaf says the way from here then, as in GitHub's checks
            text = text.replace(str(folder.relative_to(here)), "")
    return text


# The header of one image is always whole (question 99 of the plan): its length is that of the header.
@pytest.mark.parametrize("command, which", [(command, which) for command in PRINTING for which in ("one", "many")
                                            if (command, which) != ("header", "one")])
def test_a_compact_table_is_short(command: str, which: str, images: dict[str, list[str]], tmp_path: Path,
                                  capsys: pytest.CaptureFixture[str]) -> None:
    text = said(capsys, images, which, command, f"{PRINTING[command]} -f compact", tmp_path)
    assert "# rows: " in text and len(text) <= TABLE, text
    rows = [line for line in text.splitlines() if not line.startswith("#")][1:]
    assert len(rows) <= 20, text  # however many images there are


def test_one_row_for_each_star_says_the_same_in_fewer_characters(
        images: dict[str, list[str]], tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Without it agents made such a table themselves, with a script (issue #220)."""
    line = f"{PRINTING['phot']} -f compact --limit 1000"
    each, wide = (said(capsys, images | {"first": images["many"][:1]}, "first", "phot", words, tmp_path)
                  for words in (line, f"{line} --wide"))
    assert wide.count("\n") < each.count("\n") / 2 and len(wide) <= 0.8 * len(each), wide


def test_what_an_image_is_takes_few_characters(images: dict[str, list[str]], tmp_path: Path,
                                               capsys: pytest.CaptureFixture[str]) -> None:
    for line in ("{f} -f compact", "{f} --stars -f compact"):
        assert len(said(capsys, images, "one", "info", line, tmp_path)) <= INFO


@pytest.mark.parametrize("command", WRITING)
def test_a_command_that_writes_says_little(command: str, images: dict[str, list[str]], tmp_path: Path,
                                           capsys: pytest.CaptureFixture[str]) -> None:
    text = said(capsys, images, "many", command, WRITING[command], tmp_path)
    assert any(tmp_path.iterdir()) and 0 < len(text) <= (NIGHT if command == "reduce" else NOTE), text


@pytest.mark.parametrize("command", ["reduce", "ccdproc", "clean", "combine", "fix-sky"])
def test_what_was_done_takes_few_characters(command: str, images: dict[str, list[str]], tmp_path: Path,
                                            capsys: pytest.CaptureFixture[str]) -> None:
    """Agents measured these results themselves, with scripts of about 1000 characters each (issue #217)."""
    few = images | {"few": images["many"][:3]}
    text = said(capsys, few, "few", command, WRITING[command], tmp_path)
    assert len(text.splitlines()) == (1 if command == "combine" else 4)
    assert all(len(line) <= NOTE / 1.5 for line in text.splitlines()), text
