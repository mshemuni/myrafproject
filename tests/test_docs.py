"""The documentation: every public method has a page, and every example gives what the page says.

Python examples (``>>>``) are run in the pages and in the docstrings. In the pages the
commands of ``.. code-block:: console`` are run too, after the page's Python examples and in
the same folder, which is called ``/data`` in the text. Installation commands and
``myraf gui`` stand in other blocks and are not run.
"""

import doctest
import io
import re
import shlex
from collections.abc import Iterator
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import numpy as np
import pytest
from astropy import conf
from astropy import units as u

from myraflib import config, errors, protocol, temp
from myraflib.fits import Fits
from myraflib.fitsarray import FitsArray
from myrafcli import main

DOCS = Path(__file__).parents[1] / "docs"
PAGES = {str(path.relative_to(DOCS).with_suffix("").as_posix()): path for path in sorted(DOCS.rglob("*.rst"))
         if "_build" not in path.parts and "_templates" not in path.parts and "generated" not in path.parts}
NAMES = {"Fits": Fits, "FitsArray": FitsArray, "np": np, "u": u}
FLAGS = doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE
DOCSTRINGS = {test.name: test
              for item in (Fits, FitsArray, config, errors, protocol, temp)
              for test in doctest.DocTestFinder().find(item, item.__name__, extraglobs=NAMES) if test.examples}


class SameOutput(doctest.OutputChecker):
    """Compare what an example gives here with the text, which was written on Linux, in the folder ``/data``."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def check_output(self, want: str, got: str, optionflags: int) -> bool:
        for name in (repr(str(self.folder))[1:-1], str(self.folder), self.folder.as_posix()):
            got = got.replace(name, "/data")
        got = got.replace("WindowsPath", "PosixPath").replace("\\\\", "/").replace("\\", "/")
        for varies, same in (("-{3,}", "---"),  # under a column of a table: as long as its longest text, a path perhaps
                             (r"# \S+ [\d-]+T[\d:]+Z", "# VERSION TIME")):  # in the history
            want, got = re.sub(varies, same, want), re.sub(varies, same, got)
        return super().check_output(want, got, optionflags)


def run_python(test: doctest.DocTest, folder: Path) -> None:
    report: list[str] = []
    runner = doctest.DocTestRunner(SameOutput(folder), verbose=False, optionflags=FLAGS)
    runner.run(test, out=report.append)
    assert not runner.failures, "".join(report)


def run_command(command: str) -> str:
    """Run a ``myraf`` command, writing its output to a file after ``>``; return what the terminal shows."""
    command, _, target = command.partition(" > ")
    words = shlex.split(command)
    assert words[0] == "myraf", f"{command}: only myraf commands are run; put others in a bash block"
    terminal, file = io.StringIO(), io.StringIO()
    with redirect_stderr(terminal), redirect_stdout(file if target else terminal):
        code = main(words[1:])
    assert code == 0, f"$ {command}\n{terminal.getvalue()}"
    if target:
        Path(target.strip()).write_text(file.getvalue(), encoding="utf-8")
    return terminal.getvalue()


def commands(text: str) -> list[tuple[str, str]]:
    """Return the ``myraf`` commands of a page's console blocks, each with the output the page shows."""
    found = []
    for block in re.findall(r"^\.\. code-block:: console\n((?:\n| .*\n?)+)", text, re.MULTILINE):
        for part in re.split(r"^ *\$ ", block, flags=re.MULTILINE)[1:]:
            command, _, output = part.replace("\\\n", " ").partition("\n")
            found.append((command, output))
    return found


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    monkeypatch.chdir(tmp_path)
    with conf.set_temp("max_width", 1000):  # the tables are wider here: they have the path of this folder
        yield tmp_path


@pytest.mark.parametrize("kind, page", [(Fits, "api/fits"), (FitsArray, "api/fitsarray")])
def test_every_public_method_has_a_page(kind: type, page: str) -> None:
    listed = re.findall(rf"^ +{kind.__name__}\.(\w+)$", PAGES[page].read_text(encoding="utf-8"), re.MULTILINE)
    assert len(listed) == len(set(listed))
    assert set(listed) == {name for name in vars(kind) if not name.startswith("_")}


def test_every_public_method_says_what_it_does() -> None:
    for kind in (Fits, FitsArray, config.Config, protocol.Progress, protocol.CancelEvent):
        for name, item in vars(kind).items():
            if not name.startswith("_"):
                assert (getattr(item, "__doc__", None) or "").strip(), f"{kind.__name__}.{name} has no docstring"


@pytest.mark.parametrize("name", DOCSTRINGS)
def test_examples_of_a_docstring(name: str, folder: Path) -> None:
    run_python(DOCSTRINGS[name], folder)


def test_settings_table() -> None:
    """The settings on their page exist, with the defaults it gives."""
    text = PAGES["api/config"].read_text(encoding="utf-8")
    rows = re.findall(r"^   \* - ``(.+)``\n     - (?:``(.+)``|empty)$", text, re.M)
    assert len(rows) == text.count("   * - ") - 1  # all but the headings
    for name, default in rows:
        assert str(config.config.default(name)) == default, name


@pytest.mark.parametrize("name", PAGES)
def test_examples_of_a_page(name: str, folder: Path) -> None:
    text = PAGES[name].read_text(encoding="utf-8")
    run_python(doctest.DocTestParser().get_doctest(text, {}, name, str(PAGES[name]), 0), folder)
    for command, expected in commands(text):
        shown = run_command(command)
        assert SameOutput(folder).check_output(expected, shown, FLAGS), f"$ {command}\n{shown}"
