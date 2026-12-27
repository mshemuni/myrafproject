"""Describe the ``myraf`` commands in the docs from their parser, so that a page always says what ``--help`` says.

A Sphinx extension that replaces two lines of a page, before Sphinx reads it:

- ``.. command:: bin`` becomes what the command does, its usage and its options, each with a link of its own
  (``:option:`myraf bin --factor```), and the methods of the library that it calls;
- ``.. commands:: bin crop`` becomes a table of these commands, with links to their pages.

It needs only the standard library and ``myrafcli``, so the tests can use it without Sphinx.
"""

import argparse
import re
from collections.abc import Iterator
from functools import partial
from typing import Any

from myrafcli import _common, build_parser

LINE = re.compile(r"^\.\. (commands?):: (.+)$", re.MULTILINE)
LITERAL = re.compile(r"""(?<!\w)'[^']+'(?!\w)|(?:eval |pip install )?"[^"]+"|(?<![\w-])--[a-z][\w-]*|~/[\w./]+\w""")
SHARED = ("quiet", "workers", "one_based", "format", "columns", "sort", "limit",
          "save", "output_dir", "overwrite")  # on the page "common"


def plain(text: str) -> str:
    """Return ``text`` with the characters that mean something in reStructuredText escaped."""
    return re.sub(r"([\\`*_|<>\[\]])", r"\\\1", text)


def prose(text: str) -> str:
    """Return a help text for a page: options, paths and what stands in quotes are set as code."""
    parts, end = [], 0
    for match in LITERAL.finditer(text):
        parts += [plain(text[end:match.start()]), f"``{match[0].strip("'")}``"]
        end = match.end()
    return "".join([*parts, plain(text[end:])])


def subparsers(parser: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    """Return the commands of ``parser`` by name, in order."""
    return next((dict(action.choices) for action in parser._actions
                 if isinstance(action, argparse._SubParsersAction)), {})


def options(parser: argparse.ArgumentParser) -> list[argparse.Action]:
    """Return the arguments and options of ``parser``: its own first, no ``--help``, no commands."""
    found = [action for action in parser._actions
             if not isinstance(action, argparse._SubParsersAction | argparse._HelpAction)]
    return sorted(found, key=lambda action: (bool(action.option_strings), action.dest in SHARED))


def values(action: argparse.Action) -> str:
    """Return what is written after an option (or for an argument), as ``--help`` shows it: ``N [N ...]``."""
    if action.nargs == 0:
        return ""
    name: Any = action.metavar or ("{" + ",".join(map(str, action.choices)) + "}" if action.choices else
                                   action.dest.upper() if action.option_strings else action.dest)
    if isinstance(name, tuple):
        return " ".join(name)
    if isinstance(action.nargs, int):
        return " ".join([name] * action.nargs)
    return {"+": f"{name} [{name} ...]", "?": f"[{name}]"}.get(action.nargs or "", name)


def usage(parser: argparse.ArgumentParser) -> str:
    """Return the usage of ``parser``, the same on every terminal."""
    parser.formatter_class = partial(argparse.HelpFormatter, width=100)
    parser.color = False
    return parser.format_usage().removeprefix("usage: ").replace("\n" + " " * len("usage: "), "\n").rstrip()


def describe(parser: argparse.ArgumentParser, about: str) -> Iterator[str]:
    """Yield the lines about ``parser`` and, in sections of their own, about its commands."""
    yield from (prose(about), "")
    commands = subparsers(parser)
    if not commands:
        yield from (".. code-block:: text", "", *(f"   {line}" for line in usage(parser).splitlines()), "",
                    f".. program:: {parser.prog}", "", "For example:", "", ".. code-block:: bash", "",
                    *(f"   {line}" for line in _common.EXAMPLES[parser.prog]), "")
    listed = options(parser)
    shared = next((action for action in listed if action.option_strings and action.dest in SHARED), None)
    for action in listed:
        if action is shared:
            yield from ("Options that many commands have (:doc:`common`):", "")
        shown = values(action)
        names = ", ".join(f"{name} {shown}".rstrip() for name in action.option_strings) or shown
        text = (action.help or "") % {**vars(action), "prog": parser.prog}
        needed = " (required)" if action.required and action.option_strings else ""
        yield from (f".. option:: {names}", "", f"   {prose(text)}{needed}", "")
    texts = {choice.dest: choice.help or "" for action in parser._actions
             if isinstance(action, argparse._SubParsersAction) for choice in action._choices_actions}
    for name, command in commands.items():
        yield from (command.prog, "-" * len(command.prog), "")
        text = command.description or texts[name]
        yield from describe(command, text[:1].upper() + text[1:].rstrip(".") + ".")


def methods(name: str) -> str:
    """Return the sentence about the library's methods that the command ``name`` calls."""
    from myraflib import Fits

    links = [f":meth:`~myraflib.{'Fits' if hasattr(Fits, method) else 'FitsArray'}.{method}`"
             for method in _common.COMMANDS[name]]
    return f"In Python: {', '.join(links)}." if links else ""


def command(name: str) -> str:
    """Return what a page says about the command ``name``."""
    parser = subparsers(build_parser())[name]
    return "\n".join([*describe(parser, parser.description or ""), methods(name)]).rstrip()


def table(names: list[str]) -> str:
    """Return a table of the commands ``names``: a link to the page of each, and the first sentence about it."""
    parsers = subparsers(build_parser())
    about = {name: re.split(r"(?<!e\.g)\. ", parsers[name].description or "")[0].rstrip(".") for name in names}
    rows = [f"   * - :doc:`{name}`\n     - {prose(text)}" for name, text in about.items()]
    return "\n".join([".. list-table::", "   :widths: 20 80", "   :width: 100%", "", *rows])


def expand(text: str) -> str:
    """Return the text of a page with its ``command`` and ``commands`` lines replaced."""
    return LINE.sub(lambda match: command(match[2]) if match[1] == "command" else table(match[2].split()), text)


def _read(app: Any, docname: str, content: list[str]) -> None:
    content[0] = expand(content[0])


def setup(app: Any) -> dict[str, bool]:
    """Called by Sphinx."""
    app.connect("source-read", _read)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
