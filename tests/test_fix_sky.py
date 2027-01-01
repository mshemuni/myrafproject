"""The level of the sky: ``fix_sky``, the same for ``combine`` with ``zero``, and the command ``myraf fix-sky``."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy.nddata import CCDData, StdDevUncertainty

import myrafcli
from myraflib import Fits, FitsArray
from myraflib.errors import ArgumentError, UnitMismatchError
from myraflib.utils import Fixer

SKIES = (100, 120, 155)


@pytest.fixture
def images(tmp_path: Path) -> FitsArray:
    """Three images with another sky each, and the same star: a few bright pixels."""
    random, made = np.random.default_rng(1), []
    for number, sky in enumerate(SKIES):
        data = random.normal(sky, 3, (60, 70)).astype(np.float32)
        data[10:13, 20:23] += 5000
        made.append(Fits(ccd=CCDData(data, unit="adu")).save(tmp_path / f"i{number}.fits"))
    return FitsArray.from_paths([image.path for image in made], workers=1)


def levels(images: Any) -> list[float]:
    return [float(np.median(image.data())) for image in images]


@pytest.mark.parametrize(("zero", "level"), [
    ("mean", 125), ("median", 125), ("mode", 125), (200.0, 200), (0.0, 0), (-7.5, -7.5), (0, 100), (1, 120), (-1, 155),
    ("i2.fits", 155), (Path("i1.fits"), 120)])
def test_every_kind_of_value(images: FitsArray, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, zero: Any,
                             level: float) -> None:
    monkeypatch.chdir(tmp_path)
    before = levels(images)
    fixed = images.fix_sky(zero, save_to="out")
    assert levels(fixed) == pytest.approx([level] * 3, abs=1.5) and levels(images) == before
    assert fixed[0].data().dtype == np.float32 and "fix_sky(zero=" in fixed[0].history()[-1]
    deep = images.combine("deep.fits", zero=zero).data()
    plain = fixed.combine("plain.fits", zero=None).data()
    np.testing.assert_allclose(deep, plain, rtol=0, atol=0 if isinstance(zero, str) and "." not in zero else 2e-3)


@pytest.mark.parametrize("word", ["mean", "median", "mode"])
def test_a_file_with_the_name_of_a_word(images: FitsArray, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                        word: str) -> None:
    """The word always means the same, whatever is in the folder; a path is always a file."""
    monkeypatch.chdir(tmp_path)
    images[2].fix_sky(5000.0, save_to="other").path.rename(word)
    assert levels(images.fix_sky(word, save_to="by-word")) == pytest.approx([125] * 3, abs=1.5)
    for number, file in enumerate((Path(word), f"./{word}", str(tmp_path / word), Fits.from_path(word))):
        assert levels(images.fix_sky(file, save_to=f"out{number}")) == pytest.approx([5000] * 3, abs=0.5)
        assert np.median(images.combine(f"deep{number}.fits", zero=file).data()) == pytest.approx(5000, abs=0.5)
    assert levels([images[0].fix_sky(f"./{word}", save_to="one")]) == pytest.approx([5000], abs=0.5)
    assert myrafcli.main(["fix-sky", "i?.fits", "--zero", f"./{word}", "-o", "command"]) == 0
    assert levels(FitsArray.from_pattern("command/*.fits")) == pytest.approx([5000] * 3, abs=0.5)


def test_none_does_nothing(images: FitsArray, tmp_path: Path) -> None:
    before = [(path.read_bytes(), path.stat().st_mtime_ns) for path in images.files()]
    assert images.fix_sky(None) is images and images[0].fix_sky(None) is images[0]
    assert [(path.read_bytes(), path.stat().st_mtime_ns) for path in images.files()] == before
    copied = images.fix_sky(None, save_to=tmp_path / "out")
    assert all(np.array_equal(one.data(), other.data()) for one, other in zip(images, copied, strict=True))


def test_one_image(images: FitsArray, tmp_path: Path) -> None:
    one = images[0]
    assert levels([one.fix_sky(images[2], save_to=tmp_path / "out")]) == pytest.approx([155], abs=0.5)
    assert one.fix_sky(0.0) is one and levels([one]) == pytest.approx([0], abs=0.5)  # in place
    for zero, helps in ((0, "a level has a point: 0.0"), ("mean", "FitsArray.fix_sky does that")):
        with pytest.raises(ArgumentError, match=helps):
            one.fix_sky(zero)


@pytest.mark.parametrize(("zero", "error", "text"), [
    (3, ArgumentError, "there are only 3; a level has a point: 3.0"), (True, TypeError, "not bool"),
    ("none", ArgumentError, "zero='none' is no file"), ("medain", ArgumentError, "none of mean, median, mode"),
    (float("nan"), ValueError, "finite")])
def test_what_is_refused(images: FitsArray, tmp_path: Path, zero: Any, error: type[Exception], text: str) -> None:
    for run in (images.fix_sky, lambda zero: images.combine(tmp_path / "out.fits", zero=zero)):
        with pytest.raises(error, match=text):
            run(zero)
    assert levels(images) == pytest.approx(SKIES, abs=0.5)


def test_an_image_in_another_unit_gives_no_level(images: FitsArray, tmp_path: Path) -> None:
    other = Fits(ccd=CCDData(np.ones((5, 5)), unit="electron"))
    for run in (images.fix_sky, lambda zero: images.combine(tmp_path / "out.fits", zero=zero)):
        with pytest.raises(UnitMismatchError):
            run(other)


def test_mask_and_uncertainty_stay() -> None:
    ccd = CCDData(np.full((4, 5), 10.0), unit="adu", mask=np.eye(4, 5, dtype=bool),
                  uncertainty=StdDevUncertainty(np.full((4, 5), 2.0)))
    made = Fits(ccd=ccd).fix_sky(3.0).ccd()
    assert np.all(made.data == 3) and np.array_equal(made.mask, ccd.mask) and np.all(made.uncertainty.array == 2)


def test_an_image_without_pixels_stops_nothing(images: FitsArray, tmp_path: Path,
                                               caplog: pytest.LogCaptureFixture) -> None:
    """One that does not overlap the others is masked everywhere after aligning."""
    empty = Fits(ccd=CCDData(np.zeros((60, 70)), unit="adu", mask=np.ones((60, 70), bool)))
    both = FitsArray([*images, empty], workers=1)
    made = both.combine(tmp_path / "both.fits").data()
    assert caplog.text.count("so the sky stays as it is") == 1
    np.testing.assert_array_equal(made, images.combine(tmp_path / "three.fits").data())
    assert levels(both.fix_sky(save_to=tmp_path / "out"))[-1] == 0


def test_a_level_changes_neither_blank_pixels_nor_rejections(images: FitsArray, tmp_path: Path) -> None:
    beyond = np.zeros((60, 70), bool)
    beyond[0] = True
    masked = FitsArray([Fits(ccd=CCDData(image.data(), unit="adu", mask=beyond)) for image in images])
    options: dict[str, Any] = {"reject": "avsigclip", "blank": -5.0}
    mean = masked.combine(tmp_path / "mean.fits", zero="median", **options).data()
    high = masked.combine(tmp_path / "high.fits", zero=5000.0, **options).data()
    assert np.all(mean[0] == -5) and np.all(high[0] == -5)
    assert np.ptp(high[1:] - mean[1:]) < 2e-3
    total = masked.combine(tmp_path / "sum.fits", method="sum", zero=10.0).data()
    assert np.median(total[1:]) == pytest.approx(30, abs=1)


def test_whole_numbers_are_not_cut(tmp_path: Path) -> None:
    images = FitsArray([Fits.from_data_header(np.full((4, 5), value, np.int16)) for value in (10, 11)])
    assert np.all(images.combine(tmp_path / "out.fits").data() == 10.5)
    assert all(np.all(image.data() == 10.5) for image in images.fix_sky())


def test_workers_do_the_same(images: FitsArray, tmp_path: Path) -> None:
    alone = images.fix_sky(save_to=tmp_path / "alone")
    shared = FitsArray.from_paths(images.files(), workers=2).fix_sky(save_to=tmp_path / "shared")
    assert all(np.array_equal(one.data(), other.data()) for one, other in zip(alone, shared, strict=True))


@pytest.mark.parametrize(("text", "value"), [
    ("none", None), (" None ", None), ("mean", "mean"), ("0", 0), ("-1", -1), ("0.0", 0.0), ("2e2", 200.0),
    ("dir/a.fits", "dir/a.fits"), ("./mean", "./mean"), ("./none", "./none"), ("./7", "./7")])  # the last are files
def test_a_level_as_text(text: str, value: Any) -> None:
    level = Fixer.sky_level(text)
    assert level == value and type(level) is type(value)


def test_the_commands(images: FitsArray, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                      capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(tmp_path)
    for zero, level in (("0", 100), ("-1", 155), ("200.0", 200), ("i1.fits", 120), ("mean", 125)):
        assert myrafcli.main(["fix-sky", "i?.fits", "--zero", zero, "-o", "out", "--overwrite"]) == 0
        assert levels(FitsArray.from_pattern("out/*.fits")) == pytest.approx([level] * 3, abs=1)
        assert ": sky brought to " in capsys.readouterr().err
        assert myrafcli.main(["combine", "i?.fits", "--zero", zero, "--output", "deep.fits", "--overwrite"]) == 0
        assert " brought to " in capsys.readouterr().err
    assert myrafcli.main(["combine", "i?.fits", "--zero", "none", "--output", "plain.fits"]) == 0
    assert " brought to " not in capsys.readouterr().err
    assert myrafcli.main(["fix-sky", "i?.fits", "--zero", "9"]) != 0 and "has a point: 9.0" in capsys.readouterr().err
