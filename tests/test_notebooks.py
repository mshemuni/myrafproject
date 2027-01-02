"""The example notebooks: each runs from start to end, and its results are what its text says.

They run in a kernel of their own, with nbconvert: without a network, without the user's
settings, and with two worker processes.
"""

import re
import sys
from pathlib import Path

import matplotlib
import nbformat
import pytest
from nbconvert.preprocessors import ExecutePreprocessor

FOLDER = Path(__file__).parents[1] / "docs" / "notebooks"
NOTEBOOKS = {path.stem: path for path in sorted(FOLDER.glob("*.ipynb"))}

# Run before the first cell: the right Python, and a setting that must not reach the user's own.
START = """
import sys
from pathlib import Path
from myraflib.config import config
assert sys.prefix == {prefix!r}
assert config.folder.is_relative_to(Path({home!r}))
config.set("workers", 2)
"""

# Run after the last cell: what the text of the notebook says about its results.
CHECKS = {
    "one-image": """
assert image.data().shape == (893, 891) and small.data().shape == (224, 223)
assert Fits.from_path(work / "horsehead.fits").pure_header()["OBSERVER"] == "A. Reader"
assert stars.data().std() < image.data().std() / 2  # most of the nebula is gone
here, there = image.skys_to_pixels(place), head.skys_to_pixels(place)
assert abs(here["x"][0].value - there["x"][0].value - 400) < 0.01
assert abs(here["y"][0].value - there["y"][0].value - 300) < 0.01
""",
    "stars": """
assert best == 3
for x, y in ((688, 360), (665, 833), (592, 652)):  # bright stars that only extract finds
    near = [np.hypot(table["x_centroid"] - x, table["y_centroid"] - y).min() for table in (found, sources)]
    assert near[0] > 10 and near[1] < 3
assert len(good) > 150
""",
    "calibration": """
def unevenness(image):
    return np.ptp(image.background(box_size=40).background)

assert unevenness(raw[0]) > 50 and unevenness(calibrated["V"][0]) < 5
assert len(reduced) == len(by_hand) == sum(len(images) for images in calibrated.values())
assert all(np.array_equal(image.data(), by_hand[image.path.name].data()) for image in reduced)
for old, new in zip(before, clean):
    changed = np.abs(new.data() - old.data()) > 1
    assert 25 <= changed.sum() <= 150  # 25 cosmic rays of 1 to 3 pixels, and pixels beside them
    assert not changed[ys.round().astype(int), xs.round().astype(int)].any()  # no star is taken for one
""",
    "light-curve": """
assert len(curve) == 40 and set(curve["flag"]) == {""} and set(curve.meta["tracking"].values()) == {"match"}
assert np.ptp(curve["mag_comparison1"].value) > 0.25  # the clouds
difference = curve["dmag"].value
assert np.ptp(difference[:14]) < 0.03 and np.ptp(curve["dmag_check"].value) < 0.05  # gone, in the difference
assert abs(difference.argmax() - 24) <= 1 and abs(np.ptp(difference) - 0.555) < 0.03  # the eclipse, 40 % deep
first, all_ = (image.background_level()["rms"][0] for image in (images[0], deep))
assert all_ < first / 5
assert len(deep.daofind(fwhm=4, threshold=5)) > len(images[0].daofind(fwhm=4, threshold=5)) + 10
""",
}


@pytest.fixture
def kernel_home(tmp_path: Path, system_temp: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Give the kernels a home folder of their own, and no network."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("MPLCONFIGDIR", matplotlib.get_cachedir())  # the list of fonts takes long to make
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(home))
    for name in ("TMP", "TEMP"):  # TMPDIR is set already
        monkeypatch.setenv(name, str(system_temp))
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")  # nothing answers there
    return home


def test_every_notebook_is_listed_and_checked() -> None:
    index = (FOLDER / "index.rst").read_text(encoding="utf-8")
    assert set(re.findall(r"^- :doc:`([\w-]+)`", index, re.MULTILINE)) == set(NOTEBOOKS)
    assert set(re.findall(r":download:`download <([\w-]+)\.ipynb>`", index)) == set(NOTEBOOKS)
    assert set(re.findall(r"^   ([\w-]+)$", index.split(":hidden:")[1], re.MULTILINE)) == set(NOTEBOOKS)
    assert set(CHECKS) == set(NOTEBOOKS)


@pytest.mark.parametrize("name", NOTEBOOKS)
def test_notebook_is_stored_without_results(name: str) -> None:
    """The docs run it, so results in the file would only make it large, and get old."""
    notebook = nbformat.read(NOTEBOOKS[name], as_version=4)
    nbformat.validate(notebook)
    for cell in notebook.cells:
        if cell.cell_type == "code":
            assert not cell.outputs and cell.execution_count is None, cell.source


@pytest.mark.parametrize("name", NOTEBOOKS)
def test_notebook_runs(name: str, tmp_path: Path, kernel_home: Path) -> None:
    work = tmp_path / "work"
    work.mkdir()
    notebook = nbformat.read(NOTEBOOKS[name], as_version=4)
    start = nbformat.v4.new_code_cell(START.format(prefix=sys.prefix, home=str(kernel_home)))
    notebook.cells = [start, *notebook.cells, nbformat.v4.new_code_cell(CHECKS[name])]
    ExecutePreprocessor(timeout=180, kernel_name="python3").preprocess(notebook, {"metadata": {"path": str(work)}})
    messages = [output.text for cell in notebook.cells for output in cell.get("outputs", [])
                if output.output_type == "stream" and output.name == "stderr"]
    assert not messages, "".join(messages)
    assert not list(work.iterdir())  # all its files are in the temporary folder
