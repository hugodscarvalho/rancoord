import warnings

import numpy as np
import pytest
from shapely.geometry import Point

import rancoord as rc
from rancoord import legacy


def test_coordinates_randomizer_emits_deprecation_warning():
    with pytest.warns(DeprecationWarning, match="coordinates_randomizer"):
        lat, lon, dt = legacy.coordinates_randomizer(num_locations=5)
    assert len(lat) == 5
    assert len(lon) == 5
    assert dt.shape == (5, 5)


def test_coordinates_randomizer_default_polygon_containment():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        lat, lon, _ = legacy.coordinates_randomizer(num_locations=25)
    # Legacy convention: polygon vertices are (lat, lon) as (x, y).
    for point_lat, point_lon in zip(lat, lon, strict=True):
        assert legacy.DEFAULT_POLYGON.covers(Point(point_lat, point_lon))


def test_coordinates_randomizer_matrix_option():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        _lat, _lon, dt = legacy.coordinates_randomizer(num_locations=4, matrix=True)
    assert dt.shape == (4, 4)
    assert np.all(np.diag(dt) == 0.0)


def test_coordinates_randomizer_plot_option(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        legacy.coordinates_randomizer(num_locations=4, plot=True)
    assert list((tmp_path / "maps").glob("map_*.html"))


def test_coordinates_randomizer_save_option(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        legacy.coordinates_randomizer(num_locations=4, save=True)
    assert list((tmp_path / "coordinates").glob("coordinates_*.json"))


def test_legacy_plot_coordinates_without_saving(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.warns(DeprecationWarning, match="plot_coordinates"):
        map_ = legacy.plot_coordinates([38.7, 41.1], [-9.1, -8.6], save=False)
    assert map_.__class__.__name__ == "Map"
    assert not (tmp_path / "maps").exists()


def test_legacy_plot_coordinates_default_tiles_are_credential_free(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.warns(DeprecationWarning, match="plot_coordinates"):
        map_ = legacy.plot_coordinates([38.7, 41.1], [-9.1, -8.6], save=False)
    html = map_.get_root().render().lower()
    assert "openstreetmap" in html
    assert "cartodb" not in html


def test_legacy_plot_coordinates_missing_dependency_message(monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "folium", None)
    with (
        pytest.warns(DeprecationWarning, match="plot_coordinates"),
        pytest.raises(ImportError, match="visualization"),
    ):
        legacy.plot_coordinates([38.7], [-9.1])


def test_legacy_haversine_matches_original_constant():
    with pytest.warns(DeprecationWarning, match="haversine_distance"):
        legacy_km = legacy.haversine_distance(38.7223, -9.1393, 41.1579, -8.6291)
    # Legacy path uses the equatorial radius (6378.137 km), not the modern
    # mean-radius constant, for bit-for-bit historical output parity.
    modern_km = rc.haversine_distance((38.7223, -9.1393), (41.1579, -8.6291))
    assert legacy_km != modern_km
    assert legacy_km == pytest.approx(modern_km * (6378.137 / 6371.0088), rel=1e-4)


def test_legacy_haversine_miles():
    with pytest.warns(DeprecationWarning, match="haversine_distance"):
        km = legacy.haversine_distance(38.7223, -9.1393, 41.1579, -8.6291)
    with pytest.warns(DeprecationWarning, match="haversine_distance"):
        miles = legacy.haversine_distance(38.7223, -9.1393, 41.1579, -8.6291, miles=True)
    assert miles == pytest.approx(km * 0.621371, abs=1e-2)


def test_legacy_vincenty_handles_equatorial_zero_division_guard():
    # Two equatorial points (lat=0) drive cos_sq_alpha to exactly 0.0,
    # exercising the ZeroDivisionError guard around cos_2sigma_m.
    with pytest.warns(DeprecationWarning, match="vincenty_distance"):
        km = legacy.vincenty_distance(0.0, -10.0, 0.0, 10.0)
    assert km is not None
    assert km > 0.0


def test_legacy_vincenty_miles():
    with pytest.warns(DeprecationWarning, match="vincenty_distance"):
        km = legacy.vincenty_distance(38.7223, -9.1393, 41.1579, -8.6291)
    with pytest.warns(DeprecationWarning, match="vincenty_distance"):
        miles = legacy.vincenty_distance(38.7223, -9.1393, 41.1579, -8.6291, miles=True)
    assert miles == pytest.approx(km * 0.621371, abs=1e-2)


def test_legacy_vincenty_matches_geodesic_closely():
    with pytest.warns(DeprecationWarning, match="vincenty_distance"):
        vincenty_km = legacy.vincenty_distance(38.7223, -9.1393, 41.1579, -8.6291)
    geodesic_km = rc.geodesic_distance((38.7223, -9.1393), (41.1579, -8.6291))
    assert vincenty_km == pytest.approx(geodesic_km, abs=0.1)


def test_legacy_vincenty_returns_zero_for_identical_points():
    with pytest.warns(DeprecationWarning, match="vincenty_distance"):
        assert legacy.vincenty_distance(38.0, -9.0, 38.0, -9.0) == 0.0


def test_legacy_nominatim_geocoder_returns_raw_strings(monkeypatch):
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
    with pytest.warns(DeprecationWarning, match="nominatim_geocoder"):
        bbox = legacy.nominatim_geocoder("Braga, Portugal")
    # Historical behavior: raw strings, not floats.
    assert bbox == ["38.5", "39.0", "-9.5", "-9.0"]
    assert all(isinstance(v, str) for v in bbox)


def test_legacy_nominatim_geocoder_raises_on_no_match(monkeypatch):
    class FakeGeolocator:
        def __init__(self, *args, **kwargs):
            pass

        def geocode(self, *args, **kwargs):
            return None

    import geopy.geocoders

    monkeypatch.setattr(geopy.geocoders, "Nominatim", FakeGeolocator)
    with (
        pytest.warns(DeprecationWarning, match="nominatim_geocoder"),
        pytest.raises(ValueError, match="was not found"),
    ):
        legacy.nominatim_geocoder("totally-not-a-real-place-xyz")


def test_legacy_nominatim_geocoder_missing_dependency_message(monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "geopy", None)
    monkeypatch.setitem(sys.modules, "geopy.geocoders", None)
    with (
        pytest.warns(DeprecationWarning, match="nominatim_geocoder"),
        pytest.raises(ImportError, match="geocoding"),
    ):
        legacy.nominatim_geocoder("Braga, Portugal")


def test_legacy_polygon_from_boundingbox_uses_lat_lon_order():
    bbox = ["38.5", "39.0", "-9.5", "-9.0"]
    with pytest.warns(DeprecationWarning, match="polygon_from_boundingbox"):
        polygon = legacy.polygon_from_boundingbox(bbox)
    # Historical (lat, lon)-as-(x, y) order: x ranges over latitude.
    min_x, _min_y, max_x, _max_y = polygon.bounds
    assert min_x == pytest.approx(38.5)
    assert max_x == pytest.approx(39.0)


def test_modern_polygon_from_boundingbox_uses_standard_order():
    bbox = rc.BoundingBox(min_lat=38.5, max_lat=39.0, min_lon=-9.5, max_lon=-9.0)
    polygon = rc.polygon_from_boundingbox(bbox)
    # Standard (lon, lat)-as-(x, y) order: x ranges over longitude.
    min_x, min_y, max_x, max_y = polygon.bounds
    assert (min_x, min_y, max_x, max_y) == pytest.approx((-9.5, 38.5, -9.0, 39.0))


def test_legacy_multiple_formats_saver_creates_timestamped_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.warns(DeprecationWarning, match="multiple_formats_saver"):
        legacy.multiple_formats_saver([1.0, 2.0], [3.0, 4.0], dir_name="out")
    files = list((tmp_path / "out").glob("coordinates_*.json"))
    assert len(files) == 1


def test_legacy_create_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.warns(DeprecationWarning, match="create_dir"):
        legacy.create_dir("some_dir")
    assert (tmp_path / "some_dir").is_dir()


def test_legacy_list_average():
    with pytest.warns(DeprecationWarning, match="list_average"):
        assert legacy.list_average([1, 2, 2, 3, 6, 7]) == pytest.approx(21 / 6)


def test_legacy_vincenty_fails_to_converge_near_antipodal_points():
    with pytest.warns(DeprecationWarning, match="vincenty_distance"):
        result = legacy.vincenty_distance(0.0, 0.0, 0.1, 179.9)
    assert result is None


@pytest.mark.parametrize("file_format", ["csv", "txt", "xlsx"])
def test_legacy_multiple_formats_saver_other_formats(tmp_path, monkeypatch, file_format):
    monkeypatch.chdir(tmp_path)
    with pytest.warns(DeprecationWarning, match="multiple_formats_saver"):
        legacy.multiple_formats_saver(
            [1.0, 2.0], [3.0, 4.0], dir_name="out", file_format=file_format
        )
    files = list((tmp_path / "out").glob(f"coordinates_*.{file_format}"))
    assert len(files) == 1


def test_legacy_multiple_formats_saver_rejects_mismatched_lengths():
    with pytest.raises(ValueError, match="same length"):
        legacy.multiple_formats_saver([1.0, 2.0], [3.0])


def test_legacy_multiple_formats_saver_rejects_empty_lat():
    with pytest.raises(ValueError, match="latitude list"):
        legacy.multiple_formats_saver([], [])


def test_legacy_multiple_formats_saver_rejects_empty_lon():
    with pytest.raises(ValueError, match="longitude list"):
        legacy.multiple_formats_saver([1.0], [])


def test_legacy_multiple_formats_saver_rejects_bad_columns_length():
    with pytest.raises(ValueError, match="two elements"):
        legacy.multiple_formats_saver([1.0], [2.0], columns=["Lat", "Lon", "Extra"])


def test_legacy_multiple_formats_saver_rejects_bad_file_format():
    with pytest.raises(ValueError, match="file format"):
        legacy.multiple_formats_saver([1.0], [2.0], file_format="parquet")


def test_legacy_multiple_formats_saver_xlsx_missing_dependency_message(tmp_path, monkeypatch):
    import sys

    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(sys.modules, "xlsxwriter", None)
    with (
        pytest.warns(DeprecationWarning, match="multiple_formats_saver"),
        pytest.raises(ImportError, match="excel"),
    ):
        legacy.multiple_formats_saver([1.0], [2.0], file_format="xlsx")


def test_legacy_osrm_distance_mocked_success(monkeypatch):
    class FakeResponse:
        status_code = 200

        def json(self):
            return {"routes": [{"distance": 10_000.0}]}

    import requests

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    with pytest.warns(DeprecationWarning, match="osrm_distance"):
        km = legacy.osrm_distance(38.7, -9.1, 41.1, -8.6)
    assert km == pytest.approx(10.0)


def test_legacy_osrm_distance_missing_dependency_message(monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "requests", None)
    with (
        pytest.warns(DeprecationWarning, match="osrm_distance"),
        pytest.raises(ImportError, match="routing"),
    ):
        legacy.osrm_distance(38.7, -9.1, 41.1, -8.6)


def test_legacy_osrm_distance_miles(monkeypatch):
    class FakeResponse:
        status_code = 200

        def json(self):
            return {"routes": [{"distance": 10_000.0}]}

    import requests

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    with pytest.warns(DeprecationWarning, match="osrm_distance"):
        miles = legacy.osrm_distance(38.7, -9.1, 41.1, -8.6, miles=True)
    assert miles == pytest.approx(10.0 * 0.621371, abs=1e-2)


def test_legacy_osrm_distance_returns_empty_dict_on_failure(monkeypatch):
    class FakeResponse:
        status_code = 500

        def json(self):
            return {}

    import requests

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    with pytest.warns(DeprecationWarning, match="osrm_distance"):
        result = legacy.osrm_distance(38.7, -9.1, 41.1, -8.6)
    assert result == {}


def test_legacy_distance_matrix_haversine():
    with pytest.warns(DeprecationWarning, match="distance_matrix"):
        dt = legacy.distance_matrix([38.7, 41.1], [-9.1, -8.6], method="haversine")
    assert dt.shape == (2, 2)
    assert dt[0, 0] == 0.0


def test_legacy_distance_matrix_osrm(monkeypatch):
    class FakeResponse:
        status_code = 200

        def json(self):
            return {"routes": [{"distance": 10_000.0}]}

    import requests

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeResponse())
    with pytest.warns(DeprecationWarning, match="distance_matrix"):
        dt = legacy.distance_matrix([38.7, 41.1], [-9.1, -8.6], method="osrm")
    assert dt.shape == (2, 2)
    assert np.all(dt == pytest.approx(10.0))


def test_legacy_distance_matrix_rejects_invalid_method():
    with (
        pytest.warns(DeprecationWarning, match="distance_matrix"),
        pytest.raises(ValueError, match="Invalid method"),
    ):
        legacy.distance_matrix([38.7], [-9.1], method="not-a-method")


def test_legacy_plot_coordinates_saves_by_default(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.warns(DeprecationWarning, match="plot_coordinates"):
        map_ = legacy.plot_coordinates([38.7, 41.1], [-9.1, -8.6])
    assert map_.__class__.__name__ == "Map"
    assert list((tmp_path / "maps").glob("map_*.html"))
