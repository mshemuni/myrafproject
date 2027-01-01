"""What a program gets from a command with ``--format json`` (issue #200, question 107 of the plan)."""

import json
import logging
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.io import fits
from astropy.utils.exceptions import AstropyUserWarning

import myrafcli
from myraflib import _log
from myraflib.fitsarray import FitsArray

STARS = ((15, 12, 5000.0), (40, 30, 3000.0), (25, 38, 4000.0), (90, 70, 6000.0), (60, 80, 4500.0), (100, 20, 3500.0))


def run(capsys: pytest.CaptureFixture[str], *argv: object) -> tuple[int, Any, str]:
    """Run ``myraf argv`` and return its exit code, what its JSON says (``None``: no output), and stderr."""
    try:
        code = myrafcli.main([str(word) for word in argv])
    except SystemExit as exc:
        code = int(exc.code or 0)
    out, err = capsys.readouterr()
    return code, json.loads(out) if out else None, err


@pytest.fixture
def images(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Two images of the same stars in the current folder, the second moved by (2, 1) pixels."""
    yy, xx = np.mgrid[0:100, 0:120]
    for name, dx, dy in (("a.fits", 0, 0), ("b.fits", 2, 1)):
        data = 100.0 + np.random.default_rng(3).normal(0.0, 1.0, (100, 120))
        for x, y, flux in STARS:
            data += flux / (8 * np.pi) * np.exp(-((xx - x - dx) ** 2 + (yy - y - dy) ** 2) / 8)
        header = fits.Header({"EXPTIME": 30.0, "DATE-OBS": "2020-01-01T20:00:00", "FILTER": "V"})
        fits.writeto(tmp_path / name, data.astype(np.float32), header)
    monkeypatch.chdir(tmp_path)
    return ["a.fits", "b.fits"]


def whole(*names: str) -> list[str]:
    return [str(Path.cwd() / name) for name in names]


# ----- a table ------------------------------------------------------------------------


def test_units_options_and_how_each_image_was_placed(capsys: pytest.CaptureFixture[str], images: list[str]) -> None:
    code, said, _ = run(capsys, "phot", *images, "--track", "--xy", 15, 12, "-a", 4, "--itime", "EXPTIME",
                        "--workers", 1, "-f", "json")
    assert code == 0 and list(said) == ["rows", "units", "meta", "pixel_origin", "warnings"]
    assert {name: said["units"][name] for name in ("x", "flux", "mag", "area")} == {
        "x": "pix", "flux": "adu", "mag": "mag", "area": "pix2"} and "id" not in said["units"]
    assert said["meta"]["apertures"] == [4.0]  # once, and not once for each image
    assert (said["meta"]["itime"], said["meta"]["zmag"], said["meta"]["annulus"]) == ("EXPTIME", 25.0, 10.0)
    assert said["meta"]["tracking"] == dict.fromkeys(whole(*images), "match") and said["warnings"] == []


def test_only_the_units_of_what_is_printed(capsys: pytest.CaptureFixture[str], images: list[str]) -> None:
    _, said, _ = run(capsys, "phot", "a.fits", "--xy", 15, 12, "--itime", 30, "--columns", "id", "mag", "-f", "json")
    assert said["units"] == {"mag": "mag"} and list(said["rows"][0]) == ["id", "mag"]


def test_a_table_without_units_and_options_says_so(capsys: pytest.CaptureFixture[str], images: list[str]) -> None:
    _, said, _ = run(capsys, "stat", *images, "-f", "json")
    assert (said["units"], said["meta"], said["warnings"]) == ({}, {}, [])


def test_groups_and_settings_keep_their_form(capsys: pytest.CaptureFixture[str], images: list[str]) -> None:
    _, said, _ = run(capsys, "group", *images, "-k", "FILTER", "-f", "json")
    assert said == {"groups": [{"values": {"FILTER": "V"}, "images": whole(*images)}], "warnings": []}
    _, said, _ = run(capsys, "config", "show", "-f", "json")
    assert "workers" in said and "warnings" not in said


# ----- warnings -----------------------------------------------------------------------


@pytest.mark.parametrize("workers", [1, 2])
def test_warnings(capsys: pytest.CaptureFixture[str], images: list[str], caplog: pytest.LogCaptureFixture,
                  workers: int) -> None:
    code, said, _ = run(capsys, "phot", *images, "--xy", 15, 12, "--workers", workers, "-q", "-f", "json")
    assert code == 0 and len(said["warnings"]) == 1 and said["warnings"] == caplog.messages
    assert "EXPTIME is 30" in said["warnings"][0] and "(2 of 2 images" in said["warnings"][0]


def test_warnings_of_other_packages(capsys: pytest.CaptureFixture[str], images: list[str],
                                    monkeypatch: pytest.MonkeyPatch) -> None:
    imstat, handlers = FitsArray.imstat, list(logging.getLogger().handlers)

    def odd(self: FitsArray) -> Any:
        for _ in range(2):
            warnings.warn("not by astropy", UserWarning, stacklevel=1)
            warnings.warn("by astropy", AstropyUserWarning, stacklevel=1)
        _log.logger("myraflib.test").info("this is no warning")
        return imstat(self)

    monkeypatch.setattr(FitsArray, "imstat", odd)
    with warnings.catch_warnings():
        warnings.simplefilter("always")
        warnings.showwarning = shown = lambda *about, **more: None
        code, said, _ = run(capsys, "stat", "a.fits", "-f", "json")
        assert warnings.showwarning is shown
    assert code == 0 and [text.rpartition(": ")[2] for text in said["warnings"]] == ["not by astropy", "by astropy"]
    assert logging.getLogger().handlers == handlers


def test_what_was_left_out_is_a_warning_also_with_quiet(capsys: pytest.CaptureFixture[str], images: list[str]) -> None:
    Path("stars.csv").write_text("x,y\n15,12\n,\n")
    _, said, err = run(capsys, "phot", "a.fits", "a.fits", "-p", "stars.csv", "--itime", 30, "-q", "-f", "json")
    assert not err and said["warnings"] == ["stars.csv: left out 1 row(s) without a position",
                                            "left out 1 image(s) that were given more than once"]


# ----- errors -------------------------------------------------------------------------


@pytest.mark.parametrize("words, code, error", [
    ("bin a.fits --factor 2 -o .", 1, {"kind": "OverwriteError", "message": "{here}a.fits exists",
                                       "advice": "use --overwrite to replace it"}),
    ("stat none.fits", 1, {"kind": "FileNotFoundError", "message": "no file matches 'none.fits'", "advice": None}),
    ("bin a.fits --factor 1 2 3", 2, {"kind": "UsageError", "message": "give one bin factor, or two (x and y)",
                                      "advice": None}),
    ("bin a.fits", 2, {"kind": "UsageError", "message": "the following arguments are required: --factor",
                       "advice": None}),
    ("stat a.fits --nope", 2, {"kind": "UsageError", "message": "unrecognized arguments: --nope", "advice": None}),
    ("hcalc shift a.fits", 2, {"kind": "UsageError", "message": "the following arguments are required: --amount",
                               "advice": None}),
])
@pytest.mark.parametrize("asked", ["--format json", "--format=json", "-f json", "-fjson", "MYRAF_FORMAT"])
def test_an_error(capsys: pytest.CaptureFixture[str], images: list[str], monkeypatch: pytest.MonkeyPatch, words: str,
                  code: int, error: dict[str, Any], asked: str) -> None:
    if asked == "MYRAF_FORMAT":
        monkeypatch.setenv(asked, "json")
        asked = ""
    error = {**error, "message": error["message"].replace("{here}", str(Path.cwd() / "x")[:-1])}
    found, said, err = run(capsys, *words.split(), *asked.split())
    assert (found, said) == (code, {"error": error, "warnings": []})
    last = err.splitlines()[-1]
    assert last.startswith("myraf") and last.endswith("; ".join(filter(None, (error["message"], error["advice"]))))


def test_an_error_after_a_warning_has_both(capsys: pytest.CaptureFixture[str], images: list[str]) -> None:
    _, said, _ = run(capsys, "arith", "a.fits", "a.fits", "add", "none.fits", "-f", "json")
    assert said["error"]["kind"] == "FileNotFoundError" and "more than once" in said["warnings"][0]


def test_ctrl_c(capsys: pytest.CaptureFixture[str], images: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    def interrupt(self: FitsArray) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(FitsArray, "imstat", interrupt)
    code, said, _ = run(capsys, "stat", "a.fits", "-f", "json")
    assert code == 130 and said["error"] == {"kind": "Cancelled", "message": "cancelled", "advice": None}


@pytest.mark.parametrize("words", ["stat none.fits", "stat --nope", "stat a.fits -f", "stat a.fits -f xml",
                                   "bin a.fits -f csv"])
def test_other_formats_have_errors_on_stderr_only(capsys: pytest.CaptureFixture[str], images: list[str],
                                                  words: str) -> None:
    code, said, err = run(capsys, *words.split())
    assert code in (1, 2) and said is None and "error: " in err


def test_a_command_without_a_format_prints_no_json_error(capsys: pytest.CaptureFixture[str],
                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYRAF_FORMAT", "json")
    for words in ("completion tcsh", "config set nope 1", "nope"):  # a shell runs what completion prints
        code, said, err = run(capsys, *words.split())
        assert code in (1, 2) and said is None and "error: " in err


# ----- files --------------------------------------------------------------------------


def test_files_that_were_changed_and_copies(capsys: pytest.CaptureFixture[str], images: list[str]) -> None:
    code, said, err = run(capsys, "arith", *images, "add", 1, "-o", "more", "-f", "json")
    assert code == 0 and err == "wrote 2 image(s) to more\n"
    assert said == {"files": whole("more/a.fits", "more/b.fits"), "in_place": False, "warnings": []}
    _, again, _ = run(capsys, "arith", *images, "add", 1, "-o", "more", "--overwrite", "-q", "-f", "json")
    assert again == said
    code, said, err = run(capsys, "arith", *images, "add", 1, "-q", "-f", "json")
    assert (code, err) == (0, "") and said == {"files": whole(*images), "in_place": True, "warnings": []}


def test_a_file_with_several_images_is_named_once(capsys: pytest.CaptureFixture[str], images: list[str]) -> None:
    run(capsys, "convert", *images, "--to", "multi", "--output", "mosaic.fits")
    for given in ("mosaic.fits", "mosaic.fits[2]"):
        _, said, _ = run(capsys, "arith", given, "add", 1, "-f", "json")
        assert said["files"] == whole("mosaic.fits") and said["in_place"]


def test_times_are_a_table_and_files(capsys: pytest.CaptureFixture[str], images: list[str]) -> None:
    words = ["hcalc", "timing", *images, "--target", "05:41:00 -02:27:00", "--site", 36.8, 30.3, 2500, "-f", "json"]
    _, said, _ = run(capsys, *words, "-o", "timed")
    assert len(said["rows"]) == 2 and said["files"] == whole("timed/a.fits", "timed/b.fits") and not said["in_place"]
    _, said, _ = run(capsys, *words)
    assert said["files"] == whole(*images) and said["in_place"]
    _, said, _ = run(capsys, *words, "--dry-run")
    assert len(said["rows"]) == 2 and "files" not in said


@pytest.mark.parametrize("words, files", [
    ("combine a.fits b.fits --output mean.fits", "mean.fits"),
    ("convert a.fits b.fits --to single --output copies", "copies/a.fits copies/b.fits"),
    ("convert a.fits b.fits --to cube --output cube.fits", "cube.fits"),
    ("show a.fits --output a.png", "a.png"),
])
def test_commands_with_an_output(capsys: pytest.CaptureFixture[str], images: list[str], words: str,
                                 files: str) -> None:
    code, said, _ = run(capsys, *words.split(), "-f", "json")
    assert words.startswith("combine") == ("summary" in said)  # see test_summary.py
    said.pop("summary", None)
    assert code == 0 and said == {"files": whole(*files.split()), "in_place": False, "warnings": []}
    assert all(Path(file).is_file() for file in said["files"])


@pytest.mark.parametrize("format", ["table", "csv", "compact"])
def test_other_formats_print_only_the_note(capsys: pytest.CaptureFixture[str], images: list[str], format: str) -> None:
    code, said, err = run(capsys, "bin", *images, "--factor", 2, "-o", "small", "-f", format)
    assert (code, said, err) == (0, None, "wrote 2 image(s) to small\n")


def test_deleting_leftovers(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(capsys, "analyze", "--all", "-f", "json")[:2] == (0, {"freed_bytes": 0, "warnings": []})
