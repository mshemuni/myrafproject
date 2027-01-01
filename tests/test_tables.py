"""Result tables made simple, to show, print or read them."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from astropy import units as u
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.table import QTable
from astropy.time import Time

from myraflib import Fits, FitsArray
from myraflib.choices import TABLE_COLUMNS, TABLE_FILES, TABLE_FORMATS
from myraflib.errors import OverwriteError
from myraflib.tables import (
    compact, json_table, json_value, moved_positions, origin_note, plain_table, position_columns, read_table,
    short_names, table_text, timing_table, write_table,
)


def test_plain_table() -> None:
    table = QTable({
        "image": ["a", "b"],
        "x": [1.0, 2.0] * u.pix,
        "sky": SkyCoord([10.0, 20.0], [1.0, 2.0], unit="deg"),
        "other": SkyCoord([30.0, 40.0], [3.0, 4.0], unit="deg"),
        "datetime": Time(["2020-01-01T00:00:00", "2020-01-02T00:00:00"]),
        "same": np.array([1.5, 2.5], dtype=object),
        "mixed": np.array([30, "30s"], dtype=object),
    })
    table["missing"] = np.ma.MaskedArray(np.array(["x", None], dtype=object), mask=[False, True])
    plain = plain_table(table)
    assert plain.colnames == ["image", "x", "ra", "dec", "other_ra", "other_dec", "datetime", "same", "mixed",
                              "missing"]
    assert plain["x"].unit == u.pix and plain["x"].tolist() == [1.0, 2.0]
    assert plain["ra"].tolist() == [10.0, 20.0] and plain["other_dec"].tolist() == [3.0, 4.0]
    assert plain["datetime"][0] == "2020-01-01T00:00:00.000"
    assert plain["same"].dtype == np.float64
    assert plain["mixed"].tolist() == ["30", "30s"]
    assert plain["missing"].mask.tolist() == [False, True]


def test_plain_table_masked_quantity() -> None:
    from astropy.utils.masked import Masked

    table = QTable({"flux": Masked([1.0, 2.0] * u.adu, mask=[False, True])})
    plain = plain_table(table)
    assert plain["flux"].unit == u.adu and plain["flux"].mask.tolist() == [False, True]


def test_plain_table_leaves_out_what_a_mask_hides() -> None:
    """Also when there is still a value under the mask: it is not shown, and does not make text of the numbers."""
    table = QTable({"image": ["a", "b"]})
    table["value"] = np.ma.MaskedArray(np.array([5, "old"], dtype=object), mask=[False, True])
    plain = plain_table(table)
    assert plain["value"].dtype.kind == "i" and plain["value"].tolist() == [5, None]


def test_json_value() -> None:
    assert json_value(np.int64(3)) == 3 and type(json_value(np.int64(3))) is int
    assert json_value(np.float64("nan")) is None
    assert json_value(np.ma.masked) is None
    assert json_value(b"text") == "text"
    assert json_value("text") == "text"
    assert json_value({1: (np.float32(2), np.inf), "path": Path("a")}) == {"1": [2.0, None], "path": "a"}
    assert json_value(np.ma.MaskedArray([1, 2], mask=[False, True])) == [1, None]
    assert json_value(np.bool_(True)) is True and json_value(None) is None


def test_position_columns() -> None:
    assert position_columns(["y", "id", "x", "x_centroid"]) == ("x", "y")
    assert position_columns(["x", "y", "x_centroid", "y_centroid"]) == ("x_centroid", "y_centroid")
    assert position_columns(["x", "y_centroid", "ra", "dec"]) is None


def test_moved_positions() -> None:
    table = QTable({"x": [1.0] * u.pix, "y": [2.0] * u.pix, "x_centroid": [3.0], "y_centroid": [4.0],
                    "flux": [5.0]})
    moved = moved_positions(table, 1)
    assert moved["x"].unit == u.pix and moved["x"].value.tolist() == [2.0] and moved["y_centroid"].tolist() == [5.0]
    assert moved["flux"].tolist() == [5.0] and table["x"][0] == 1.0 * u.pix  # the original is unchanged


def test_origin_note() -> None:
    table = QTable({"image": ["a"], "xcentroid": [1.0], "ycentroid": [2.0]})
    assert origin_note(table) == "pixel positions count from 0 (add 1 for IRAF/DS9)"
    assert origin_note(table, 1) == "pixel positions count from 1 (IRAF/DS9)"
    assert origin_note(QTable({"image": ["a"], "ra": [1.0]})) == ""


@pytest.mark.parametrize(("name", "kind"), [("stars.ecsv", "ascii.ecsv"), ("stars.csv", "ascii.csv"),
                                            ("stars.fits", "fits"), ("stars.vot", "votable")])
def test_read_table_knows_the_kind_of_file(tmp_path: Path, name: str, kind: str) -> None:
    table = QTable({"x": [1.5, 3.0], "y": [2.0, 4.0]})
    table.write(tmp_path / name, format=kind)
    assert read_table(tmp_path / name)["y"].tolist() == [2, 4]


def test_read_table_falls_back_to_ascii(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "stars.dat").write_text("x y\n1 2\n3 4\n")
    assert read_table(str(tmp_path / "stars.dat"))["y"].tolist() == [2, 4]
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))  # Windows
    assert read_table("~/stars.dat")["x"].tolist() == [1, 3]
    with pytest.raises(FileNotFoundError, match="no such file: .*nothing.csv"):
        read_table(tmp_path / "nothing.csv")


def test_timing_table_has_the_keywords_that_set_timing_writes() -> None:
    values = Fits.sample().timing(target=SkyCoord(85.25, -2.45, unit="deg"),
                                  location=EarthLocation.from_geodetic(150 * u.deg, 0 * u.deg, 2500 * u.m))
    own, iraf = timing_table(["a", "b"], [values, values]), timing_table(["a"], [values], iraf_keys=True)
    assert own.colnames == ["image", "MY-JD", "MY-HJD", "MY-BJD", "MY-ARMSS", "altitude"]
    assert iraf.colnames == ["image", "JD", "HJD", "MY-BJD", "AIRMASS", "altitude"]
    for table in (own, iraf):
        assert list(table[0])[1:] == [values.jd, values.hjd, values.bjd, values.airmass, values.altitude]
    assert own["image"].tolist() == ["a", "b"]


# ----- a table as text ----------------------------------------------------------------


def lines(text: str) -> list[str]:
    assert not text.endswith("\n") and "\r" not in text
    return text.splitlines()


@pytest.fixture
def stars() -> QTable:
    """Like the photometry of 30 stars on one image, the brightest last; one has no magnitude."""
    count = 30
    table = QTable({
        "image": [str(Path.cwd() / "night" / "a.fits")] * count, "id": np.arange(1, count + 1),
        "x_centroid": (np.arange(count) + 0.123456) * u.pix, "y_centroid": np.full(count, 7.0) * u.pix,
        "aperture": np.full(count, 5.0) * u.pix, "flux": np.arange(count) * 1000.123456 * u.adu,
        "cier": np.zeros(count, dtype=int), "flag": ["low SNR"] + [""] * (count - 1),
        "mag": (20 - np.arange(count) / 10 + 0.000004) * u.mag, "mag_err": np.full(count, 0.00002) * u.mag,
    })
    table["mag"][3] = np.nan * u.mag
    table.meta.update(itime=1.0, epadu="GAIN", zmag=25.0, annulus=10.0)
    return table


def test_compact_shows_the_brightest_stars_of_one_image(stars: QTable) -> None:
    said = lines(compact(stars, rest="all in a.ecsv"))
    assert said[:4] == [
        "# rows: 20 of 30, the brightest; columns: 8 of 10; all in a.ecsv",
        f"# all rows: image={Path('night') / 'a.fits'}, y_centroid=7, aperture=5, mag_err=2e-05, itime=1, epadu=GAIN, "
        "zmag=25",
        "# pixels count from 0; aperture in pix",
        "id,x_centroid,mag,flag",
    ]
    assert said[4] == "30,29.12,17.1," and len(said) == 24
    assert [int(line.split(",")[0]) for line in said[4:]] == list(range(30, 10, -1))


def test_compact_shows_all_of_a_short_table_in_its_order(stars: QTable) -> None:
    said = lines(compact(stars[:5], rest="more"))
    assert said[0] == "# rows: 5; columns: 8 of 10; more" and said[1].startswith("# image=")
    assert said[4:] == ["1,0.12,20,low SNR", "2,1.12,19.9,", "3,2.12,19.8,", "4,3.12,,", "5,4.12,19.6,"]
    assert lines(compact(stars[["id", "flag"]][:2], rest="more")) == ["# rows: 2", "id,flag", "1,low SNR", "2,"]


def test_compact_of_several_images_shows_the_first_rows(stars: QTable) -> None:
    stars["image"] = [str(Path.cwd() / "night" / f"{number // 2}.fits") for number in range(30)]
    said = lines(compact(stars, limit=3))
    assert said[0] == "# rows: 3 of 30, the first; columns: 8 of 10"
    assert said[1].startswith("# all rows: folder=night, y_centroid=7,")
    assert said[3:] == ["image,id,x_centroid,mag,flag", "0.fits,1,0.12,20,low SNR", "0.fits,2,1.12,19.9,",
                        "1.fits,3,2.12,19.8,"]


def test_compact_with_columns_and_an_order(stars: QTable) -> None:
    said = lines(compact(stars, columns=["id", "flux"], sort="-flux", limit=2))
    assert said == ["# rows: 2 of 30, largest flux first; columns: 2 of 10", "# itime=1, epadu=GAIN, zmag=25",
                    "# flux in adu", "id,flux", "30,29003.6", "29,28003.5"]
    said = lines(compact(stars, columns=["id"], sort="mag", limit=None))
    assert said[0] == "# rows: 30; columns: 1 of 10" and said[-1] == "4"  # it has no magnitude
    with pytest.raises(ValueError, match="limit=0: at least 1 row is shown"):
        compact(stars, limit=0)
    for options in ({"columns": ["nope"]}, {"sort": "-nope"}):
        with pytest.raises(ValueError, match="column='nope' is not valid"):
            compact(stars, **options)  # type: ignore[arg-type]


def test_compact_of_one_row_for_each_star() -> None:
    places = [(107, 519), (325, 590), (797, 132), (60, 2)]  # the last is too near the edge for the large aperture
    table = Fits.sample().photometry(places, apertures=[5, 1.5], wide=True, headers=["OBJECT"])
    said = lines(compact(table, limit=3))
    assert said[0] == f"# rows: 3 of 4, the brightest; columns: 11 of {len(table.colnames)}"
    assert said[1].startswith("# all rows: image=") and ', flag_5="", flag_1.5="", OBJECT_hea=' in said[1]
    assert said[2:4] == ["# pixels count from 0", "id,x_centroid,y_centroid,mag_5,mag_err_5,mag_1.5,mag_err_1.5"]
    brightest = np.argsort(table["mag_5"].value)[:3]  # in the first aperture; NaN comes last
    assert [line.split(",")[0] for line in said[4:]] == [str(table["id"][row]) for row in brightest]
    assert np.isnan(table["mag_5"][3].value) and lines(compact(table))[-1].startswith("4,60,2,,,")


def test_compact_counts_pixels_from_1_when_asked(stars: QTable) -> None:
    said = lines(compact(stars, columns=["x_centroid", "y_centroid"], limit=1, origin=1))
    assert said[1].startswith("# all rows: y_centroid=8")
    assert said[2:] == ["# pixels count from 1", "x_centroid", "30.12"]
    assert stars["x_centroid"][0].value == 0.123456


@pytest.mark.parametrize("name, unit, value, text", [
    ("fwhm", u.pix, 4.3034111, "4.3"), ("x", None, 400.00000000001194, "400"), ("y", None, -0.0001, "0"),
    ("mag", None, -13.375099941, "-13.3751"), ("mag_err", u.mag, 0.0000312, "3e-05"), ("mag_err", u.mag, 0.0, "0"),
    ("ra", u.deg, 85.38145745282237, "85.38146"), ("MY-BJD", None, 2461376.3321803585, "2461376.33218"),
    ("flux", u.adu, 1275802.9739, "1275803"), ("mean", None, 1305.4911, "1305.49"),
    ("rms", None, 0.0123456789, "0.0123457"),
    ("rate", None, 1.23456789e-9, "1.23457e-09"), ("count", None, 100000.0, "100000"), ("level", None, np.inf, "inf"),
])
def test_compact_digits(name: str, unit: u.UnitBase | None, value: float, text: str) -> None:
    column = [value, 1.0] if unit is None else [value, 1.0] * unit
    assert lines(compact(QTable({name: column})))[-2] == text


def test_compact_leaves_header_values_as_they_are() -> None:
    table = QTable({"image": ["a.fits", "b.fits"]})
    table["value"] = np.array([2456789.123456789, 1.0], dtype=object)
    assert lines(compact(table))[-2:] == ["a.fits,2456789.123456789", "b.fits,1.0"]


def test_compact_of_an_empty_table_and_of_one_row() -> None:
    assert compact(QTable(names=["image", "history"], dtype=[str, str])) == "# rows: 0\nimage,history"
    assert compact(QTable({"image": ["memory"], "mean": [2.5]})) == "# rows: 1\nimage,mean\nmemory,2.5"


def test_a_compact_table_can_be_read(stars: QTable, tmp_path: Path) -> None:
    """Astropy tries many formats, and one of them takes a comment that begins with a number for its own."""
    path = tmp_path / "stars.csv"
    path.write_text(compact(stars), encoding="utf-8")
    table = read_table(path)
    assert table.colnames == ["id", "x_centroid", "mag", "flag"] and len(table) == 20


def test_short_names() -> None:
    here = Path.cwd()
    assert short_names([str(here / "n" / "a.fits"), str(here / "n" / "b.fits[2]")]) == ("n", ["a.fits", "b.fits[2]"])
    assert short_names([str(here / "n" / "a.fits")] * 2) == ("", [str(Path("n") / "a.fits")] * 2)
    deeper = str(Path("n") / "a.fits")
    assert short_names([str(here / "a.fits"), str(here / deeper)]) == ("", ["a.fits", deeper])
    outside = here.parent / "elsewhere"
    assert short_names([str(outside / "a.fits"), str(outside / "b.fits")]) == (str(outside), ["a.fits", "b.fits"])
    for names in ([], ["memory_1", "memory_2"], [str(here / "a.fits"), "memory"]):
        assert short_names(names) == ("", names)


def test_every_format(stars: QTable) -> None:
    assert set(TABLE_FORMATS) == {"table", "csv", "json", "compact"}
    note = "# pixel positions count from 1 (IRAF/DS9)"
    assert lines(table_text(stars, origin=1))[0] == note
    said = lines(table_text(stars, "csv", origin=1))
    assert said[0] == note and said[2].split(",")[2] == "1.123456" and len(said) == 32
    values = json.loads(table_text(stars, "json", origin=1))
    assert values["pixel_origin"] == 1 and values["rows"][0]["x_centroid"] == 1.123456
    short = {"origin": 1, "limit": 2, "rest": "more", "columns": ["id", "flux"], "sort": "-flux"}
    assert table_text(stars, "compact", **short) == compact(stars, **short)  # type: ignore[arg-type]
    assert table_text(QTable(names=["image"], dtype=[str])) == "(no rows)"
    with pytest.raises(ValueError, match="format='xml' is not valid; use one of 'table', 'csv', 'json', 'compact'"):
        table_text(stars, "xml")


@pytest.mark.parametrize("ending", TABLE_FILES)
def test_write_table(ending: str, stars: QTable, tmp_path: Path) -> None:
    path = tmp_path / f"stars{ending}"
    assert write_table(stars, path, origin=1) == path
    table = read_table(path)
    assert table.colnames == stars.colnames and len(table) == 30
    assert np.allclose(u.Quantity(table["x_centroid"]).value, stars["x_centroid"].value + 1, atol=1e-12)
    said = {name.lower(): value for name, value in table.meta.items()}
    assert ending == ".vot" or said.get("pixel_origin") == 1 or "count from 1" in said["comments"][0]
    assert "pixel_origin" not in stars.meta
    with pytest.raises(OverwriteError):
        write_table(stars[:2], path)
    assert len(read_table(path)) == 30
    write_table(stars[:2], path, overwrite=True)
    assert len(read_table(path)) == 2 and [each.name for each in tmp_path.iterdir()] == [path.name]


def test_a_table_is_not_written_to_other_kinds_of_files(stars: QTable, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=r"a table can be written to \.ecsv, \.csv, \.fits, \.vot"):
        write_table(stars, tmp_path / "stars.txt")
    assert not list(tmp_path.iterdir())


def test_json_has_the_units_and_options(stars: QTable) -> None:
    stars.meta = {"zmag": 25.0, "apertures": [3.0], "tracking": {"a.fits": "match"}}
    stars["share"] = stars["aperture"] / stars["aperture"]  # a number without a unit
    values = json_table(stars, columns=["id", "x_centroid", "share"], limit=1, origin=1)
    assert values == {"rows": [{"id": 1, "x_centroid": 1.123456, "share": 1.0}], "units": {"x_centroid": "pix"},
                      "meta": {"zmag": 25.0, "apertures": [3.0], "tracking": {"a.fits": "match"}},
                      "pixel_origin": 1, "total_rows": 30}
    assert json.loads(table_text(stars, "json")) == json_table(stars)


CHOICE: dict[str, Any] = {"columns": ["id", "mag"], "sort": "-mag", "limit": 2}


def test_columns_order_and_rows_in_every_format(stars: QTable) -> None:
    said = "# rows: 2 of 30, largest mag first; more"
    assert lines(table_text(stars, "csv", rest="more", **CHOICE)) == [said, "id,mag", "1,20.000004", "2,19.900004"]
    shown = lines(table_text(stars, rest="more", **CHOICE))
    assert shown[0] == said and shown[1].split() == ["id", "mag"] and shown[-1].split() == ["2", "19.900004"]
    assert json.loads(table_text(stars, "json", rest="more", **CHOICE)) == {
        "rows": [{"id": 1, "mag": 20.000004}, {"id": 2, "mag": 19.900004}], "units": {"mag": "mag"},
        "meta": stars.meta, "total_rows": 30}
    assert lines(table_text(stars, "compact", **CHOICE))[-2:] == ["1,20", "2,19.9"]


@pytest.mark.parametrize("format", TABLE_FORMATS)
def test_missing_values_come_last(format: str, stars: QTable) -> None:
    for sort, first in (("mag", 30), ("-mag", 1)):
        shown = table_text(stars, format, columns=["id"], sort=sort, limit=30)
        ids = [row["id"] for row in json.loads(shown)["rows"]] if format == "json" else \
            [int(line) for line in lines(shown)[-30:]]
        assert ids[0] == first and ids[-1] == 4 and len(ids) == 30


def test_a_table_that_is_not_cut_says_nothing_of_its_rows(stars: QTable) -> None:
    columns = ["id", "x_centroid", "id"]
    shown = lines(table_text(stars, "csv", columns, sort="-x_centroid", limit=30, rest="more"))
    assert shown[:2] == ["# pixel positions count from 0 (add 1 for IRAF/DS9)", "id,x_centroid"] and len(shown) == 32
    assert "total_rows" not in table_text(stars, "json", limit=30)


def test_a_chosen_row_keeps_its_types_and_position() -> None:
    table = QTable({"image": ["a", "b", "c"], "sky": SkyCoord([1, 2, 3], [4, 5, 6], unit="deg")})
    table["value"] = np.array([True, "V", 30], dtype=object)
    rows = json.loads(table_text(table, "json", columns=["value", "ra"], sort="-dec", limit=2))["rows"]
    assert rows == [{"value": 30, "ra": 3.0}, {"value": "V", "ra": 2.0}] and list(rows[0]) == ["value", "ra"]


@pytest.mark.parametrize("format", TABLE_FORMATS)
def test_a_choice_that_cannot_be(format: str, stars: QTable) -> None:
    for options in ({"columns": ["nope"]}, {"sort": "nope"}, {"limit": 0}, {"limit": -1}):
        with pytest.raises(ValueError):
            table_text(stars, format, **options)  # type: ignore[arg-type]


def test_the_columns_of_every_result() -> None:
    """``TABLE_COLUMNS`` is what the commands complete and check names with before the work."""
    images = FitsArray([Fits.sample().crop(60, 100, 200, 150)] * 2)
    results = {
        "background_level": images.background_level(), "daofind": images.daofind(5, 10), "extract": images.extract(),
        "header": images.header(), "history": images.history(), "hselect": images.hselect(["FILTER"]),
        "imstat": images.imstat(), "info": images.info(stars=True), "photometry": images.photometry([[20, 20]]),
        "light_curve": images.light_curve((86, 57.5), (164, 72), track=False, itime=60, target="85.25 -2.45",
                                          location=(36.8, 30.3, 2500)),
        "timing": timing_table(images.labels(), images.timing(target="85.25 -2.45", location=(36.8, 30.3, 2500))),
        "value": images.value([1], [2]), "pixels_to_skys": images.pixels_to_skys([1], [2]),
        "skys_to_pixels": images.skys_to_pixels("85.25 -2.45"),
    }
    for name, table in results.items():
        assert tuple(plain_table(table).colnames) == TABLE_COLUMNS[name], name
    assert set(TABLE_COLUMNS) == {*results, "map_to_sky"}  # which asks Simbad: see test_astrometry
