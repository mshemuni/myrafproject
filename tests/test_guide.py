"""The guide for LLMs: it stays short, what it names exists, and all its commands run on a simulated night.

Also what else is there for LLMs: errors that say what took the place of MYRaf 3's arguments, ``llms.txt`` and
``AGENTS.md``.
"""

import argparse
import importlib.util
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.io import fits
from astropy.table import QTable
from astropy.time import Time
from astropy.wcs import WCS

import myraflib
from myraflib import Fits, FitsArray
from myraflib.choices import light_curve_columns, wide_columns
from myrafcli import build_parser, main
from tokens.measure import STARS, make_night

ROOT = Path(__file__).parents[1]
LIMIT = 4300  # characters, about 1200 tokens: with more, MYRaf costs over 65 % of astropy (questions 102 and 112)
SHOWN = 1500  # characters that one command of the guide may print: an LLM reads them
GUIDE = myraflib.guide()
PROSE = "\n".join(line for line in GUIDE.splitlines() if not line.startswith("    "))


def test_the_guide_is_short() -> None:
    assert len(GUIDE) <= LIMIT, "leave something out: help() and the docs have the rest"
    assert GUIDE.isascii()  # every terminal can print it


def test_the_guide_is_found(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["guide"]) == 0
    assert capsys.readouterr().out == GUIDE == (ROOT / "src/myraflib/guide.md").read_text(encoding="utf-8")
    assert "myraflib.guide()" in (myraflib.__doc__ or "")
    assert GUIDE.startswith(f"# MYRaf {myraflib.__version__.partition('.')[0]},")


@pytest.mark.parametrize("words", [[], ["--help"]], ids=["myraf", "myraf --help"])
def test_the_help_begins_with_the_guide(words: list[str], capsys: pytest.CaptureFixture[str],
                                        monkeypatch: pytest.MonkeyPatch) -> None:
    """An LLM reads ``myraf --help | head``: in issue #212 it did not see the guide, which was in the last line."""
    monkeypatch.setenv("COLUMNS", "80")
    try:
        assert main(words) == 0
    except SystemExit as end:  # argparse ends the program after --help
        assert end.code == 0
    first = capsys.readouterr().out.splitlines()[:10]
    assert "LLMs: run 'myraf guide' first." in " ".join(" ".join(first).split())


def options(parser: argparse.ArgumentParser, name: str = "") -> dict[str, set[str]]:
    """Return the options of every command, such as ``stat`` and ``hcalc timing``."""
    inner = [action for action in parser._actions if isinstance(action, argparse._SubParsersAction)]
    if not inner:
        return {name: set(parser._option_string_actions)}
    return {command: found for action in inner for word, part in action.choices.items()
            for command, found in options(part, f"{name} {word}".strip()).items()}


def test_what_the_guide_names_exists() -> None:
    known, others = options(build_parser()), set()
    spans = re.findall(r"`([^`\n]+)`", PROSE)
    for span in spans:
        first, *more = span.removeprefix("myraf ").split()
        given = {word for word in (first, *more) if re.match(r"--?[a-z]", word)}
        command = next((name for name in (first, " ".join([first, *more[:1]])) if name in known), "")
        if command:
            assert given <= known[command], span
        elif not given or not any(given <= found for found in known.values()):
            others.add(span)
    assert len(spans) > 40
    columns = {"id", "mag", "-mag", *wide_columns([3]), *light_curve_columns(check=True)}
    assert others & columns == {"id", "mag", "-mag", "mag_3", "flag_3", "flag", "bjd", "airmass", "dmag", "flux_star",
                                "mag_comparison1"}
    assert others - columns == {"&&", "#", "flat", "save_to"}  # signs, a value of --kind, and Python's -o


@pytest.fixture
def night(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The folder ``night`` with raw images: 3 zeros, 3 darks, 3 flats, and 4 of a field that moves, with its WCS."""
    monkeypatch.chdir(tmp_path)
    make_night(tmp_path / "night", objects=4)
    for number, path in enumerate(sorted((tmp_path / "night").glob("object-*.fits"))):
        place = WCS(naxis=2)
        place.wcs.ctype, place.wcs.crval, place.wcs.cdelt = ["RA---TAN", "DEC--TAN"], [305, 4.63], [-0.0003, 0.0003]
        place.wcs.crpix = [76 + 0.7 * number, 76 - 0.4 * number]  # pixel (75, 75) of the first image, and as it moves
        with fits.open(path, mode="update") as hdus:
            hdus[0].header.update(place.to_header())
    return tmp_path / "night"


def run_the_guide(capsys: pytest.CaptureFixture[str]) -> dict[str, str]:
    """Do all that the guide shows, from top to bottom, and return what each command printed."""
    shown, recipe = {}, []
    for line in [*GUIDE.splitlines(), ""]:
        if line.startswith("    ") and not line.startswith("    myraf "):
            recipe.append(line[4:])
            continue
        if recipe:
            exec(compile("\n".join(recipe), "the guide", "exec"), {})
            recipe = []
        if line.startswith("    myraf "):
            capsys.readouterr()
            code = main(shlex.split(line)[1:])
            text = capsys.readouterr()
            assert code == 0, line + text.err
            shown[line.removeprefix("    myraf ")] = text.out
    return shown


def test_the_guide_from_top_to_bottom(night: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before = {path: path.read_bytes() for path in night.iterdir()}
    shown = run_the_guide(capsys)
    assert {path: path.read_bytes() for path in night.iterdir()} == before  # the raw images are as they were
    assert len(shown) > 20
    for line, text in shown.items():
        assert len(text) <= SHOWN, line

    def said(command: str) -> list[list[str]]:
        text = next(text for line, text in shown.items() if line.startswith(command))
        return [row.split(",") for row in text.splitlines() if not row.startswith("#")][1:]

    done = FitsArray.from_pattern("done/*.fits")
    for folder in ("one", "clean", "edited", "utc", "aligned", "cropped", "difference", "planes", "frames"):
        assert len(list(Path(folder).iterdir())) == len(done) == 4, folder
    corrected = done[0].data()
    assert abs(np.median(corrected[:20]) - np.median(corrected[65:85])) < 5  # as bright at the edge as in the middle
    assert np.array_equal(corrected, Fits.from_path("one/object-00.fits").data())  # the commands do what Python does
    assert fits.getheader("utc/object-00.fits")["SITE"] == "TUG"
    local, utc = (Time(fits.getheader(f"{folder}/object-00.fits")["DATE-OBS"]) for folder in ("edited", "utc"))
    assert (local - utc).to_value("h") == pytest.approx(3)

    assert [float(value) for value in said("daofind")[0][1:3]] == pytest.approx((80, 82), abs=0.1)
    assert [float(value) for value in said("phot sum.fits")[0][1:3]] == pytest.approx((80, 82), abs=0.1)
    assert [float(value) for value in said("s2p")[0][:2]] == pytest.approx((75, 75), abs=0.01)
    assert Path("stars.png").stat().st_size and Path("sum.png").stat().st_size
    assert fits.getdata("binned/object-00.fits").shape == (40, 50)
    for path in Path("planes").iterdir():
        assert any(np.array_equal(fits.getdata(path), image.data()) for image in done)


def test_the_recipe_says_what_it_did(night: Path, tmp_path: Path) -> None:
    """An LLM that runs it as it is sees the numbers that others measured with scripts of their own (issue #217)."""
    recipe = next(re.finditer(r"(?:^    (?!myraf ).+\n)+", GUIDE, re.MULTILINE))[0].replace("\n    ", "\n").strip()
    home = {"HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}  # away from the user's settings
    done = subprocess.run([sys.executable, "-c", recipe], env=os.environ | home, capture_output=True, text=True,
                          encoding="utf-8")
    assert not done.returncode and not done.stdout, done.stderr
    said = [line.removeprefix("INFO:myraflib.summary:") for line in done.stderr.splitlines()]
    assert [line.partition(":")[0] for line in said] == [
        "master/zero.fits", *(f"dark-{number}.fits" for number in range(3)), "master/dark.fits",
        *(f"flat-{number}.fits" for number in range(3)), "master/flat-V.fits", "4 images"]
    assert said[-1].startswith("4 images: zero, 1 x dark, flat: median ") and len(done.stderr) < SHOWN


def test_the_light_curve_of_the_guide(night: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run_the_guide(capsys)
    curve, stars = QTable.read("curve.ecsv"), QTable.read("stars.ecsv")
    assert len(stars) == len(STARS) and len(curve) == 4
    assert curve["flag"].mask.all()  # an empty flag in a file, as the guide says
    assert np.allclose(np.diff(curve["bjd"]) * 1440, 3, atol=0.01)  # minutes
    assert np.all(curve["airmass"] > 1)
    light = []  # of the stars with the numbers that the guide gives
    for number in (1, 2, 3, 4):
        x, y = (stars[column][stars["id"] == number].value[0] for column in ("x_centroid", "y_centroid"))
        light.append(min(STARS, key=lambda star: np.hypot(star[0] - x, star[1] - y))[2])
    for name, own in (("dmag", light[0]), ("dmag_check", light[3])):
        assert np.allclose(curve[name].value, -2.5 * np.log10(own / (light[1] + light[2])), atol=0.03), name
    for star in ("star", "comparison1", "comparison2", "check"):  # the file has what the guide says
        assert all(np.all(curve[f"{name}_{star}"].value > 0) for name in ("flux", "flux_error", "mag", "mag_err"))


def test_what_the_guide_says_is_refused(night: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(shlex.split("combine night/zero* --kind zero --output zero.fits")) == 0
    assert main(shlex.split("ccdproc night/obj* --zero zero.fits -o done")) == 0
    assert main(shlex.split("ccdproc done/*.fits --zero zero.fits -o again")) == 1  # a second correction
    assert main(shlex.split("bin done/*.fits --factor 2 -o done")) == 1  # files that are there already
    Path("done/object-02.fits").write_bytes(Path("done/object-02.fits").read_bytes()[:4000])
    capsys.readouterr()
    assert main(shlex.split("bin done/*.fits --factor 2 -o binned")) == 1  # one bad file stops all
    assert "object-02.fits" in capsys.readouterr().err and not Path("binned/object-03.fits").exists()


@pytest.mark.parametrize("count", [5, 20])
def test_how_low_the_guide_says_that_masters_are(count: int, tmp_path: Path) -> None:
    random, noise = np.random.default_rng(5), 4.0
    zeros = FitsArray([Fits.from_data_header(random.normal(1000, noise, (200, 200)).astype(np.float32))
                       for _ in range(count)])
    low = (1000 - zeros.zero_combine(tmp_path / "zero.fits").data().mean()) / noise
    assert 0.05 < low < 0.35
    assert abs(1000 - zeros.zero_combine(tmp_path / "clipped.fits", reject="avsigclip").data().mean()) < 0.02 * noise


# ----- the arguments of MYRaf 3 -----------------------------------------------------------------------


COPYING = ["imarith", "align", "solve_field", "zero_correction", "dark_correction", "flat_correction", "ccdproc",
           "shift", "rotate", "crop", "bin", "cosmic_clean", "fix_sky"]
COMBINING = ["combine", "zero_combine", "dark_combine", "flat_combine"]


@pytest.mark.parametrize("argument, advice", [
    ("output", 'save_to="folder"'), ("override", "save(path, overwrite=True)")])
@pytest.mark.parametrize("name", COPYING)
def test_an_argument_of_myraf_3_names_the_new_one(name: str, argument: str, advice: str, small: Fits) -> None:
    for thing in (small, FitsArray([small])):
        with pytest.raises(TypeError) as error:
            getattr(thing, name)(**{argument: "new.fits"})
        text = str(error.value)
        assert text.startswith(f"{type(thing).__name__}.{name}() has no argument {argument!r} since MYRaf 4: ")
        assert advice in text
    assert small.data().shape == (10, 10)


@pytest.mark.parametrize("argument, advice", [("output", "is the file to write"), ("override", "overwrite=True")])
@pytest.mark.parametrize("name", COMBINING)
def test_combining_names_the_new_argument(name: str, argument: str, advice: str, small: Fits) -> None:
    said = rf"^FitsArray\.{name}\(\) has no argument '{argument}' since MYRaf 4: "
    with pytest.raises(TypeError, match=said) as error:
        getattr(FitsArray([small]), name)(**{argument: "new.fits"})
    assert advice in str(error.value)


def test_another_wrong_argument_is_as_python_has_it(small: Fits) -> None:
    for thing in (small, FitsArray([small])):
        with pytest.raises(TypeError, match="unexpected keyword argument 'wrong'"):
            thing.bin(2, wrong=1)  # type: ignore[call-arg]


# ----- llms.txt and AGENTS.md -------------------------------------------------------------------------


def _writer() -> Any:
    spec = importlib.util.spec_from_file_location("docs_llms", ROOT / "docs" / "llms.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_llms_txt() -> None:
    page = ("start.html", "Getting started", "A first image")
    assert _writer().text("https://a.org/", "MYRaf measures stars", {"Pages": [page], "More": [page]}) == (
        "# MYRaf\n\n> MYRaf measures stars\n\n"
        "## Pages\n\n- [Getting started](https://a.org/start.html): A first image\n\n"
        "## More\n\n- [Getting started](https://a.org/start.html): A first image\n")


@pytest.mark.parametrize("paragraph, first", [
    ("One\nimage. It has pixels.", "One image"),
    ("Group files by keywords (e.g. FILTER).", "Group files by keywords (e.g. FILTER)"),
    ("Header calculator: shift times.", "Header calculator: shift times"),
])
def test_the_first_sentence_of_a_page(paragraph: str, first: str) -> None:
    assert _writer().sentence(paragraph) == first


def test_what_agents_md_names_exists() -> None:
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    paths = re.findall(r"(?:src|tests|docs)/[\w/.*]+\w|[\w-]+\.md\b", text)
    assert len(paths) > 8
    for path in paths:
        assert any(ROOT.glob(path)), path
