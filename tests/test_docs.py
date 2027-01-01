"""The documentation: every method and command has a page, and every example gives what the page says.

Python examples (``>>>``) are run in the pages and in the docstrings. In the pages the
commands of ``.. code-block:: console`` are run too, after the page's Python examples and in
the same folder, which is called ``/data`` in the text. Installation commands and those that
need a window or the network stand in other blocks. They are not run, but ``myraf`` must know them.
The guide to the window has its own tests, in ``test_docs_window.py``.

The examples at the end of the help of the commands are run too. They and the docstrings find the files of
``example_files.py``, and must leave them as they are.
"""

import argparse
import ast
import doctest
import importlib.util
import inspect
import io
import json
import re
import shlex
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy import conf
from astropy import units as u

import myrafcli
from myraflib import config, errors, protocol, temp
from myraflib.fits import Fits
from myraflib.fitsarray import FitsArray
from example_files import forget, make_files
from myrafcli import _common, build_parser, completion, main

DOCS = Path(__file__).parents[1] / "docs"
PAGES = {str(path.relative_to(DOCS).with_suffix("").as_posix()): path for path in sorted(DOCS.rglob("*.rst"))
         if "_build" not in path.parts and "_templates" not in path.parts and "generated" not in path.parts}
NAMES = {"Fits": Fits, "FitsArray": FitsArray, "np": np, "u": u}
FLAGS = doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE
DOCSTRINGS = {test.name: test
              for item in (Fits, FitsArray, config, errors, protocol, temp)
              for test in doctest.DocTestFinder().find(item, item.__name__, extraglobs=NAMES) if test.examples}


def _describer() -> Any:
    """Return ``docs/commands.py``, which writes the pages of the commands."""
    spec = importlib.util.spec_from_file_location("docs_commands", DOCS / "commands.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


describer = _describer()
COMMANDS: dict[str, argparse.ArgumentParser] = describer.subparsers(build_parser())
EXAMPLES = {name: lines for name, lines in _common.EXAMPLES.items()
            if name not in ("myraf hcalc", "myraf config", "myraf observatory")}  # these show those of their commands
NOT_RUN = {"myraf solve", "myraf map2sky", "myraf gui", "myraf analyze --restore", "Fits.solve_field"}
"""Examples that need the internet, a window, or what a stopped job left behind: only their form is tested."""
WITH_EXAMPLES = {
    *(f"FitsArray.{name}" for name in ("from_pattern", "group_by", "ccdproc", "combine", "zero_combine", "dark_combine",
                                       "flat_combine", "align", "photometry", "light_curve", "save")),
    *(f"Fits.{name}" for name in ("from_path", "save", "extract", "ccdproc", "cosmic_clean", "imarith", "solve_field")),
}
"""Methods that must have an example (question 106 of the plan)."""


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


def parsed(command: str) -> argparse.Namespace:
    """Return the options of a ``myraf`` command, without running it; it ends the test when it does not know a word."""
    return build_parser().parse_args(myrafcli._joined(shlex.split(command)[1:]))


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


@pytest.fixture(scope="module")
def made(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The files of the examples, made once, away from the user's settings and temporary folder."""
    files, home = tmp_path_factory.mktemp("files"), tmp_path_factory.mktemp("home")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("myraflib.config._default_folder", lambda: home / "MYRaf")
        patch.setattr(tempfile, "tempdir", str(home))
        patch.setattr(temp, "_session", None)
        config.config.set("workers", 1)
        make_files(files)
    return files


@pytest.fixture
def files(name: str, folder: Path, made: Path) -> Iterator[Path]:
    """Copies of the files for the examples of ``name``, in the current folder; at the end they must be as they were."""
    shutil.copytree(made, folder, dirs_exist_ok=True)
    forget(folder, name)
    before = {path: path.read_bytes() for path in folder.rglob("*") if path.is_file()}
    yield folder
    assert [path for path, content in before.items() if path.read_bytes() != content] == []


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
def test_examples_of_a_docstring(name: str, files: Path) -> None:
    if name not in NOT_RUN:
        run_python(DOCSTRINGS[name], files)
        return
    method = getattr(NAMES[name.partition(".")[0]], name.partition(".")[2])
    calls = [node for example in DOCSTRINGS[name].examples for node in ast.walk(ast.parse(example.source))
             if isinstance(node, ast.Call) and ast.unparse(node.func).endswith(f".{method.__name__}")]
    assert calls
    for call in calls:
        inspect.signature(method).bind(None, *call.args, **{str(each.arg): each.value for each in call.keywords})


def test_methods_that_one_needs_first_have_examples() -> None:
    assert set(DOCSTRINGS) >= WITH_EXAMPLES


def test_every_command_has_examples() -> None:
    inner = {f"myraf {name}": describer.subparsers(parser) for name, parser in COMMANDS.items()}
    assert set(EXAMPLES) == {name for name, parts in inner.items() if not parts} | {
        f"{name} {part}" for name, parts in inner.items() for part in parts}
    for name, parts in inner.items():
        own = _common.EXAMPLES[name]
        assert 1 <= len(own) <= 2 and (not parts or set(own) <= {line for part in parts
                                                                 for line in EXAMPLES[f"{name} {part}"]})


@pytest.mark.parametrize("name", EXAMPLES)
def test_examples_in_the_help_of_a_command(name: str, files: Path) -> None:
    words = name.split()[1:]
    parser = COMMANDS[words[0]] if len(words) == 1 else describer.subparsers(COMMANDS[words[0]])[words[1]]
    page = describer.expand(PAGES[f"cli/{words[0]}"].read_text(encoding="utf-8"))
    assert parser.format_help().endswith("\nexamples:\n" + "".join(f"  {line}\n" for line in EXAMPLES[name]))
    if name != "myraf observatory add":
        config.config.add_observatory("Home", 36.9, 30.7, 50)
    for line in EXAMPLES[name]:
        assert (line + " ").startswith(name + " ") and f"\n   {line}\n" in page
        parsed(line)
        if not any(line.startswith(other) for other in NOT_RUN):
            run_command(line)


@pytest.mark.parametrize("name", [
    name for name, lines in EXAMPLES.items() if name not in NOT_RUN and hasattr(parsed(lines[0]), "format")
    and name != "myraf config show"])  # these are the settings by name
def test_examples_give_a_program_json(name: str, files: Path) -> None:
    config.config.add_observatory("Home", 36.9, 30.7, 50)
    for line in EXAMPLES[name]:
        if "--cards" in line or any(line.startswith(other) for other in NOT_RUN):
            continue
        run_command(f"{line} -f json > said.json")
        said = json.loads(Path("said.json").read_text(encoding="utf-8"))
        assert isinstance(said["warnings"], list) and said.keys() & {"rows", "groups", "files"}
        given = parsed(line)
        if getattr(given, "output_dir", None) or hasattr(given, "output"):
            assert said["files"] and not said["in_place"] and all(Path(file).is_file() for file in said["files"])


def test_every_command_that_writes_files_has_a_format() -> None:
    for parser in (*COMMANDS.values(), *describer.subparsers(COMMANDS["hcalc"]).values()):
        options = parser._option_string_actions
        assert "--format" in options or not {"--output-dir", "--output"} & options.keys(), parser.prog


@pytest.mark.parametrize("name", EXAMPLES)
def test_examples_that_would_change_files_write_copies(name: str) -> None:
    for line in EXAMPLES[name]:
        given = parsed(line)
        if hasattr(given, "output_dir") and not hasattr(given, "format"):
            assert given.output_dir, line


def test_every_command_has_a_page() -> None:
    names = set(COMMANDS)
    pages = {name.removeprefix("cli/") for name in PAGES if name.startswith("cli/")} - {"index", "common"}
    assert pages == names
    for name in names:
        assert PAGES[f"cli/{name}"].read_text(encoding="utf-8").count(f"\n.. command:: {name}\n") == 1, name
    index = PAGES["cli/index"].read_text(encoding="utf-8")
    listed = " ".join(re.findall(r"^\.\. commands:: (.+)$", index, re.MULTILINE)).split()
    assert sorted(listed) == sorted(names)
    assert set(re.findall(r"^   ([\w-]+)$", index.split(":hidden:")[1], re.MULTILINE)) == names | {"common"}


@pytest.mark.parametrize("name", COMMANDS)
def test_page_of_a_command_has_every_option(name: str) -> None:
    text = describer.expand(PAGES[f"cli/{name}"].read_text(encoding="utf-8"))
    parsers = [COMMANDS[name]]
    for parser in parsers:  # the commands of a command are added below
        assert f".. program:: {parser.prog}\n" in text or describer.subparsers(parser)
        parsers += describer.subparsers(parser).values()
        for action in parser._actions:
            if isinstance(action, argparse._HelpAction | argparse._SubParsersAction):
                continue
            for option in action.option_strings or [describer.values(action)]:
                assert re.search(rf"^\.\. option:: (.*, )?{re.escape(option)}( |,|$)", text, re.MULTILINE), option
            assert (action.help or "").strip(), f"{parser.prog} {action.dest} has no help"


def test_commands_that_are_not_run_exist() -> None:
    parser, found = build_parser(), 0
    for name, path in PAGES.items():
        for block in re.findall(r"^\.\. code-block:: bash\n((?:\n| .*\n?)+)", path.read_text(encoding="utf-8"), re.M):
            for line in block.splitlines():
                words = shlex.split(line.partition(" > ")[0])
                if words[:1] == ["myraf"]:
                    parser.parse_args(words[1:])  # ends the test when it does not know a word
                    found += 1
    assert found > 10


def test_completion_page_has_the_line_of_every_shell() -> None:
    text = PAGES["cli/completion"].read_text(encoding="utf-8")
    for shell, line in completion.SETUP.items():
        command, _, file = line.partition("#")
        assert f"\n{shell}\n{'-' * len(shell)}\n" in text
        assert f"\n   {command.strip()}\n" in text and f"``{file.strip().removeprefix('in ')}``" in text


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
