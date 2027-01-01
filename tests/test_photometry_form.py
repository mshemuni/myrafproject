"""Phase 7e: the Photometry form with star tracking, the Light curve form that shares much with it (issue #224), and
"Use in Photometry" of result tables."""

import inspect
from pathlib import Path
from typing import Any, cast

import numpy as np
import pytest
from astropy.io import fits
from astropy.table import QTable

pytest.importorskip("PySide6")
from PySide6 import QtWidgets  # noqa: E402

from myrafgui import app  # noqa: E402
from myrafgui.forms.header import HeaderCalculatorForm  # noqa: E402
from myrafgui.forms.light_curve import LightCurveForm, read_numbers  # noqa: E402
from myrafgui.forms.photometry import AUTO, PhotometryForm, StarsForm, read_apertures  # noqa: E402
from myrafgui.main_window import MainWindow  # noqa: E402
from myrafgui.plot import PlotWindow  # noqa: E402
from myrafgui.results import ResultWindow, export_table  # noqa: E402
from myrafgui.widgets import Toaster  # noqa: E402
from myraflib.choices import CENTER_ALGORITHMS, SKY_ALGORITHMS  # noqa: E402
from myraflib.config import DEFAULT_SETTINGS, config  # noqa: E402
from myraflib.fits import Fits  # noqa: E402
from myraflib.fitsarray import FitsArray  # noqa: E402

SHAPE = (140, 160)
SHIFTS = [(0, 0), (5, -3), (-4, 6)]  # of each image's stars, in pixels
_random = np.random.default_rng(3)
STARS = [(float(x), float(y)) for x, y in zip(_random.permutation(np.arange(20, 145, 10)),
                                              _random.permutation(np.arange(20, 125, 8))[:13], strict=False)]


def _write(path: Path, seed: int, shift: tuple[int, int], stars: bool = True) -> Path:
    y, x = np.indices(SHAPE)
    data = np.random.default_rng(seed).normal(200, 3, SHAPE)
    for number, (x0, y0) in enumerate(STARS if stars else []):
        data += (3000 + 700 * number) * np.exp(-((x - x0 - shift[0]) ** 2 + (y - y0 - shift[1]) ** 2) / (2 * 1.5 ** 2))
    header = fits.Header({"OBJECT": "V1", "EXPTIME": 20.0 + seed, "GAIN": 2.0, "FILTER": "R",
                          "DATE-OBS": f"2026-12-20T20:0{seed}:00"})
    fits.PrimaryHDU(data.astype(np.float32), header).writeto(path)
    return path


@pytest.fixture
def files(tmp_path: Path) -> list[Path]:
    """Three images of the same stars, each moved by a few pixels."""
    return [_write(tmp_path / f"n{seed}.fits", seed, shift) for seed, shift in enumerate(SHIFTS)]


@pytest.fixture
def window(qtbot: Any, files: list[Path]) -> MainWindow:
    """The window with the three images, their group selected."""
    main = app.create_window()
    qtbot.addWidget(main)
    main.show()
    dialog = main.import_files(files)
    assert dialog is not None
    qtbot.waitUntil(lambda: dialog.result_ is not None, timeout=10000)
    main.files.tree.setCurrentItem(main.files.groups()[0])
    return main


def _open(window: MainWindow) -> PhotometryForm:
    window.tools["Photometry"].trigger()
    (form,) = window.ui.mdi.findChildren(PhotometryForm)
    return cast(PhotometryForm, form)


def _wait(window: MainWindow, qtbot: Any) -> None:
    qtbot.waitUntil(lambda: not window.jobs.busy(), timeout=30000)
    qtbot.waitUntil(lambda: not any(form.busy() for form in window.ui.mdi.findChildren(StarsForm)), timeout=5000)


def _run(form: StarsForm, qtbot: Any) -> ResultWindow | None:
    """Run the form; return the table's window, or ``None`` when none opened."""
    before = _tables(form.main)
    form.ui.runButton.click()
    _wait(form.main, qtbot)
    new = [table for table in _tables(form.main) if table not in before]
    return new[0] if new else None


def _tables(window: MainWindow) -> list[ResultWindow]:
    return cast(list[ResultWindow], window.ui.mdi.findChildren(ResultWindow))


def _messages(window: MainWindow) -> str:
    return " | ".join(toast.label.text() for toast in window.ui.mdi.findChildren(Toaster))


def _same(window: ResultWindow | None, expected: QTable) -> None:
    assert window is not None
    found = window.model.table
    assert found.colnames == expected.colnames and len(found) == len(expected)
    for name in ("x_centroid", "y_centroid", "aperture", "flux", "mag", "mag_err", "sky"):
        np.testing.assert_allclose(np.asarray(found[name], dtype=float), np.asarray(expected[name], dtype=float))


# ----- the form ------------------------------------------------------------------------------------


def test_defaults_are_the_library_s(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form = _open(window)
    assert _run(form, qtbot) is None and "mark the stars to measure" in _messages(window)
    form.positions.picker.add(STARS[:4])
    table = _run(form, qtbot)
    _same(table, FitsArray.from_paths(files).photometry(STARS[:4]))
    assert table is not None and not table.marks_action.isChecked() and len(table.model.plain) == 12


def test_every_option_is_used(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form = _open(window)
    form.positions.picker.add(STARS[:3])
    ui = form.form
    for name, text in {"apertures": "2.5, 4", "annulus": "8", "dannulus": "6", "cbox": "7", "zmag": "23.5",
                       "readnoise": "4"}.items():
        getattr(ui, name).setText(text)
    ui.salgorithm.setCurrentText("median")
    ui.calgorithm.setCurrentText("centroid")
    ui.itime.setEditText("EXPTIME")
    ui.epadu.setEditText("GAIN")
    ui.fwhmGauss.setChecked(True)
    form.headers.choose(["FILTER", "OBJECT"])
    table = _run(form, qtbot)
    _same(table, FitsArray.from_paths(files).photometry(
        STARS[:3], apertures=[2.5, 4], annulus=8, dannulus=6, zmag=23.5, itime="EXPTIME", epadu="GAIN", readnoise=4,
        calgorithm="centroid", cbox=7, salgorithm="median", headers=["FILTER", "OBJECT"], fwhm_gauss=True))
    assert table is not None and table.model.names[-2:] == ["FILTER_hea", "OBJECT_hea"]
    assert table.model.table.meta["readnoise"] == 4 and np.isfinite(table.model.plain["fwhm_gauss"]).all()


def test_wrong_values_are_refused(window: MainWindow, qtbot: Any) -> None:
    form = _open(window)
    form.positions.picker.add(STARS[:1])
    for field, text, message in ((form.form.apertures, "", "give the radius of an aperture"),
                                 (form.form.apertures, "3 wide", "'wide' is not a number"),
                                 (form.form.zmag, "", "give the zero point"),
                                 (form.form.annulus, "x", "sky ring's radius")):
        before = field.text()
        field.setText(text)
        assert _run(form, qtbot) is None and message in _messages(window)
        field.setText(before)
    form.form.epadu.setEditText(" ")
    assert _run(form, qtbot) is None and "give the gain" in _messages(window)
    form.form.epadu.setEditText("1")
    form.form.itime.setEditText("NOTHERE")
    assert _run(form, qtbot) is None and "NOTHERE" in _messages(window)  # the library's own refusal


def test_an_exposure_that_is_not_used_is_said(window: MainWindow, qtbot: Any) -> None:
    form = _open(window)
    form.positions.picker.add(STARS[:1])
    assert cast(QtWidgets.QLineEdit, form.form.itime.lineEdit()).placeholderText() == "1"
    table = _run(form, qtbot)
    assert table is not None and table.model.table.meta["itime"] == 1
    assert "Photometry: no itime was given" in _messages(window) and "EXPTIME is " in _messages(window)
    for toast in window.ui.mdi.findChildren(Toaster):
        toast.close()
    form.form.itime.setEditText("EXPTIME")
    _run(form, qtbot)
    assert not [toast for toast in window.ui.mdi.findChildren(Toaster) if toast.isVisible()]


def test_apertures_typed() -> None:
    assert read_apertures("3 5,8.5, 10") == [3, 5, 8.5, 10]


def test_lists_match_the_library(window: MainWindow) -> None:
    form = _open(window).form
    assert tuple(form.salgorithm.itemText(row) for row in range(form.salgorithm.count())) == SKY_ALGORITHMS
    assert tuple(form.calgorithm.itemText(row) for row in range(form.calgorithm.count())) == (AUTO, *CENTER_ALGORITHMS)


def test_pages_and_fields_in_use(window: MainWindow) -> None:
    form = _open(window)
    for page, button in enumerate((form.form.starsTab, form.form.optionsTab, form.form.headersTab)):
        button.click()
        assert form.form.pages.currentIndex() == page
    assert not form.form.cbox.isEnabled() and not form.reference.isEnabled()
    form.form.track.setChecked(True)
    assert form.form.cbox.isEnabled() and form.reference.isEnabled()  # auto centres when tracking
    form.form.calgorithm.setCurrentText("none")
    assert not form.form.cbox.isEnabled()
    offered = [form.form.itime.itemText(row) for row in range(form.form.itime.count())]
    assert offered == ["EXPTIME"] and form.form.epadu.itemText(0) == "GAIN"  # of the file clicked


def test_one_row_for_each_star(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form = _open(window)
    form.positions.picker.add(STARS[:3])
    form.form.apertures.setText("3 5.5")
    form.form.wide.setChecked(True)
    table = _run(form, qtbot)
    assert table is not None and config.get("operations.photometry.wide") is True
    expected = FitsArray.from_paths(files).photometry(STARS[:3], apertures=[3, 5.5], wide=True)
    assert table.model.names == expected.colnames and len(table.model.plain) == 9
    np.testing.assert_array_equal(table.model.plain["mag_5.5"], expected["mag_5.5"].value)
    plot = table.plot()
    assert plot.ui.y.currentText() == "mag_3" and plot.ui.invert.isChecked()  # a magnitude, small ones at the top
    table.ui.filter.setText("id > 1")
    table.apply_filter()
    table.use_in_photometry()
    _wait(window, qtbot)
    assert form.positions.points() == STARS[1:3]


# ----- settings ------------------------------------------------------------------------------------


def test_options_are_kept(window: MainWindow, qtbot: Any) -> None:
    form = _open(window)
    form.positions.picker.add(STARS[:2])
    form.form.apertures.setText("3 6.5")
    form.form.zmag.setText("22.25")
    form.form.itime.setEditText("EXPTIME")
    form.form.salgorithm.setCurrentText("mean")
    form.headers.choose(["FILTER", "AIRMASS"])  # the second is not in the header
    _run(form, qtbot)
    prefix = "operations.photometry"
    assert config.get(f"{prefix}.apertures") == [3, 6.5] and config.get("ZMag") == 22.25
    assert config.get(f"{prefix}.exposure") == "EXPTIME" and config.get(f"{prefix}.salgorithm") == "mean"
    assert config.get(f"{prefix}.headers_to_extract") == ["FILTER", "AIRMASS"]
    window.ui.mdi.closeAllSubWindows()
    qtbot.waitUntil(lambda: not window.ui.mdi.findChildren(PhotometryForm), timeout=5000)
    again = _open(window)
    assert read_apertures(again.form.apertures.text()) == [3, 6.5] and again.form.itime.currentText() == "EXPTIME"
    assert again.headers.chosen() == ["FILTER", "AIRMASS"] and not again.positions.points()
    again.ui.defaultsButton.click()
    assert again.form.apertures.text() == "3.0" and again.form.itime.currentText() == ""
    assert again.form.salgorithm.currentText() == "mode" and again.headers.chosen() == []


def test_v3_settings_are_read(window: MainWindow) -> None:
    config.set("operations.photometry.exposure", "None")
    config.set("operations.photometry.apertures", [])
    config.set("ZMag", 21)
    form = _open(window)
    assert form.form.itime.currentText() == "" and form.form.apertures.text() == "3.0"
    assert float(form.form.zmag.text()) == 21


def test_default_options_are_the_library_s() -> None:
    library = {name: each.default for name, each in inspect.signature(FitsArray.photometry).parameters.items()}
    options = DEFAULT_SETTINGS["operations"]["photometry"]
    assert DEFAULT_SETTINGS["ZMag"] == library["zmag"] and options["apertures"] == [library["apertures"]]
    assert options["exposure"] == "" and library["itime"] is None and float(options["epadu"]) == library["epadu"]
    assert options["calgorithm"] == AUTO and library["calgorithm"] is None
    for name in ("annulus", "dannulus", "salgorithm", "cbox", "readnoise", "fwhm_gauss", "wide", "track"):
        assert options[name] == library[name], name


# ----- tracking ------------------------------------------------------------------------------------


def test_tracking_follows_the_stars(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form = _open(window)
    viewer = window.display(files, "n")
    viewer.show_frame(1)
    form.positions.pick()
    dx, dy = SHIFTS[1]
    points = [(x + dx, y + dy) for x, y in STARS[:5]]
    form.positions.picker.add(points)
    viewer.show_frame(2)  # looking at another frame does not move the stars there
    form.form.track.setChecked(True)
    line = form.reference.ui.image.lineEdit()
    assert line is not None and line.placeholderText() == "n1.fits, where the stars were marked"
    table = _run(form, qtbot)
    _same(table, FitsArray.from_paths(files).photometry(points, track=True, reference=1))
    assert table is not None and "Photometry: 3 image(s): 3 matched" in _messages(window)
    plain = table.model.plain
    for path, shift in zip(files, SHIFTS, strict=True):
        rows = plain[plain["image"] == str(path)]
        assert list(rows["id"]) == [1, 2, 3, 4, 5]
        expected = np.asarray(STARS[:5]) + shift
        np.testing.assert_allclose(np.column_stack([rows["x_centroid"], rows["y_centroid"]]), expected, atol=0.1)
    assert table.marks_action.isChecked() and table.marks is not None and len(table.marks.on(files[2])) == 5


def test_tracking_without_positions(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form = _open(window)
    form.form.track.setChecked(True)
    assert form.form.note.text().startswith("No position given")
    _same(_run(form, qtbot), FitsArray.from_paths(files).photometry(track=True))


def test_another_reference(window: MainWindow, qtbot: Any, files: list[Path], tmp_path: Path) -> None:
    other = _write(tmp_path / "other.fits", 7, (8, 8))
    form = _open(window)
    form.form.track.setChecked(True)
    form.positions.picker.add([(x + 8, y + 8) for x, y in STARS[:4]])
    assert form.positions.picker.marked_on is None and not form.form.note.isVisibleTo(form)  # typed: on no image
    form.positions.picker.set_image(files[0], None)
    form.positions.picker.add([(STARS[4][0] + 8, STARS[4][1] + 8)])
    form.reference.set_path(other)
    assert "were marked on n0.fits" in form.form.note.text()
    points = [(x + 8, y + 8) for x, y in STARS[:5]]
    expected = FitsArray.from_paths(files).photometry(points, track=True, reference=Fits.from_path(other))
    _same(_run(form, qtbot), expected)
    form.reference.ui.image.setEditText("nowhere.fits")
    assert _run(form, qtbot) is None and "no file nowhere.fits" in _messages(window)


def test_images_that_cannot_be_matched_are_told(window: MainWindow, qtbot: Any, files: list[Path],
                                                tmp_path: Path) -> None:
    _write(files[2].with_name("blank.fits"), 8, (0, 0), stars=False)
    window.add_files([files[0], files[1], tmp_path / "blank.fits"], "mixed")
    qtbot.waitUntil(lambda: len(window.files.groups()) == 2, timeout=10000)
    window.files.tree.setCurrentItem(window.files.groups()[1])
    form = _open(window)
    form.form.track.setChecked(True)
    form.positions.picker.add(STARS[:3])
    table = _run(form, qtbot)
    assert table is not None and "2 matched, 1 " in _messages(window)


def test_tracked_table_can_be_exported(window: MainWindow, qtbot: Any, tmp_path: Path,
                                       monkeypatch: pytest.MonkeyPatch) -> None:
    form = _open(window)
    form.form.track.setChecked(True)
    table = _run(form, qtbot)
    assert table is not None
    for ending in ("ecsv", "csv", "fits", "vot"):
        target = tmp_path / f"phot.{ending}"
        monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *args, **kwargs: (str(target), ""))
        assert export_table(window, table, table.model, "phot", "Export") == target and target.stat().st_size


# ----- the Light curve form ------------------------------------------------------------------------


TARGET, SITE = "20:20:00 +04:38:00", (36.82, 30.34, 2500.0)


def _light_curve(window: MainWindow, stars: int = 4) -> LightCurveForm:
    """Return the open form with what the times need, and with so many stars marked."""
    window.tools["Light curve"].trigger()
    (form,) = window.ui.mdi.findChildren(LightCurveForm)
    form.more.target.setEditText(TARGET)
    form.more.location.setEditText("36.82 30.34 2500")
    form.positions.picker.replace(STARS[:stars])
    return cast(LightCurveForm, form)


def _same_curve(window: ResultWindow | None, expected: QTable) -> None:
    assert window is not None
    found = window.model.table
    assert found.colnames == expected.colnames and len(found) == len(expected)
    for name in expected.colnames:
        if expected[name].dtype.kind == "f":  # and a time to a millisecond, not to a part of 2 461 395 days
            np.testing.assert_allclose(np.asarray(found[name], dtype=float), np.asarray(expected[name], dtype=float),
                                       rtol=0 if name == "bjd" else 1e-7, atol=1e-8, err_msg=name)


def test_the_first_star_is_compared_with_the_others(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form = _light_curve(window)
    table = _run(form, qtbot)
    _same_curve(table, FitsArray.from_paths(files).light_curve(STARS[0], STARS[1:4], target=TARGET, location=SITE))
    assert table is not None and table.marks is None and "Light curve: 3 image(s): 3 matched" in _messages(window)
    (plot,) = window.ui.mdi.findChildren(PlotWindow)  # it opens with the table
    assert (plot.ui.x.currentText(), plot.ui.y.currentText()) == ("bjd", "dmag") and plot.ui.invert.isChecked()


def test_numbers_say_which_star_is_which(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form, images = _light_curve(window), FitsArray.from_paths(files)
    form.more.check.setText("2")  # and the comparison stars are the others: not this one
    _same_curve(_run(form, qtbot), images.light_curve(STARS[0], STARS[2:4], STARS[1], target=TARGET, location=SITE))
    form.more.star.setText("3")
    form.more.comparison.setText("4, 1")
    _same_curve(_run(form, qtbot), images.light_curve(STARS[2], [STARS[3], STARS[0]], STARS[1], target=TARGET,
                                                      location=SITE))


def test_every_option_of_a_light_curve_is_used(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form = _light_curve(window, 3)
    for name, text in {"apertures": "3.5, 5", "annulus": "8", "dannulus": "6", "cbox": "7", "zmag": "23.5",
                       "readnoise": "4"}.items():
        getattr(form.form, name).setText(text)
    form.form.salgorithm.setCurrentText("median")
    form.form.calgorithm.setCurrentText("none")
    form.form.itime.setEditText("60")
    form.form.epadu.setEditText("GAIN")
    form.form.track.setChecked(False)
    form.headers.choose(["FILTER"])
    table = _run(form, qtbot)
    _same_curve(table, FitsArray.from_paths(files).light_curve(
        STARS[0], STARS[1:3], apertures=[3.5, 5], annulus=8, dannulus=6, zmag=23.5, itime=60, epadu="GAIN",
        readnoise=4, calgorithm="none", cbox=7, salgorithm="median", headers=["FILTER"], track=False, target=TARGET,
        location=SITE))
    assert table is not None and table.model.names[-1] == "FILTER_hea" and "matched" not in _messages(window)
    meta = table.model.table.meta
    assert meta["readnoise"] == 4 and meta["salgorithm"] == "median" and meta["itime"] == 60


def test_the_observatory_of_the_header(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form, images = _light_curve(window, 2), FitsArray.from_paths(files)
    form.more.location.setEditText("")
    assert _run(form, qtbot) is None and "has no OBSGEO/SITELAT/LAT-OBS keywords" in _messages(window)
    images.hedit(["SITELAT", "SITELONG", "SITEELEV"], [36.82, -30.34, 2500.0])  # to the west
    form.more.westLongitude.setChecked(True)
    _same_curve(_run(form, qtbot), images.light_curve(STARS[0], STARS[1], target=TARGET, location=SITE))


def test_light_curves_that_are_refused(window: MainWindow, qtbot: Any) -> None:
    form = _light_curve(window, 0)
    assert form.form.note.text() == "Mark the star first, and then those to compare it with"
    for count, star, comparison, check, message in (
            (0, "", "", "", "mark the star, and at least one more"), (1, "", "", "", "at least one more"),
            (2, "", "", "2", "at least one more"), (3, "4", "", "", "there is no star 4 in the list: it has 1 to 3"),
            (3, "", "2 x", "", "there is no star x"), (3, "", "0", "", "there is no star 0"),
            (3, "1 2", "", "", "give one number for the star"), (3, "", "", "2 3", "one for the check star"),
            (3, "1", "1 2", "", "star and comparison1 are the same star")):  # the library's own refusal
        form.positions.picker.replace(STARS[:count])
        for field, text in ((form.more.star, star), (form.more.comparison, comparison), (form.more.check, check)):
            field.setText(text)
        for toast in window.ui.mdi.findChildren(Toaster):
            toast.close()
        qtbot.waitUntil(lambda: not window.ui.mdi.findChildren(Toaster), timeout=5000)
        assert _run(form, qtbot) is None and message in _messages(window), message
    form.more.comparison.setText("")
    form.more.location.setEditText("36.8 30.3")
    assert _run(form, qtbot) is None and "give latitude, longitude and height" in _messages(window)
    assert not window.ui.mdi.findChildren(PlotWindow)
    assert read_numbers(" 2,1  3 ", 3) == [1, 0, 2] and read_numbers("", 3) == []


def test_a_star_that_is_missing_is_said(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    form = _light_curve(window, 0)
    inner = sorted(STARS, key=lambda star: min(star[0], star[1], SHAPE[1] - star[0], SHAPE[0] - star[1]))
    edge = min(STARS)
    assert edge[0] == 20
    form.positions.picker.add([*inner[-2:], edge])
    form.form.apertures.setText("17")  # on the last image it is 16 pixels from the edge
    assert _run(form, qtbot) is not None
    assert "Light curve: 1 of 3 rows have no dmag: 1 x 'comparison2: cut by the edge'" in _messages(window)
    form.form.track.setChecked(False)
    form.positions.picker.add([(500.0, 500.0)])
    assert _run(form, qtbot) is None and "no image has a difference in magnitude: " in _messages(window)


def test_pages_and_fields_of_the_light_curve(window: MainWindow) -> None:
    form = _light_curve(window)
    for button, page in ((form.form.optionsTab, form.form.optionsPage), (form.more.timesTab, form.more.timesPage),
                         (form.form.headersTab, form.form.headersPage), (form.form.starsTab, form.form.starsPage)):
        button.click()
        assert form.form.pages.currentWidget() is page
        assert [tab.isChecked() for tab in (form.form.starsTab, form.form.optionsTab, form.more.timesTab,
                                            form.form.headersTab)].count(True) == 1
    names = {box.objectName() for box in form.ui.body.findChildren(QtWidgets.QCheckBox)}
    assert names == {"track", "westLongitude"}  # neither one row for each star, nor a fitted width
    assert form.form.track.isChecked() and form.form.cbox.isEnabled()
    form.form.track.setChecked(False)
    assert form.form.cbox.isEnabled()  # auto centres without tracking, too
    itime = cast(QtWidgets.QLineEdit, form.form.itime.lineEdit())
    assert form.form.itime.currentText() == "" and itime.placeholderText() == "EXPTIME"
    offered = {form.more.target.itemText(row) for row in range(form.more.target.count())}
    assert offered == {"OBJECT", "FILTER", "BUNIT"}  # texts that are no time
    assert form.more.target.currentText() == TARGET


def test_both_forms_follow_each_other(window: MainWindow, qtbot: Any) -> None:
    """They have the same settings for the stars, so what one is run with shows in the other at once."""
    curve, phot = _light_curve(window, 3), _open(window)
    window.tools["Header calculator"].trigger()
    (calculator,) = window.ui.mdi.findChildren(HeaderCalculatorForm)
    phot.positions.picker.add(STARS[:1])
    phot.form.apertures.setText("3 6.5")
    phot.form.annulus.setText("12")
    phot.form.salgorithm.setCurrentText("median")
    phot.form.itime.setEditText("EXPTIME")
    phot.headers.choose(["FILTER"])
    assert _run(phot, qtbot) is not None
    assert phot.form.apertures.text() == "3 6.5" and phot.form.annulus.text() == "12"  # as they were typed
    assert read_apertures(curve.form.apertures.text()) == [3, 6.5] and float(curve.form.annulus.text()) == 12
    assert curve.form.salgorithm.currentText() == "median" and curve.form.itime.currentText() == "EXPTIME"
    assert curve.headers.chosen() == ["FILTER"] and curve.form.track.isChecked() and not phot.form.track.isChecked()
    curve.form.apertures.setText("4")
    curve.more.westLongitude.setChecked(True)
    assert _run(curve, qtbot) is not None
    assert read_apertures(phot.form.apertures.text()) == [4] and not phot.form.track.isChecked()
    assert calculator.form.location.currentText() == "36.82 30.34 2500" and calculator.form.westLongitude.isChecked()
    assert calculator.form.target.currentText() == ""
    curve.form.track.setChecked(False)
    _run(curve, qtbot)
    assert config.get("operations.light_curve.track") is False is config.get("operations.photometry.track")


# ----- where the marks are -------------------------------------------------------------------------


def test_marks_remember_their_image(window: MainWindow, files: list[Path]) -> None:
    picker = _open(window).positions.picker
    viewer = window.display(files, "n")
    picker.start(viewer)
    picker.add(STARS[:2])
    assert picker.marked_on == files[0]
    viewer.show_frame(1)
    assert picker.path == files[1] and picker.marked_on == files[0]
    picker.set_point(0, 30, 30)
    assert picker.marked_on == files[1]
    picker.undo()
    assert picker.marked_on == files[0] and picker.points == STARS[:2]
    picker.replace(STARS[:2], files[2])  # the same positions, on another image
    assert picker.marked_on == files[2]


# ----- Use in Photometry ---------------------------------------------------------------------------


def _detected(window: MainWindow, files: list[Path]) -> ResultWindow:
    return window.show_table(FitsArray.from_paths(files).daofind(threshold=20), "found")


def test_use_in_photometry(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    table = _detected(window, files)
    table.ui.photometryButton.click()
    _wait(window, qtbot)
    (form,) = window.ui.mdi.findChildren(PhotometryForm)
    first = Fits.from_path(files[0]).daofind(threshold=20)
    np.testing.assert_allclose(form.positions.points(), np.column_stack([first["x_centroid"], first["y_centroid"]]))
    assert form.positions.picker.marked_on == files[0]
    assert f"Photometry: {len(first)} position(s) of n0.fits" in _messages(window)
    # the image in the viewer used last, the rows shown and their order
    form.form.optionsTab.click()
    window.display(files, "n").show_frame(1)
    table.ui.filter.setText("x_centroid > 80")
    table.apply_filter()
    table.model.sort(table.model.names.index("flux"))
    table.photometry_action.trigger()
    _wait(window, qtbot)
    second = Fits.from_path(files[1]).daofind(threshold=20)
    second = second[second["x_centroid"] > 80]
    second.sort("flux")
    np.testing.assert_allclose(form.positions.points(), np.column_stack([second["x_centroid"], second["y_centroid"]]))
    assert form.positions.picker.marked_on == files[1] and form.form.starsTab.isChecked()
    form.positions.picker.undo()
    assert len(form.positions.points()) == len(first) and form.positions.picker.marked_on == files[0]


def test_use_photometry_s_own_table(window: MainWindow, qtbot: Any, files: list[Path]) -> None:
    table = window.show_table(FitsArray.from_paths(files[:1]).photometry(STARS[:3], apertures=[3, 5, 8]), "phot")
    assert len(table.model.plain) == 9 and table.marks is not None
    table.use_in_photometry()
    _wait(window, qtbot)
    (form,) = window.ui.mdi.findChildren(PhotometryForm)
    assert form.positions.points() == STARS[:3]  # each star once


def test_use_in_photometry_needs_a_row(window: MainWindow, files: list[Path]) -> None:
    table = _detected(window, files)
    table.ui.filter.setText("x_centroid > 9999")
    table.apply_filter()
    table.use_in_photometry()
    assert "no row with a position is shown" in _messages(window)
    assert not window.ui.mdi.findChildren(PhotometryForm)
    plain = window.show_table(FitsArray.from_paths(files).imstat(), "imstat")
    assert plain.ui.photometryButton.isHidden()


def test_a_star_in_several_apertures_is_one_mark(window: MainWindow, files: list[Path],
                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    from myrafgui import marks

    drawn: list[Any] = []
    monkeypatch.setattr(marks, "draw_marks", lambda *args: drawn.append(args))
    table = window.show_table(FitsArray.from_paths(files[:1]).photometry(STARS[:3], apertures=[3, 5]), "phot")
    table.ui.table.selectRow(3)  # the second star, in its second aperture
    assert table.marks is not None
    table.marks.draw(files[0], None, None)
    _, _, points, names, selected, _ = drawn[-1]
    assert sorted(map(tuple, points.tolist())) == sorted(STARS[:3])
    assert [names[index] for index in selected] == ["2"]
