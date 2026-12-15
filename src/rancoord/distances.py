"""Planar and geographic distance functions, and vectorized distance matrices.

Coordinate order matters here, unlike in `rancoord.sampling`:

* `"euclidean"` and `"manhattan"` treat points as planar `(x, y)` pairs.
* `"haversine"` and `"geodesic"` treat points as geographic
  `(latitude, longitude)` pairs in degrees, in that order, matching the
  convention used throughout the rest of RanCoord's geographic API.
"""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from typing import Literal, cast

import numpy as np
from geographiclib.geodesic import Geodesic
from numpy.typing import ArrayLike, NDArray

from ._validation import as_point_array, as_single_point, validate_latitude, validate_longitude

Unit = Literal["km", "mi"]
PlanarMetric = Literal["euclidean", "manhattan"]
GeographicMetric = Literal["haversine", "geodesic"]
Metric = Literal["euclidean", "manhattan", "haversine", "geodesic"]

#: Mean Earth radius in kilometers (IUGG), used by `haversine_distance`.
EARTH_RADIUS_KM = 6371.0088
MILES_PER_KILOMETER = 0.621371


def _convert_km(km: NDArray[np.float64] | float, unit: Unit) -> NDArray[np.float64] | float:
    if unit == "km":
        return km
    if unit == "mi":
        return km * MILES_PER_KILOMETER
    msg = f"`unit` must be 'km' or 'mi', got {unit!r}."
    raise ValueError(msg)


def euclidean_distance(point1: tuple[float, float], point2: tuple[float, float]) -> float:
    """Compute the planar Euclidean distance between two `(x, y)` points.

    Args:
        point1: `(x, y)` planar point.
        point2: `(x, y)` planar point.

    Returns:
        The Euclidean distance between `point1` and `point2`, in the same
        units as the input coordinates.

    Example:
        >>> import rancoord as rc
        >>> rc.euclidean_distance((0.0, 0.0), (3.0, 4.0))
        5.0
    """
    a = as_single_point(point1)
    b = as_single_point(point2)
    return float(np.linalg.norm(a - b))


def manhattan_distance(point1: tuple[float, float], point2: tuple[float, float]) -> float:
    """Compute the planar Manhattan (L1) distance between two `(x, y)` points.

    Args:
        point1: `(x, y)` planar point.
        point2: `(x, y)` planar point.

    Returns:
        The Manhattan distance between `point1` and `point2`, in the same
        units as the input coordinates.

    Example:
        >>> import rancoord as rc
        >>> rc.manhattan_distance((0.0, 0.0), (3.0, 4.0))
        7.0
    """
    a = as_single_point(point1)
    b = as_single_point(point2)
    return float(np.sum(np.abs(a - b)))


def haversine_distance(
    point1: tuple[float, float],
    point2: tuple[float, float],
    *,
    unit: Unit = "km",
) -> float:
    """Compute the great-circle distance between two points on a sphere.

    Uses the haversine formula with the mean Earth radius (`EARTH_RADIUS_KM`
    = 6371.0088 km, IUGG). This is a spherical approximation: for
    sub-meter ellipsoidal accuracy, especially over long distances or near
    the poles, use `geodesic_distance` instead.

    Args:
        point1: `(latitude, longitude)` in degrees.
        point2: `(latitude, longitude)` in degrees.
        unit: `"km"` or `"mi"`.

    Returns:
        The great-circle distance between `point1` and `point2`.

    Raises:
        ValueError: If a latitude is outside `[-90, 90]`, a value is
            non-finite, or `unit` is invalid.

    Example:
        >>> import rancoord as rc
        >>> rc.haversine_distance((41.4781, -8.1992), (40.8761, -9.1222))
        102.216
    """
    lat1, lon1 = point1
    lat2, lon2 = point2
    validate_latitude([lat1, lat2])
    validate_longitude([lon1, lon2])

    lat1_r, lon1_r, lat2_r, lon2_r = (radians(v) for v in (lat1, lon1, lat2, lon2))
    dlon = lon2_r - lon1_r
    dlat = lat2_r - lat1_r
    a = sin(dlat / 2) ** 2 + cos(lat1_r) * cos(lat2_r) * sin(dlon / 2) ** 2
    # For near-antipodal pairs, floating-point rounding can push `a` a few ULP
    # past 1.0, which `sqrt` does not always round back down; an unclamped
    # value then makes `asin` raise "math domain error". `pairwise_distances`
    # already clips the vectorized equivalent (`h`) to [0, 1] for the same
    # reason, so this mirrors that bound exactly rather than only the upper one.
    central_angle = 2 * asin(sqrt(min(max(a, 0.0), 1.0)))
    km = EARTH_RADIUS_KM * central_angle
    return round(float(_convert_km(km, unit)), 3)


def geodesic_distance(
    point1: tuple[float, float],
    point2: tuple[float, float],
    *,
    unit: Unit = "km",
) -> float:
    """Compute the accurate ellipsoidal (geodesic) distance between two points.

    Uses Karney's algorithm (via `geographiclib`) on the WGS84 ellipsoid.
    Unlike the historical Vincenty implementation this package used to
    ship, this method converges for all pairs of points, including
    near-antipodal ones.

    Args:
        point1: `(latitude, longitude)` in degrees.
        point2: `(latitude, longitude)` in degrees.
        unit: `"km"` or `"mi"`.

    Returns:
        The geodesic distance between `point1` and `point2`.

    Raises:
        ValueError: If a latitude is outside `[-90, 90]`, a value is
            non-finite, or `unit` is invalid.

    Example:
        >>> import rancoord as rc
        >>> rc.geodesic_distance((41.4781, -8.1992), (40.8761, -9.1222))
        102.312
    """
    lat1, lon1 = point1
    lat2, lon2 = point2
    validate_latitude([lat1, lat2])
    validate_longitude([lon1, lon2])

    result = Geodesic.WGS84.Inverse(lat1, lon1, lat2, lon2)
    km = result["s12"] / 1000.0
    return round(float(_convert_km(km, unit)), 3)


def pairwise_distances(
    points_a: ArrayLike,
    points_b: ArrayLike,
    *,
    metric: Metric = "euclidean",
    unit: Unit = "km",
) -> NDArray[np.float64]:
    """Compute the distance between every point in `points_a` and `points_b`.

    Args:
        points_a: `(m, 2)` array-like of points.
        points_b: `(k, 2)` array-like of points.
        metric: `"euclidean"` or `"manhattan"` for planar `(x, y)` points;
            `"haversine"` or `"geodesic"` for geographic `(latitude,
            longitude)` points in degrees.
        unit: `"km"` or `"mi"`. Ignored for planar metrics.

    Returns:
        A `(m, k)` `float64` matrix where entry `[i, j]` is the distance
        between `points_a[i]` and `points_b[j]`.

    Raises:
        ValueError: If `points_a`/`points_b` are malformed, a latitude is
            out of range (geographic metrics), or `metric`/`unit` is
            invalid.

    Note:
        `"geodesic"` is computed with one `geographiclib` call per pair
        (no closed-form vectorization exists for the ellipsoidal
        geodesic); for large matrices where ellipsoidal precision is not
        required, prefer `"haversine"`, which is fully vectorized.
    """
    a = as_point_array(points_a)
    b = as_point_array(points_b)

    if metric == "euclidean":
        diff = a[:, None, :] - b[None, :, :]
        return cast(NDArray[np.float64], np.sqrt(np.sum(diff**2, axis=-1)))
    if metric == "manhattan":
        diff = a[:, None, :] - b[None, :, :]
        return cast(NDArray[np.float64], np.sum(np.abs(diff), axis=-1))
    if metric == "haversine":
        validate_latitude(np.concatenate([a[:, 0], b[:, 0]]))
        validate_longitude(np.concatenate([a[:, 1], b[:, 1]]))
        lat1 = np.radians(a[:, 0])[:, None]
        lon1 = np.radians(a[:, 1])[:, None]
        lat2 = np.radians(b[:, 0])[None, :]
        lon2 = np.radians(b[:, 1])[None, :]
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        h = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
        central_angle = 2 * np.arcsin(np.sqrt(np.clip(h, 0.0, 1.0)))
        km = EARTH_RADIUS_KM * central_angle
        return np.asarray(_convert_km(km, unit))
    if metric == "geodesic":
        validate_latitude(np.concatenate([a[:, 0], b[:, 0]]))
        validate_longitude(np.concatenate([a[:, 1], b[:, 1]]))
        out = np.empty((a.shape[0], b.shape[0]), dtype=np.float64)
        for i in range(a.shape[0]):
            for j in range(b.shape[0]):
                result = Geodesic.WGS84.Inverse(a[i, 0], a[i, 1], b[j, 0], b[j, 1])
                out[i, j] = result["s12"] / 1000.0
        return np.asarray(_convert_km(out, unit))
    msg = (
        f"`metric` must be one of 'euclidean', 'manhattan', 'haversine', "
        f"'geodesic', got {metric!r}."
    )
    raise ValueError(msg)


def distance_matrix(
    points: ArrayLike,
    *,
    metric: Metric = "euclidean",
    unit: Unit = "km",
) -> NDArray[np.float64]:
    """Compute the full pairwise distance matrix for a set of points.

    The result is forced to be exactly symmetric with an exactly zero
    diagonal, correcting for floating-point asymmetry that could
    otherwise arise between `distance[i, j]` and `distance[j, i]`.

    Args:
        points: `(n, 2)` array-like of points.
        metric: `"euclidean"` or `"manhattan"` for planar `(x, y)` points;
            `"haversine"` or `"geodesic"` for geographic `(latitude,
            longitude)` points in degrees.
        unit: `"km"` or `"mi"`. Ignored for planar metrics.

    Returns:
        A symmetric `(n, n)` `float64` matrix with a zero diagonal.

    Raises:
        ValueError: If `points` is malformed, a latitude is out of range
            (geographic metrics), or `metric`/`unit` is invalid.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_uniform(5, bounds=(0.0, 0.0, 10.0, 10.0), seed=42)
        >>> matrix = rc.distance_matrix(points)
        >>> matrix.shape
        (5, 5)
    """
    arr = as_point_array(points)
    matrix = pairwise_distances(arr, arr, metric=metric, unit=unit)
    matrix = (matrix + matrix.T) / 2.0
    np.fill_diagonal(matrix, 0.0)
    return matrix
