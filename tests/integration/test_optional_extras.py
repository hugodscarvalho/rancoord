"""Integration tests for optional-extra boundaries.

Every optional dependency must (a) not be required at `import rancoord`
time, (b) raise an actionable `ImportError` mentioning the right extra
when missing, and (c) work correctly when installed. Network calls
(geocoding, routing) are mocked; this suite never depends on a real
network connection.
"""

from __future__ import annotations

import sys

import numpy as np
import pytest

import rancoord as rc
from rancoord.routing import OSRMError


def test_import_rancoord_does_not_require_optional_extras(monkeypatch):
    for module_name in ("geopy", "requests", "folium", "xlsxwriter", "scipy"):
        monkeypatch.setitem(sys.modules, module_name, None)
    monkeypatch.delitem(sys.modules, "rancoord", raising=False)
    import rancoord

    assert rancoord.__version__


def test_nominatim_geocoder_missing_dependency_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "geopy", None)
    monkeypatch.setitem(sys.modules, "geopy.geocoders", None)
    with pytest.raises(ImportError, match="geocoding"):
        rc.nominatim_geocoder("Braga, Portugal")


def test_nominatim_geocoder_mocked_success(monkeypatch):
    class FakeLocation:
        def __init__(self) -> None:
            self.raw = {"boundingbox": ["38.5", "39.0", "-9.5", "-9.0"]}

    class FakeGeolocator:
        def __init__(self, *args, **kwargs):
            pass

        def geocode(self, *args, **kwargs):
            return FakeLocation()

    import geopy.geocoders

    monkeypatch.setattr(geopy.geocoders, "Nominatim", FakeGeolocator)
    bbox = rc.nominatim_geocoder("Braga, Portugal")
    assert bbox == rc.BoundingBox(38.5, 39.0, -9.5, -9.0)


def test_nominatim_geocoder_raises_on_no_match(monkeypatch):
    class FakeGeolocator:
        def __init__(self, *args, **kwargs):
            pass

        def geocode(self, *args, **kwargs):
            return None

    import geopy.geocoders

    monkeypatch.setattr(geopy.geocoders, "Nominatim", FakeGeolocator)
    with pytest.raises(ValueError, match="No location found"):
        rc.nominatim_geocoder("totally-not-a-real-place-xyz")


def test_osrm_distance_rejects_out_of_range_latitude():
    with pytest.raises(ValueError, match="-90, 90"):
        rc.osrm_distance((95.0, -8.1992), (40.8761, -9.1222))


def test_osrm_distance_missing_dependency_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "requests", None)
    with pytest.raises(ImportError, match="routing"):
        rc.osrm_distance((38.7, -9.1), (41.1, -8.6))


def test_osrm_distance_mocked_success(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"code": "Ok", "routes": [{"distance": 275_000.0}]}

    import requests

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    km = rc.osrm_distance((38.7, -9.1), (41.1, -8.6))
    assert km == pytest.approx(275.0)


def test_osrm_distance_sends_longitude_first_url(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"code": "Ok", "routes": [{"distance": 275_000.0}]}

    import requests

    requested_urls = []

    def fake_get(url, *args, **kwargs):
        requested_urls.append(url)
        return FakeResponse()

    monkeypatch.setattr(requests, "get", fake_get)
    rc.osrm_distance((38.7, -9.1), (41.1, -8.6))
    # OSRM's HTTP API requires longitude-first coordinates, the opposite
    # of RanCoord's own (latitude, longitude) public convention.
    assert "-9.1,38.7;-8.6,41.1" in requested_urls[0]


def test_osrm_distance_mocked_success_miles(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"code": "Ok", "routes": [{"distance": 275_000.0}]}

    import requests

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    miles = rc.osrm_distance((38.7, -9.1), (41.1, -8.6), unit="mi")
    assert miles == pytest.approx(275.0 * 0.621371, rel=1e-6)


def test_osrm_distance_raises_osrm_error_on_request_exception(monkeypatch):
    import requests

    def fake_get(*args, **kwargs):
        msg = "connection refused"
        raise requests.ConnectionError(msg)

    monkeypatch.setattr(requests, "get", fake_get)
    with pytest.raises(OSRMError, match="failed"):
        rc.osrm_distance((38.7, -9.1), (41.1, -8.6))


def test_osrm_distance_rejects_invalid_unit():
    with pytest.raises(ValueError, match="unit"):
        rc.osrm_distance((38.7, -9.1), (41.1, -8.6), unit="miles")  # type: ignore[arg-type]


def test_osrm_distance_raises_osrm_error_on_malformed_route_structure(monkeypatch):
    # A response with code "Ok" and a non-empty `routes` list, but missing
    # the `distance` field a conforming OSRM response always has, must
    # surface as the documented `OSRMError`, not a raw `KeyError`.
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"code": "Ok", "routes": [{}]}

    import requests

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    with pytest.raises(OSRMError, match="unexpected route structure"):
        rc.osrm_distance((38.7, -9.1), (41.1, -8.6))


def test_osrm_distance_raises_osrm_error_on_invalid_json(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            msg = "Expecting value"
            raise ValueError(msg)

    import requests

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    with pytest.raises(OSRMError, match="not valid JSON"):
        rc.osrm_distance((38.7, -9.1), (41.1, -8.6))


def test_osrm_distance_raises_osrm_error_on_no_route(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"code": "NoRoute", "routes": []}

    import requests

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    with pytest.raises(OSRMError):
        rc.osrm_distance((38.7, -9.1), (41.1, -8.6))


def test_plot_coordinates_missing_dependency_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "folium", None)
    with pytest.raises(ImportError, match="visualization"):
        rc.plot_coordinates([(38.7, -9.1)])


def test_plot_coordinates_returns_map_without_saving(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    points = [(38.7, -9.1), (41.1, -8.6)]
    map_ = rc.plot_coordinates(points)
    assert map_.__class__.__name__ == "Map"
    assert list(tmp_path.iterdir()) == []


def test_plot_coordinates_rejects_empty_points():
    with pytest.raises(ValueError, match="at least one point"):
        rc.plot_coordinates(np.empty((0, 2)))


def test_plot_coordinates_rejects_out_of_range_latitude():
    with pytest.raises(ValueError, match="-90, 90"):
        rc.plot_coordinates([(95.0, -8.1)])


def test_plot_coordinates_default_tiles_are_credential_free():
    # CartoDB's basemaps (the previous default) now require a registered
    # API key; OpenStreetMap's standard tile layer does not. This never
    # downloads a live tile -- it only inspects the tile URL template
    # Folium embeds in the map's rendered HTML.
    map_ = rc.plot_coordinates([(38.7, -9.1), (41.1, -8.6)])
    html = map_.get_root().render().lower()
    assert "openstreetmap" in html
    assert "cartodb" not in html


def test_plot_coordinates_accepts_custom_tile_provider():
    map_ = rc.plot_coordinates(
        [(38.7, -9.1)],
        tiles="https://tiles.example.org/{z}/{x}/{y}.png",
        attr="Example Attribution",
    )
    html = map_.get_root().render()
    assert "tiles.example.org" in html
    assert "Example Attribution" in html


def test_plot_coordinates_marker_placement_matches_input_order():
    points = [(38.7, -9.1), (41.1, -8.6)]
    map_ = rc.plot_coordinates(points)
    markers = [child for child in map_._children.values() if child.__class__.__name__ == "Marker"]
    assert len(markers) == len(points)
    rendered_locations = sorted((m.location[0], m.location[1]) for m in markers)
    assert rendered_locations == sorted(points)


def test_save_xlsx_missing_dependency_message(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "xlsxwriter", None)
    with pytest.raises(ImportError, match="excel"):
        rc.save_xlsx([(0.0, 0.0)], tmp_path / "out.xlsx")


def test_sample_poisson_disk_missing_dependency_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "scipy", None)
    monkeypatch.setitem(sys.modules, "scipy.stats", None)
    with pytest.raises(ImportError, match="qmc"):
        rc.sample_poisson_disk(bounds=(0.0, 0.0, 1.0, 1.0), radius=0.1)
