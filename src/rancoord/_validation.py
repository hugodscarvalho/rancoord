"""Shared input validation for sampling and distance computations."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray


def validate_n(n: int) -> int:
    """Validate a requested sample count.

    Args:
        n: Number of points requested.

    Returns:
        `n`, unchanged.

    Raises:
        TypeError: If `n` is not an integer.
        ValueError: If `n` is negative.
    """
    if isinstance(n, bool) or not isinstance(n, int):
        msg = f"`n` must be an int, got {type(n).__name__}."
        raise TypeError(msg)
    if n < 0:
        msg = f"`n` must be non-negative, got {n}."
        raise ValueError(msg)
    return n


def validate_bounds(bounds: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    """Validate an axis-aligned rectangular domain.

    Args:
        bounds: `(min_x, min_y, max_x, max_y)`.

    Returns:
        The bounds as a tuple of four `float`.

    Raises:
        ValueError: If `bounds` does not have four elements, contains
            non-finite values, or `min_x >= max_x` / `min_y >= max_y`.
    """
    if len(bounds) != 4:
        msg = (
            f"`bounds` must have exactly 4 elements (min_x, min_y, max_x, max_y), "
            f"got {len(bounds)}."
        )
        raise ValueError(msg)
    min_x, min_y, max_x, max_y = (float(v) for v in bounds)
    if not all(np.isfinite(v) for v in (min_x, min_y, max_x, max_y)):
        msg = f"`bounds` must be finite, got {bounds!r}."
        raise ValueError(msg)
    if min_x >= max_x:
        msg = f"`bounds` must satisfy min_x < max_x, got min_x={min_x}, max_x={max_x}."
        raise ValueError(msg)
    if min_y >= max_y:
        msg = f"`bounds` must satisfy min_y < max_y, got min_y={min_y}, max_y={max_y}."
        raise ValueError(msg)
    return min_x, min_y, max_x, max_y


def as_single_point(point: tuple[float, float]) -> NDArray[np.float64]:
    """Coerce an `(x, y)` tuple into a validated 2-element `float64` array.

    Args:
        point: An `(x, y)` pair.

    Returns:
        A `float64` NumPy array of shape `(2,)`.

    Raises:
        ValueError: If `point` does not have exactly 2 elements or
            contains non-finite values.
    """
    arr = np.asarray(point, dtype=np.float64)
    if arr.shape != (2,):
        msg = f"A point must have exactly 2 elements (x, y), got shape {arr.shape}."
        raise ValueError(msg)
    if not np.all(np.isfinite(arr)):
        msg = "A point must contain only finite values."
        raise ValueError(msg)
    return arr


def as_point_array(points: ArrayLike) -> NDArray[np.float64]:
    """Coerce an array-like of 2-D points into a validated `(n, 2)` array.

    Args:
        points: Array-like of shape `(n, 2)`.

    Returns:
        A `float64` NumPy array of shape `(n, 2)`.

    Raises:
        ValueError: If the array does not have shape `(n, 2)` or contains
            non-finite values.
    """
    arr = np.asarray(points, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] != 2:
        msg = f"`points` must have shape (n, 2), got {arr.shape}."
        raise ValueError(msg)
    if not np.all(np.isfinite(arr)):
        msg = "`points` must contain only finite values."
        raise ValueError(msg)
    return arr


def validate_latitude(latitude: ArrayLike) -> NDArray[np.float64]:
    """Validate that latitude values fall within `[-90, 90]` degrees.

    Args:
        latitude: Scalar or array-like of latitude values in degrees.

    Returns:
        `latitude` as a `float64` NumPy array.

    Raises:
        ValueError: If any value is outside `[-90, 90]` or non-finite.
    """
    arr = np.asarray(latitude, dtype=np.float64)
    if not np.all(np.isfinite(arr)):
        msg = "Latitude values must be finite."
        raise ValueError(msg)
    if np.any(arr < -90.0) or np.any(arr > 90.0):
        msg = f"Latitude values must be within [-90, 90] degrees, got {arr!r}."
        raise ValueError(msg)
    return arr


def validate_longitude(longitude: ArrayLike) -> NDArray[np.float64]:
    """Validate that longitude values are finite degrees.

    RanCoord does not normalize longitude; values outside `[-180, 180]`
    are accepted as long as they are finite, since some data sources use
    an unwrapped or `[0, 360)` convention.

    Args:
        longitude: Scalar or array-like of longitude values in degrees.

    Returns:
        `longitude` as a `float64` NumPy array.

    Raises:
        ValueError: If any value is non-finite.
    """
    arr = np.asarray(longitude, dtype=np.float64)
    if not np.all(np.isfinite(arr)):
        msg = "Longitude values must be finite."
        raise ValueError(msg)
    return arr
