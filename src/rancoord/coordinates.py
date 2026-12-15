"""Coordinate axis-order utilities.

RanCoord's distance and visualization functions use `(latitude,
longitude)`; GeoJSON, Shapely and most GIS tools use `(longitude,
latitude)`. `reorder_coordinates` converts between the two column orders
explicitly, so callers never need to write their own axis-swap.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

from ._validation import as_point_array

CoordinateOrder = Literal["latlon", "lonlat"]
_VALID_ORDERS = ("latlon", "lonlat")


def reorder_coordinates(
    points: ArrayLike,
    *,
    source_order: CoordinateOrder,
    target_order: CoordinateOrder,
) -> NDArray[np.float64]:
    """Swap the column order of geographic coordinate pairs.

    This is a column swap only: it does not reproject, transform a
    coordinate reference system, or validate latitude/longitude ranges.
    Reordering coordinates does not change the coordinate reference
    system they are expressed in.

    Args:
        points: `(n, 2)` array-like of geographic coordinate pairs.
        source_order: The column order `points` is currently in,
            `"latlon"` or `"lonlat"`.
        target_order: The column order to return, `"latlon"` or
            `"lonlat"`.

    Returns:
        A new `(n, 2)` `float64` array with columns reordered to
        `target_order`. `points` is never mutated in place.

    Raises:
        ValueError: If `points` is malformed, or `source_order`/
            `target_order` is not `"latlon"` or `"lonlat"`.

    Example:
        >>> import rancoord as rc
        >>> rc.reorder_coordinates([(41.5, -8.4)], source_order="latlon", target_order="lonlat")
        array([[-8.4, 41.5]])
    """
    arr = as_point_array(points)
    if source_order not in _VALID_ORDERS:
        msg = f"`source_order` must be 'latlon' or 'lonlat', got {source_order!r}."
        raise ValueError(msg)
    if target_order not in _VALID_ORDERS:
        msg = f"`target_order` must be 'latlon' or 'lonlat', got {target_order!r}."
        raise ValueError(msg)
    if source_order == target_order:
        return arr.copy()
    return np.asarray(arr[:, ::-1].copy(), dtype=np.float64)
