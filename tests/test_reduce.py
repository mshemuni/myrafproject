"""A night in one step: ``reduce``, and the command ``myraf reduce`` (issue #223)."""

import json
import logging
import re
import shlex
import shutil
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.io import fits

from myraflib import Fits, FitsArray, _header, _log, _reduce
from myraflib.errors import ArgumentError, MYRafError, OverwriteError
from myraflib.utils import Fixer
from myrafcli import main

SHAPE = (30, 40)
LEVELS = {"zero": 100.0, "bias": 100.0, "dark": 112.0, "flat": 20000.0}  # the others have 600
Expose = Callable[..., None]


@pytest.fixture
def expose(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Expose:
    """Return what writes raw images to the folder ``night`` in the current one; a keyword of ``None`` is left out."""
    monkeypatch.chdir(tmp_path)
    Path("night").mkdir()
    random = np.random.default_rng(223)

    def write(name: str, kind: str | None, count: int = 3, shape: tuple[int, int] = SHAPE, **header: Any) -> None:
        level = next((level for word, level in LEVELS.items() if kind and word in kind.lower()), 600.0)
        cards = {"IMAGETYP": kind, "EXPTIME": 60.0, **header}
        for number in range(count):
            fits.writeto(Path("night", f"{name}{number}.fits"), random.normal(level, 3, shape).astype(np.int16),
                         fits.Header({key: value for key, value in cards.items() if value is not None}))

    return write


@pytest.fixture
def simple(expose: Expose) -> Expose:
    """Three images of each kind are there, in one filter and with one exposure."""
    expose("zero", "zero", EXPTIME=0.0)
    expose("dark", "dark")
    expose("flat", "flat", EXPTIME=2.0, FILTER="V")
    expose("object", "object", FILTER="V")
    return expose


@pytest.fixture
def heard(caplog: pytest.LogCaptureFixture) -> Callable[..., list[str]]:
    """Listen to the library; return what it said since the last time, or only its warnings."""
    caplog.set_level(logging.INFO, logger=_log.SUMMARY)

    def said(level: int = logging.INFO) -> list[str]:
        messages = [record.getMessage() for record in caplog.records if record.levelno >= level]
        caplog.clear()
        return messages

    return said


def raw(pattern: str = "night/*") -> FitsArray:
    return FitsArray.from_pattern(pattern, workers=1)


def names(folder: str | Path) -> list[str]:
    return sorted(path.name for path in Path(folder).iterdir() if path.is_file())


def contents(folder: str | Path) -> dict[str, bytes]:
    return {str(path): path.read_bytes() for path in Path(folder).rglob("*") if path.is_file()}


def corrections(image: Fits) -> str:
    """Return which corrections an image has: ``zdf`` is all of them."""
    return "".join(letter for letter, key in (("z", "ZEROCOR"), ("d", "DARKCOR"), ("f", "FLATCOR"))
                   if key in image.pure_header())


# ----- the whole -----------------------------------------------------------------------


def test_it_gives_what_the_single_steps_give(expose: Expose, heard: Callable[..., list[str]]) -> None:
    """Two filters, and darks of 120 s that are scaled for one of them."""
    expose("zero", "Bias Frame", 5, EXPTIME=0.0)
    expose("dark", "Dark Frame", 5, EXPTIME=120.0)
    for band, exposure in (("R", 60.0), ("V", 120.0)):
        expose(f"flat-{band}", "Flat Field", 4, EXPTIME=3.0, FILTER=band)
        expose(f"object-{band}", "Light Frame", 4, EXPTIME=exposure, FILTER=band)
    before = contents("night")
    made = raw().reduce("reduced")
    said = heard()
    assert contents("night") == before
    assert [path.name for path in made.files()] == names("reduced") == names_of("object-R", "object-V", count=4)
    assert said[:2] == ["26 images: 5 zero, 5 dark, 8 flat, 8 object", f"masters in {Path('reduced/masters')}: "
                        "zero.fits (5 images), dark-120s.fits (5), flat-R.fits (4), flat-V.fits (4)"]
    assert [line.partition(": median")[0] for line in said[2:]] == [
        "R, 4 images: zero, 0.5 x dark, flat", "V, 4 images: zero, 1 x dark, flat"]

    zero = raw("night/zero*").zero_combine("steps/zero.fits")
    dark = raw("night/dark*").zero_correction(zero, save_to="tmp").dark_combine("steps/dark-120s.fits")
    for band in "RV":
        flats = raw(f"night/flat-{band}*").ccdproc(zero=zero, dark=dark, save_to="tmp")
        raw(f"night/object-{band}*").ccdproc(zero=zero, dark=dark, flat=flats.flat_combine(f"steps/flat-{band}.fits"),
                                             save_to="by-hand")
    for folder, other in (("reduced", "by-hand"), ("reduced/masters", "steps")):
        assert names(folder) == names(other)
        for name in names(folder):
            assert np.array_equal(fits.getdata(Path(folder, name)), fits.getdata(Path(other, name))), name
    assert fits.getheader("reduced/masters/dark-120s.fits")["EXPTIME"] == 120


def names_of(*stems: str, count: int = 3) -> list[str]:
    return [f"{stem}{number}.fits" for stem in stems for number in range(count)]


@pytest.mark.parametrize("workers", [1, 2])
def test_the_command(simple: Expose, capsys: pytest.CaptureFixture[str], heard: Callable[..., list[str]],
                     workers: int) -> None:
    simple("small", "object", 1, (20, 20), FILTER="V")
    assert main(shlex.split(f'reduce "night/*.fits" -o reduced --workers {workers}')) == 0
    shown = capsys.readouterr()
    kinds, masters, objects, wrote = [line for line in shown.err.splitlines() if "left out" not in line]
    assert not shown.out and heard(logging.WARNING) == ["left out: small0.fits: there is no zero of 20x20"]
    assert kinds == "13 images: 3 zero, 3 dark, 3 flat, 4 object" and wrote == "wrote 3 image(s) to reduced"
    assert masters == f"masters in {Path('reduced/masters')}: zero.fits (3 images), dark-60s.fits (3), flat-V.fits (3)"
    assert objects.startswith("V, 3 images: zero, 1 x dark, flat: median ")
    assert names("reduced") == names_of("object")

    assert main(shlex.split("reduce 'night/object?.fits' 'night/flat*' --zero reduced/masters/zero.fits --dark none "
                            "-o other --masters mine --reject none -f json --workers 1")) == 0
    report = json.loads(capsys.readouterr().out)
    assert [Path(name).name for name in report["files"]] == names_of("object") and not report["in_place"]
    assert report["summary"][:2] == ["6 images: 3 flat, 3 object", "masters in mine: flat-V.fits (3 images)"]
    assert names("mine") == ["flat-V.fits"] and corrections(Fits.from_path("other/object0.fits")) == "zf"


def test_the_errors_of_the_command(simple: Expose, capsys: pytest.CaptureFixture[str]) -> None:
    def error(words: str) -> str:
        assert main(shlex.split(words)) == 1
        return capsys.readouterr().err.strip()

    assert error("reduce night/object* -o out").endswith("there is no zero (3 images); --zero none goes on without it")
    assert error("reduce night/object* --zero none -o out").endswith(
        "there is no flat (3 images); --flat none goes on without it")
    assert error("reduce night/zero* -o out").endswith("(3 zero); myraf combine makes masters alone")
    assert not Path("out").exists()
    assert main(shlex.split("reduce night/* -o out --quiet")) == 0 and not capsys.readouterr().err
    assert error("reduce night/* -o out").endswith("exists; use --overwrite to replace it")


# ----- what an image is ----------------------------------------------------------------


@pytest.mark.parametrize(("kind", "words"), [
    ("zero", ["zero", "Bias Frame", "BIAS", "bias_frame", "Master Bias", "offset"]),
    ("dark", ["dark", "Dark Frame", "DARKFLAT", "Flat Dark"]),
    ("flat", ["flat", "Flat Field", "FlatField", "SKYFLAT", "dome flat", "twilight flat", "dark sky flat"]),
    ("object", ["object", "Light Frame", "LIGHT", "science", "EXPOSE", "Standard", "focus"]),
    ("", ["", "comp", "arc", "twilight", "object bias", "unknown"])])
def test_the_words_for_each_kind(kind: str, words: list[str]) -> None:
    assert {word: _reduce.kind_of(word) for word in words} == dict.fromkeys(words, kind)


def test_obstype_says_it_too(simple: Expose) -> None:
    for path in Path("night").iterdir():
        kind = fits.getval(path, "IMAGETYP")
        fits.delval(path, "IMAGETYP")
        fits.setval(path, "OBSTYPE", value=kind)
    assert len(raw().reduce("reduced")) == 3


# ----- which masters an image gets -----------------------------------------------------


def frame(kind: str, band: str = "", exposure: float | None = 60.0, size: str = "40x30", **more: Any) -> _reduce.Frame:
    setup = _reduce.Setup(size, **{key: more.pop(key) for key in ("binning", "unit", "place") if key in more})
    return _reduce.Frame(f"{kind}.fits", kind, band, setup, {} if exposure is None else {"EXPTIME": exposure}, **more)


def plan(frames: Iterable[_reduce.Frame], **given: Any) -> _reduce.Night:
    return _reduce.Night(list(frames), dict.fromkeys(_reduce.STEPS, "auto") | given)


@pytest.mark.parametrize(("darks", "exposure", "factor"), [
    ([120], 120, 1), ([120], 60, 0.5), ([120], 0, 0), ([60, 120], 60, 1), ([60, 120], 60.3, 60.3 / 60),
    ([60, 120], 90, 0.75), ([60, 120], 30, 0.25), ([120], 240, 2), ([120], 250, None), ([2], 25, None),
    ([10, 120], 250, None), ([0], 60, None), ([None], 60, 1), ([120], None, 1)])
def test_the_dark_of_an_image(darks: list[float | None], exposure: float | None, factor: float | None) -> None:
    """The one of its exposure, or else the longest one, which is never multiplied by more than 2."""
    night = plan([frame("zero"), frame("flat"), frame("object", exposure=exposure),
                  *(frame("dark", exposure=each) for each in darks)])
    dark = night.gets[2].get("dark")
    assert (dark and dark.factor(night.frames[2].exposures)) == (factor if factor is None else pytest.approx(factor))
    assert (2 in night.without_dark) == (factor is None) and night.objects == [2]


def test_a_dark_that_has_the_zero_is_not_scaled() -> None:
    """Without a zero, only a dark of the same exposure can be subtracted: the zero level is in both."""
    frames = [frame("dark", exposure=60), frame("flat"), frame("object", exposure=60), frame("object", exposure=30)]
    night = plan(frames, zero=None)
    assert list(night.gets[2]) == ["dark", "flat"] and list(night.gets[3]) == ["flat"]
    assert night.without_dark[3] == "the zero level is still in the darks, so they cannot be scaled"
    assert night.warnings() == [f"corrected without a dark: object.fits: {night.without_dark[3]}"]  # flats: not said


@pytest.mark.parametrize("ours, theirs, fits_it", [
    ({}, {}, True), ({"size": "20x15"}, {}, False), ({"binning": "bin2x2"}, {"binning": "bin1x1"}, False),
    ({"binning": "bin2x2"}, {}, True), ({"unit": "electron"}, {"unit": "adu"}, False),
    ({"place": "hdu1"}, {"place": "hdu2"}, False), ({"place": "hdu1"}, {}, True)])
def test_a_master_has_the_size_of_its_image(ours: dict[str, str], theirs: dict[str, str], fits_it: bool) -> None:
    """And all else that is known of both."""
    night = plan([frame("zero", **theirs), frame("object", **ours)], dark=None, flat=None)
    assert (night.objects == [1]) == fits_it
    if not fits_it:
        assert night.left_out[1] == f"there is no zero of {next(iter(ours.values()))}"


def test_a_flat_has_the_filter_of_its_image() -> None:
    night = plan([frame("zero"), frame("flat", "R"), frame("flat", "V"), frame("flat"), frame("object", "V"),
                  frame("object", "B"), frame("object")], dark=None)
    flats = {place: night.gets[place]["flat"].places for place in night.objects}
    assert flats == {4: [2], 6: [3]} and night.left_out == {5: "there is no flat for the filter B"}
    assert night.said() == "7 images: 1 zero, 3 flat, 3 object; not needed: flat.fits"


@pytest.mark.parametrize("frames, files", [
    ([frame("zero", size="20x15"), frame("object", size="20x15")], ["zero-40x30.fits", "zero-20x15.fits"]),
    ([frame("dark", exposure=0.5), frame("object", exposure=0.5)], ["zero.fits", "dark-0.5s.fits"]),
    ([frame("dark", exposure=None)], ["zero.fits", "dark.fits"]),
    ([frame("dark"), frame("dark", exposure=10), frame("object", exposure=10)],
     ["zero.fits", "dark-10s.fits", "dark-60s.fits"]),
    ([frame("flat", "r"), frame("flat", "R"), frame("object", "r"), frame("object", "R")],
     ["zero.fits", "flat-r.fits", "flat-R-2.fits"]),  # the same name on some systems
    ([frame("flat", "SDSS g' + OG570"), frame("object", "SDSS g' + OG570")], ["zero.fits", "flat-SDSS_g_+_OG570.fits"]),
    ([frame("zero", place="hdu1"), frame("zero", place="hdu2"), frame("object", place="hdu1"),
      frame("object", place="hdu2")], ["zero.fits", "zero-hdu1.fits", "zero-hdu2.fits"])])
def test_the_names_of_the_masters(frames: list[_reduce.Frame], files: list[str]) -> None:
    given = {} if any(one.kind == "flat" for one in frames) else {"flat": None}
    night = plan([frame("zero"), frame("object"), *frames], **given)
    assert [master.file for master in night.new] == files


# ----- what is left out, or missing ----------------------------------------------------


def test_what_does_not_fit_is_left_out(simple: Expose, heard: Callable[..., list[str]]) -> None:
    """It is named, with the reason, and the rest is done."""
    raw().reduce("before")
    simple("small", "object", 1, (20, 25), FILTER="V")
    simple("blue", "object", 1, FILTER="B")
    simple("bare", "object", 1)
    simple("lamp", "comp", 2)
    simple("nobody", None, 1)
    shutil.copy("before/object1.fits", "night/again.fits")
    shutil.copy("before/masters/zero.fits", "night/a-master.fits")
    whole = Path("night/object2.fits").read_bytes()
    Path("night/cut.fits").write_bytes(whole[:4000])
    Path("night/empty.fits").write_bytes(b"")
    Path("night/text.fits").write_text("no image\n" * 400)
    heard()
    made = raw().reduce("reduced")
    said = heard()
    assert [path.name for path in made.files()] == names("reduced") == names_of("object")
    for line in (
            "small0.fits: there is no zero of 25x20", "blue0.fits: there is no flat for the filter B",
            "bare0.fits: there is no flat for images without a filter in the header",
            "lamp0.fits, lamp1.fits: IMAGETYP is 'comp', which is no zero, dark, flat or object",
            "nobody0.fits: its header has no IMAGETYP",
            "again.fits: it was corrected before (ZEROCOR, DARKCOR, FLATCOR)",
            "a-master.fits: it is a master zero already",
            f"cut.fits: the file is incomplete: 4000 of {len(whole)} bytes"):
        assert f"left out: {line}" in said, said
    assert sum(line.startswith(("left out: empty.fits: ", "left out: text.fits: ")) for line in said) == 2
    assert "23 images: 4 zero, 3 dark, 3 flat, 7 object, 6 other" in said
    assert np.array_equal(made[0].data(), fits.getdata("before/object0.fits"))  # none of them changed a master


def test_without_darks(expose: Expose, heard: Callable[..., list[str]]) -> None:
    """A cold camera needs none, but it is said."""
    expose("zero", "zero")
    expose("flat", "flat")
    expose("object", "object")
    made = raw().reduce("reduced")
    said = heard()
    assert said[0] == "9 images: 3 zero, no dark, 3 flat, 3 object" and {corrections(image) for image in made} == {"zf"}
    raw().reduce("again", dark=None)
    assert heard()[0] == "9 images: 3 zero, 3 flat, 3 object"  # as it was asked for


def test_darks_that_are_too_short(expose: Expose, heard: Callable[..., list[str]]) -> None:
    for kind, exposure in (("zero", 0.0), ("dark", 2.0), ("flat", 1.0), ("object", 25.0)):
        expose(kind, kind, EXPTIME=exposure)
    made = raw().reduce("reduced")
    assert heard(logging.WARNING) == ["corrected without a dark: object0.fits, object1.fits, object2.fits: "
                                      "the longest one would be multiplied by 12.5, and its noise, too"]
    assert {corrections(image) for image in made} == {"zf"}
    assert names("reduced/masters") == ["dark-2s.fits", "flat.fits", "zero.fits"]  # the flats got it


@pytest.mark.parametrize(("kinds", "options", "error"), [
    (["dark", "flat", "object"], {}, "none of the 3 objects can be corrected: there is no zero (3 images); "
                                     "zero=None goes on without it"),
    (["zero", "object"], {}, "none of the 3 objects can be corrected: there is no flat (3 images); "
                             "flat=None goes on without it"),
    (["zero", "flat"], {}, "none of the 6 images is an object (3 zero, 3 flat); "
                           "FitsArray.zero_combine makes masters alone"),
    (["comp"], {}, "none of the 3 images is an object (3 other): IMAGETYP is 'comp', which is no zero, dark, flat or "
                   "object (3 images); write what they are into IMAGETYP with hedit"),
    (["object"], {"zero": None, "dark": None, "flat": None}, "none of the 3 objects can be corrected: "
                                                             "there is no master for it (3 images)"),
    (["object"], {"reject": "best"}, "reject='best' is not valid; use one of 'none', 'minmax', 'avsigclip', 'sigclip'"),
])
def test_when_nothing_can_be_done(expose: Expose, kinds: list[str], options: dict[str, Any], error: str) -> None:
    """It is an error that says what helps, and nothing is written."""
    for kind in kinds:
        expose(kind, kind)
    with pytest.raises(ValueError) as raised:
        raw().reduce("reduced", **options)
    assert str(raised.value) == error and not Path("reduced").exists()


@pytest.mark.parametrize("missing", ["zero", "flat"])
def test_none_goes_on_without_a_correction(simple: Expose, missing: str) -> None:
    for path in Path("night").glob(f"{missing}*"):
        path.unlink()
    made = raw().reduce("reduced", **{missing: None})  # type: ignore[arg-type]
    assert {corrections(image) for image in made} == {"zdf".replace(missing[0], "")}


# ----- masters that are there ----------------------------------------------------------


def test_masters_that_are_there(simple: Expose, heard: Callable[..., list[str]]) -> None:
    """A file, a pattern, an image, or a list of these; they are used as they are."""
    first = raw().reduce("first")
    masters = contents("first/masters")
    for path in Path("night").glob("[zdf]*"):
        path.unlink()
    heard()
    for number, given in enumerate((
            {"zero": "first/masters/zero.fits", "dark": "first/masters/dark*", "flat": "first/masters/flat-*.fits"},
            {"zero": Path("first/masters/zero.fits"), "dark": Fits.from_path("first/masters/dark-60s.fits"),
             "flat": ["first/masters/flat-V.fits"]},
            {"zero": raw("first/masters/z*"), "dark": raw("first/masters/d*"), "flat": raw("first/masters/f*")})):
        made = raw().reduce(f"again{number}", **given)  # type: ignore[arg-type]
        assert heard()[0] == "3 images: 3 object" and names(f"again{number}") == names_of("object")
        assert all(np.array_equal(one.data(), other.data()) for one, other in zip(first, made, strict=True))
        assert not Path(f"again{number}/masters").exists()
    assert contents("first/masters") == masters


def test_each_filter_gets_the_flat_that_was_given(expose: Expose) -> None:
    for band in "RV":
        expose(f"flat-{band}", "flat", FILTER=band)
        expose(f"object-{band}", "object", 1, FILTER=band)
    raw().reduce("first", zero=None)
    one = raw("night/object*").reduce("again", zero=None, flat="first/masters/flat-*.fits")
    assert all(np.array_equal(image.data(), fits.getdata(Path("first", image.path.name))) for image in one)
    lonely = raw("night/object*").reduce("lonely", zero=None, flat="first/masters/flat-R.fits")
    assert [path.name for path in lonely.files()] == ["object-R0.fits"]
    fits.delval("first/masters/flat-R.fits", "FILTER")  # one that does not say its filter is for all
    assert len(raw("night/object*").reduce("both", zero=None, flat="first/masters/flat-R.fits")) == 2


def test_masters_that_cannot_be_used(simple: Expose) -> None:
    raw().reduce("first")
    Path("cut.fits").write_bytes(Path("first/masters/zero.fits").read_bytes()[:4000])
    for given, text in (
            (["first/masters/zero.fits", "night/zero0.fits"], "are for the same images: give only one zero"),
            ("cut.fits", "cut.fits: the file is incomplete: 4000 of "), ("nothing.fits", "nothing.fits")):
        with pytest.raises((MYRafError, OSError), match=text):
            raw().reduce("out", zero=given)  # type: ignore[arg-type]
        assert not Path("out").exists()


def test_the_words_of_the_command_line() -> None:
    assert Fixer.masters(["none"]) is None and Fixer.masters(["None"]) is None and Fixer.masters(["auto"]) == "auto"
    assert Fixer.masters(["a.fits", "none"]) == ["a.fits", "none"] and Fixer.masters(["./none"]) == ["./none"]
    assert [Path(name) for name in Fixer.masters(["~/flat-*.fits"])] == [Path.home() / "flat-*.fits"]


# ----- the files -----------------------------------------------------------------------


def test_files_that_are_there(simple: Expose) -> None:
    raw().reduce("reduced", masters="masters")
    before = contents(".")
    for folder, there in (("reduced", "object0.fits"), ("other", "zero.fits")):  # refused before any work
        with pytest.raises(OverwriteError, match=there):
            raw().reduce(folder, masters="masters")
    assert contents(".") == before and not Path("other").exists()
    raw().reduce("reduced", masters="masters", reject="none", overwrite=True)
    after = contents(".")
    assert after.keys() == before.keys()
    assert {path for path in after if after[path] != before[path]} == {
        path for path in before if not path.startswith("night")}


@pytest.mark.parametrize("overwrite", [False, True])
def test_a_master_and_an_object_in_one_folder(simple: Expose, overwrite: bool) -> None:
    """That is allowed, unless they are called the same: the object would replace the master."""
    assert names_of("object") == [path.name for path in raw().reduce("all", masters="all").files()]
    assert len(names("all")) == 6
    Path("night/object0.fits").replace("night/zero.fits")
    with pytest.raises(ArgumentError, match=r"zero\.fits would be a master and an object: choose another folder"):
        raw().reduce("same", masters="night/../same", overwrite=overwrite)
    assert not Path("same").exists()


@pytest.mark.parametrize("overwrite", [False, True])
def test_what_it_reads_is_never_replaced(simple: Expose, overwrite: bool) -> None:
    raw().reduce("first", masters="mine")
    Path("mine/flat-V.fits").replace("mine/dark-60s.fits")  # a flat with the name that the new dark will get
    Path("night/flat0.fits").replace("night/zero.fits")
    before = contents(".")
    for save_to, options in (("night", {}), ("out", {"masters": "night"}),
                             ("out", {"masters": "mine", "flat": "mine/dark-60s.fits"})):
        with pytest.raises(ArgumentError, match="is one of the images, and it would be replaced: choose another"):
            raw().reduce(save_to, overwrite=overwrite, **options)  # type: ignore[arg-type]
        assert contents(".") == before


def test_one_image_of_each_kind(expose: Expose) -> None:
    for kind in ("zero", "dark", "flat", "object"):
        expose(kind, kind, 1)
    (made,) = raw().reduce("reduced")
    assert corrections(made) == "zdf" and np.array_equal(
        fits.getdata("reduced/masters/zero.fits"), fits.getdata("night/zero0.fits").astype(np.float32))


def test_reject_is_for_all_masters(simple: Expose) -> None:
    with fits.open("night/flat1.fits", mode="update") as opened:
        opened[0].data[5, 5] = 32000
    raw().reduce("kept", reject="none")
    raw().reduce("out")
    kept, out = (fits.getdata(Path(folder, "masters/flat-V.fits"))[5, 5] for folder in ("kept", "out"))
    assert kept > 23000 and abs(out - 19888) < 50
    zeros = np.mean([fits.getdata(f"night/zero{number}.fits") for number in range(3)], axis=0)
    assert np.allclose(fits.getdata("kept/masters/zero.fits"), zeros, atol=1e-3)


# ----- cameras -------------------------------------------------------------------------


def test_a_camera_that_writes_exposure(expose: Expose, heard: Callable[..., list[str]]) -> None:
    """Without DARKTIME and EXPTIME the dark is scaled by EXPOSURE."""
    for kind, exposure in (("zero", 0.0), ("dark", 100.0), ("flat", 2.0)):
        expose(kind, kind, EXPTIME=None, EXPOSURE=exposure)
    expose("object", "object", 1, EXPTIME=None, EXPOSURE=50.0)
    (made,) = raw().reduce("reduced")
    assert "dark-100s.fits" in names("reduced/masters")
    assert heard()[-1].startswith("1 image: zero, 0.5 x dark, flat: ")
    master = fits.getheader("reduced/masters/dark-100s.fits")
    assert master["EXPOSURE"] == 100 and "scaled by 0.5" in made.pure_header()["DARKCOR"]


def test_each_chip_has_its_own_masters(expose: Expose) -> None:
    random = np.random.default_rng(1)
    for kind, level, count in (("zero", 100, 3), ("flat", 20000, 3), ("object", 600, 2)):
        for number in range(count):
            header = fits.Header({"IMAGETYP": kind, "EXPTIME": 10.0, "FILTER": "V"})
            chips = [fits.ImageHDU(random.normal(level + 50 * chip, 3, SHAPE).astype(np.int16),
                                   fits.Header({"INHERIT": True}), name=f"chip{chip}") for chip in (1, 2)]
            fits.HDUList([fits.PrimaryHDU(header=header), *chips]).writeto(f"night/{kind}{number}.fits")
    made = raw().reduce("reduced")
    assert names("reduced/masters") == ["flat-V-hdu1.fits", "flat-V-hdu2.fits", "zero-hdu1.fits", "zero-hdu2.fits"]
    assert names("reduced") == ["object0.fits", "object1.fits"] and len(made) == 4
    for chip, name in enumerate(("zero-hdu1.fits", "zero-hdu2.fits"), start=1):
        assert np.median(fits.getdata(Path("reduced/masters", name))) == pytest.approx(100 + 50 * chip, abs=3)
    assert all(np.median(image.data()) == pytest.approx(500, abs=5) for image in made)


def test_images_that_are_in_no_file(simple: Expose) -> None:
    there = raw().reduce("reduced")
    memory = FitsArray([Fits(ccd=image.ccd()) for image in raw()]).reduce("memory")
    assert len(memory) == 3
    assert all(np.array_equal(one.data(), other.data()) for one, other in zip(there, memory, strict=True))


def test_packed_files(simple: Expose) -> None:
    there = raw().reduce("reduced")
    for path in Path("night").iterdir():
        with fits.open(path, memmap=False) as opened:  # Windows removes no file that is still in use
            packed = fits.CompImageHDU(opened[0].data, opened[0].header)
            fits.HDUList([fits.PrimaryHDU(), packed]).writeto(f"{path}.fz")
        path.unlink()
    made = raw().reduce("packed")
    assert all(np.array_equal(one.data(), other.data()) for one, other in zip(there, made, strict=True))


def test_the_history_names_the_raw_images(simple: Expose, monkeypatch: pytest.MonkeyPatch) -> None:
    """And not the copies of them that were corrected on the way."""
    monkeypatch.setattr(_header, "_MAX_CARDS", 99)  # else long names of folders are left out of an entry
    made = raw().reduce("reduced")
    master = Fits.from_path("reduced/masters/dark-60s.fits").history()[-1]
    assert re.findall(r"night[\\/]+(\w+\.fits)", master) == names_of("dark")
    used = re.findall(r"masters[\\/]+([\w-]+\.fits)", made[0].history()[-1])
    assert used == ["zero.fits", "dark-60s.fits", "flat-V.fits"]
