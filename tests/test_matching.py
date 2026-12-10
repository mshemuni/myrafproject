"""Star-pattern matching (_matching)."""

import time

import numpy as np
import pytest

from myraflib import _detection, _geometry, _matching
from myraflib.fits import Fits
from myraflib._matching import affine_parts, find_transform
from myraflib.errors import MatchError


def copy(image: Fits) -> Fits:
    """Return an in-memory copy, so an in-place operation leaves ``image`` as it was."""
    return Fits(ccd=image.ccd())


def _rotation(angle: float, scale: float = 1.0) -> np.ndarray:
    radians = np.deg2rad(angle)
    return scale * np.array([[np.cos(radians), -np.sin(radians)], [np.sin(radians), np.cos(radians)]])


@pytest.fixture
def stars() -> np.ndarray:
    return np.random.default_rng(7).uniform(0, 1000, (40, 2))


@pytest.mark.parametrize(
    ("kind", "matrix", "shift"),
    [
        ("euclidean", _rotation(0), (12.5, -3.25)),
        ("euclidean", _rotation(37), (100.0, 50.0)),
        ("similarity", _rotation(-120, 1.3), (-40.0, 7.0)),
        ("similarity", _rotation(180, 0.7), (0.0, 0.0)),
        ("affine", np.array([[1.02, 0.05], [-0.03, 0.97]]), (5.0, 9.0)),
    ],
)
def test_recovers_known_transform(stars: np.ndarray, kind: str, matrix: np.ndarray,
                                  shift: tuple[float, float]) -> None:
    target = stars @ matrix.T + shift
    found, (src, dst) = find_transform(stars, target, kind=kind)
    m, t = affine_parts(found)
    assert np.allclose(m, matrix, atol=1e-9)
    assert np.allclose(t, shift, atol=1e-7)
    assert len(src) == len(stars)
    assert np.allclose(src @ matrix.T + shift, dst)


def test_reflection_is_matched(stars: np.ndarray) -> None:
    mirror = np.array([[-1.0, 0.0], [0.0, 1.0]])
    found, _ = find_transform(stars, stars @ mirror.T + (1000, 0))
    assert np.allclose(affine_parts(found)[0], mirror, atol=1e-9)


def test_noise_outliers_and_order(stars: np.ndarray) -> None:
    rng = np.random.default_rng(3)
    matrix, shift = _rotation(15, 1.1), np.array([30.0, -20.0])
    keep = rng.permutation(len(stars))[:30]  # different stars missing, in another order
    target = stars[keep] @ matrix.T + shift + rng.normal(0, 0.2, (30, 2))
    target = np.vstack([target, rng.uniform(0, 1000, (15, 2))])  # stars only the target has
    found, (src, dst) = find_transform(stars, target)
    m, t = affine_parts(found)
    assert np.allclose(m, matrix, atol=2e-3)
    assert np.allclose(t, shift, atol=0.5)
    assert len(src) == 30
    assert np.all(np.linalg.norm(src @ m.T + t - dst, axis=1) < 1.5)


def test_without_best_fit_and_with_more_samples(stars: np.ndarray) -> None:
    target = stars @ _rotation(10).T + (1, 2)
    for options in ({"best_fit": False}, {"n_samples": 3}):
        found, _ = find_transform(stars, target, **options)  # type: ignore[arg-type]
        assert np.allclose(affine_parts(found)[0], _rotation(10), atol=1e-9)


def test_only_brightest_control_points_used(stars: np.ndarray) -> None:
    target = stars @ _rotation(5).T
    _, (src, _) = find_transform(stars, target, max_control_points=10)
    assert len(src) == 10
    assert set(map(tuple, src)) <= set(map(tuple, stars[:10]))


def test_three_stars() -> None:
    triangle = np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 25.0]])
    found, (src, _) = find_transform(triangle, triangle + 5)
    assert np.allclose(affine_parts(found)[1], 5)
    assert len(src) == 3


def test_duplicates_are_ignored(stars: np.ndarray) -> None:
    doubled = np.vstack([stars[:2], stars[:2]])
    with pytest.raises(MatchError, match="2 distinct stars"):
        find_transform(doubled, stars)


@pytest.mark.parametrize("count", [0, 1, 2])
def test_too_few_stars(stars: np.ndarray, count: int) -> None:
    with pytest.raises(MatchError, match="at least 3"):
        find_transform(stars[:count].reshape(-1, 2), stars)
    with pytest.raises(MatchError, match="target"):
        find_transform(stars, stars[:count].reshape(-1, 2))


def test_stars_on_a_line() -> None:
    line = np.column_stack([np.arange(10.0) ** 1.5, np.zeros(10)])
    found, (src, _) = find_transform(line, line + (3, 4), kind="euclidean")
    assert np.allclose(affine_parts(found)[1], (3, 4))
    assert len(src) == 10


def test_unrelated_lists() -> None:
    rng = np.random.default_rng(11)
    with pytest.raises(MatchError, match="no transform found"):
        find_transform(rng.uniform(0, 1000, (8, 2)), rng.uniform(0, 1000, (8, 2)), search_radius=1e-6)
    with pytest.raises(MatchError, match="no transform found"):
        find_transform(rng.uniform(0, 1000, (30, 2)), rng.uniform(0, 1000, (30, 2)), pixel_tolerance=1e-6)


def test_bad_input(stars: np.ndarray) -> None:
    with pytest.raises(ValueError):
        find_transform(np.zeros((5, 3)), stars)
    with pytest.raises(ValueError):
        find_transform(stars, stars, kind="projective")


def test_degenerate_fit_is_nan() -> None:
    same = np.zeros((3, 2))
    assert np.all(np.isnan(_matching._arun_and_horn(same, same, True)))


def test_speed(stars: np.ndarray) -> None:
    target = stars @ _rotation(33, 1.2).T + (4, 5)
    start = time.perf_counter()
    find_transform(stars, target)
    assert time.perf_counter() - start < 1.0


def test_sample_rotated_and_shifted(sample: Fits) -> None:
    """Stars found on sample.fits are matched to the same stars on a rotated copy."""
    angle, shift = 20.0, (6.0, -4.0)
    turned = copy(sample).rotate(angle).shift(*shift)
    reference = _detection.clean_sources(sample.ccd(), threshold=5)
    moved = _detection.clean_sources(turned.ccd(), threshold=5)
    src = np.column_stack([reference["x_centroid"], reference["y_centroid"]])
    dst = np.column_stack([moved["x_centroid"], moved["y_centroid"]])
    found, (matched, _) = find_transform(src, dst, kind="euclidean")
    m, t = affine_parts(found)

    height, width = sample.data().shape
    centre = np.array([(width - 1) / 2, (height - 1) / 2])
    expected_m = _geometry.rotation_matrix(angle)
    expected_t = centre - expected_m @ centre + shift
    assert np.allclose(m, expected_m, atol=2e-3)
    assert np.allclose(t, expected_t, atol=0.5)
    assert len(matched) >= 10
