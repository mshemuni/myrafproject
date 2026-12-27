"""The guide for LLMs: it stays short, what it names exists, and its recipes run on a simulated night.

Also what else is there for LLMs: errors that say what took the place of MYRaf 3's arguments, ``llms.txt`` and
``AGENTS.md``.
"""

import ast
import importlib.util
import inspect
import re
import shlex
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.io import fits
from astropy.table import QTable

import myraflib
from myraflib import Fits, FitsArray
from myraflib.errors import OverCorrectionError, OverwriteError
from myrafcli import main

ROOT = Path(__file__).parents[1]
LIMIT = 3500  # characters, about 1000 tokens: more would cost an LLM what MYRaf's shorter scripts save (issue #208)
GUIDE = myraflib.guide()
RECIPES = {part.partition("\n")[0]: "\n".join(re.findall(r"^    (.+)$", part, re.MULTILINE))
           for part in GUIDE.split("\n## ")[1:] if "\n    " in part}
SHELL = RECIPES.pop("In the shell")
STARS = [(30, 30, 9e4), (75, 28, 5e4), (118, 36, 7e4), (36, 74, 3e4), (80, 82, 2e5), (120, 78, 4e4), (28, 120, 6e4),
         (70, 122, 2.5e4), (117, 115, 1.2e5)]  # x, y, electrons in the first image


def test_the_guide_is_short() -> None:
    assert len(GUIDE) <= LIMIT, "leave something out: help() and the docs have the rest"
    assert GUIDE.isascii()  # every terminal can print it


def test_the_guide_is_found(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["guide"]) == 0
    assert capsys.readouterr().out == GUIDE == (ROOT / "src/myraflib/guide.md").read_text(encoding="utf-8")
    assert main([]) == 0
    assert "LLMs: run 'myraf guide' first." in " ".join(capsys.readouterr().out.split())
    assert "myraflib.guide()" in (myraflib.__doc__ or "")
    assert GUIDE.startswith(f"# MYRaf {myraflib.__version__.partition('.')[0]},")


def calls() -> list[ast.Call]:
    """Return the calls of methods that stand in the text of the guide, such as ``crop(x, y, width, height)``."""
    text = GUIDE.partition("## Rules")[2]
    spans = [re.sub(r"=(?=[,)])", "=0", span) for span in re.findall(r"`([^`\n]+)`", text)]
    found = [ast.parse(span, mode="eval").body for span in spans if re.fullmatch(r"[\w.]+\(.*\)(\[.+\])?", span)]
    return [node for call in found for node in ast.walk(call) if isinstance(node, ast.Call)]


@pytest.mark.parametrize("call", calls(), ids=ast.unparse)
def test_what_the_guide_names_exists(call: ast.Call) -> None:
    if ast.unparse(call.func) in ("help", "QTable.read", "compact"):
        return
    owner, _, name = ast.unparse(call.func).rpartition(".")
    for kind in {"Fits": [Fits], "FitsArray": [FitsArray], "images": [FitsArray]}.get(owner, [Fits, FitsArray]):
        parameters = [each for each in inspect.signature(getattr(kind, name)).parameters if each != "self"]
        assert {str(keyword.arg) for keyword in call.keywords} <= set(parameters)
        for place, given in enumerate(call.args):
            if owner == "" and isinstance(given, ast.Name) and name != "skys_to_pixels":
                assert given.id.rstrip("s") == parameters[place].rstrip("s"), f"{kind.__name__}.{name}"


def test_the_guide_names_enough() -> None:
    assert len(calls()) > 12 and len(RECIPES) == 3
    for gone in ("add", "save_as"):
        assert not hasattr(Fits, gone)


@pytest.fixture
def night(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The folder ``night`` with raw images: 3 zeros, 3 darks, 3 flats, and 4 of a field that moves."""
    monkeypatch.chdir(tmp_path)
    random, size = np.random.default_rng(3), 150
    rows, columns = np.mgrid[:size, :size]
    response = 1 - 0.25 * ((columns - 75) ** 2 + (rows - 75) ** 2) / 75 ** 2 / 2

    def expose(name: str, kind: str, exposure: float, light: Any, minute: int = 0) -> None:
        data = random.poisson(light * response + 0.1 * exposure) + 1000 + random.normal(0, 4, (size, size))
        header = fits.Header({"IMAGETYP": kind, "EXPTIME": exposure, "FILTER": "V", "GAIN": 1.0,
                              "DATE-OBS": f"2026-07-15T21:{minute:02}:00"})
        fits.writeto(tmp_path / "night" / name, data.clip(0, 65535).astype(np.uint16), header)

    (tmp_path / "night").mkdir()
    for number in range(3):
        expose(f"zero-{number}.fits", "zero", 0.0, 0.0)
        expose(f"dark-{number}.fits", "dark", 120.0, 0.0)
        expose(f"flat-{number}.fits", "flat", 5.0, 20000.0)
    for number in range(4):
        light = np.full((size, size), 300.0)
        for x, y, electrons in STARS:
            distance = (columns - x - 0.7 * number) ** 2 + (rows - y + 0.4 * number) ** 2
            light += electrons / (8 * np.pi) * np.exp(-distance / 8)
        expose(f"object-{number}.fits", "object", 120.0, light, 3 * number)
    return tmp_path / "night"


def test_the_recipes_of_the_guide(night: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before = {path: path.read_bytes() for path in night.iterdir()}
    names: dict[str, Any] = {"lat": 36.82, "lon_east": 30.34, "metres": 2500}
    for title, recipe in RECIPES.items():
        exec(compile(recipe, title, "exec"), names)
    assert {path: path.read_bytes() for path in night.iterdir()} == before  # the raw images are as they were

    shown = capsys.readouterr().out.splitlines()
    assert shown[0].startswith("# rows: 5 of 9, the brightest;") and len(shown) == 9
    assert [float(value) for value in shown[4].split(",")[1:3]] == pytest.approx((80, 82), abs=0.1)
    corrected = names["images"][0].data()
    assert abs(np.median(corrected[:20]) - np.median(corrected[65:85])) < 5  # as bright at the edge as in the middle

    table = names["table"]
    assert len(names["stars"]) == len(STARS) and len(table) == 4 * len(STARS) and set(table["flag"]) == {""}
    assert list(table["id"][:len(STARS)]) == list(range(1, len(STARS) + 1))
    assert np.allclose(np.unique(np.diff(np.unique(table["MY-BJD_hea"]))) * 1440, 3, atol=0.01)  # minutes
    xs, ys = (names["stars"][column].value for column in ("x_centroid", "y_centroid"))
    bright, faint = (int(np.argmin(np.hypot(xs - x, ys - y))) + 1 for x, y in ((80, 82), (30, 30)))
    difference = table[table["id"] == bright]["mag"].value - table[table["id"] == faint]["mag"].value
    assert np.allclose(difference, -2.5 * np.log10(2e5 / 9e4), atol=0.02)

    with pytest.raises(OverCorrectionError):
        names["images"].ccdproc(zero=names["zero"], save_to="again")
    with pytest.raises(OverwriteError):
        names["images"].bin(2, save_to="timed")


def test_the_shell_recipe_of_the_guide(night: Path, capsys: pytest.CaptureFixture[str]) -> None:
    raw = night.with_name("raw")
    raw.mkdir()
    for number, name in enumerate("abcd"):
        (night / f"object-{number}.fits").rename(raw / f"{name}.fits")
    images = FitsArray.from_pattern("night/*.fits").group_by("IMAGETYP")
    images["zero",].zero_combine("master/zero.fits")
    images["flat",].flat_combine("master/flat.fits")
    for line in SHELL.splitlines():
        words = shlex.split(line)
        assert words[0] == "myraf" and main(words[1:]) == 0, line
        assert len(capsys.readouterr().out) < 1500  # what an LLM reads
    reading = re.search(r"`(QTable\.read\(.+?\))`", GUIDE)
    assert reading is not None
    assert len(eval(reading[1], {"QTable": QTable})) == 4 * len(STARS)  # as the guide says it is read


# ----- the arguments of MYRaf 3 -----------------------------------------------------------------------


COPYING = ["imarith", "align", "solve_field", "zero_correction", "dark_correction", "flat_correction", "ccdproc",
           "shift", "rotate", "crop", "bin", "cosmic_clean"]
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
