"""Files get their place when they are whole: errors half-way, files that came meanwhile, and what is left behind."""

import logging
import os
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits

from myraflib import _writing
from myraflib.errors import FileFormatError, OverwriteError
from myraflib.fits import Fits
from myraflib.fitsarray import FitsArray

# What a program does that is killed while it writes: nothing is tidied up.
KILLED = """import os, sys
from pathlib import Path
from myraflib import _writing
with _writing.replacing(Path(sys.argv[1])) as new:
    new.write_bytes(b"half")
    os._exit(9)
"""


@pytest.fixture
def noise() -> Fits:
    """An image of 2 MB, which does not become much smaller when it is compressed."""
    return Fits.from_data_header(np.random.default_rng(1).normal(size=(700, 700)).astype(np.float32))


@contextmanager
def full_disk() -> Iterator[None]:
    """Let writing fail when a file gets larger than 1 MB, as on a full disk."""
    resource = pytest.importorskip("resource", reason="Windows has no limit for the size of files")
    limits = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (2 ** 20, limits[1]))
    try:
        yield
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, limits)


def _killed_while_writing(path: Path) -> Path:
    """Return the hidden folder that a program killed while writing ``path`` has left."""
    before = set(path.parent.iterdir())
    assert subprocess.run([sys.executable, "-c", KILLED, str(path)]).returncode == 9
    (left,) = set(path.parent.iterdir()) - before
    assert left.name.startswith(".myraf-") and (left / path.name).read_bytes() == b"half"
    return left


# ----- errors half-way ----------------------------------------------------------------


@pytest.mark.parametrize("name", ["a.fits", "a.fits.gz", "a.fits.fz"])
@pytest.mark.parametrize("write", [
    lambda image, path: (image * 2).save(path, overwrite=True),
    lambda image, path: FitsArray([image, image]).combine(path, overwrite=True),
    lambda image, path: Fits.from_path(path).imarith(1.5, "+"),
    lambda image, path: Fits.from_path(path).hedit([f"KEY{number}" for number in range(60)], 1)],
    ids=["save", "combine", "in place", "header in place"])
def test_an_old_file_stays_when_the_new_one_cannot_be_written(tmp_path: Path, noise: Fits, name: str,
                                                              write: Callable[[Fits, Path], object]) -> None:
    path = tmp_path / name
    noise.save(path)
    before = path.read_bytes()
    with full_disk(), pytest.raises(OSError):
        write(noise, path)
    assert os.listdir(tmp_path) == [name] and path.read_bytes() == before
    write(noise, path)
    assert os.listdir(tmp_path) == [name] and path.read_bytes() != before


def test_no_part_of_a_new_file_is_left(tmp_path: Path, noise: Fits) -> None:
    with full_disk(), pytest.raises(OSError):
        noise.save(tmp_path / "a.fits")
    with full_disk(), pytest.raises(OSError):
        FitsArray([noise]).imarith(2, "*", save_to=tmp_path)
    assert os.listdir(tmp_path) == []


def test_a_file_that_came_in_the_meantime_is_not_replaced(tmp_path: Path, noise: Fits,
                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    path, writeto = tmp_path / "a.fits", fits.HDUList.writeto

    def slow(self: fits.HDUList, new: Path) -> None:
        writeto(self, new)
        path.write_bytes(b"mine")

    monkeypatch.setattr(fits.HDUList, "writeto", slow)
    with pytest.raises(OverwriteError, match="a.fits exists"):
        noise.save(path)
    assert os.listdir(tmp_path) == ["a.fits"] and path.read_bytes() == b"mine"
    noise.save(path, overwrite=True)
    np.testing.assert_array_equal(Fits.from_path(path).data(), noise.data())


def test_a_folder_one_may_not_write_to_is_named(tmp_path: Path, noise: Fits) -> None:
    folder = tmp_path / "archive"
    folder.mkdir()
    folder.chmod(0o500)
    if os.access(folder, os.W_OK):
        pytest.skip("the administrator may write to every folder, and Windows has no such folders")
    with pytest.raises(PermissionError) as error:
        noise.save(folder / "a.fits")
    folder.chmod(0o700)
    assert error.value.filename == str(folder)


def test_moving_waits_for_a_virus_scanner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    new, path = tmp_path / "new", tmp_path / "old"
    new.write_bytes(b"new")
    replace, busy, waited = os.replace, [True, True], []

    def refuse(source: Path, target: Path) -> None:
        if busy and busy.pop():
            raise PermissionError(13, "The process cannot access the file")
        replace(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", refuse)
        patch.setattr("time.sleep", waited.append)
        with pytest.raises(PermissionError):  # on other systems nobody else can hold a file
            patch.setattr(sys, "platform", "linux")
            _writing.move(new, path)
        patch.setattr(sys, "platform", "win32")
        _writing.move(new, path)
    assert path.read_bytes() == b"new" and len(waited) == 1


# ----- what is left behind ---------------------------------------------------------------


@pytest.mark.parametrize("change", [lambda image: image.imarith(1, "+"), lambda image: image.hedit("OBJECT", "M42")],
                         ids=["pixels", "header"])
def test_what_a_killed_program_left_is_removed(tmp_path: Path, noise: Fits, caplog: pytest.LogCaptureFixture,
                                               monkeypatch: pytest.MonkeyPatch, change: Callable[[Fits], Fits]) -> None:
    path = tmp_path / "a.fits"
    noise.save(path)
    left = _killed_while_writing(path)
    _, computer, process, number = left.name.split("-")
    others = [tmp_path / name for name in (f".myraf-0badc0de-{process}-{number}",  # there it may still run
                                           f"myraf-{computer}-{process}-{number}",  # a session: a setting keeps them
                                           f".myraf-{computer}-{os.getpid()}-{number}", ".myraf-notes")]
    for folder in others:
        folder.mkdir()
    monkeypatch.setattr(_writing, "_looked_at", set())  # as in a program that has not written here yet
    with caplog.at_level(logging.INFO, logger="myraflib"):
        change(Fits.from_path(path))
    assert set(tmp_path.iterdir()) == {path, *others} and f"{left}: removed" in caplog.text


def test_nothing_is_left_of_workers_that_were_stopped(tmp_path: Path) -> None:
    paths = [tmp_path / f"{number}.fits" for number in range(4)]
    for path in paths:
        Fits.from_data_header(np.ones((6, 8), dtype=np.float32)).save(path)
    paths[3].write_text("not FITS")  # an error in a worker: the others are stopped
    out = tmp_path / "out"
    out.mkdir()
    left = [_killed_while_writing(paths[0]), _killed_while_writing(out / "0.fits")]
    with pytest.raises(FileFormatError):
        FitsArray.from_paths(paths, workers=2).bin(2, save_to=out)
    assert not any(folder.exists() for folder in left)
