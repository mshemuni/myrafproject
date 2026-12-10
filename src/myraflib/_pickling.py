"""Pickling fixes for objects that travel to and from worker processes.

Importing this module registers them (``_worker`` imports it, so both sides of
the pipe use them). They live outside ``_worker`` because the worker runs
that module as ``__main__``, where pickled function names could not be found
by the parent.
"""

from __future__ import annotations

import copyreg
from collections.abc import Callable
from typing import Any

import numpy as np
from astropy.utils.masked import Masked, MaskedNDArray


def _rebuild_masked(data: Any, mask: Any) -> Any:
    return Masked(data, mask=mask)


def _reduce_masked(value: Any) -> tuple[Callable[..., Any], tuple[Any, Any]]:
    return _rebuild_masked, (np.asarray(value.unmasked), np.asarray(value.mask))


def register() -> None:
    """Pickle astropy's ``MaskedNDArray`` with its mask.

    astropy 8.0.3 loses the mask, so a masked ``Time`` (the ``datetime`` of an
    image without ``DATE-OBS``) and any table holding one cannot be unpickled.
    """
    copyreg.pickle(MaskedNDArray, _reduce_masked)


register()
