"""Optional OSRM road-network distance adapter.

Requires the optional `routing` extra (`pip install rancoord[routing]`).
No CI or test in this package depends on the public OSRM demo server
being reachable; network tests are mocked by default. Road distance from
OSRM is not a straight-line distance; see `rancoord.distances` for
planar/geodesic metrics.
"""

from __future__ import annotations

from typing import Literal

from ._validation import validate_latitude, validate_longitude

DEFAULT_OSRM_BASE_URL = "https://router.project-osrm.org"
Unit = Literal["km", "mi"]
MILES_PER_KILOMETER = 0.621371


class OSRMError(RuntimeError):
    """Raised when an OSRM request fails or returns no route."""


def osrm_distance(
    point1: tuple[float, float],
    point2: tuple[float, float],
    *,
    unit: Unit = "km",
    base_url: str = DEFAULT_OSRM_BASE_URL,
    timeout: float = 10.0,
) -> float:
    """Compute the road-network driving distance between two points via OSRM.

    Args:
        point1: `(latitude, longitude)` in degrees.
        point2: `(latitude, longitude)` in degrees.
        unit: `"km"` or `"mi"`.
        base_url: Base URL of the OSRM HTTP service. Defaults to the
            public demo server; for anything beyond light manual testing,
            point this at your own OSRM instance.
        timeout: Request timeout in seconds.

    Returns:
        The road driving distance between `point1` and `point2`.

    Raises:
        ImportError: If `requests` is not installed.
        ValueError: If a latitude is outside `[-90, 90]`, a value is
            non-finite, or `unit` is invalid.
        OSRMError: If the HTTP request fails, times out, OSRM returns no
            route, or the response is not a well-formed OSRM route
            response.

    Example:
        >>> import rancoord as rc
        >>> rc.osrm_distance((41.4781, -8.1992), (40.8761, -9.1222))  # doctest: +SKIP
    """
    try:
        import requests
    except ImportError as exc:
        msg = (
            "`osrm_distance` requires the optional 'routing' extra. "
            "Install it with `pip install rancoord[routing]`."
        )
        raise ImportError(msg) from exc

    if unit not in ("km", "mi"):
        msg = f"`unit` must be 'km' or 'mi', got {unit!r}."
        raise ValueError(msg)

    lat1, lon1 = point1
    lat2, lon2 = point2
    validate_latitude([lat1, lat2])
    validate_longitude([lon1, lon2])
    coordinates = f"{lon1},{lat1};{lon2},{lat2}"
    url = f"{base_url}/route/v1/driving/{coordinates}"

    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
    except requests.RequestException as exc:
        msg = f"OSRM request to {base_url!r} failed: {exc}"
        raise OSRMError(msg) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        msg = f"OSRM response from {base_url!r} was not valid JSON: {exc}"
        raise OSRMError(msg) from exc

    if not isinstance(payload, dict) or payload.get("code") != "Ok" or not payload.get("routes"):
        reason = (
            payload.get("message", payload.get("code")) if isinstance(payload, dict) else payload
        )
        msg = f"OSRM returned no route for {point1} -> {point2}: {reason}"
        raise OSRMError(msg)

    try:
        meters = float(payload["routes"][0]["distance"])
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        msg = f"OSRM response from {base_url!r} had an unexpected route structure: {exc}"
        raise OSRMError(msg) from exc

    km = meters / 1000.0
    if unit == "mi":
        return round(km * MILES_PER_KILOMETER, 3)
    return round(km, 3)
