"""Images with a ``TNX`` or ``ZPX`` WCS, as KPNO and IRAF's ``mscred`` write them (issues #229 to #232).

Their polynomial is in the ``WATi_nnn`` cards. astropy writes it as ``DQi``, and wcslib corrupts the memory when a
header has both. So a file is first read in a process of its own: a crash there fails the test, and not all of them.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import pytest
from astropy.io import fits
from astropy.nddata import CCDData
from astropy.wcs import WCS

from myraflib import Fits, FitsArray, _astrometry, _storage
from myraflib.positions import celestial_wcs

PLACE: dict[str, Any] = {"CRPIX1": 60.0, "CRPIX2": 50.0, "CRVAL1": 150.0, "CRVAL2": 30.0}
MATRICES: dict[str, dict[str, Any]] = {
    "cd": {"CD1_1": -1e-4, "CD2_2": 1e-4},
    "skewed cd": {"CD1_1": -1e-4, "CD1_2": 2e-5, "CD2_1": 3e-5, "CD2_2": 1.2e-4},
}
LNGCOR = '"3. 3. 3. 2. -0.01 0.01 -0.01 0.01 1.0E-5 2.0E-3 1.0E-4 3.0E-3 2.0E-5 1.0E-4 "'
LATCOR = '"3. 3. 3. 2. -0.01 0.01 -0.01 0.01 2.0E-5 1.0E-3 2.0E-4 1.0E-3 3.0E-5 2.0E-4 "'
OTHER = '"3. 3. 3. 2. -0.01 0.01 -0.01 0.01 3.0E-5 1.0E-3 5.0E-4 2.0E-3 1.0E-5 3.0E-4 "'
PLAIN = {"WAT0_001": "system=image", "WAT1_001": "wtype=tan axtype=ra", "WAT2_001": "wtype=tan axtype=dec"}
CHANGES: dict[str, Callable[[Fits, Path], Fits]] = {
    "crop": lambda image, folder: image.crop(5, 3, 100, 90, save_to=folder),
    "bin": lambda image, folder: image.bin(2, save_to=folder),
    "shift": lambda image, folder: image.shift(1.5, -2, save_to=folder),
    "rotate": lambda image, folder: image.rotate(30, save_to=folder),
}
PLACES = np.array([[0.0, 0.0], [30.0, 20.0], [55.0, 44.0]])
READ = """
import json, sys, warnings
from astropy.io import fits
from astropy.wcs import WCS
warnings.simplefilter("ignore")
header = fits.getheader(sys.argv[1])
for _ in range(50):
    found = WCS(header).all_pix2world(json.loads(sys.argv[2]), 0)
print(json.dumps(found.tolist()))
"""


def axes(projection: str) -> dict[str, Any]:
    return {"CTYPE1": f"RA---{projection}", "CTYPE2": f"DEC--{projection}"} | PLACE


def iraf(kind: str, first: str = LNGCOR, second: str = LATCOR) -> dict[str, Any]:
    """Return a WCS as IRAF writes it: with the attributes in pieces of 68 characters."""
    terms = "projp1=1. projp3=220. " if kind == "zpx" else ""
    cards = axes(kind.upper()) | {"WAT0_001": "system=image"}
    for axis, name, function in ((1, "axtype=ra", f"lngcor = {first}"), (2, "axtype=dec", f"latcor = {second}")):
        text = f"wtype={kind} {name} {terms}{function}"
        cards |= {f"WAT{axis}_{n // 68 + 1:03d}": text[n:n + 68] for n in range(0, len(text), 68)}
    return cards


def blank(kind: str, *ends: int) -> dict[str, Any]:
    """Return the WCS of ``iraf(kind)``, with zeros after a number that move the first cut of these axes to a blank."""
    functions = {1: LNGCOR, 2: LATCOR}
    for axis in ends:
        longer = [functions[axis].replace('"3.', '"3.' + "0" * zeros, 1) for zeros in range(12)]
        functions[axis] = next(text for text in longer if iraf(kind, text, text)[f"WAT{axis}_001"].endswith(" "))
    return iraf(kind, functions[1], functions[2])


def make(path: Path, *cards: dict[str, Any]) -> Fits:
    header = fits.Header()
    for some in cards:
        header.update(some)
    path.parent.mkdir(exist_ok=True)
    fits.PrimaryHDU(np.arange(12000, dtype=np.float32).reshape(100, 120), header).writeto(path)
    return Fits.from_path(path)


def read(path: Path | None, places: npt.NDArray[np.float64] = PLACES) -> npt.NDArray[np.float64]:
    """Return the positions that astropy finds in a file; it reads the file 50 times, in another process."""
    done = subprocess.run([sys.executable, "-c", READ, str(path), json.dumps(places.tolist())],
                          capture_output=True, text=True)
    assert done.returncode == 0, f"Python crashed or failed ({done.returncode}): {done.stderr}"
    return np.array(json.loads(done.stdout))


def wat(header: fits.Header) -> list[str]:
    return [card.image for card in header.cards if card.keyword.startswith("WAT")]


def stored(path: Path | None) -> list[bytes]:
    """Return the ``WATi_nnn`` cards as they are in a file: astropy leaves out the blanks at the end of a value."""
    assert path is not None
    content = path.read_bytes()
    return [content[at:at + 80] for at in range(0, 2 * 2880, 80) if content[at:at + 3] == b"WAT"]


def polynomial(header: fits.Header) -> bool:
    return any(key.startswith(("DQ", "CQDIS")) for key in header)


def moved(before: Fits, after: Fits) -> npt.NDArray[np.float64]:
    """Return where the pixels at PLACES were before, from two images with a plain WCS."""
    old, new = (WCS(fits.getheader(image.path)) for image in (before, after))
    found: npt.NDArray[np.float64] = old.wcs_world2pix(new.wcs_pix2world(PLACES, 0), 0)
    return found


def same(found: npt.NDArray[np.float64], wanted: npt.NDArray[np.float64], within: float = 1e-10) -> None:
    np.testing.assert_allclose(found, wanted, rtol=0, atol=within)


@pytest.mark.parametrize("change", CHANGES)
@pytest.mark.parametrize("matrix", MATRICES)
@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_the_positions_stay(tmp_path: Path, kind: str, matrix: str, change: str) -> None:
    image = make(tmp_path / "a.fits", iraf(kind), MATRICES[matrix])
    plain = make(tmp_path / "plain.fits", axes("TAN"), MATRICES[matrix])
    before = moved(plain, CHANGES[change](plain, tmp_path / "out"))
    result = CHANGES[change](image, tmp_path / "out")
    wanted = read(image.path, before)
    assert np.abs(wanted - read(plain.path, before)).max() > 1e-5  # degrees: the polynomial is seen
    same(read(result.path), wanted)
    same(result.ccd().wcs.all_pix2world(PLACES, 0), wanted)
    # The header is what IRAF writes: the matrix is new, and the rest is as it was.
    old, new = fits.getheader(image.path), fits.getheader(result.path)
    assert new["CTYPE1"] == old["CTYPE1"] and new["CTYPE2"] == old["CTYPE2"]
    assert wat(new) == wat(old) and not polynomial(new) and "PV2_1" not in new


@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_in_place_and_twice(tmp_path: Path, kind: str) -> None:
    whole = make(tmp_path / "whole.fits", iraf(kind), MATRICES["cd"])
    image = make(tmp_path / "a.fits", iraf(kind), MATRICES["cd"])
    image.crop(5, 3, 100, 90)
    same(read(image.path), read(whole.path, PLACES + [5, 3]))  # before MYRaf reads it here
    image.crop(2, 1, 80, 70)
    same(read(image.path), read(whole.path, PLACES + [7, 4]))
    header = fits.getheader(image.path)
    image.hedit("OBJECT", "M 44")  # the WCS is not touched
    assert wat(fits.getheader(image.path)) == wat(header) and fits.getheader(image.path)["CRPIX1"] == 53


@pytest.mark.parametrize("matrix", [{"CDELT1": -1e-4, "CDELT2": 1.1e-4},
                                    {"PC1_1": 0.9, "PC1_2": 0.3, "PC2_1": -0.2, "CDELT1": -1e-4, "CDELT2": 1.1e-4}])
def test_a_matrix_with_steps(tmp_path: Path, matrix: dict[str, Any]) -> None:
    """astropy puts the polynomial before CDELT then: with CD the positions would be others."""
    image = make(tmp_path / "a.fits", iraf("tnx"), matrix)
    result = image.crop(5, 3, 100, 90, save_to=tmp_path / "out")
    same(read(result.path), read(image.path, PLACES + [5, 3]))


@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_align(tmp_path: Path, kind: str) -> None:
    """The result has the positions of the reference, with the same polynomial, another one or none."""
    references = {
        "the same": (iraf(kind), MATRICES["cd"], {"CRPIX1": 62.0}),
        "another": (iraf(kind, OTHER, OTHER), MATRICES["cd"]),
        "none": (axes("TAN"), MATRICES["cd"], {"CRPIX1": 61.0}),
        "sine": (axes("SIN"), MATRICES["cd"], PLAIN | {"WAT1_001": "wtype=sin axtype=ra"}),
    }
    image = make(tmp_path / "a.fits", iraf(kind), MATRICES["cd"])
    for name, cards in references.items():
        reference = make(tmp_path / name / "reference.fits", *cards)
        aligned = FitsArray([reference, image]).align(0, method="wcs", save_to=tmp_path / name / "out")[1]
        same(read(aligned.path), read(reference.path))
        header = fits.getheader(aligned.path)
        assert bool(wat(header)) == (name == "the same") and polynomial(header) == (name == "another")
        written = kind.upper() if name == "the same" else {"another": "TAN" if kind == "tnx" else "ZPN",
                                                           "none": "TAN", "sine": "SIN"}[name]
        assert header["CTYPE1"] == f"RA---{written}" and header["CTYPE2"] == f"DEC--{written}"


def test_a_plain_image_aligned_to_one_with_a_polynomial(tmp_path: Path) -> None:
    """``wtype=tan`` next to ``DQi`` is no crash, but wcslib would leave out the polynomial."""
    image = make(tmp_path / "a.fits", axes("TAN"), MATRICES["cd"], PLAIN)
    reference = make(tmp_path / "b.fits", iraf("tnx"), MATRICES["cd"])
    aligned = FitsArray([reference, image]).align(0, method="wcs", save_to=tmp_path / "out")[1]
    same(read(aligned.path), read(reference.path))
    assert polynomial(fits.getheader(aligned.path)) and not wat(fits.getheader(aligned.path))


@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_plate_solving(tmp_path: Path, kind: str) -> None:
    """The old polynomial does not stay: wcslib and IRAF would put it on the new solution."""
    image = make(tmp_path / "a.fits", iraf(kind), MATRICES["cd"])
    solution = fits.Header(axes("TAN") | MATRICES["skewed cd"])
    Fits(ccd=_astrometry._with_wcs(image.ccd(), solution)).save(tmp_path / "solved.fits")
    same(read(tmp_path / "solved.fits"), WCS(solution).all_pix2world(PLACES, 0))
    assert not wat(fits.getheader(tmp_path / "solved.fits"))


@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_an_image_that_astropy_read(tmp_path: Path, kind: str) -> None:
    """``CCDData.read`` takes the WCS out of the header, but leaves the cards of IRAF there."""
    path = make(tmp_path / "a.fits", iraf(kind), MATRICES["cd"]).path
    Fits(ccd=CCDData.read(path, unit="adu")).save(tmp_path / "saved.fits")
    same(read(tmp_path / "saved.fits"), read(path))
    assert not wat(fits.getheader(tmp_path / "saved.fits"))


def test_cards_of_a_plain_projection(tmp_path: Path) -> None:
    """They stay while they are true, as in IRAF, for which they count more than CTYPE."""
    image = make(tmp_path / "a.fits", axes("TAN"), MATRICES["cd"], PLAIN)
    assert wat(fits.getheader(image.crop(5, 3, 100, 90, save_to=tmp_path / "out").path)) == wat(image.pure_header())
    sine = make(tmp_path / "b.fits", axes("SIN"), MATRICES["cd"])
    aligned = FitsArray([sine, image]).align(0, method="wcs", save_to=tmp_path / "aligned")[1]
    header = fits.getheader(aligned.path)
    assert header["CTYPE1"] == "RA---SIN" and not wat(header)


@pytest.mark.parametrize("beside", ["tnx", "tan"])
def test_a_file_that_has_both_already(tmp_path: Path, beside: str) -> None:
    """MYRaf wrote such files up to 4.0.0.dev41. ``DQi`` are right, and the next operation makes the file whole."""
    right = make(tmp_path / "right.fits", iraf("tnx"), MATRICES["cd"])
    wanted = read(right.path)
    header = WCS(fits.getheader(right.path)).to_header(relax=True)
    header.update({key: value for key, value in (iraf("tnx") if beside == "tnx" else PLAIN).items() if "WAT" in key})
    path = tmp_path / "both.fits"
    fits.PrimaryHDU(np.zeros((100, 120), np.float32), header).writeto(path)
    code = ("import sys\nfrom myraflib import Fits\nfrom myraflib.positions import celestial_wcs\n"
            "from astropy.io import fits\nheader = fits.getheader(sys.argv[1])\n"
            "for _ in range(50):\n    Fits.from_path(sys.argv[1]).ccd(), celestial_wcs(header)\n")
    done = subprocess.run([sys.executable, "-c", code, str(path)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    found = celestial_wcs(fits.getheader(path))
    assert found is not None
    same(found.all_pix2world(PLACES, 0), wanted)
    image = Fits.from_path(path)
    same(image.ccd().wcs.all_pix2world(PLACES, 0), wanted)
    image.hedit("OBJECT", "M 44")
    same(read(path), wanted)
    assert polynomial(fits.getheader(path)) and not wat(fits.getheader(path))


@pytest.mark.parametrize("where", ["file", "folder", "memory"])
def test_hedit_of_a_card(tmp_path: Path, where: str) -> None:
    """The WCS follows a change of the polynomial, as it does for the other keywords of a WCS."""
    image = make(tmp_path / "a.fits", iraf("tnx"), MATRICES["cd"])
    wanted = make(tmp_path / "wanted.fits", iraf("tnx", OTHER), MATRICES["cd"])
    if where == "memory":
        image = Fits(ccd=image.ccd())
    new = {key: value for key, value in iraf("tnx", OTHER).items() if key.startswith("WAT1")}
    edited = image.hedit(list(new), list(new.values()), save_to=tmp_path / "out" if where == "folder" else None)
    if where != "memory":  # in a process of its own first
        same(read(edited.path), read(wanted.path))
    same(edited.ccd().wcs.all_pix2world(PLACES, 0), read(wanted.path))
    header = edited.pure_header()
    assert wat(header) == wat(wanted.pure_header()) and not polynomial(header)


def test_a_cube(tmp_path: Path) -> None:
    """A cube has the whole WCS of its images, or none of it: ``WATi`` without ``CTYPEi`` would be half of one."""
    images = [make(tmp_path / f"{number}.fits", iraf("tnx"), MATRICES["cd"], {"CRPIX1": 60.0 + number})
              for number in range(3)]
    path = FitsArray(images).save(tmp_path / "cube.fits", save_as="cube")
    assert not wat(fits.getheader(path)) and "CTYPE1" not in fits.getheader(path)
    for image, plane in zip(images, FitsArray.from_cube(path), strict=True):
        same(plane.ccd().wcs.all_pix2world(PLACES, 0), read(image.path))
        plane.save(tmp_path / "plane.fits", overwrite=True)
        same(read(tmp_path / "plane.fits"), read(image.path))
        assert wat(plane.pure_header()) == wat(image.pure_header())


def test_the_keywords_of_a_wcs() -> None:
    header = fits.Header(iraf("tnx") | MATRICES["cd"])
    assert _storage.safe_wcs_header(header) is header
    assert all(_storage.is_wcs_keyword(key) for key in header)
    assert not _storage.is_wcs_keyword("WAT3_001") and not _storage.is_wcs_keyword("WATER")


# ----- a blank at the end of a piece (issue #230): wcslib drops it, and the text ends there -----

ENDS = [(1,), (2,), (1, 2)]


def found(image: Fits) -> npt.NDArray[np.float64]:
    """Return the positions that MYRaf finds: astropy alone cannot read these files."""
    wcs = image.ccd().wcs
    assert wcs is not None
    places: npt.NDArray[np.float64] = wcs.all_pix2world(PLACES, 0)
    return places


@pytest.mark.parametrize("ends", ENDS)
@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_a_blank_at_the_end_of_a_piece(tmp_path: Path, kind: str, ends: tuple[int, ...]) -> None:
    image = make(tmp_path / "a.fits", blank(kind, *ends), MATRICES["skewed cd"])
    assert [card[10:].startswith(b"'") and card[78:] == b" '" for card in stored(image.path) if b"_001" in card[:8]
            ] == [False, 1 in ends, 2 in ends]
    wanted = read(make(tmp_path / "other.fits", iraf(kind), MATRICES["skewed cd"]).path)
    same(found(image), wanted)
    # A program that writes the value again leaves out the blank. IRAF puts one after a piece that is too short.
    again = make(tmp_path / "again.fits", dict(fits.getheader(image.path)))
    assert stored(again.path) != stored(image.path)
    for path in (image.path, again.path):
        same(found(Fits.from_path(path)), wanted)
        sky = celestial_wcs(fits.getheader(path))
        assert sky is not None
        same(sky.all_pix2world(PLACES, 0), wanted)


@pytest.mark.parametrize("change", CHANGES)
@pytest.mark.parametrize("ends", ENDS)
@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_a_blank_and_moved_pixels(tmp_path: Path, kind: str, ends: tuple[int, ...], change: str) -> None:
    image = make(tmp_path / "a.fits", blank(kind, *ends), MATRICES["cd"])
    other = make(tmp_path / "other.fits", iraf(kind), MATRICES["cd"])
    result, wanted = (CHANGES[change](one, tmp_path / "out") for one in (image, other))
    same(found(result), read(wanted.path))
    assert stored(result.path) == stored(image.path)
    old, new = fits.getheader(wanted.path), fits.getheader(result.path)
    for key in ("CTYPE1", "CTYPE2", "CRPIX1", "CRPIX2", "CD1_1", "CD2_2"):
        assert new[key] == (old[key] if isinstance(old[key], str) else pytest.approx(old[key], rel=1e-12))
    assert not polynomial(new)


@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_a_blank_and_align(tmp_path: Path, kind: str) -> None:
    """The cards stay when the reference has the same polynomial, also when it is cut elsewhere."""
    image = make(tmp_path / "a.fits", blank(kind, 1, 2), MATRICES["cd"])
    for name, cards in {"alike": blank(kind, 1, 2), "elsewhere": iraf(kind), "plain": axes("TAN")}.items():
        reference = make(tmp_path / name / "reference.fits", cards, MATRICES["cd"], {"CRPIX1": 62.0})
        first, second = FitsArray([reference, image]).align(0, method="wcs", save_to=tmp_path / name / "out")
        same(found(second), found(reference))
        assert stored(first.path) == stored(reference.path)
        assert stored(second.path) == ([] if name == "plain" else stored(image.path))


@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_a_blank_and_headers_that_are_written_anew(tmp_path: Path, kind: str) -> None:
    """In place, after ``hedit`` of the polynomial, in an extension, in a cube, and after plate solving."""
    image = make(tmp_path / "a.fits", blank(kind, 1, 2), MATRICES["cd"])
    wanted, cards = read(make(tmp_path / "other.fits", iraf(kind), MATRICES["cd"]).path), stored(image.path)
    image.hedit("OBJECT", "M 44")
    assert stored(image.path) == cards
    same(found(image), wanted)

    path = FitsArray([image, make(tmp_path / "b.fits", blank(kind, 1), MATRICES["cd"])]).save(
        tmp_path / "cube.fits", save_as="cube")
    for plane in FitsArray.from_cube(path):
        plane.save(tmp_path / "plane.fits", overwrite=True)
        same(found(Fits.from_path(tmp_path / "plane.fits")), wanted)

    edited = make(tmp_path / "c.fits", iraf(kind, OTHER, OTHER), MATRICES["cd"])
    new = {key: value for key, value in blank(kind, 1, 2).items() if key.startswith("WAT")}
    edited.hedit(list(new), list(new.values()))
    same(found(edited), wanted)

    primary = fits.PrimaryHDU(header=fits.getheader(image.path))
    fits.HDUList([primary, fits.ImageHDU(image.data(), fits.Header({"INHERIT": True}))]).writeto(tmp_path / "e.fits")
    extension = Fits.from_path(tmp_path / "e.fits", hdu=1)
    same(found(extension), wanted)
    extension.hedit("OBJECT", delete=True)  # it takes over nothing any more, and has the cards itself
    assert "WAT1_001" in fits.getheader(tmp_path / "e.fits", 1)
    same(found(extension), wanted)

    solution = fits.Header(axes("TAN") | MATRICES["skewed cd"])
    Fits(ccd=_astrometry._with_wcs(image.ccd(), solution)).save(tmp_path / "solved.fits")
    same(read(tmp_path / "solved.fits"), WCS(solution).all_pix2world(PLACES, 0))
    assert not stored(tmp_path / "solved.fits")


def test_pieces_for_wcslib() -> None:
    """Each piece has 68 characters and does not end with a blank, and the numbers are the same."""
    random = np.random.default_rng(230)
    changed = 0
    for _ in range(300):
        kind = str(random.choice(["tnx", "zpx"]))
        functions = ['"3. 4. 4. 2. {} "'.format(" ".join(f"{number:.{random.integers(2, 17)}g}" for number in
                                                         [-0.3, 0.3, -0.2, 0.2, *random.normal(0, 1e-3, 10)]))
                     for _ in range(2)]
        header = fits.Header(iraf(kind, *functions) | MATRICES["cd"])
        before = header.tostring()
        safe = _storage.safe_wcs_header(header)
        assert header.tostring() == before
        for axis in "12":
            old, new = ([one[key] for key in sorted(one) if key.startswith(f"WAT{axis}")] for one in (header, safe))
            assert all(len(piece) == 68 and piece[-1] != " " for piece in new[:-1])
            words, others = ("".join(piece.ljust(68) for piece in pieces).split() for pieces in (old, new))
            assert len(words) == len(others)
            assert all(one == two or float(one) == float(two) for one, two in zip(words, others, strict=True))
        assert (safe is header) == all(len(str(header[f"WAT{axis}_{number:03d}"])) == 68 for axis in "12"
                                       for number in range(1, 9) if f"WAT{axis}_{number + 1:03d}" in header)
        changed += safe is not header
        # The coefficients that wcslib finds are the ones of the text.
        for axis, function in enumerate(functions, start=1):
            wcs = _storage.wcs_from_header(header)
            assert wcs is not None and f"DQ{axis}.TPD.FWD.0" in wcs.to_header(relax=True)
    assert 50 < changed < 300


def test_words_that_are_no_numbers_move_whole() -> None:
    """A cut after ``lngcor`` or ``projp3=220.``: blanks between the attributes say nothing."""
    good = _storage.wcs_from_header(fits.Header(iraf("zpx") | MATRICES["cd"]))
    assert good is not None
    for blanks in range(1, 60):
        cards = axes("ZPX") | MATRICES["cd"]
        for axis, (name, function) in enumerate((("ra", f"lngcor = {LNGCOR}"), ("dec", f"latcor = {LATCOR}")), start=1):
            text = f"wtype=zpx{' ' * blanks}axtype={name} projp1=1. projp3=220. {function}"
            cards |= {f"WAT{axis}_{n // 68 + 1:03d}": text[n:n + 68] for n in range(0, len(text), 68)}
        wcs = _storage.wcs_from_header(fits.Header(cards))
        assert wcs is not None
        same(wcs.all_pix2world(PLACES, 0), good.all_pix2world(PLACES, 0))


def test_a_damaged_card(tmp_path: Path) -> None:
    """A card without the quote at its end costs the WCS, not the image."""
    path = make(tmp_path / "a.fits", blank("tnx", 1), MATRICES["cd"]).path
    assert path is not None
    content = path.read_bytes()
    at = content.index(b"WAT1_002")
    path.write_bytes(content[:at] + b"WAT1_002= '1.0E-5 2.0E-3".ljust(80) + content[at + 80:])
    image = Fits.from_path(path)
    assert image.ccd().wcs is None and image.data().shape == (100, 120)


# ----- a coefficient of 0 (issue #231): wcslib reads it again for each term after it -----

COEFFICIENTS = ["1.0E-5", "2.0E-3", "1.0E-4", "3.0E-3", "2.0E-5", "1.0E-4"]
ZEROS = {"first": (0,), "middle": (2,), "several": (0, 2, 3), "all but the last": (0, 1, 2, 3, 4)}
KEEP = {"last": (5,), "the last three": (3, 4, 5), "all": (0, 1, 2, 3, 4, 5)}  # wcslib reads these right


def with_zeros(places: tuple[int, ...]) -> str:
    """Return a polynomial with a coefficient of 0 at each of ``places``, written in different ways."""
    zeros = ["0.", "0", "-0.", "0.0E0", ".0", "0.000E+00"]
    numbers = [zeros[n] if n in places else number for n, number in enumerate(COEFFICIENTS)]
    return f'"3. 3. 3. 2. -0.01 0.01 -0.01 0.01 {" ".join(numbers)} "'


def terms(columns: int, rows: int, cross: int) -> list[tuple[int, int]]:
    """Return the powers of x and y in the order of IRAF, without cross terms (0), with all (1) or half of them (2)."""
    return [(i, j) for j in range(rows) for i in range(columns)
            if cross == 1 or cross == 0 and not i * j or cross == 2 and i + j < max(columns, rows)]


def surface(text: str, x: npt.NDArray[np.float64], y: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """Evaluate ``lngcor`` or ``latcor`` as IRAF does (``wf_gseval``), without wcslib."""
    numbers = [float(word) for word in text.strip('" ').split()]
    kind, columns, rows, cross = (int(number) for number in numbers[:4])

    def powers(values: npt.NDArray[np.float64], low: float, high: float, order: int) -> list[Any]:
        if kind == 3:
            return [values ** n for n in range(order)]
        evaluate = {1: np.polynomial.chebyshev.chebval, 2: np.polynomial.legendre.legval}[kind]
        return [evaluate((2 * values - high - low) / (high - low), [0] * n + [1]) for n in range(order)]

    in_x, in_y = powers(x, *numbers[4:6], columns), powers(y, *numbers[6:8], rows)
    places = terms(columns, rows, cross)
    result: npt.NDArray[np.float64] = sum((number * in_x[i] * in_y[j] for number, (i, j)
                                           in zip(numbers[8:], places, strict=True)), np.zeros_like(x))
    return result


def evaluated(kind: str, first: str, second: str, places: npt.NDArray[np.float64] = PLACES) -> npt.NDArray[np.float64]:
    """Return the positions as IRAF finds them (``wf_tnx_fwd``): the polynomial comes after the matrix."""
    x, y = (places[:, axis] + 1 - PLACE[f"CRPIX{axis + 1}"] for axis in (0, 1))
    x, y = x * MATRICES["cd"]["CD1_1"], y * MATRICES["cd"]["CD2_2"]
    x, y = x + surface(first, x, y), y + surface(second, x, y)
    terms_of_zpn = {"PV2_1": 1.0, "PV2_3": 220.0} if kind == "zpx" else {}
    sky = WCS(fits.Header(axes("ZPN" if kind == "zpx" else "TAN") | {"CRPIX1": 0.0, "CRPIX2": 0.0} | terms_of_zpn))
    positions: npt.NDArray[np.float64] = sky.wcs_pix2world(np.column_stack([x, y]), 1)
    return positions


@pytest.mark.parametrize("ends", ENDS)
@pytest.mark.parametrize("zeros", ZEROS | KEEP)
@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_a_coefficient_of_zero(tmp_path: Path, kind: str, zeros: str, ends: tuple[int, ...]) -> None:
    functions = [with_zeros((ZEROS | KEEP)[zeros]) if axis in ends else other
                 for axis, other in ((1, LNGCOR), (2, LATCOR))]
    image = make(tmp_path / "a.fits", iraf(kind, *functions), MATRICES["cd"])
    cards = stored(image.path)
    wanted = evaluated(kind, *functions)
    without = evaluated(kind, *(function if axis not in ends else with_zeros(KEEP["all"])
                                for axis, function in enumerate(functions, start=1)))
    assert zeros == "all" or np.abs(wanted - without).max() > 1e-9  # degrees: the coefficients after it are seen
    same(found(image), wanted)
    sky = celestial_wcs(fits.getheader(image.path))
    assert sky is not None
    same(sky.all_pix2world(PLACES, 0), wanted)

    cropped = image.crop(5, 3, 100, 90, save_to=tmp_path / "out")
    same(found(cropped), evaluated(kind, *functions, PLACES + [5, 3]))
    image.hedit("OBJECT", "M 44")
    same(found(image), wanted)
    assert stored(image.path) == stored(cropped.path) == cards


@pytest.mark.parametrize("change", CHANGES)
@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_a_coefficient_of_zero_and_moved_pixels(tmp_path: Path, kind: str, change: str) -> None:
    functions = with_zeros(ZEROS["first"]), with_zeros(ZEROS["several"])
    image = make(tmp_path / "a.fits", iraf(kind, *functions), MATRICES["cd"])
    plain = make(tmp_path / "plain.fits", axes("TAN"), MATRICES["cd"])
    before = moved(plain, CHANGES[change](plain, tmp_path / "out"))
    result = CHANGES[change](image, tmp_path / "out")
    same(found(result), evaluated(kind, *functions, before))
    assert stored(result.path) == stored(image.path) and not polynomial(fits.getheader(result.path))


@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_a_coefficient_of_zero_and_align(tmp_path: Path, kind: str) -> None:
    """The result has the whole polynomial of the reference: in the cards of IRAF, or as astropy writes it."""
    functions = with_zeros(ZEROS["first"]), with_zeros(ZEROS["several"])
    image = make(tmp_path / "a.fits", iraf(kind, *functions), MATRICES["cd"])
    other = make(tmp_path / "b.fits", iraf(kind), MATRICES["cd"])
    reference = make(tmp_path / "reference.fits", iraf(kind, *functions), MATRICES["cd"], {"CRPIX1": 62.0})
    aligned = FitsArray([reference, image, other]).align(0, method="wcs", save_to=tmp_path / "out")
    for result in aligned:
        same(found(result), evaluated(kind, *functions, PLACES - [2, 0]))
    assert stored(aligned[1].path) == stored(image.path)
    assert not stored(aligned[2].path) and polynomial(fits.getheader(aligned[2].path))


def numbered(function: int, orders: tuple[int, int], cross: int, zero: int | None = None) -> str:
    """Return a polynomial with another coefficient for each term, and 0 for the one at the place ``zero``."""
    numbers = [f"{(-1) ** n * (n + 2)}.5E-4" if n != zero else "0." for n in range(len(terms(*orders, cross)))]
    return f'"{function}. {orders[0]}. {orders[1]}. {cross}. 0. 0.01 -0.01 0. {" ".join(numbers)} "'


@pytest.mark.parametrize("orders", [((3, 3), (3, 3)), ((2, 4), (4, 2)), ((4, 2), (3, 3)), ((3, 3), (2, 5))])
@pytest.mark.parametrize("cross", [0, 1, 2])
@pytest.mark.parametrize("function", [1, 2, 3])
def test_a_zero_at_each_place(function: int, cross: int, orders: tuple[tuple[int, int], tuple[int, int]]) -> None:
    """For the polynomials of IRAF (Chebyshev, Legendre, powers), with each kind of cross terms."""
    first, second = (numbered(function, each, cross) for each in orders)
    for place in range(max(len(terms(*each, cross)) for each in orders)):
        zero_first, zero_second = (numbered(function, each, cross, place) for each in orders)
        for functions in ((zero_first, second), (first, zero_second), (zero_first, zero_second)):
            header = fits.Header(iraf("tnx", *functions) | MATRICES["cd"])
            before = header.tostring()
            wcs = _storage.wcs_from_header(header)
            assert wcs is not None and header.tostring() == before
            same(wcs.all_pix2world(PLACES, 0), evaluated("tnx", *functions))


def test_only_coefficients_of_zero_change() -> None:
    """The control numbers and the limits stay, also when they are 0, and so do zeros at the end."""
    def words(header: fits.Header, axis: int) -> list[str]:
        return "".join(str(header[key]).ljust(68) for key in sorted(header) if key.startswith(f"WAT{axis}")).split()

    text = '"3. 3. 3. 0. 0. 0.01 -0.01 0. 0. 0.50 -0.0E+00 0.00 0. "'
    header = fits.Header(iraf("zpx", text, LATCOR) | MATRICES["cd"])
    old, new = (words(one, 1) for one in (header, _storage.safe_wcs_header(header)))
    changed = {n - old.index('"3.'): number for n, number in enumerate(new) if float_or(number) != float_or(old[n])}
    assert changed == {8: "1e-99"} and len(old) == len(new)
    assert words(header, 2) == words(_storage.safe_wcs_header(header), 2)


def float_or(word: str) -> float | str:
    try:
        return float(word)
    except ValueError:
        return word


def test_zeros_at_the_end_are_no_terms() -> None:
    """wcslib takes terms up to degree 9: a last coefficient of 0, of degree 10, must not cost the WCS."""
    numbers = ["0.", *(f"{n}.5E-5" for n in range(1, 35)), "0."]
    text = f'"3. 6. 6. 1. -0.01 0.01 -0.01 0.01 {" ".join(numbers)} "'
    wcs = _storage.wcs_from_header(fits.Header(iraf("tnx", text, text) | MATRICES["cd"]))
    assert wcs is not None
    same(wcs.all_pix2world(PLACES, 0), evaluated("tnx", text, text))


# ----- half cross terms (issue #232): wcslib takes the higher order of the second axis for the first one, too -----

HIGHER = {"on the first": ((4, 2), (3, 3)), "on the second": ((3, 3), (2, 5)),
          "on the first, in y": ((2, 5), (2, 2)), "on the second, in x": ((2, 3), (5, 1))}
READ_WITH_MYRAF = """
import sys
from astropy.io import fits
from myraflib import _storage
header = fits.getheader(sys.argv[1])
for _ in range(50):
    _storage.wcs_from_header(header)
"""


@pytest.mark.parametrize("higher", HIGHER)
@pytest.mark.parametrize("cross", [0, 1, 2])
@pytest.mark.parametrize("function", [1, 2, 3])
@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_half_cross_terms_and_other_orders(tmp_path: Path, kind: str, function: int, cross: int, higher: str) -> None:
    """For the polynomials of IRAF (Chebyshev, Legendre, powers), and each kind of cross terms on the second axis."""
    first, second = HIGHER[higher]
    functions = numbered(function, first, 2), numbered(function, second, cross)
    image = make(tmp_path / "a.fits", iraf(kind, *functions), MATRICES["cd"])
    cards = stored(image.path)
    wanted = evaluated(kind, *functions)
    same(found(image), wanted)
    sky = celestial_wcs(fits.getheader(image.path))
    assert sky is not None
    same(sky.all_pix2world(PLACES, 0), wanted)

    cropped = image.crop(5, 3, 100, 90, save_to=tmp_path / "out")
    same(found(cropped), evaluated(kind, *functions, PLACES + [5, 3]))
    image.hedit("OBJECT", "M 44")
    same(found(image), wanted)
    assert stored(image.path) == stored(cropped.path) == cards


@pytest.mark.parametrize("change", CHANGES)
@pytest.mark.parametrize("higher", ["on the first", "on the second"])
@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_half_cross_terms_and_moved_pixels(tmp_path: Path, kind: str, higher: str, change: str) -> None:
    functions = [numbered(3, orders, 2) for orders in HIGHER[higher]]
    image = make(tmp_path / "a.fits", iraf(kind, *functions), MATRICES["cd"])
    plain = make(tmp_path / "plain.fits", axes("TAN"), MATRICES["cd"])
    before = moved(plain, CHANGES[change](plain, tmp_path / "out"))
    result = CHANGES[change](image, tmp_path / "out")
    same(found(result), evaluated(kind, *functions, before))
    assert stored(result.path) == stored(image.path) and not polynomial(fits.getheader(result.path))


@pytest.mark.parametrize("higher", ["on the first", "on the second"])
@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_half_cross_terms_and_align(tmp_path: Path, kind: str, higher: str) -> None:
    """The result has the polynomial of the reference: in the cards of IRAF, or as astropy writes it."""
    functions = [numbered(3, orders, 2) for orders in HIGHER[higher]]
    image = make(tmp_path / "a.fits", iraf(kind, *functions), MATRICES["cd"])
    other = make(tmp_path / "b.fits", iraf(kind), MATRICES["cd"])
    reference = make(tmp_path / "reference.fits", iraf(kind, *functions), MATRICES["cd"], {"CRPIX1": 62.0})
    aligned = FitsArray([reference, image, other]).align(0, method="wcs", save_to=tmp_path / "out")
    for result in aligned:
        same(found(result), evaluated(kind, *functions, PLACES - [2, 0]))
    assert stored(aligned[1].path) == stored(image.path)
    assert not stored(aligned[2].path) and polynomial(fits.getheader(aligned[2].path))


@pytest.mark.parametrize("cross", [0, 1, 2])
@pytest.mark.parametrize("function", [1, 2, 3])
def test_half_cross_terms_of_many_orders(function: int, cross: int) -> None:
    """A polynomial is written anew only for wcslib, and only when the higher orders of the axes differ."""
    orders = [(1, 1), (1, 3), (2, 2), (3, 2), (2, 4), (4, 4), (5, 2)]
    for first in orders:
        for second in orders:
            functions = numbered(function, first, 2), numbered(function, second, cross)
            header = fits.Header(iraf("tnx", *functions) | MATRICES["cd"])
            before = header.tostring()
            wcs = _storage.wcs_from_header(header)
            assert wcs is not None, (first, second)
            same(wcs.all_pix2world(PLACES, 0), evaluated("tnx", *functions))
            assert header.tostring() == before
            texts = {"1": f"lngcor = {functions[0]}", "2": f"latcor = {functions[1]}"}
            assert (_storage._with_equal_orders(texts) == texts) == (max(first) == max(second))


@pytest.mark.parametrize("kind", ["tnx", "zpx"])
def test_half_cross_terms_and_a_full_card(tmp_path: Path, kind: str) -> None:
    """Nothing stops wcslib after a last card with 68 characters: it looked for more terms and corrupted the memory."""
    first, second = numbered(3, (2, 5), 2), numbered(3, (6, 7), 2)
    longer = [iraf(kind, first.replace('"3.', '"3.' + "0" * zeros, 1), second) for zeros in range(4 * 68)]
    full = [cards for cards in longer if not any(cards[key].endswith(" ") for key in cards if key.startswith("WAT1"))
            and len(cards[max(key for key in cards if key.startswith("WAT1"))]) == 68]
    image = make(tmp_path / "a.fits", full[0], MATRICES["cd"])
    done = subprocess.run([sys.executable, "-c", READ_WITH_MYRAF, str(image.path)], capture_output=True, text=True,
                          env=os.environ | {"HOME": str(tmp_path), "USERPROFILE": str(tmp_path)})
    assert done.returncode == 0, f"Python crashed or failed ({done.returncode}): {done.stderr}"
    same(found(image), evaluated(kind, first, second))


@pytest.mark.parametrize("cross", [0, 1])
def test_other_cross_terms_stay_as_they_are(cross: int) -> None:
    """wcslib reads the first axis right when its cross terms are not half ones, whatever the orders are."""
    for second in (0, 1, 2):
        functions = numbered(3, (4, 2), cross), numbered(3, (3, 3), second)
        header = fits.Header(iraf("tnx", *functions) | MATRICES["cd"])
        texts = {"1": f"lngcor = {functions[0]}", "2": f"latcor = {functions[1]}"}
        assert _storage._with_equal_orders(texts) == texts
        wcs = _storage.wcs_from_header(header)
        assert wcs is not None
        same(wcs.all_pix2world(PLACES, 0), evaluated("tnx", *functions))


def test_the_terms_that_are_added() -> None:
    """The order in y gets higher, and the terms keep their coefficients: x runs first, up to i + j < 4 here."""
    higher = f"latcor = {numbered(3, (4, 2), 2)}"
    texts = _storage._with_equal_orders({"1": f"wtype=tnx axtype=ra lngcor = {LNGCOR}", "2": higher})
    assert texts["2"] == higher
    assert texts["1"] == ('wtype=tnx axtype=ra lngcor = "3. 3. 4. 2. -0.01 0.01 -0.01 0.01 '
                          '1.0E-5 2.0E-3 1.0E-4 3.0E-3 2.0E-5 0. 1.0E-4 0. 0. "')


@pytest.mark.parametrize("orders", [((10, 2), (3, 3), 2), ((2, 3), (1, 10), 0), ((8, 3), (5, 5), 1)])
def test_added_terms_and_the_highest_degree(orders: tuple[tuple[int, int], tuple[int, int], int]) -> None:
    """wcslib takes terms up to degree 9: the added ones must not cost the WCS."""
    first, second, cross = orders
    functions = numbered(3, first, 2), numbered(3, second, cross)
    wcs = _storage.wcs_from_header(fits.Header(iraf("tnx", *functions) | MATRICES["cd"]))
    assert wcs is not None
    same(wcs.all_pix2world(PLACES, 0), evaluated("tnx", *functions))


@pytest.mark.parametrize("damaged", [
    '"3. 4. 2. 2. -0.01 0.01 -0.01 0.01 2.5E-4 -3.5E-4 "', '"3. 4. "', '""', '"3. four 2. 2. 0. 1. 0. 1. 1.0E-5 "',
    '"3. 1.0E9 1.0E9 2. 0. 1. 0. 1. 1.0E-5 "', '"3. inf 2. 2. 0. 1. 0. 1. 1.0E-5 "', '"3. nan 2. 2. 0. 1. 0. 1. 1. "'])
def test_a_polynomial_that_is_not_whole_stays(damaged: str) -> None:
    for functions in ((damaged, LATCOR), (LNGCOR, damaged)):
        texts = {"1": f"lngcor = {functions[0]}", "2": f"latcor = {functions[1]}"}
        assert _storage._with_equal_orders(texts) == texts
