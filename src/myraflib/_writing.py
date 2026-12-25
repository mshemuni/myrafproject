"""Writing files so that whoever looks finds the old one or the whole new one, never a part.

A new file is written to a hidden folder beside its place and moved there when it is
whole, which is one step on the same disk. After an error, on a full disk or after a
crash, the old file is as it was.
"""

from __future__ import annotations

import os
import secrets
import shutil
import stat
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path


@contextmanager
def hidden_folder(folder: Path) -> Iterator[Path]:
    """Make a hidden folder in ``folder``, for files that are not whole yet, and remove it at the end."""
    folder = folder.absolute()
    hidden = folder / f".myraf-{os.getpid()}-{secrets.token_hex(4)}"
    try:
        # Nobody else may look into it. On Windows a file would keep that rule at its place, so there it has none.
        hidden.mkdir(mode=0o777 if sys.platform == "win32" else 0o700)
    except OSError as exc:
        raise OSError(exc.errno, exc.strerror, str(folder)) from exc  # the hidden name says nothing to the user
    try:
        yield hidden
    finally:
        shutil.rmtree(hidden, ignore_errors=True)


@contextmanager
def replacing(path: Path) -> Iterator[Path]:
    """Say where to write the new file for ``path``; it takes its place at the end, unless there was an error.

    It has the same name there: a ``.gz`` file holds the name it was written with.
    """
    with hidden_folder(path.parent) as hidden:
        yield hidden / path.name
        move(hidden / path.name, path)


def move(new: Path, path: Path) -> None:
    """Move the file ``new`` to ``path``, in place of the file there, if any."""
    for pause in (0.1, 0.3, 0.6, 0):
        try:
            os.replace(new, path)
            return
        except PermissionError:
            if sys.platform != "win32" or not pause:
                raise
            time.sleep(pause)  # there a virus scanner may be reading the file that was just written


def keep_access(old: Path, new: Path) -> None:
    """Give the file ``new`` the permissions of ``old``, and its owner and group where the system allows it.

    When the group cannot be kept, the new one may do what everybody may: the rest was for the old group only.
    """
    if sys.platform == "win32":  # there a file has the rights of its folder; mypy knows sys.platform, not os.name
        return
    before, now = old.stat(), new.stat()
    mode = stat.S_IMODE(before.st_mode)
    if now.st_uid != before.st_uid:
        with suppress(OSError):  # only the administrator may give a file to somebody else
            os.chown(new, before.st_uid, -1)
    if now.st_gid != before.st_gid:
        try:
            os.chown(new, -1, before.st_gid)
        except OSError:
            mode = mode & ~0o070 | (mode & 0o007) << 3
    if stat.S_IMODE(now.st_mode) != mode:
        new.chmod(mode)
