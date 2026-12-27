"""The ``completion`` command: print the shell setup for tab completion."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common
from myrafcli._complete import SHELLS

SETUP = {
    "bash": 'eval "$(myraf completion bash)"   # in ~/.bashrc',
    "zsh": 'eval "$(myraf completion zsh)"    # in ~/.zshrc',
    "fish": "myraf completion fish | source   # in ~/.config/fish/config.fish",
}


def register(subparsers: Any) -> None:
    """Add ``completion``."""
    parser = _common.add_command(
        subparsers, "completion", run_completion,
        "Print the script that turns on tab completion for myraf. Add one line to your shell's startup file: "
        + "; ".join(SETUP.values()) + ".")
    parser.add_argument("shell", choices=SHELLS, help="your shell")
    _common.add_examples(parser, "myraf completion bash")


def run_completion(args: argparse.Namespace) -> int:
    import argcomplete

    print(argcomplete.shellcode(["myraf"], shell=args.shell))
    return 0
