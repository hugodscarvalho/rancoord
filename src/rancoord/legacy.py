"""Deprecated compatibility wrappers for RanCoord's pre-0.1.0 API.

Everything in this module reproduces the historical function names,
signatures and observable behavior of the pre-modernization package as
closely as possible, and is reachable as `rancoord.legacy.<name>`. Each
function emits a `DeprecationWarning` pointing at its modern replacement
in `rancoord`. New code should not use this module.

Four functions here are intentionally **not** reproduced bit-for-bit, each
for a specific, stated reason:

* `coordinates_randomizer` now samples via `rancoord.sample_polygon`
  (constrained-Delaunay triangulation) instead of the original's
  rejection-sampling loop. Both target the same distribution (uniform by
  area within the polygon); the new path is simply not pathological on
  low-fill-ratio polygons. Returned types/shapes are unchanged.
* `coordinates_randomizer`'s randomness uses Python's global `random`
  module, exactly as the original did, for historical-behavior parity.
  This is a deliberate, scoped exception to RanCoord's "never touch
  global RNG state" rule elsewhere in the package.
* `multiple_formats_saver` raises `ValueError` on invalid input where the
  original used bare `assert` statements (with the same messages).
  `assert` is stripped under Python's `-O`/`-OO` flags, which would
  silently disable these checks; `ValueError` cannot be disabled this way.
* `osrm_distance` sends an explicit 10-second request `timeout`; the
  original had none and could hang indefinitely on an unresponsive server.
* `plot_coordinates` defaults to the `"OpenStreetMap"` basemap instead of
  the original's `"CartoDB positron"`; CartoDB's basemaps now require a
  registered API key, so the original default no longer renders tiles
  without one.

Everything else -- including `vincenty_distance`'s known non-convergence
on some near-antipodal pairs (returning `None`), and `nominatim_geocoder`
returning raw string coordinates instead of floats -- is reproduced as-is.
"""

from __future__ import annotations

import csv
import json
import random
import warnings
from collections.abc import Callable
from datetime import datetime
from math import asin, atan, atan2, cos, radians, sin, sqrt, tan
from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast

import numpy as np
from shapely.geometry import Polygon

from .sampling import sample_polygon

if TYPE_CHECKING:
    import folium

#: Historical default polygon around the district of Lisbon, Portugal.
#: Vertices are in the package's original, non-standard (latitude,
#: longitude) order -- i.e. opposite of the standard Shapely/GIS (x, y) =
#: (longitude, latitude) convention used by `rancoord.polygon_from_boundingbox`.
DEFAULT_POLYGON = Polygon(
    [
        (38.78562804689748, -9.47276949903965),
        (38.713870245772654, -9.139059782242775),
        (38.89740476139506, -9.055975675797463),
        (38.96871087768789, -8.969115019059181),
        (39.05061092686942, -8.92894625685215),
        (39.08579612091302, -9.407538175797463),
        (38.984457987516386, -9.397238493180275),
    ]
)

# WGS 84 ellipsoid parameters, used only by the legacy Vincenty implementation.
_WGS84_A = 6378.137
_WGS84_F = 1 / 298.257223563
_WGS84_B = (1 - _WGS84_F) * _WGS84_A
_VINCENTY_MAX_ITERATIONS = 200
_VINCENTY_CONVERGENCE_THRESHOLD = 1e-12
_EARTH_RADIUS_KM_LEGACY = 6378.137  # equatorial radius; kept for output parity
_MILES_PER_KILOMETER = 0.621371
_KILOMETERS_PER_METER = 0.001


def _deprecated(old_name: str, replacement: str) -> None:
    warnings.warn(
        f"`rancoord.legacy.{old_name}` is deprecated and will be removed in a "
        f"future release; use `{replacement}` instead.",
        DeprecationWarning,
        stacklevel=3,
    )


def create_dir(dir_name: str = "data") -> None:
    """Deprecated: create a directory if it does not already exist.

    Args:
        dir_name: Directory path to create.
    """
    _deprecated("create_dir", "pathlib.Path(dir_name).mkdir(parents=True, exist_ok=True)")
    Path(dir_name).mkdir(parents=True, exist_ok=True)


def list_average(list_of_numbers: list[float]) -> float:
    """Deprecated: average of a list of numbers.

    Args:
        list_of_numbers: Numbers to average.
    """
    _deprecated("list_average", "numpy.mean")
    return sum(list_of_numbers) / len(list_of_numbers)


def nominatim_geocoder(address: str) -> list[str]:
    """Deprecated: geocode an address via Nominatim, returning raw string coordinates.

    Note:
        Returns the four bounding-box values as the **strings** Nominatim
        itself returns (`[min_lat, max_lat, min_lon, max_lon]`), not
        `float`. `rancoord.nominatim_geocoder` returns a `BoundingBox` of
        `float`, which is not a drop-in replacement for code that treats
        this result as strings (e.g. string concatenation or JSON output).

    Args:
        address: Free-text address or place name to geocode.

    Raises:
        ImportError: If `geopy` is not installed.
        ValueError: If no location matches `address`.
    """
    _deprecated("nominatim_geocoder", "rancoord.nominatim_geocoder")
    try:
        from geopy.geocoders import Nominatim
    except ImportError as exc:
        msg = (
            "`rancoord.legacy.nominatim_geocoder` requires the optional "
            "'geocoding' extra. Install it with `pip install rancoord[geocoding]`."
        )
        raise ImportError(msg) from exc

    geolocator = Nominatim(user_agent="hugodscarvalho/rancoord")
    location = geolocator.geocode(
        address,
        exactly_one=True,
        language="english",
        namedetails=True,
        addressdetails=True,
    )
    if location is None:
        msg = "The introduced adress was not found. Please introduce a valid address."
        raise ValueError(msg)
    return cast("list[str]", location.raw["boundingbox"])


def polygon_from_boundingbox(boundingbox: list[str | float]) -> Polygon:
    """Deprecated: build a polygon from a bounding box.

    Uses the historical, non-standard `(latitude, longitude)`-as-`(x, y)`
    vertex order.

    Args:
        boundingbox: `[min_lat, max_lat, min_lon, max_lon]`.
    """
    _deprecated("polygon_from_boundingbox", "rancoord.polygon_from_boundingbox")
    min_lat, max_lat, min_lon, max_lon = (float(v) for v in boundingbox)
    return Polygon(
        [
            (min_lat, max_lon),
            (max_lat, max_lon),
            (max_lat, min_lon),
            (min_lat, min_lon),
        ]
    )


def plot_coordinates(
    lat: list[float],
    lon: list[float],
    zoom: int = 11,
    save: bool = True,
) -> folium.Map:
    """Deprecated: plot `(lat, lon)` lists on a Folium map, saving by default.

    Args:
        lat: Latitudes.
        lon: Longitudes.
        zoom: Initial zoom level.
        save: If `True` (the default, matching historical behavior), save
            the map under `maps/map_<timestamp>.html`.
    """
    _deprecated("plot_coordinates", "rancoord.plot_coordinates")
    try:
        import folium as folium_module
    except ImportError as exc:
        msg = (
            "`rancoord.legacy.plot_coordinates` requires the optional "
            "'visualization' extra. Install it with `pip install rancoord[visualization]`."
        )
        raise ImportError(msg) from exc

    avg_lat = sum(lat) / len(lat)
    avg_lon = sum(lon) / len(lon)
    date = datetime.now().strftime("%d%m%Y_%H%M%S")
    map_ = folium_module.Map(location=[avg_lat, avg_lon], zoom_start=zoom, tiles="OpenStreetMap")
    for point_lat, point_lon in zip(lat, lon, strict=True):
        folium_module.Marker([point_lat, point_lon]).add_to(map_)
    if save:
        create_dir("maps")
        map_.save(f"maps/map_{date}.html")
    return map_


def multiple_formats_saver(
    lat: list[float],
    lon: list[float],
    columns: list[str] | None = None,
    file_format: str = "json",
    file_name: str = "coordinates",
    dir_name: str = "coordinates",
) -> None:
    """Deprecated: save `(lat, lon)` lists under an auto-timestamped filename.

    Args:
        lat: Latitudes.
        lon: Longitudes.
        columns: Column/field names. Defaults to `["Latitude", "Longitude"]`.
        file_format: One of `"csv"`, `"json"`, `"txt"`, `"xlsx"`.
        file_name: Base file name (a timestamp is appended).
        dir_name: Output directory (created if missing).
    """
    _deprecated("multiple_formats_saver", "rancoord.save_csv / save_json / save_txt / save_xlsx")
    columns = columns or ["Latitude", "Longitude"]
    if len(lat) == 0:
        msg = "No values found on the latitude list"
        raise ValueError(msg)
    if len(lon) == 0:
        msg = "No values found on the longitude list"
        raise ValueError(msg)
    if len(lat) != len(lon):
        msg = "The lists must have the same length"
        raise ValueError(msg)
    if len(columns) != 2:
        msg = "The column names list must have two elements"
        raise ValueError(msg)
    if file_format not in ("csv", "json", "txt", "xlsx"):
        msg = "The file format must be one of the following: csv, json, txt or xlsx"
        raise ValueError(msg)

    create_dir(dir_name)
    date = datetime.now().strftime("%d%m%Y_%H%M%S")
    file_path = Path(dir_name) / f"{file_name}_{date}.{file_format}"
    lat_name, lon_name = columns

    if file_format == "csv":
        with file_path.open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow([lat_name, lon_name])
            writer.writerows(zip(lat, lon, strict=True))
    elif file_format == "json":
        records = [
            {lat_name: v_lat, lon_name: v_lon} for v_lat, v_lon in zip(lat, lon, strict=True)
        ]
        with file_path.open("w") as handle:
            json.dump(records, handle)
    elif file_format == "txt":
        with file_path.open("w") as handle:
            handle.write(f"{lat_name}\t{lon_name}\n")
            for v_lat, v_lon in zip(lat, lon, strict=True):
                handle.write(f"{v_lat}\t{v_lon}\n")
    elif file_format == "xlsx":  # pragma: no branch
        try:
            import xlsxwriter
        except ImportError as exc:
            msg = (
                "`rancoord.legacy.multiple_formats_saver` with file_format='xlsx' "
                "requires the optional 'excel' extra. Install it with "
                "`pip install rancoord[excel]`."
            )
            raise ImportError(msg) from exc
        workbook = xlsxwriter.Workbook(str(file_path))
        worksheet = workbook.add_worksheet()
        worksheet.write_row(0, 0, [lat_name, lon_name])
        worksheet.write_column(1, 0, lat)
        worksheet.write_column(1, 1, lon)
        workbook.close()


def haversine_distance(
    pickup_lat: float,
    pickup_long: float,
    dropoff_lat: float,
    dropoff_long: float,
    miles: bool = False,
) -> float:
    """Deprecated: haversine distance with the original 4-float signature.

    Note:
        Uses the original equatorial-radius constant (6378.137 km) for
        bit-for-bit output parity with pre-0.1.0 releases.
        `rancoord.haversine_distance` uses the scientifically preferable
        mean Earth radius (6371.0088 km) and takes `(lat, lon)` tuples.

    Args:
        pickup_lat: Latitude of the first point.
        pickup_long: Longitude of the first point.
        dropoff_lat: Latitude of the second point.
        dropoff_long: Longitude of the second point.
        miles: If `True`, return miles instead of kilometers.
    """
    _deprecated("haversine_distance", "rancoord.haversine_distance")
    pickup_lat_r, pickup_long_r, dropoff_lat_r, dropoff_long_r = (
        radians(v) for v in (pickup_lat, pickup_long, dropoff_lat, dropoff_long)
    )
    dlon = dropoff_long_r - pickup_long_r
    dlat = dropoff_lat_r - pickup_lat_r
    a = sin(dlat / 2) ** 2 + cos(pickup_lat_r) * cos(dropoff_lat_r) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    km = _EARTH_RADIUS_KM_LEGACY * c
    if miles:
        km *= _MILES_PER_KILOMETER
    return round(km, 3)


def vincenty_distance(
    pickup_lat: float,
    pickup_long: float,
    dropoff_lat: float,
    dropoff_long: float,
    miles: bool = False,
) -> float | None:
    """Deprecated: original iterative Vincenty ellipsoidal distance.

    Note:
        This iterative formula is known to fail to converge for some
        near-antipodal point pairs, in which case it returns `None`
        (matching the original implementation). Use
        `rancoord.geodesic_distance` instead, which is robust for all
        inputs.

    Args:
        pickup_lat: Latitude of the first point.
        pickup_long: Longitude of the first point.
        dropoff_lat: Latitude of the second point.
        dropoff_long: Longitude of the second point.
        miles: If `True`, return miles instead of kilometers.
    """
    _deprecated("vincenty_distance", "rancoord.geodesic_distance")
    if pickup_lat == dropoff_lat and pickup_long == dropoff_long:
        return 0.0

    u1 = atan((1 - _WGS84_F) * tan(radians(pickup_lat)))
    u2 = atan((1 - _WGS84_F) * tan(radians(dropoff_lat)))
    big_l = radians(dropoff_long - pickup_long)
    lam = big_l

    sin_u1, cos_u1 = sin(u1), cos(u1)
    sin_u2, cos_u2 = sin(u2), cos(u2)

    cos_sq_alpha = 0.0
    cos_2sigma_m = 0.0
    sigma = 0.0
    sin_sigma = 0.0
    cos_sigma = 0.0

    for _ in range(_VINCENTY_MAX_ITERATIONS):
        sin_lambda, cos_lambda = sin(lam), cos(lam)
        sin_sigma = sqrt(
            (cos_u2 * sin_lambda) ** 2 + (cos_u1 * sin_u2 - sin_u1 * cos_u2 * cos_lambda) ** 2
        )
        if sin_sigma == 0:  # pragma: no cover
            # Coincident points are already short-circuited above; this
            # guard (inherited from the reference Vincenty implementation)
            # exists only to avoid a division by zero on the next line for
            # inputs that are not realistically constructible otherwise.
            return 0.0
        cos_sigma = sin_u1 * sin_u2 + cos_u1 * cos_u2 * cos_lambda
        sigma = atan2(sin_sigma, cos_sigma)
        sin_alpha = cos_u1 * cos_u2 * sin_lambda / sin_sigma
        cos_sq_alpha = 1 - sin_alpha**2
        try:
            cos_2sigma_m = cos_sigma - 2 * sin_u1 * sin_u2 / cos_sq_alpha
        except ZeroDivisionError:
            cos_2sigma_m = 0.0
        big_c = _WGS84_F / 16 * cos_sq_alpha * (4 + _WGS84_F * (4 - 3 * cos_sq_alpha))
        lambda_prev = lam
        lam = big_l + (1 - big_c) * _WGS84_F * sin_alpha * (
            sigma
            + big_c * sin_sigma * (cos_2sigma_m + big_c * cos_sigma * (-1 + 2 * cos_2sigma_m**2))
        )
        if abs(lam - lambda_prev) < _VINCENTY_CONVERGENCE_THRESHOLD:
            break
    else:
        return None

    u_sq = cos_sq_alpha * (_WGS84_A**2 - _WGS84_B**2) / (_WGS84_B**2)
    big_a = 1 + u_sq / 16384 * (4096 + u_sq * (-768 + u_sq * (320 - 175 * u_sq)))
    big_b = u_sq / 1024 * (256 + u_sq * (-128 + u_sq * (74 - 47 * u_sq)))
    delta_sigma = (
        big_b
        * sin_sigma
        * (
            cos_2sigma_m
            + big_b
            / 4
            * (
                cos_sigma * (-1 + 2 * cos_2sigma_m**2)
                - big_b / 6 * cos_2sigma_m * (-3 + 4 * sin_sigma**2) * (-3 + 4 * cos_2sigma_m**2)
            )
        )
    )
    s = _WGS84_B * big_a * (sigma - delta_sigma)
    if miles:
        s *= _MILES_PER_KILOMETER
    return round(s, 3)


def osrm_distance(
    pickup_lat: float,
    pickup_long: float,
    dropoff_lat: float,
    dropoff_long: float,
    miles: bool = False,
) -> float | dict[str, object]:
    """Deprecated: OSRM road distance with the original 4-float signature.

    Note:
        Returns `{}` on any request failure, matching the original
        implementation. `rancoord.osrm_distance` raises `OSRMError`
        instead.

    Args:
        pickup_lat: Latitude of the first point.
        pickup_long: Longitude of the first point.
        dropoff_lat: Latitude of the second point.
        dropoff_long: Longitude of the second point.
        miles: If `True`, return miles instead of kilometers.
    """
    _deprecated("osrm_distance", "rancoord.osrm_distance")
    try:
        import requests
    except ImportError as exc:
        msg = (
            "`rancoord.legacy.osrm_distance` requires the optional 'routing' "
            "extra. Install it with `pip install rancoord[routing]`."
        )
        raise ImportError(msg) from exc

    loc = f"{pickup_long},{pickup_lat};{dropoff_long},{dropoff_lat}"
    url = "http://router.project-osrm.org/route/v1/driving/"
    response = requests.get(url + loc, timeout=10.0)
    if response.status_code != 200:
        return {}

    res = response.json()
    distance = res["routes"][0]["distance"]
    km = distance * _KILOMETERS_PER_METER
    if miles:
        km *= _MILES_PER_KILOMETER
    return round(km, 3)


def distance_matrix(
    lat: list[float],
    lon: list[float],
    method: Literal["haversine", "vincenty", "osrm"] = "vincenty",
) -> np.ndarray:
    """Deprecated: distance matrix from parallel `lat`/`lon` lists.

    Args:
        lat: Latitudes.
        lon: Longitudes.
        method: `"haversine"`, `"vincenty"`, or `"osrm"`.
    """
    _deprecated("distance_matrix", "rancoord.distance_matrix")
    fn: Callable[[float, float, float, float, bool], object]
    if method == "haversine":
        fn = haversine_distance
    elif method == "vincenty":
        fn = vincenty_distance
    elif method == "osrm":
        fn = osrm_distance
    else:
        msg = "Invalid method"
        raise ValueError(msg)

    return np.array(
        [[fn(lat[i], lon[i], lat[j], lon[j]) for j in range(len(lat))] for i in range(len(lat))]
    )


def coordinates_randomizer(
    polygon: Polygon = DEFAULT_POLYGON,
    num_locations: int = 10,
    plot: bool = False,
    save: bool = False,
    matrix: bool = False,
) -> tuple[list[float], list[float], np.ndarray]:
    """Deprecated: sample points in a polygon, returning `(lat, lon, distances)`.

    Args:
        polygon: Polygon to sample within. The default reproduces the
            original Lisbon-district polygon, in the historical
            `(latitude, longitude)`-as-`(x, y)` vertex order.
        num_locations: Number of points to generate.
        plot: If `True`, also build (and, per `plot_coordinates`'s legacy
            default, save) a Folium map.
        save: If `True`, also save the coordinates via
            `multiple_formats_saver`.
        matrix: If `True`, also compute a Vincenty distance matrix.

    Returns:
        `(lat, lon, distance_matrix)`, where `distance_matrix` is an all-zero
        `(num_locations, num_locations)` array unless `matrix=True`.
    """
    _deprecated(
        "coordinates_randomizer",
        "rancoord.sample_polygon (+ rancoord.distance_matrix / "
        "rancoord.plot_coordinates as needed)",
    )
    points = sample_polygon(polygon, num_locations, seed=random.randrange(2**32))
    lat = points[:, 0].tolist()
    lon = points[:, 1].tolist()

    dt = np.zeros(shape=(len(lat), len(lat)))
    if plot:
        plot_coordinates(lat, lon)
    if save:
        multiple_formats_saver(lat, lon)
    if matrix:
        dt = distance_matrix(lat, lon)

    return lat, lon, dt
