"""The same warning is said once for all images of a batch (issue #210)."""

import logging
import re
import threading
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.io import fits

import myraflib
from myraflib import _log
from myraflib.errors import MYRafError
from myraflib.fits import Fits
from myraflib.fitsarray import FitsArray

logger = _log.logger("myraflib.somewhere")
NEVER_UP: dict[str, Any] = {"target": "00:00:00 -80:00:00", "location": (80, 0, 0)}
NO_AIRMASS = "the target is below the horizon: it has no airmass"
BAD_UNIT = "unreadable BUNIT 'counts per hour', using ADU"


@pytest.fixture
def files(tmp_path: Path) -> list[Path]:
    """Five images with a time, a field of stars and a unit that cannot be read."""
    yy, xx = np.mgrid[0:90, 0:90]
    data = 100.0 + np.random.default_rng(1).normal(0.0, 1.0, (90, 90))
    for x, y, flux in ((15, 12, 5000.0), (40, 30, 3000.0), (25, 58, 4000.0), (70, 66, 6000.0), (60, 20, 3500.0)):
        data += flux / (8 * np.pi) * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 8)
    paths = [tmp_path / "raw" / f"{name}.fits" for name in "abcde"]
    paths[0].parent.mkdir()
    for minute, path in enumerate(paths):
        header = fits.Header([("DATE-OBS", f"2026-01-01T20:0{minute}:00"), ("EXPTIME", 30.0),
                              ("BUNIT", "counts per hour")])
        fits.PrimaryHDU(data.astype(np.float32), header).writeto(path)
    return paths


def said(caplog: pytest.LogCaptureFixture, level: int = logging.WARNING) -> list[str]:
    messages = [record.getMessage() for record in caplog.records if record.levelno >= level]
    caplog.clear()
    return messages


# ----- what is the same ---------------------------------------------------------------


def warn(texts: dict[str, str], labels: list[str] | None = None) -> None:
    with _log.batch(labels or list(texts)):
        for label, text in texts.items():
            with _log.image(label):
                logger.warning(text)


@pytest.mark.parametrize("count, end", [
    (1, ""), (2, " (2 of 2 images: 0.fits, 1.fits)"), (3, " (3 of 3 images: 0.fits, 1.fits, 2.fits)"),
    (4, " (4 of 4 images, the first is 0.fits)"), (333, " (333 of 333 images, the first is 0.fits)"),
])
def test_the_number_of_images(count: int, end: str, caplog: pytest.LogCaptureFixture) -> None:
    warn({f"/night/{number}.fits": "no exposure" for number in range(count)})
    assert said(caplog) == [f"no exposure{end}"]


def test_the_first_is_that_of_the_batch_and_not_the_first_to_warn(caplog: pytest.LogCaptureFixture) -> None:
    labels = [f"{name}.fits" for name in "abcdef"]
    warn({label: f"{label}: 3 of {place} pixels" for place, label in reversed(list(enumerate(labels[1:])))}, labels)
    assert said(caplog) == ["b.fits: 3 of 0 pixels (5 of 6 images, the first is b.fits)"]


def test_numbers_and_the_name_may_differ_but_not_the_reason(caplog: pytest.LogCaptureFixture) -> None:
    warn({"/n/a.fits": "a.fits: 3 pixels, -1.5e-07 to 2", "/n/b.fits": "b.fits: 14 pixels, 0.25 to 1e5",
          "/n/c.fits": "c.fits: no pixels", "/n/d.fits": "the unit 'foo1'", "/n/e.fits": "the unit 'foo2'"})
    assert said(caplog) == [
        "a.fits: 3 pixels, -1.5e-07 to 2 (2 of 5 images: a.fits, b.fits)", "c.fits: no pixels",
        "the unit 'foo1' (1 of 5 images: d.fits)", "the unit 'foo2' (1 of 5 images: e.fits)"]


def test_the_name_of_the_new_file_may_differ_too(caplog: pytest.LogCaptureFixture) -> None:
    warn({"memory_1": "x.fits: 3 pixels cut", "/n/m.fits[2]": "m.fits: 4 pixels cut", "/n/b.ser": "b.ser: 1 pixels cut",
          "/n/c.fits.gz": "c.fits.gz: 9 pixels cut"})
    assert said(caplog) == ["x.fits: 3 pixels cut (4 of 4 images, the first is memory_1)"]


def test_an_image_that_is_not_of_the_batch(caplog: pytest.LogCaptureFixture) -> None:
    warn({"flat.fits": "no unit"}, ["a.fits", "b.fits"])
    warn({"a.fits": "no unit", "flat.fits": "no unit"}, ["a.fits", "b.fits"])
    assert said(caplog) == ["no unit (flat.fits)", "no unit (2 images: a.fits, flat.fits)"]


def test_other_lines_do_not_wait(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="myraflib"), _log.batch(["a.fits", "b.fits"]):
        logger.warning("the flat has %d zeros", 3)  # not about an image
        with _log.image("a.fits"):
            logger.warning("later")
            logger.info("now")
        with _log.batch(["a.fits"]), _log.image("a.fits"):  # a part of the same operation
            logger.warning("later")
        assert said(caplog, logging.INFO) == ["the flat has 3 zeros", "now"]
    assert said(caplog) == ["later (1 of 2 images: a.fits)"]
    logger.warning("alone %s", "too")
    assert caplog.records[0].funcName == "test_other_lines_do_not_wait" and said(caplog) == ["alone too"]


def test_warnings_are_said_after_an_error_too(caplog: pytest.LogCaptureFixture) -> None:
    with pytest.raises(ValueError, match="stop"), _log.batch(["a.fits", "b.fits"]), _log.image("a.fits"):
        logger.warning("no unit")
        raise ValueError("stop")
    assert said(caplog) == ["no unit (1 of 2 images: a.fits)"]
    logger.warning("no unit")
    assert said(caplog) == ["no unit"]


def test_batches_in_threads_have_their_own_warnings(caplog: pytest.LogCaptureFixture) -> None:
    ready = threading.Barrier(2)

    def work(name: str) -> None:
        with _log.batch([f"{name}1", f"{name}2"]):
            for number in "12":
                with _log.image(name + number):
                    ready.wait(10)
                    logger.warning("no unit")

    threads = [threading.Thread(target=work, args=(name,)) for name in "ab"]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(said(caplog)) == ["no unit (2 of 2 images: a1, a2)", "no unit (2 of 2 images: b1, b2)"]


# ----- workers ------------------------------------------------------------------------


def test_a_worker_sends_what_it_and_other_packages_say(caplog: pytest.LogCaptureFixture) -> None:
    sent: list[tuple[str, int, str | _log.Numbers, str]] = []
    package, shown = logging.getLogger("myraflib"), warnings.showwarning
    before = package.level
    with _log.sending(lambda *what: sent.append(what)) as set_levels, _log.image("a.fits"):
        set_levels({"myraflib": logging.WARNING})
        logger.info("not sent")
        logger.warning("%d zeros", 3)
        warnings.warn("a strange card", UserWarning, stacklevel=1)
    assert sent == [("myraflib.somewhere", 30, "3 zeros", "a.fits"),
                    ("py.warnings", 30, "UserWarning: a strange card", "a.fits")]
    assert not caplog.records and package.level == before and warnings.showwarning is shown


@pytest.mark.parametrize("workers", [1, 2])
def test_one_line_for_a_batch(files: list[Path], tmp_path: Path, workers: int,
                              caplog: pytest.LogCaptureFixture) -> None:
    images = FitsArray.from_paths(files, workers=workers)
    everywhere = " (5 of 5 images, the first is a.fits)"
    images.set_timing(**NEVER_UP, save_to=tmp_path / "timed")
    assert said(caplog) == [BAD_UNIT + everywhere, NO_AIRMASS + everywhere]
    assert "MY-ARMSS" not in Fits.from_path(tmp_path / "timed" / "a.fits").pure_header()
    images[1:3].imstat()
    assert said(caplog) == [f"{BAD_UNIT} (2 of 2 images: b.fits, c.fits)"]
    images[:1].imstat()
    assert said(caplog) == [BAD_UNIT]


@pytest.mark.parametrize("workers", [1, 2])
def test_an_operation_of_several_steps_is_one_batch(files: list[Path], tmp_path: Path, workers: int,
                                                    caplog: pytest.LogCaptureFixture) -> None:
    images = FitsArray.from_paths(files, workers=workers)
    line = f"{BAD_UNIT} (5 of 5 images, the first is a.fits)"
    images.photometry(track=True, reference=2, itime="EXPTIME")
    assert said(caplog) == [line]
    images.combine(save_to=tmp_path / "mean.fits", scale="mode")
    assert said(caplog) == [line]
    images.save(tmp_path / "all.fits", save_as="cube")
    assert said(caplog) == [line]
    images.shift_time(1, "h", save_to=tmp_path / "later")
    assert said(caplog) == [line]
    images.save(tmp_path / "copies")
    assert said(caplog) == [line]
    images.save(tmp_path / "small", dtype="uint8")
    assert re.fullmatch(r"a\.fits: \d+ of 8100 pixels do not fit uint8 .* \(5 of 5 images, the first is a\.fits\)",
                        max(said(caplog), key=len))


@pytest.mark.parametrize("workers", [1, 2])
def test_debug_has_a_line_for_each_image(files: list[Path], workers: int, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG, logger="myraflib"):
        FitsArray.from_paths(files, workers=workers).timing(**NEVER_UP)
    lines = sorted(line for line in said(caplog) if NO_AIRMASS in line)
    number = r"worker \d+: " if workers > 1 else ""
    assert len(lines) == 5
    for path in files:
        assert any(re.fullmatch(f"{number}{path.name}: {NO_AIRMASS}", line) for line in lines)


@pytest.mark.parametrize("workers", [1, 2])
def test_an_error_of_one_image_keeps_the_warnings(files: list[Path], workers: int,
                                                  caplog: pytest.LogCaptureFixture) -> None:
    fits.delval(files[4], "DATE-OBS")
    with pytest.raises(MYRafError, match=r"e\.fits: "):
        FitsArray.from_paths(files, workers=workers).timing(**NEVER_UP)
    assert any(line.startswith(NO_AIRMASS) for line in said(caplog))


# ----- the modules ----------------------------------------------------------------------


def test_every_module_has_its_logger_from_here() -> None:
    for path in Path(myraflib.__file__).parent.glob("*.py"):
        if path.name != "_log.py":
            assert "getLogger(__name__)" not in path.read_text(encoding="utf-8"), path.name
