# Working on MYRaf's code

For LLMs that change this repository. To use MYRaf, read `src/myraflib/guide.md` instead.

MYRaf 4 reduces astronomical images. `src/myraflib` is the library and does all the work; `src/myrafcli` (the command `myraf`) and `src/myrafgui` (the window, PySide6) only call it. `myraf-v4-plan.md` has the design and why it is so.

## Before you change code
- Every change has an issue in `mshemuni/myrafproject`. Open one if there is none.
- A new decision goes into `myraf-v4-plan.md` first: the question with its answer, a new row at the top of the Version table, and the number above it. Do not decide again what is decided there.
- Branch from `main`. Commit, push or merge only when you are asked to. `main` of `myrafproject/myrafproject` is MYRaf 3: leave it alone.

## Rules
- Do what IRAF does where nothing is decided, and check it in IRAF's source.
- `Fits` and `FitsArray` have the same methods with the same arguments, and every operation has a command. Tests compare them, so change all of them together.
- The command line and the window use only public names of `myraflib`: no module or method that begins with `_`.
- Building the parser of `myraf` must not import numpy or astropy: Tab completion does it on every key. Commands import `myraflib` when they run.
- An operation changes the file in place unless it gets `save_to`. Do not write files in another way than the library does.
- Expected errors are kinds of `MYRafError`, in `src/myraflib/errors.py`, with an `Advice` for what helps.
- Forms are drawn in `src/myrafgui/ui/*.ui`. The `ui_*.py` beside them are made by `pyside6-uic`: do not edit them.
- A module of `myraflib` gets its logger from `_log.logger(__name__)`, so that a batch says the same warning once.
- Docstrings and pages are for users, in simple English. Their examples run as tests.
- A fix or an improvement raises the version in `src/myraflib/_version.py`, and what users notice goes into `CHANGELOG.md`.
- An LLM must spend less with MYRaf than with astropy: `tests/test_tokens.py` limits the guide, the warnings and what commands print. `python tests/tokens/measure.py` shows the count.
- Never commit `data/`. Tests use no network and no settings of the user.

## Checks
Python 3.14, and `pip install -e ".[test,docs,gui]"`. Without a screen, set `QT_QPA_PLATFORM=offscreen`.

```bash
pytest tests/test_geometry.py   # one file; all of tests/ takes over 10 minutes in one process
flake8 src tests docs
mypy
tox -e docs                     # every warning is an error
```

Run the test files that your change touches, and `tests/test_docs.py`, `tests/test_parameters.py` and `tests/test_public.py` when you add or rename anything public. A new command needs an example in its help (`_common.add_examples`) and a page in `docs/cli`, a new method a line in `docs/api`.
