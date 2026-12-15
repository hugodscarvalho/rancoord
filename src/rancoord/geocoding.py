"""Optional Nominatim geocoding helpers.

Requires the optional `geocoding` extra (`pip install rancoord[geocoding]`).
Nominatim's public instance is operated by the OpenStreetMap Foundation
under a usage policy (no heavy bulk automation, identifying User-Agent
required); see https://operations.osmfoundation.org/policies/nominatim/.
RanCoord does not automate repeated or bulk geocoding on your behalf.
"""

from __future__ import annotations

from typing import NamedTuple

from shapely.geometry import Polygon


class BoundingBox(NamedTuple):
    """A geographic bounding box, as returned by `nominatim_geocoder`."""

    min_lat: float
    max_lat: float
    min_lon: float
    max_lon: float


def nominatim_geocoder(
    address: str,
    *,
    user_agent: str = "rancoord",
    timeout: float = 10.0,
) -> BoundingBox:
    """Geocode an address via Nominatim and return its bounding box.

    Args:
        address: Free-text address or place name to geocode.
        user_agent: Identifying `User-Agent` sent to Nominatim, per OSMF
            policy. Override with an identifier for your own application.
        timeout: Request timeout in seconds.

    Returns:
        The `BoundingBox` of the matched location.

    Raises:
        ImportError: If `geopy` is not installed.
        ValueError: If no location matches `address`.

    Example:
        >>> import rancoord as rc
        >>> bbox = rc.nominatim_geocoder("Braga, Portugal")  # doctest: +SKIP
    """
    try:
        from geopy.geocoders import Nominatim
    except ImportError as exc:
        msg = (
            "`nominatim_geocoder` requires the optional 'geocoding' extra. "
            "Install it with `pip install rancoord[geocoding]`."
        )
        raise ImportError(msg) from exc

    geolocator = Nominatim(user_agent=user_agent, timeout=timeout)
    location = geolocator.geocode(
        address,
        exactly_one=True,
        language="english",
        namedetails=True,
        addressdetails=True,
    )
    if location is None:
        msg = f"No location found for address {address!r}."
        raise ValueError(msg)

    min_lat, max_lat, min_lon, max_lon = (float(v) for v in location.raw["boundingbox"])
    return BoundingBox(min_lat, max_lat, min_lon, max_lon)


def polygon_from_boundingbox(bounding_box: BoundingBox) -> Polygon:
    """Build a standard `(longitude, latitude)`-ordered polygon from a bounding box.

    Args:
        bounding_box: A `BoundingBox`, e.g. from `nominatim_geocoder`.

    Returns:
        A rectangular `shapely.Polygon` whose vertices follow the standard
        GIS/Shapely `(x, y)` = `(longitude, latitude)` convention.

    Example:
        >>> import rancoord as rc
        >>> bbox = rc.BoundingBox(38.5, 39.0, -9.5, -9.0)
        >>> polygon = rc.polygon_from_boundingbox(bbox)
        >>> list(polygon.bounds)
        [-9.5, 38.5, -9.0, 39.0]
    """
    min_lat, max_lat, min_lon, max_lon = bounding_box
    return Polygon(
        [
            (min_lon, min_lat),
            (max_lon, min_lat),
            (max_lon, max_lat),
            (min_lon, max_lat),
        ]
    )
