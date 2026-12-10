"""Phase 1 checks: version, entry points, package data and package boundaries."""

import re
import subprocess
import sys
from importlib import resources

import pytest

import myraflib
import myrafcli
from myrafgui import app


def test_version_is_pep440_dev_of_4() -> None:
    assert re.fullmatch(r"4\.\d+\.\d+((a|b|rc)\d+)?(\.dev\d+)?", myraflib.__version__)


def test_release_name() -> None:
    assert myraflib.RELEASE_NAME == "Arf"
    assert myraflib.version_string() == f'{myraflib.__version__} "Arf"'


def test_im_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        myrafcli.main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"MYRaf {myraflib.version_string()}"


def test_im_without_arguments_prints_help(capsys: pytest.CaptureFixture[str]) -> None:
    assert myrafcli.main([]) == 0
    assert "usage: myraf" in capsys.readouterr().out


def test_sample_fits_is_package_data() -> None:
    sample = resources.files("myraflib") / "sample.fits"
    assert sample.is_file()
    assert sample.read_bytes()[:6] == b"SIMPLE"


def test_gui_logo_is_package_data() -> None:
    assert (resources.files("myrafgui") / "assets" / "myraf.png").is_file()


def test_myraf_gui_without_gui_extra_prints_hint(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(app, "missing_modules", lambda: ["PySide6"])
    assert myrafcli.main(["gui"]) == 1
    assert app.INSTALL_HINT in capsys.readouterr().err


def test_myraf_gui_with_gui_extra(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(app, "missing_modules", lambda: [])
    assert myrafcli.main(["gui"]) == 1
    assert app.NOT_BUILT in capsys.readouterr().err


def test_missing_modules_lists_only_uninstalled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app, "REQUIRED_MODULES", ("sys", "no_such_module_xyz"))
    assert app.missing_modules() == ["no_such_module_xyz"]


def _imported_after(statement: str) -> set[str]:
    code = f"import sys; {statement}; print('\\n'.join(sys.modules))"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout
    return set(out.split())


def test_myraflib_imports_no_front_end_or_qt() -> None:
    loaded = _imported_after("import myraflib")
    assert not {"myrafcli", "myrafgui", "PySide6"} & loaded


def test_cli_parser_does_not_import_astropy() -> None:
    loaded = _imported_after("import myrafcli; myrafcli.build_parser()")
    assert not {"astropy", "numpy", "myrafgui", "PySide6"} & loaded


def test_only_the_myraf_script() -> None:
    import tomllib
    from pathlib import Path

    project = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
    assert project["project"]["scripts"] == {"myraf": "myrafcli:main"}
