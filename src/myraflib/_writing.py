"""Writing files so that whoever looks finds the old one or the whole new one, never a part.

A new file is written to a hidden folder beside its place and moved there when it is
whole, which is one step on the same disk. After an error, on a full disk or after a
crash, the old file is as it was.

The hidden folder is removed at the end. One that is left by a program that was killed
is removed by the next program that writes there: the name tells the computer and the
process, so it is known whether the folder is still in use.
"""

from __future__ import annotations

import os
import re
import secrets
import shutil
import socket
import stat
import sys
import time
import zlib
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

import psutil

from myraflib import _log

logger = _log.logger(__name__)

# Several computers may write to the same network drive. Windows and a Linux inside it have one name, but each has
# processes of its own.
COMPUTER = f"{zlib.crc32(f'{sys.platform} {socket.gethostname()}'.encode()):08x}"
FOLDER = re.compile(r"myraf-([0-9a-f]{8})-([0-9]{1,9})-[a-z0-9_-]+")  # the computer, the process and a random end

_looked_at: set[Path] = set()  # the folders where this process has looked for leftovers


def folder_prefix() -> str:
    """Return how the names of the folders begin that this process makes: they tell the computer and the process."""
    return f"myraf-{COMPUTER}-{os.getpid()}-"


def maker(name: str) -> int | None:
    """Return the process of this computer that made the folder ``name``, or ``None`` if none of them did."""
    made = FOLDER.fullmatch(name)
    return int(made[2]) if made is not None and made[1] == COMPUTER else None


@contextmanager
def hidden_folder(folder: Path) -> Iterator[Path]:
    """Make a hidden folder in ``folder``, for files that are not whole yet, and remove it at the end."""
    folder = folder.absolute()
    remove_leftovers(folder)
    hidden = folder / f".{folder_prefix()}{secrets.token_hex(4)}"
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


def remove_leftovers(folder: Path, again: bool = False) -> None:
    """Remove the hidden folders in ``folder`` that processes of this computer made which do not run any more.

    Each process looks once at every folder that it writes to, unless ``again``.
    """
    folder = folder.absolute()
    if folder in _looked_at and not again:
        return
    _looked_at.add(folder)
    try:
        names = os.listdir(folder)
    except OSError:  # one may be allowed to write to a folder and not to list it
        return
    for name in names:
        process, left = maker(name[1:]) if name.startswith(".") else None, folder / name
        if process is not None and not psutil.pid_exists(process):
            shutil.rmtree(left, ignore_errors=True)
            if not left.exists():  # what another user left stays
                logger.info("%s: removed what a program that was stopped had left", left)
