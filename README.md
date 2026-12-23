[![tests](https://github.com/myrafproject/myrafproject/actions/workflows/tests.yml/badge.svg)](https://github.com/myrafproject/myrafproject/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.14%2B-3776ab?logo=python)
![OS](https://img.shields.io/badge/OS-Linux%20%7C%20Windows%20%7C%20macOS-lightgrey)
![License](https://img.shields.io/badge/License-GPLv3-a32d2a?logo=GNU)

# MYRaf

MYRaf is free software for astronomical image reduction and photometry, built on astropy.
It offers the same operations three ways: as a Python library (`myraflib`), as a command
line tool (`myraf`), and as a desktop application (`myraf gui`).

> **Status:** MYRaf 4.0.0 "Arf" is in development. MYRaf 3 is discontinued and will get no
> further releases; users on Python older than 3.14 can keep using the last v3 release.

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
