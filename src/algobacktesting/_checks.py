"""Input checks shared by the modules (private)."""

from __future__ import annotations

import math
import numbers


def require_whole(name: str, value: object) -> int:
    """Return a count such as the number of folds as an ``int``, or raise a clear error.

    A count of 2.5 folds was once cut to 2 without a word, so a value with a fractional
    part raises ``ValueError``. A whole float such as ``4.0`` is accepted as ``4``, since
    calls like that already worked. Booleans (which Python counts as integers) and
    anything that is not a real number raise ``TypeError``. NumPy integers and floats
    are accepted on the same terms.

    >>> require_whole("n_splits", 5)
    5
    >>> require_whole("n_splits", 4.0)
    4
    >>> require_whole("n_splits", 2.5)
    Traceback (most recent call last):
    ...
    ValueError: n_splits must be a whole number, got 2.5

    """
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise TypeError(f"{name} must be a whole number, got {value!r}")
    if isinstance(value, numbers.Integral):
        return int(value)
    as_float = float(value)
    if not (math.isfinite(as_float) and as_float.is_integer()):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    return int(as_float)
