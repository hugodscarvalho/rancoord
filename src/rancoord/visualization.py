"""Optional Folium map visualization.

Requires the optional `visualization` extra
(`pip install rancoord[visualization]`). `plot_coordinates` never writes
to disk; call `.save(path)` on the returned map explicitly if you want a
file.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from numpy.typing import ArrayLike

from ._validation import as_point_array, validate_latitude, validate_longitude

if TYPE_CHECKING:
    import folium


#: Default basemap tile provider for `plot_coordinates`. OpenStreetMap's
#: standard tile layer requires no API key or account, unlike Folium's
#: previous default ("CartoDB positron"), which now needs a registered
#: CartoDB API key and emits a `FutureWarning` without one.
DEFAULT_TILES = "OpenStreetMap"


def plot_coordinates(
    points: ArrayLike,
    *,
    zoom: int = 11,
    tiles: str = DEFAULT_TILES,
    attr: str | None = None,
) -> folium.Map:
    """Plot `(latitude, longitude)` points on an interactive Folium map.

    Args:
        points: `(n, 2)` array-like of `(latitude, longitude)` points in
            degrees.
        zoom: Initial zoom level.
        tiles: Basemap tile provider, forwarded to `folium.Map`. Accepts
            any value Folium itself accepts: a built-in provider name
            (e.g. `"OpenStreetMap"`, the default), or a custom XYZ tile
            URL template. Using a custom URL template requires `attr`.
        attr: Attribution string for a custom `tiles` URL template.
            Required by Folium when `tiles` is a URL rather than a
            built-in provider name; ignored otherwise.

    Returns:
        A `folium.Map` centered on the mean of `points`, with one marker
        per point. The map is not saved; call `map_.save("path.html")` if
        you want a file.

    Raises:
        ImportError: If `folium` is not installed.
        ValueError: If `points` is empty or malformed, or a latitude is
            outside `[-90, 90]`.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_uniform(10, bounds=(38.7, -9.3, 38.9, -9.0), seed=42)
        >>> map_ = rc.plot_coordinates(points)  # doctest: +SKIP
        >>> map_.save("map.html")  # doctest: +SKIP
    """
    try:
        import folium as folium_module
    except ImportError as exc:
        msg = (
            "`plot_coordinates` requires the optional 'visualization' extra. "
            "Install it with `pip install rancoord[visualization]`."
        )
        raise ImportError(msg) from exc

    arr = as_point_array(points)
    if arr.shape[0] == 0:
        msg = "`points` must contain at least one point."
        raise ValueError(msg)
    validate_latitude(arr[:, 0])
    validate_longitude(arr[:, 1])

    center = arr.mean(axis=0)
    map_ = folium_module.Map(
        location=[center[0], center[1]],
        zoom_start=zoom,
        tiles=tiles,
        attr=attr,
    )
    for lat, lon in arr:
        folium_module.Marker([lat, lon]).add_to(map_)
    return map_
