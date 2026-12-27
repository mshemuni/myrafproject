"""What images take for positions, places and times, as types.

They stand in the signatures of ``Fits`` and ``FitsArray``, and say in one word which forms an argument
can have. Options with fixed choices have their types in :mod:`myraflib.choices`, beside the choices.

>>> from myraflib.inputs import Positions
>>> def brightest(image, stars: Positions):
...     return min(image.photometry(stars)["mag"])
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import numpy.typing as npt
from astropy import units as u
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.table import Column, Table
from astropy.time import Time

#: Pixels, counted from 0: a table with the columns ``x`` and ``y``, or ``x_centroid`` and ``y_centroid``; or pairs of
#: ``(x, y)``. A number or a list is the ``x`` alone, and needs its ``y`` in ``ys``.
type Pixels = Table | npt.ArrayLike

#: :data:`Pixels`, or where they are on the sky: a ``SkyCoord``, or a table with a ``sky`` column.
type Positions = Pixels | SkyCoord

#: Places on the sky, one or many: a ``SkyCoord``, or text with RA and Dec such as ``"05:41:00 -02:27:00"`` (hours and
#: degrees) or ``"85.25 -2.45"`` (degrees).
type SkyPositions = SkyCoord | str | Sequence[SkyCoord | str] | npt.NDArray[np.str_] | Column

#: The RA or the Dec alone, one or many: numbers in degrees, with a unit or as a table's column, or text. RA as
#: ``"05:41:00"`` is in hours.
type Angles = float | str | Sequence[float | str] | npt.NDArray[Any] | u.Quantity | Column

#: What was observed: a ``SkyCoord``, a position as text, the name of an object, or the header keyword that holds one of
#: these.
type Target = SkyCoord | str

#: Where it was observed: the name of an observatory, or the header keyword that holds it; latitude, longitude (east
#: positive) and height in degrees and metres; or an ``EarthLocation``.
type Location = str | tuple[float, float, float] | EarthLocation

#: When something began: a ``Time``, text such as ``"2026-12-09T21:30:00"``, or a JD.
type Moment = Time | str | float
