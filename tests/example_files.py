"""The files that the examples in the help and in the docstrings work on: a small simulated night.

They have the names that ``myrafcli._common.add_examples`` tells: raw images in ``night``, the masters in ``master``,
the corrected images in ``reduced``, one of them as ``image.fits``, and its stars in ``stars.ecsv``.
"""

import shutil
from pathlib import Path

from astropy.io import fits
from astropy.wcs import WCS

from myraflib import FitsArray
from myraflib.tables import write_table
from tokens.measure import make_night

WRITES = {  # what an example makes that others need, so it is not there yet
    "myraf reduce": "reduced", "myraf ccdproc": "reduced", "myraf align": "aligned",
    "myraf combine": "master/zero.fits", "myraf daofind": "stars.ecsv", "myraf convert": "night.mp4",
    "FitsArray.reduce": "reduced", "FitsArray.ccdproc": "reduced", "FitsArray.align": "aligned",
    "FitsArray.combine": "aligned",
    "FitsArray.zero_combine": "master/zero.fits", "FitsArray.dark_combine": "master/dark.fits",
    "FitsArray.flat_combine": "master/flat.fits", "FitsArray.save": "night.mp4", "Fits.ccdproc": "reduced",
}


def make_files(folder: Path) -> None:
    """Make all the files in ``folder``, in the way that the examples do it."""
    night, master = folder / "night", folder / "master"
    make_night(night, objects=4)
    for number, path in enumerate(sorted(night.glob("object*.fits"))):  # the field moves, and its WCS with it
        place = WCS(naxis=2)
        place.wcs.ctype, place.wcs.crval = ["RA---TAN", "DEC--TAN"], [305.0, 4 + 38 / 60]
        place.wcs.crpix, place.wcs.cdelt = [76 + 0.7 * number, 76 - 0.4 * number], [-0.0003, 0.0003]
        with fits.open(path, mode="update") as hdus:
            hdus[0].header.update(place.to_header())
    groups = FitsArray.from_pattern(str(night / "*.fits")).group_by("IMAGETYP")
    zero = groups["zero",].zero_combine(master / "zero.fits")
    dark = groups["dark",].zero_correction(zero, save_to=folder / "tmp").dark_combine(master / "dark.fits")
    flat = groups["flat",].ccdproc(zero=zero, dark=dark, save_to=folder / "tmp").flat_combine(master / "flat.fits")
    shutil.rmtree(folder / "tmp")
    reduced = groups["object",].ccdproc(zero=zero, dark=dark, flat=flat, save_to=folder / "reduced")
    reduced.align(save_to=folder / "aligned")
    image = reduced[0].save(folder / "image.fits")
    write_table(image.daofind(fwhm=5, threshold=10), folder / "stars.ecsv")
    for name, kind in (("mosaic.fits", "multi"), ("cube.fits", "cube"), ("night.mp4", "mp4"), ("night.adv", "adv")):
        reduced.save(folder / name, save_as=kind)
    (folder / "pictures").mkdir()
    image.show(output=folder / "pictures" / "moon.png")


def forget(folder: Path, example: str) -> None:
    """Remove from ``folder`` what the examples of ``example``, a command or a method, write themselves."""
    for name in WRITES.get(example, "").split():
        path = folder / name
        shutil.rmtree(path) if path.is_dir() else path.unlink()
