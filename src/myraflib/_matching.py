"""Star-pattern matching: find the transform between two star lists.

Triangles of neighbouring stars are described by two ratios of their sides,
which do not change under shift, rotation, scale or reflection. Triangles
with matching ratios are paired, and RANSAC keeps the transform most pairs
agree on. Taken from aafitrans 0.2.1 (itself built on astroalign's
``find_transform``) and maintained as MYRaf code since; the triangle
building is vectorised with numpy.

Please cite astroalign when publishing results that use this module:
Beroiz, M., Cabral, J. B., & Sanchez, B., "Astroalign: A Python module for
astronomical image registration", Astronomy & Computing 32, 100384 (2020).

----------------------------------------------------------------------------
MIT License

Copyright (c) 2016-2019 Martin Beroiz

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

Modified by Prajwel Joseph (aafitrans). Modified for MYRaf.
----------------------------------------------------------------------------
"""

from __future__ import annotations

from itertools import combinations
from typing import Any

import numpy as np
import numpy.typing as npt
from scipy.spatial import KDTree
from skimage import transform

from myraflib.errors import MatchError
from myraflib.utils import Checker

Points = npt.NDArray[np.float64]
Indices = npt.NDArray[np.int64]

TRANSFORM_TYPES = ("euclidean", "similarity", "affine")
_SKIMAGE_TYPES: dict[str, Any] = {
    "euclidean": transform.EuclideanTransform,
    "similarity": transform.SimilarityTransform,
    "affine": transform.AffineTransform,
}


# ----- estimating a transform from point pairs ---------------------------------


def _arun_and_horn(src: Points, dst: Points, estimate_scale: bool) -> Points:
    """Return the homogeneous 3x3 similarity (or Euclidean) matrix taking ``src`` to ``dst``.

    Arun and Horn's method. A reflection is allowed, so lists that are
    mirrored along one axis still match.
    """
    count, dim = src.shape
    src_mean, dst_mean = src.mean(axis=0), dst.mean(axis=0)
    src_demean, dst_demean = src - src_mean, dst - dst_mean
    covariance = dst_demean.T @ src_demean / count
    matrix = np.eye(dim + 1, dtype=np.float64)
    left, singular, right = np.linalg.svd(covariance)
    if np.linalg.matrix_rank(covariance) == 0:
        return np.full_like(matrix, np.nan)
    matrix[:dim, :dim] = left @ right
    scale = float(singular.sum() / src_demean.var(axis=0).sum()) if estimate_scale else 1.0
    matrix[:dim, dim] = dst_mean - scale * (matrix[:dim, :dim] @ src_mean)
    matrix[:dim, :dim] *= scale
    return matrix


def _affine_least_squares(src: Points, dst: Points) -> Points:
    """Return the homogeneous 3x3 affine matrix that best maps ``src`` to ``dst`` (least squares)."""
    design = np.column_stack([src, np.ones(len(src))])
    solution, *_ = np.linalg.lstsq(design, dst, rcond=None)
    matrix = np.eye(3)
    matrix[:2, :] = solution.T
    return matrix


class _Model:
    """Fits transforms to matched triangles and measures how well triangles fit them.

    The vertex positions of every candidate triangle pair are gathered once,
    so RANSAC's many fits and error checks are plain numpy on small arrays.
    """

    def __init__(self, source: Points, target: Points, kind: str, data: Indices) -> None:
        self.kind = kind
        self.src = source[data[:, :, 0]]  # (pairs, 3, 2)
        self.dst = target[data[:, :, 1]]

    def fit(self, pairs: Indices) -> Points:
        """Return the 3x3 matrix that best maps the source vertices of ``pairs`` onto their targets."""
        src, dst = self.src[pairs].reshape(-1, 2), self.dst[pairs].reshape(-1, 2)
        if self.kind == "affine":
            return _affine_least_squares(src, dst)
        return _arun_and_horn(src, dst, estimate_scale=self.kind == "similarity")

    def _residuals(self, pairs: Indices, matrix: Points) -> npt.NDArray[np.float64]:
        moved = self.src[pairs] @ matrix[:2, :2].T + matrix[:2, 2]
        return np.asarray(np.linalg.norm(moved - self.dst[pairs], axis=-1))  # (pairs, 3)

    def error(self, pairs: Indices, matrix: Points) -> npt.NDArray[np.float64]:
        """Return, for each triangle pair, the largest residual of its three vertices."""
        return self._residuals(pairs, matrix).max(axis=1)

    def total_error(self, pairs: Indices, matrix: Points) -> float:
        residuals = self._residuals(pairs, matrix)
        return float(np.sqrt(np.sum(residuals**2) / (residuals.size * 3)))


# ----- triangle invariants ------------------------------------------------------


def _triangles(points: Points, neighbours: int) -> tuple[Points, Indices]:
    """Return the invariants and ordered vertices of every triangle among each star's nearest neighbours.

    Each triangle is listed once. Invariants are ``[L3/L2, L2/L1]`` for sides
    ``L1 <= L2 <= L3``. Vertices are ordered ``(a, b, c)``: ``a`` joins L1 and
    L2, ``b`` joins L2 and L3, ``c`` joins L3 and L1, so the same star sits
    at the same position in matching triangles.
    """
    count = min(len(points), neighbours)
    _, nearest = KDTree(points).query(points, count)
    nearest = np.asarray(nearest).reshape(len(points), count)
    picks = np.array(list(combinations(range(count), 3)))
    triangles = nearest[:, picks].reshape(-1, 3)
    triangles = np.unique(np.sort(triangles, axis=1), axis=0)

    first, second, third = (points[triangles[:, k]] for k in range(3))
    # Sides 0-1, 1-2, 2-0; the vertex opposite each side is 2, 0, 1.
    lengths = np.stack([np.linalg.norm(first - second, axis=1),
                        np.linalg.norm(second - third, axis=1),
                        np.linalg.norm(third - first, axis=1)], axis=1)
    order = np.argsort(lengths, axis=1)
    sides = np.take_along_axis(lengths, order, axis=1)
    # Points are distinct (see _unique_rows), so no side is zero.
    invariants = np.stack([sides[:, 2] / sides[:, 1], sides[:, 1] / sides[:, 0]], axis=1)
    opposite = np.array([2, 0, 1])
    # a is opposite the longest side, b opposite the shortest, c opposite the middle one.
    vertex_slot = opposite[order[:, [2, 0, 1]]]
    return invariants, np.take_along_axis(triangles, vertex_slot, axis=1)


def _unique_rows(points: npt.ArrayLike) -> Points:
    """Return the distinct rows of ``points``, in their first-seen order."""
    array = np.asarray(points, dtype=np.float64)
    _, first = np.unique(array, axis=0, return_index=True)
    return array[np.sort(first)]


# ----- RANSAC ---------------------------------------------------------------------
#
# Copyright (c) 2004-2007, Andrew D. Straw. All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are
# met:
#
#     * Redistributions of source code must retain the above copyright
#       notice, this list of conditions and the following disclaimer.
#
#     * Redistributions in binary form must reproduce the above
#       copyright notice, this list of conditions and the following
#       disclaimer in the documentation and/or other materials provided
#       with the distribution.
#
#     * Neither the name of the Andrew D. Straw nor the names of its
#       contributors may be used to endorse or promote products derived
#       from this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
# "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
# LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
# A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
# OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
# SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
# LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
# DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
# THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
# (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
#
# Modified by Martin Beroiz, Prajwel Joseph, and for MYRaf.


def _ransac(model: _Model, count: int, tolerance: float, min_matches: int, n_samples: int,
            best_fit: bool, seed: int | None) -> tuple[Points, Indices]:
    """Return the transform matrix most triangle pairs agree on, and the indices of those pairs.

    Each pair (in random order) proposes a transform; one that at least
    ``min_matches`` other pairs fit within ``tolerance`` pixels is refitted on
    all of them. With ``best_fit`` the proposal with the smallest total error
    is kept (stopping after 100 improvements). Proposals also stop once the
    best agreeing fraction ``w`` makes another good proposal certain to have
    been seen already: after ``log(1 - 0.9999) / log(1 - w)`` tries (adaptive
    RANSAC; MYRaf addition). The result is then refined by refitting on all
    agreeing pairs until that set stops changing.
    """
    order = np.arange(count)
    np.random.default_rng(seed).shuffle(order)
    best: Points | None = None
    best_error = np.inf
    improvements = 0
    needed = float(count)
    for start in range(count):
        if start >= needed:
            break
        maybe = order[start:start + n_samples]
        rest = np.concatenate([order[:start], order[start + n_samples:]])
        proposal = model.fit(maybe)
        with np.errstate(invalid="ignore"):
            agreeing = rest[model.error(rest, proposal) < tolerance]
        if len(agreeing) < min_matches:
            continue
        good = np.concatenate([maybe, agreeing])
        fitted = model.fit(good)
        needed = min(needed, _tries_needed(len(good) / count))
        if not best_fit:
            best = fitted
            continue
        error = model.total_error(good, fitted)
        if error < best_error:
            best, best_error = fitted, error
            improvements += 1
            if improvements == 100:
                break
    if best is None:
        raise MatchError("no transform found: the star lists do not share enough matching triangles")

    everything = np.arange(count)
    inliers = everything[model.error(everything, best) < tolerance]
    for _ in range(100):
        best = model.fit(inliers)
        refreshed = everything[model.error(everything, best) < tolerance]
        if np.array_equal(refreshed, inliers):
            break
        inliers = refreshed
    return best, inliers


def _tries_needed(fraction: float, confidence: float = 0.9999) -> float:
    """Return how many proposals make it ``confidence`` certain one came from the agreeing ``fraction``."""
    if fraction >= 1:
        return 1.0
    return float(np.log(1 - confidence) / np.log(1 - fraction))


# ----- public ---------------------------------------------------------------------


def find_transform(
    source: npt.ArrayLike,
    target: npt.ArrayLike,
    kind: str = "similarity",
    max_control_points: int = 50,
    pixel_tolerance: float = 2.0,
    min_matches: int = 4,
    neighbours: int = 8,
    search_radius: float = 0.02,
    n_samples: int = 1,
    best_fit: bool = True,
    seed: int | None = 0,
) -> tuple[Any, tuple[Points, Points]]:
    """Return the transform taking ``source`` star positions onto ``target`` ones.

    Both are ``(x, y)`` lists, brightest first; only the first
    ``max_control_points`` of each are used. ``kind`` is ``euclidean``
    (shift and rotation), ``similarity`` (plus scale) or ``affine``.

    Returns the scikit-image transform and the matched positions
    ``(source_points, target_points)``. Raises :class:`MatchError` when a
    list has fewer than 3 stars or no transform is found.
    """
    Checker.choice("kind", kind, TRANSFORM_TYPES)
    src_all, dst_all = np.asarray(source, dtype=np.float64), np.asarray(target, dtype=np.float64)
    if src_all.ndim != 2 or src_all.shape[1:] != (2,) or dst_all.ndim != 2 or dst_all.shape[1:] != (2,):
        raise ValueError("source and target must be lists of (x, y) positions")
    src = _unique_rows(src_all)[:max_control_points]
    dst = _unique_rows(dst_all)[:max_control_points]
    for name, points in (("source", src), ("target", dst)):
        if len(points) < 3:
            raise MatchError(f"the {name} list has {len(points)} distinct stars; at least 3 are needed")

    src_invariants, src_triangles = _triangles(src, neighbours)
    dst_invariants, dst_triangles = _triangles(dst, neighbours)
    neighbours_of = KDTree(src_invariants).query_ball_tree(KDTree(dst_invariants), r=search_radius)
    pairs = [np.stack([src_triangles[i], dst_triangles[j]], axis=1)
             for i, found in enumerate(neighbours_of) for j in found]
    if not pairs:
        raise MatchError("no transform found: no triangle in one list resembles one in the other")
    data = np.asarray(pairs, dtype=np.int64)

    model = _Model(src, dst, kind, data)
    if len(data) == 1 and (len(src) == 3 or len(dst) == 3):
        matrix, inliers = model.fit(np.arange(1)), np.arange(1)
    else:
        matrix, inliers = _ransac(model, len(data), pixel_tolerance, min_matches, n_samples, best_fit, seed)
    matched = np.unique(data[inliers].reshape(-1, 2), axis=0)
    return _SKIMAGE_TYPES[kind](matrix=matrix), (src[matched[:, 0]], dst[matched[:, 1]])


def affine_parts(found: Any) -> tuple[Points, Points]:
    """Return ``(M, t)`` of a found transform, so that ``target = M @ source + t`` (as in ``_geometry``)."""
    params = np.asarray(found.params, dtype=np.float64)
    return params[:2, :2].copy(), params[:2, 2].copy()
