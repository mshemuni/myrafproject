"""Geometry: crop, bin, shift, rotate, and the WCS carried through them."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import pytest
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.nddata import CCDData, StdDevUncertainty
from astropy.wcs import WCS, DistortionLookupTable
from scipy import ndimage

from myraflib import _geometry
from myraflib.errors import MatchError, MYRafError, NotSolvedError
from myraflib.fits import Fits


def copy(image: Fits) -> Fits:
    """Return an in-memory copy, so an in-place operation leaves ``image`` as it was."""
    return Fits(ccd=image.ccd())


Array = npt.NDArray[np.float64]
Forward = Callable[[Array, Array], tuple[Array, Array]]


def _sip_header(width: int = 60, height: int = 40) -> fits.Header:
    header = fits.Header()
    header["CTYPE1"], header["CTYPE2"] = "RA---TAN-SIP", "DEC--TAN-SIP"
    header["CRPIX1"], header["CRPIX2"] = 25.5, 18.0
    header["CRVAL1"], header["CRVAL2"] = 150.0, 2.0
    header["CD1_1"], header["CD1_2"], header["CD2_1"], header["CD2_2"] = -2.8e-4, 1.1e-5, 9.0e-6, 2.8e-4
    header["A_ORDER"] = header["B_ORDER"] = 3
    header["A_2_0"], header["A_1_1"], header["A_0_2"], header["A_3_0"] = 2e-5, -1e-5, 3e-6, 1e-8
    header["B_2_0"], header["B_1_1"], header["B_0_2"], header["B_0_3"] = -4e-6, 2e-5, 1e-5, -2e-8
    header["AP_ORDER"] = header["BP_ORDER"] = 3
    header["AP_2_0"], header["AP_0_2"], header["AP_1_2"] = -2e-5, -3e-6, 4e-9
    header["BP_1_1"], header["BP_0_2"], header["BP_2_1"] = -2e-5, -1e-5, 3e-9
    return header


@pytest.fixture
def sip_image() -> Fits:
    data = np.random.default_rng(1).integers(0, 1000, size=(40, 60)).astype(np.uint16)
    return Fits.from_data_header(data, _sip_header())


def _grid(shape: tuple[int, ...]) -> tuple[Array, Array]:
    """Corners, centre and points in between (0-based x, y)."""
    height, width = shape
    xs = np.linspace(0, width - 1, 7)
    ys = np.linspace(0, height - 1, 5)
    x, y = np.meshgrid(xs, ys)
    return x.ravel(), y.ravel()


def _assert_same_sky(before: Fits, after: Fits, forward: Forward) -> None:
    """Every grid position must have the same RA/Dec, with the old and new WCS."""
    old, new = WCS(before.pure_header()), WCS(after.pure_header())
    x, y = _grid(before.data().shape)
    x2, y2 = forward(x, y)
    sky_old = np.array(old.pixel_to_world_values(x, y))
    sky_new = np.array(new.pixel_to_world_values(x2, y2))
    assert np.allclose(sky_old, sky_new, rtol=0, atol=1e-11)
    # The inverse polynomials (AP, BP; used by wcs_world2pix) must move with the pixels too.
    if old.sip is not None and old.sip.ap is not None:
        old_x, old_y = old.wcs_world2pix(*sky_old, 0)
        new_x, new_y = new.wcs_world2pix(*sky_old, 0)
        moved_x, moved_y = forward(old_x, old_y)
        assert np.allclose([new_x, new_y], [moved_x, moved_y], rtol=0, atol=1e-8)


def _rotation_forward(shape: tuple[int, ...], angle: float) -> Forward:
    height, width = shape
    centre = np.array([(width - 1) / 2, (height - 1) / 2])
    matrix = _geometry.rotation_matrix(angle)

    def forward(x: Array, y: Array) -> tuple[Array, Array]:
        moved = matrix @ (np.array([x, y]) - centre[:, None]) + centre[:, None]
        return moved[0], moved[1]

    return forward


# ----- WCS through every transform ----------------------------------------------


@pytest.mark.parametrize("image_name", ["sample", "sip_image"])
def test_wcs_crop(image_name: str, request: pytest.FixtureRequest) -> None:
    image: Fits = request.getfixturevalue(image_name)
    _assert_same_sky(image, copy(image).crop(7, 4, 30, 20), lambda x, y: (x - 7, y - 4))


@pytest.mark.parametrize("image_name", ["sample", "sip_image"])
@pytest.mark.parametrize("factor", [2, 3, (2, 5)])
def test_wcs_bin(image_name: str, factor: int | tuple[int, int], request: pytest.FixtureRequest) -> None:
    image: Fits = request.getfixturevalue(image_name)
    fx, fy = (factor, factor) if isinstance(factor, int) else factor
    _assert_same_sky(image, copy(image).bin(factor), lambda x, y: ((x - (fx - 1) / 2) / fx, (y - (fy - 1) / 2) / fy))


@pytest.mark.parametrize("kind", [np.int64, np.int16, np.uint8])
def test_numbers_of_numpy_are_like_pythons(sample: Fits, kind: type[np.generic]) -> None:
    """Numbers from arrays and tables are numpy's; uint8 holds no negative ones, and its sine has three digits."""
    pairs: list[tuple[Callable[[Fits], Fits], Callable[[Fits], Fits]]] = [
        (lambda image: image.bin(kind(2)), lambda image: image.bin(2)),
        (lambda image: image.bin((kind(2), kind(4))), lambda image: image.bin((2, 4))),
        (lambda image: image.bin(np.array([2, 4], kind)), lambda image: image.bin((2, 4))),
        (lambda image: image.rotate(kind(30)), lambda image: image.rotate(30)),
        (lambda image: image.rotate(kind(90)), lambda image: image.rotate(90))]
    for numpys, pythons in pairs:
        one, other = numpys(copy(sample)), pythons(copy(sample))
        np.testing.assert_array_equal(one.data(), other.data())
        assert one.history()[-1].partition(" # ")[0] == other.history()[-1].partition(" # ")[0]


@pytest.mark.parametrize("factor", [2.0, np.float32(2), True, "2", None, (2, 2.5)])
def test_bin_refuses_what_is_no_whole_number(small: Fits, factor: object) -> None:
    with pytest.raises(TypeError, match="factor=.* must be a whole number"):
        small.bin(factor)  # type: ignore[arg-type]
    for factors in ((), (1, 2, 3)):
        with pytest.raises(ValueError, match=f"factor has {len(factors)} items, expected 2"):
            small.bin(factors)  # type: ignore[arg-type]


@pytest.mark.parametrize("image_name", ["sample", "sip_image"])
@pytest.mark.parametrize(("dx", "dy"), [(3, -2), (2.25, -7.5)])
def test_wcs_shift(image_name: str, dx: float, dy: float, request: pytest.FixtureRequest) -> None:
    image: Fits = request.getfixturevalue(image_name)
    _assert_same_sky(image, copy(image).shift(dx, dy), lambda x, y: (x + dx, y + dy))


@pytest.mark.parametrize("image_name", ["sample", "sip_image"])
@pytest.mark.parametrize("angle", [90, 180, -90, 30, 123.4])
def test_wcs_rotate(image_name: str, angle: float, request: pytest.FixtureRequest) -> None:
    image: Fits = request.getfixturevalue(image_name)
    _assert_same_sky(image, copy(image).rotate(angle), _rotation_forward(image.data().shape, angle))


def test_wcs_chain_and_save(tmp_path: pytest.TempPathFactory, sip_image: Fits) -> None:
    result = copy(sip_image).rotate(17).bin(2).crop(1, 2, 20, 15).save(
        tmp_path / "chain.fits")  # type: ignore[operator]
    rotate = _rotation_forward(sip_image.data().shape, 17)

    def forward(x: Array, y: Array) -> tuple[Array, Array]:
        rx, ry = rotate(x, y)
        return (rx - 0.5) / 2 - 1, (ry - 0.5) / 2 - 2

    _assert_same_sky(sip_image, result, forward)
    assert "A_2_0" in result.pure_header() and "AP_2_0" in result.pure_header()


def _assert_same_sky_with_tables(before: Fits, after: Fits, forward: Forward) -> None:
    """Like ``_assert_same_sky``, through the WCS objects (headers alone cannot hold lookup tables)."""
    old, new = before.ccd().wcs, after.ccd().wcs
    assert new.cpdis1 is not None and new.cpdis2 is not None and new.det2im1 is not None
    x, y = _grid(before.data().shape)
    x2, y2 = forward(x, y)
    assert np.allclose(old.all_pix2world(x, y, 0), new.all_pix2world(x2, y2, 0), rtol=0, atol=1e-11)


@pytest.mark.parametrize(("operation", "forward"), [
    (lambda image: copy(image).crop(5, 7, 45, 30), lambda x, y: (x - 5, y - 7)),
    (lambda image: copy(image).shift(3.5, -2.25), lambda x, y: (x + 3.5, y - 2.25)),
    (lambda image: copy(image).bin(2), lambda x, y: ((x - 0.5) / 2, (y - 0.5) / 2)),
    (lambda image: copy(image).bin(3).crop(1, 2, 15, 10), lambda x, y: ((x - 1) / 3 - 1, (y - 1) / 3 - 2)),
])
def test_lookup_tables_move_with_crop_shift_and_bin(lookup_file: Path, operation: Callable[[Fits], Fits],
                                                    forward: Forward) -> None:
    image = Fits.from_path(lookup_file)
    _assert_same_sky_with_tables(image, operation(image), forward)


def test_lookup_tables_refuse_rotation(lookup_file: Path) -> None:
    image = Fits.from_path(lookup_file)
    for angle in (10, 180):
        with pytest.raises(MYRafError, match="not with rotation"):
            copy(image).rotate(angle)
    with pytest.raises(MYRafError, match="not with rotation"):
        copy(image).rotate(10, match_iraf=True)
    assert copy(image).rotate(0).ccd().wcs.cpdis1 is not None


def test_same_celestial_compares_lookup_tables(lookup_wcs: WCS) -> None:
    wcs = lookup_wcs
    other = wcs.deepcopy()
    assert _geometry._same_celestial(wcs, other)
    other.cpdis1 = DistortionLookupTable(np.zeros((3, 3), np.float32), (1.0, 1.0), (1.0, 1.0), (1.0, 1.0))
    assert not _geometry._same_celestial(wcs, other)
    other.cpdis1 = None
    assert not _geometry._same_celestial(wcs, other)


def test_image_without_wcs() -> None:
    image = Fits.from_data_header(np.arange(16.0).reshape(4, 4))
    assert copy(image).rotate(90).ccd().wcs is None
    assert copy(image).bin(2).ccd().wcs is None


# ----- crop ---------------------------------------------------------------------


def test_crop_copies_pixels_exactly(small: Fits) -> None:
    out = copy(small).crop(2, 3, 4, 5)
    assert out.data().dtype == small.data().dtype
    assert np.array_equal(out.data(), small.data()[3:8, 2:6])
    assert out.history()[0].startswith("crop(x=2, y=3, width=4, height=5)")


@pytest.mark.parametrize("box", [(-1, 0, 3, 3), (0, 0, 11, 3), (8, 8, 3, 3), (0, 0, 0, 3)])
def test_crop_outside(small: Fits, box: tuple[int, int, int, int]) -> None:
    with pytest.raises(ValueError):
        copy(small).crop(*box)


# ----- bin ----------------------------------------------------------------------


def test_bin_average_and_sum_with_partial_blocks() -> None:
    data = np.arange(15, dtype=np.uint8).reshape(3, 5)
    image = Fits.from_data_header(data)
    average = copy(image).bin(2).data()
    assert average.shape == (2, 3) and average.dtype == np.float32
    assert average[0, 0] == pytest.approx((0 + 1 + 5 + 6) / 4)
    assert average[0, 2] == pytest.approx((4 + 9) / 2)
    assert average[1, 2] == pytest.approx(14)
    total = copy(image).bin((2, 3), method="sum").data()
    assert total.shape == (1, 3)
    assert total[0, 0] == data[:, :2].sum()


def test_bin_errors(small: Fits) -> None:
    with pytest.raises(ValueError):
        copy(small).bin(0)
    with pytest.raises(ValueError):
        copy(small).bin(2, method="median")


def test_bin_mask_and_uncertainty() -> None:
    mask = np.zeros((2, 4), bool)
    mask[0, 0] = True
    ccd = CCDData(np.ones((2, 4)), unit="adu", mask=mask, uncertainty=StdDevUncertainty(np.full((2, 4), 2.0)))
    average = _geometry.bin_image(ccd, 2, 2, "average")
    assert average.mask.tolist() == [[True, False]]
    assert np.allclose(average.uncertainty.array, 2.0 * 2 / 4)
    assert np.allclose(_geometry.bin_image(ccd, 2, 2, "sum").uncertainty.array, 4.0)


# ----- shift --------------------------------------------------------------------


def test_integer_shift_is_exact(small: Fits) -> None:
    out = copy(small).shift(2, -1)
    data = small.data()
    assert out.data().dtype == data.dtype
    assert np.array_equal(out.data()[0:9, 2:], data[1:10, :8])
    assert np.array_equal(out.data()[:, 0], out.data()[:, 2])  # nearest boundary repeats the edge


@pytest.mark.parametrize(
    ("boundary", "expected_left"),
    [("nearest", [0, 0]), ("reflect", [2, 1]), ("wrap", [8, 9]), ("constant", [-5, -5])],
)
def test_integer_shift_boundaries(boundary: str, expected_left: list[int]) -> None:
    image = Fits.from_data_header(np.arange(10, dtype=np.int16).reshape(1, 10))
    out = copy(image).shift(2, 0, boundary=boundary, constant=-5)
    assert out.data()[0, :2].tolist() == expected_left
    assert out.data()[0, 2:].tolist() == list(range(8))


def test_constant_boundary_changes_type_when_needed() -> None:
    image = Fits.from_data_header(np.arange(4, dtype=np.uint8).reshape(1, 4))
    assert copy(image).shift(1, 0, boundary="constant", constant=np.nan).data().dtype == np.float32
    assert copy(image).shift(1, 0, boundary="constant", constant=0.5).data()[0, 0] == 0.5
    for constant in (7, 7.0, np.float32(7), 255):
        shifted = copy(image).shift(1, 0, boundary="constant", constant=constant).data()
        assert shifted.dtype == np.uint8 and shifted.tolist() == [[constant, 0, 1, 2]]


@pytest.mark.parametrize(("pixels", "constant", "expected"), [
    (np.uint8, 300, np.int16), (np.uint8, -1, np.int16), (np.uint8, 40000, np.uint16), (np.uint8, 70000, np.int32),
    (np.int16, 32768, np.int32), (np.int16, -32769, np.int32), (np.uint16, 65536, np.int32), (np.uint16, -1, np.int32),
    (np.int32, 2 ** 31, np.int64), (np.int64, 2 ** 63, np.float32), (np.int16, 1e30, np.float32)])
def test_a_constant_that_does_not_fit_gets_a_type_for_both(pixels: type[np.generic], constant: float,
                                                           expected: type[np.generic]) -> None:
    """It stopped with an OverflowError, but only where whole pixels were copied."""
    data = np.arange(1, 33, dtype=pixels).reshape(4, 8)
    image = Fits.from_data_header(data)
    for match_iraf in (False, True):
        shifted = copy(image).shift(2, 0, boundary="constant", constant=constant, match_iraf=match_iraf).data()
        assert shifted.dtype == expected
        assert np.array_equal(shifted[:, 2:], data[:, :-2]) and np.all(shifted[:, :2] == expected(constant))
    turned = copy(image).rotate(90, boundary="constant", constant=constant).data()
    assert turned.dtype == expected and np.all(turned[:, [0, 1, 6, 7]] == expected(constant))
    assert np.array_equal(turned[:, 2:6], np.rot90(data[:, 2:6], -1))


def test_whole_pixels_are_copied_exactly_beside_a_constant() -> None:
    """The constant of the command line and the window is 0.0: it made float32 of every image."""
    data = np.full((2, 4), 2 ** 24 + 1, np.int32)  # one more than what float32 holds exactly
    shifted = Fits.from_data_header(data).shift(1, 0, boundary="constant").data()
    assert shifted.dtype == np.int32 and shifted.tolist() == [[0, *data[0, 1:]]] * 2


def test_reflect_on_single_pixel_axis() -> None:
    image = Fits.from_data_header(np.array([[5]], dtype=np.int16))
    assert copy(image).shift(0, 1, boundary="reflect").data()[0, 0] == 5


@pytest.mark.parametrize(("interpolant", "order"), [("nearest", 0), ("linear", 1), ("spline3", 3)])
def test_fractional_shift_matches_scipy(sample: Fits, interpolant: str, order: int) -> None:
    out = copy(sample).shift(1.25, -0.5, interpolant=interpolant)
    expected = ndimage.shift(sample.data().astype(np.float64), (-0.5, 1.25), order=order, mode="nearest")
    assert out.data().dtype == np.float32
    assert np.allclose(out.data()[5:-5, 5:-5], expected[5:-5, 5:-5], rtol=1e-6)


def test_shift_history(small: Fits) -> None:
    entry = copy(small).shift(1.5, 0, boundary="wrap").history()[0]
    assert entry.startswith(
        "shift(x_shift=1.5, y_shift=0, interpolant='linear', boundary='wrap', constant=0.0, match_iraf=False)"
    )


def test_resampling_options_are_checked(small: Fits) -> None:
    with pytest.raises(ValueError, match="no fast equivalent"):
        copy(small).shift(0.5, 0, interpolant="poly5")
    with pytest.raises(ValueError):
        copy(small).shift(0.5, 0, interpolant="cubic")
    with pytest.raises(ValueError):
        copy(small).rotate(10, boundary="edge")
    with pytest.raises(ValueError, match="no fast equivalent"):
        copy(small).rotate(10, interpolant="poly5")


def test_shift_mask_and_uncertainty() -> None:
    mask = np.zeros((3, 3), bool)
    mask[1, 1] = True
    ccd = CCDData(np.ones((3, 3)), unit="adu", mask=mask, uncertainty=StdDevUncertainty(np.full((3, 3), 0.5)))
    whole = _geometry.shift(ccd, 1, 0, boundary="constant")
    assert whole.mask[1, 2] and not whole.mask[1, 1]
    assert whole.uncertainty.array[1, 0] == 0.0 and whole.uncertainty.array[1, 2] == 0.5
    part = _geometry.shift(ccd, 0.5, 0)
    assert np.allclose(part.uncertainty.array, 0.5)
    assert part.mask.dtype == bool


# ----- what an image does not cover --------------------------------------------------


@pytest.mark.parametrize("match_iraf", [False, True])
@pytest.mark.parametrize("boundary", ["nearest", "constant", "reflect"])
@pytest.mark.parametrize("shift", [(2, -1), (1.7, -1.3)])
def test_what_an_image_does_not_cover_is_masked(small: Fits, shift: tuple[float, float], boundary: Any,
                                                match_iraf: bool) -> None:
    """combine took the copies of the last pixel in the border for real (#227)."""
    out = copy(small).shift(*shift, boundary=boundary, constant=5, match_iraf=match_iraf)
    border = np.zeros(small.data().shape, bool)
    border[:, :2] = border[-1:, :] = True
    if boundary == "constant" and shift[1] == -1.3:
        border[-2, :] = True  # 0.3 pixels from the last one, and 30 % of its value are the constant
    assert np.array_equal(out.ccd().mask, border)
    assert copy(small).shift(*shift, boundary="wrap", match_iraf=match_iraf).ccd().mask is None


@pytest.mark.parametrize("match_iraf", [False, True])
def test_a_drift_below_half_a_pixel_needs_no_mask(small: Fits, match_iraf: bool) -> None:
    moved = copy(small).shift(0.45, -0.5, match_iraf=match_iraf)
    assert moved.ccd().mask is None  # a file with a mask is a quarter larger
    filled = copy(small).shift(0.3, 0, boundary="constant", match_iraf=match_iraf)
    assert filled.ccd().mask[:, 0].all() and not filled.ccd().mask[:, 1:].any()


@pytest.mark.parametrize("match_iraf", [False, True])
@pytest.mark.parametrize("angle", [90, 180, -90, 360])
def test_a_quarter_turn_of_a_square_covers_all(angle: int, match_iraf: bool) -> None:
    square = Fits.from_data_header(np.arange(900.0).reshape(30, 30))
    assert square.rotate(angle, boundary="constant", match_iraf=match_iraf).ccd().mask is None


@pytest.mark.parametrize("match_iraf", [False, True])
def test_the_corners_of_a_turned_image_are_masked(match_iraf: bool) -> None:
    mask = Fits.from_data_header(np.ones((41, 41))).rotate(45, match_iraf=match_iraf).ccd().mask
    rows, cols = np.indices(mask.shape) - 20
    beyond = (np.abs(rows) + np.abs(cols)) / np.sqrt(2) - 20.5  # of the edges, which are diagonals now
    assert mask[beyond > 0.01].all() and not mask[beyond < -0.01].any()


@pytest.mark.parametrize("match_iraf", [False, True])
@pytest.mark.parametrize("method", ["stars", "wcs"])
def test_align_masks_what_the_image_does_not_cover(sample: Fits, method: Any, match_iraf: bool) -> None:
    moved = copy(sample).crop(50, 0, sample.data().shape[1] - 50, 700)  # without the first columns and the last rows
    mask = copy(moved).align(sample, method, match_iraf=match_iraf).ccd().mask
    expected = np.ones(sample.data().shape, bool)
    expected[:700, 50:] = False
    assert mask.shape == expected.shape and np.count_nonzero(mask != expected) <= 0.002 * expected.size
    assert copy(sample).align(moved, method, match_iraf=match_iraf).ccd().mask is None


@pytest.mark.parametrize("match_iraf", [False, True])
@pytest.mark.parametrize("interpolant", ["linear", "spline3"])
def test_a_constant_that_is_no_number_stays_in_the_border(small: Fits, interpolant: Any, match_iraf: bool) -> None:
    """It went into the line at the other side, and with spline3 into every pixel."""
    out = copy(small).shift(2.3, 0, interpolant, boundary="constant", constant=np.nan, match_iraf=match_iraf)
    assert out.data().dtype == np.float32
    assert np.array_equal(np.isnan(out.data()), out.ccd().mask) and out.ccd().mask.sum() == 2 * len(out.data())
    whole = copy(small).shift(2, 0, boundary="constant", constant=np.nan, match_iraf=match_iraf).data()
    assert whole.dtype == np.float32 and np.isnan(whole[:, :2]).all()
    assert np.array_equal(whole[:, 2:], small.data()[:, :-2])


def test_a_mask_moves_with_the_image_and_the_border_joins_it() -> None:
    mask = np.zeros((6, 6), bool)
    mask[2, 2] = mask[0, 0] = True
    ccd = CCDData(np.ones((6, 6)), unit="adu", mask=mask)
    moved = _geometry.shift(ccd, 1, 0).mask
    assert moved[2, 3] and moved[0, 1] and moved[:, 0].all() and moved.sum() == 2 + 6
    round_about = _geometry.shift(ccd, -1, 0, boundary="wrap").mask
    assert round_about[2, 1] and round_about[0, 5] and round_about.sum() == 2


# ----- rotate -------------------------------------------------------------------


def test_rotate_counter_clockwise() -> None:
    data = np.zeros((5, 5), np.int32)
    data[2, 4] = 1  # right of centre (x=4, y=2)
    out = Fits.from_data_header(data).rotate(90)
    assert out.data().dtype == np.int32  # 90° on a square image copies pixels
    assert out.data()[4, 2] == 1  # now above the centre (y up)
    assert np.array_equal(Fits.from_data_header(data).rotate(360).data(), data)


def test_rotate_180_is_flip(small: Fits) -> None:
    assert np.array_equal(copy(small).rotate(180).data(), small.data()[::-1, ::-1])


def test_rotate_keeps_size_and_interpolates(sample: Fits) -> None:
    out = copy(sample).rotate(30)
    assert out.data().shape == sample.data().shape
    assert out.data().dtype == np.float32
    assert out.history()[0].startswith("rotate(angle=30, interpolant='linear'")


def test_rotation_matrix_exact_quarters() -> None:
    assert _geometry.rotation_matrix(90).tolist() == [[0, -1], [1, 0]]
    assert _geometry.rotation_matrix(-90).tolist() == [[0, 1], [-1, 0]]
    assert _geometry.rotation_matrix(540).tolist() == [[-1, 0], [0, -1]]


def test_original_unchanged(small: Fits) -> None:
    before = small.data().copy()
    copy(small).rotate(45).shift(1.5, 2).bin(2).crop(0, 0, 2, 2)
    assert np.array_equal(small.data(), before)
    assert small.history() == []


# ----- align --------------------------------------------------------------------


def test_star_transform_recovers_rotation_and_shift(sample: Fits) -> None:
    angle, shift = 7.0, np.array([4.5, -3.25])
    moved = copy(sample).rotate(angle).shift(*shift)
    matrix, offset = _geometry.star_transform(moved.ccd(), sample.ccd())
    height, width = sample.data().shape
    centre = np.array([(width - 1) / 2, (height - 1) / 2])
    back = _geometry.rotation_matrix(angle).T
    assert np.allclose(matrix, back, atol=5e-4)  # rotation within ~0.03°, scale within 5e-4
    assert np.allclose(offset, centre - back @ (shift + centre), atol=0.1)


def test_align_by_stars(sample: Fits) -> None:
    moved = copy(sample).rotate(7).shift(4.5, -3.25)
    out = copy(moved).align(sample)
    assert out.data().shape == sample.data().shape and out.data().dtype == np.float32
    assert out.pure_header()["CRPIX1"] == sample.pure_header()["CRPIX1"]  # the reference's WCS
    # Star positions agree with the reference to a fraction of a pixel.
    matrix, offset = _geometry.star_transform(out.ccd(), sample.ccd())
    assert np.allclose(matrix, np.eye(2), atol=5e-4) and np.allclose(offset, 0, atol=0.1)


def test_align_by_stars_onto_another_size(sample: Fits) -> None:
    reference = copy(sample).crop(60, 40, 760, 800)  # the stars must largely overlap (brightest 50 are matched)
    out = copy(sample).shift(2.5, 1).align(reference)
    assert out.data().shape == (800, 760)
    assert out.pure_header()["CRPIX1"] == reference.pure_header()["CRPIX1"]


def test_align_by_stars_unsolved_reference_keeps_own_wcs(sample: Fits) -> None:
    reference = Fits.from_data_header(sample.data())
    assert reference.ccd().wcs is None
    out = copy(sample).shift(3, 2).align(reference)
    x, y = _grid(sample.data().shape)
    expected = np.array(WCS(sample.pure_header()).pixel_to_world_values(x, y))
    got = np.array(WCS(out.pure_header()).pixel_to_world_values(x, y))
    assert np.allclose(got, expected, rtol=0, atol=1e-5)
    assert Fits.from_data_header(sample.data()).align(reference).ccd().wcs is None


@pytest.mark.parametrize("image_name", ["sample", "sip_image"])
def test_align_by_wcs_looks_up_exact_positions(image_name: str, request: pytest.FixtureRequest) -> None:
    image: Fits = request.getfixturevalue(image_name)
    angle, dx, dy = 30.0, 2.25, -1.5
    moved = copy(image).rotate(angle).shift(dx, dy)
    shape = image.data().shape
    in_x, in_y = _geometry._wcs_lookup(moved.ccd().wcs, image.ccd().wcs, shape)
    rows, cols = np.indices(shape, dtype=np.float64)
    expected_x, expected_y = _rotation_forward(shape, angle)(cols.ravel(), rows.ravel())
    assert np.allclose(in_x.ravel(), expected_x + dx, rtol=0, atol=1e-6)
    assert np.allclose(in_y.ravel(), expected_y + dy, rtol=0, atol=1e-6)
    # One interpolation at those positions: the same as resampling with the known map.
    out = copy(moved).align(image, method="wcs")
    by_hand = ndimage.map_coordinates(moved.data().astype(np.float64), [in_y, in_x], order=1, mode="nearest")
    assert np.allclose(out.data(), by_hand, rtol=1e-6)


def test_align_by_wcs_same_grid_copies_pixels(sample: Fits) -> None:
    out = copy(sample).align(sample, method="wcs")
    assert out.data().dtype == sample.data().dtype
    assert np.array_equal(out.data(), sample.data())


def test_align_by_wcs_onto_a_crop(sample: Fits) -> None:
    reference = copy(sample).crop(10, 20, 300, 200)
    out = copy(sample).align(reference, method="wcs")
    assert out.data().shape == (200, 300)
    assert np.allclose(out.data(), reference.data(), rtol=1e-6, atol=1e-3)


def test_align_by_wcs_between_kinds_of_axes(sky_header: Callable[..., fits.Header]) -> None:
    rows, columns = np.indices((100, 100), dtype=np.float64)
    middle = SkyCoord(120, 10, unit="deg", frame="galactic").icrs
    galactic = Fits.from_data_header(columns + 1000 * rows, sky_header("GLON-TAN", "GLAT-TAN"))
    equatorial = Fits.from_data_header(np.zeros((100, 100)), sky_header(
        "RA---TAN", "DEC--TAN", CRVAL1=middle.ra.deg, CRVAL2=middle.dec.deg))
    out = copy(galactic).align(equatorial, method="wcs").data()
    place = galactic.skys_to_pixels(equatorial.pixels_to_skys(55, 40)["sky"])
    assert out[49, 49] == pytest.approx(galactic.data()[49, 49], abs=1e-3)
    assert out[40, 55] == pytest.approx(place["x"][0].value + 1000 * place["y"][0].value, abs=1e-3)
    solar = [Fits.from_data_header(columns, sky_header("HPLN-TAN", "HPLT-TAN", CRPIX1=x)) for x in (50.0, 53.0)]
    assert copy(solar[0]).align(solar[1], method="wcs").data()[50, 40] == pytest.approx(37)


def test_align_errors(sample: Fits) -> None:
    flat = Fits.from_data_header(np.full((50, 50), 100.0))
    with pytest.raises(MatchError, match="method='wcs'"):
        copy(flat).align(sample)
    with pytest.raises(NotSolvedError, match="the image has no celestial WCS"):
        copy(flat).align(sample, method="wcs")
    with pytest.raises(NotSolvedError, match="the reference has no celestial WCS"):
        copy(sample).align(flat, method="wcs")
    with pytest.raises(ValueError):
        copy(sample).align(sample, method="pixels")
    with pytest.raises(ValueError, match="method="):
        copy(sample).align(sample, method="pixels", match_iraf=True)


def test_align_history_and_original_unchanged(sample: Fits) -> None:
    moved = copy(sample).shift(1.5, 0)
    before = moved.data().copy()
    out = copy(moved).align(sample, method="wcs", boundary="constant")
    assert out.history()[-1].startswith(
        f"align(reference=Fits({sample.label!r}), method='wcs', interpolant='linear', boundary='constant', "
        "constant=0.0, match_iraf=False)"
    )
    assert np.array_equal(moved.data(), before) and moved.history() == out.history()[:-1]


# ----- shift with match_iraf --------------------------------------------------------------


@pytest.mark.parametrize("interpolant", ["linear", "poly3", "poly5", "spline3", "sinc", "lsinc", "drizzle"])
def test_shift_match_iraf(sample: Fits, interpolant: str) -> None:
    out = copy(sample).shift(1.25, -0.5, interpolant=interpolant, match_iraf=True)
    assert out.data().shape == sample.data().shape and out.data().dtype == np.float32
    assert "match_iraf=True" in out.history()[0]


def test_shift_match_iraf_whole_and_nearest_copy_pixels(small: Fits) -> None:
    whole = copy(small).shift(2, -1, interpolant="poly5", match_iraf=True)
    assert whole.data().dtype == small.data().dtype
    assert np.array_equal(whole.data(), copy(small).shift(2, -1).data())
    nearest = copy(small).shift(1.5, -0.4, interpolant="nearest", match_iraf=True)  # nint: (2, 0)
    assert np.array_equal(nearest.data(), copy(small).shift(2, 0).data())


def test_shift_match_iraf_wcs_mask_and_uncertainty(sip_image: Fits) -> None:
    out = copy(sip_image).shift(2.25, -7.5, interpolant="poly3", match_iraf=True)
    _assert_same_sky(sip_image, out, lambda x, y: (x + 2.25, y - 7.5))
    mask = np.zeros((6, 6), bool)
    mask[2, 2] = True
    ccd = CCDData(np.ones((6, 6)), unit="adu", mask=mask, uncertainty=StdDevUncertainty(np.full((6, 6), 0.5)))
    moved = _geometry.shift(ccd, 1.25, 0, interpolant="poly3", boundary="nearest", match_iraf=True)
    assert moved.mask[2, 3] and moved.mask[:, 0].all() and moved.mask.sum() == 1 + 6  # and what came in at the left
    assert np.allclose(moved.uncertainty.array, 0.5, atol=1e-6)
    with pytest.raises(ValueError, match="out of bounds"):
        _geometry.shift(ccd, 7.5, 0, match_iraf=True)


# ----- rotate and align with match_iraf ------------------------------------------------------


@pytest.mark.parametrize("interpolant", ["nearest", "linear", "poly3", "poly5", "spline3", "sinc", "lsinc",
                                         "drizzle"])
def test_rotate_match_iraf(small: Fits, interpolant: str) -> None:
    out = copy(small).rotate(12.5, interpolant=interpolant, match_iraf=True)
    assert out.data().shape == small.data().shape and out.data().dtype == np.float32
    assert "match_iraf=True" in out.history()[0]


def test_rotate_match_iraf_agrees_with_the_fast_path(sample: Fits) -> None:
    """IRAF's linear and scipy's are the same interpolant; only float32 rounding differs."""
    data = sample.data()
    iraf = copy(sample).rotate(33, match_iraf=True).data()
    fast = copy(sample).rotate(33).data()
    inner = (slice(200, -200), slice(200, -200))
    assert np.allclose(iraf[inner], fast[inner], rtol=0, atol=1e-3 * float(np.abs(data).max()))


def test_rotate_match_iraf_wcs_mask_and_uncertainty(sip_image: Fits) -> None:
    out = copy(sip_image).rotate(20, interpolant="poly3", match_iraf=True)
    _assert_same_sky(sip_image, out, _rotation_forward(sip_image.data().shape, 20))
    mask = np.zeros((9, 9), bool)
    mask[4, 6] = True
    ccd = CCDData(np.ones((9, 9)), unit="adu", mask=mask, uncertainty=StdDevUncertainty(np.full((9, 9), 0.5)))
    turned = _geometry.rotate(ccd, 90, interpolant="poly3", boundary="nearest", match_iraf=True)
    assert turned.mask[6, 4] and turned.mask.sum() == 1  # (x 6, y 4) turns to (x 4, y 6) about the centre
    assert np.allclose(turned.uncertainty.array, 0.5, atol=1e-5)


@pytest.mark.parametrize("method", ["stars", "wcs"])
def test_align_match_iraf_agrees_with_the_fast_path(sample: Fits, method: str) -> None:
    moved = copy(sample).rotate(7).shift(4.5, -3.25)
    iraf = copy(moved).align(sample, method=method, match_iraf=True)
    fast = copy(moved).align(sample, method=method)
    assert iraf.data().dtype == np.float32 and iraf.pure_header()["CRPIX1"] == fast.pure_header()["CRPIX1"]
    inner = (slice(100, -100), slice(100, -100))
    scale = float(np.abs(sample.data()).max())
    assert np.allclose(iraf.data()[inner], fast.data()[inner], rtol=0, atol=1e-3 * scale)
    assert "match_iraf=True" in iraf.history()[-1]


def test_shift_defaults_to_no_move_in_the_other_direction(small: Fits) -> None:
    np.testing.assert_array_equal(copy(small).shift(y_shift=-2).data(), copy(small).shift(0, -2).data())
    np.testing.assert_array_equal(copy(small).shift(3).data(), copy(small).shift(3, 0).data())
