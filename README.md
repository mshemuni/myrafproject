[![tests](https://github.com/myrafproject/myrafproject/actions/workflows/tests.yml/badge.svg)](https://github.com/myrafproject/myrafproject/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.14%2B-3776ab?logo=python)
![OS](https://img.shields.io/badge/OS-Linux%20%7C%20Windows%20%7C%20macOS-lightgrey)
![License](https://img.shields.io/badge/License-GPLv3-a32d2a?logo=GNU)

# MYRaf

MYRaf is free software for astronomical image reduction and photometry, built on astropy.
It offers the same operations three ways: as a Python library (`myraflib`), as a command
line tool (`myraf`), and as a desktop application (`myraf gui`).

> **Status:** MYRaf 4.0.0 "Arf" is in development. **MYRaf 3 is discontinued** and will get no
> further releases. Scripts written for it need changes:
> [From MYRaf 3 to 4](https://myraf.readthedocs.io/en/latest/migration.html).

## Installation

MYRaf needs Python 3.14 or newer.

| Install | What you get |
|---|---|
| `pip install myraf` | the library and the `myraf` command |
| `pip install "myraf[gui]"` | also the desktop application, opened with `myraf gui` |

```bash
myraf --version
myraf --help
myraf gui
```

The last MYRaf 3, for Python 3.11, can still be installed with `pip install "myraf<4"`.

### Tab completion

The Tab key completes commands, options, file names and header keywords, once your shell's startup
file has the line for your shell:

```bash
eval "$(myraf completion bash)"   # bash, in ~/.bashrc
eval "$(myraf completion zsh)"    # zsh, in ~/.zshrc, below compinit
myraf completion fish | source    # fish, in ~/.config/fish/config.fish
```

### With an LLM

MYRaf comes with a short guide for LLMs, for the version that is installed. Tell yours to run this first:

```bash
myraf guide
```

## Documentation

- [Getting started](https://myraf.readthedocs.io/en/latest/start.html): a first image in Python, on the
  command line and in the window
- [How MYRaf works](https://myraf.readthedocs.io/en/latest/overview.html), above all when it changes your files
- [Example notebooks](https://myraf.readthedocs.io/en/latest/notebooks/index.html), from raw images to a light curve
- [The window](https://myraf.readthedocs.io/en/latest/gui/index.html),
  [the command line](https://myraf.readthedocs.io/en/latest/cli/index.html) and
  [the Python library](https://myraf.readthedocs.io/en/latest/api/index.html)
- [From MYRaf 3 to 4](https://myraf.readthedocs.io/en/latest/migration.html), and the
  [changelog](https://myraf.readthedocs.io/en/latest/changelog.html)

## Development

```bash
pyenv install 3.14.2        # the version pinned in .python-version
python -m venv .venv
source .venv/bin/activate
pip install -e ".[test,docs,gui]"
tox                         # tests with coverage, flake8, mypy and the docs
tox -e docs                 # only the docs, into docs/_build/html
pytest -m speed             # timing checks (not part of tox)
```

## License

MYRaf is distributed under the GNU General Public License v3. See [LICENSE](LICENSE).

Bug reports and questions: [issues](https://github.com/myrafproject/myrafproject/issues).
