import csv
import json

import numpy as np
import pytest

from rancoord import (
    provenance,
    sample_uniform,
    save_csv,
    save_geojson,
    save_json,
    save_tsplib,
    save_txt,
)
from rancoord.io import save_xlsx

POINTS = sample_uniform(10, bounds=(0.0, 0.0, 100.0, 100.0), seed=42)


def test_provenance_contents():
    meta = provenance("sample_uniform", seed=42, n=10, bounds=(0, 0, 100, 100))
    assert meta["generator"] == "sample_uniform"
    assert meta["seed"] == 42
    assert meta["parameters"] == {"n": 10, "bounds": (0, 0, 100, 100)}
    assert isinstance(meta["rancoord_version"], str)


def test_save_csv_roundtrip(tmp_path):
    path = tmp_path / "points.csv"
    save_csv(POINTS, path)
    with path.open() as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == ["x", "y"]
    assert len(rows) == len(POINTS) + 1
    assert float(rows[1][0]) == pytest.approx(POINTS[0, 0])


def test_save_csv_missing_parent_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        save_csv(POINTS, tmp_path / "missing_dir" / "points.csv")


def test_save_txt_roundtrip(tmp_path):
    path = tmp_path / "points.txt"
    save_txt(POINTS, path)
    lines = path.read_text().splitlines()
    assert lines[0] == "x\ty"
    assert len(lines) == len(POINTS) + 1


def test_save_json_bare_list(tmp_path):
    path = tmp_path / "points.json"
    save_json(POINTS, path)
    data = json.loads(path.read_text())
    assert isinstance(data, list)
    assert len(data) == len(POINTS)
    assert set(data[0].keys()) == {"x", "y"}


def test_save_json_with_provenance(tmp_path):
    path = tmp_path / "points.json"
    meta = provenance("sample_uniform", seed=42)
    save_json(POINTS, path, provenance=meta)
    data = json.loads(path.read_text())
    assert data["provenance"]["generator"] == "sample_uniform"
    assert len(data["points"]) == len(POINTS)


def test_save_geojson_structure(tmp_path):
    path = tmp_path / "points.geojson"
    save_geojson(POINTS, path)
    data = json.loads(path.read_text())
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) == len(POINTS)
    feature = data["features"][0]
    assert feature["geometry"]["type"] == "Point"
    assert feature["geometry"]["coordinates"] == [POINTS[0, 0], POINTS[0, 1]]


def test_save_geojson_with_provenance(tmp_path):
    path = tmp_path / "points.geojson"
    meta = provenance("sample_uniform", seed=42)
    save_geojson(POINTS, path, provenance=meta)
    data = json.loads(path.read_text())
    assert data["properties"]["generator"] == "sample_uniform"


def test_save_geojson_is_consumable_by_shapely(tmp_path):
    # Independent RFC 7946 consumer: shapely's own geometry constructor,
    # not RanCoord's own writer, confirms the output is standard GeoJSON.
    from shapely.geometry import shape

    path = tmp_path / "points.geojson"
    save_geojson(POINTS, path)
    data = json.loads(path.read_text())
    for feature, (lon, lat) in zip(data["features"], POINTS, strict=True):
        geom = shape(feature["geometry"])
        assert geom.x == pytest.approx(lon)
        assert geom.y == pytest.approx(lat)


def test_save_xlsx_roundtrip(tmp_path):
    openpyxl_or_skip = pytest.importorskip("xlsxwriter")
    assert openpyxl_or_skip is not None
    path = tmp_path / "points.xlsx"
    save_xlsx(POINTS, path)
    assert path.exists()
    assert path.stat().st_size > 0


def test_save_tsplib_euc2d_structure(tmp_path):
    path = tmp_path / "instance.tsp"
    save_tsplib(POINTS, path, name="test-instance")
    text = path.read_text()
    assert "NAME: test-instance" in text
    assert "EDGE_WEIGHT_TYPE: EUC_2D" in text
    assert f"DIMENSION: {len(POINTS)}" in text
    assert text.strip().endswith("EOF")
    node_lines = [line for line in text.splitlines() if line and line[0].isdigit() and " " in line]
    assert len(node_lines) == len(POINTS)


def test_save_tsplib_rejects_bad_edge_weight_type(tmp_path):
    with pytest.raises(ValueError, match="edge_weight_type"):
        save_tsplib(POINTS, tmp_path / "bad.tsp", edge_weight_type="ATT")  # type: ignore[arg-type]


def test_save_tsplib_custom_comment(tmp_path):
    path = tmp_path / "instance.tsp"
    save_tsplib(POINTS, path, comment="custom benchmark instance")
    text = path.read_text()
    assert "COMMENT: custom benchmark instance" in text


def test_save_tsplib_geo_edge_weight_type(tmp_path):
    path = tmp_path / "instance.tsp"
    save_tsplib(POINTS, path, edge_weight_type="GEO")
    text = path.read_text()
    assert "EDGE_WEIGHT_TYPE: GEO" in text


def _tsplib_decode_geo(coord: float) -> float:
    """Reference decoder: TSPLIB95's `RadianGeo`/`parse_degrees`, in degrees."""
    degrees = float(int(coord))
    minutes = coord - degrees
    return degrees + minutes * 5 / 3


@pytest.mark.parametrize(
    ("lat", "lon"),
    [(38.9667, -9.1992), (-33.8667, 151.2167), (0.0, 0.0), (89.5, -179.75)],
)
def test_save_tsplib_geo_roundtrips_through_reference_decoder(tmp_path, lat, lon):
    path = tmp_path / "geo.tsp"
    save_tsplib(np.array([[lat, lon]]), path, edge_weight_type="GEO")
    text = path.read_text()
    node_line = next(line for line in text.splitlines() if line.startswith("1 "))
    written_lat, written_lon = (float(v) for v in node_line.split()[1:])
    assert _tsplib_decode_geo(written_lat) == pytest.approx(lat, abs=1e-4)
    assert _tsplib_decode_geo(written_lon) == pytest.approx(lon, abs=1e-4)


def test_save_tsplib_euc2d_does_not_reencode_coordinates(tmp_path):
    path = tmp_path / "euc.tsp"
    save_tsplib(np.array([[38.9667, -9.1992]]), path, edge_weight_type="EUC_2D")
    text = path.read_text()
    node_line = next(line for line in text.splitlines() if line.startswith("1 "))
    written_x, written_y = (float(v) for v in node_line.split()[1:])
    assert written_x == pytest.approx(38.9667)
    assert written_y == pytest.approx(-9.1992)


def test_save_functions_reject_malformed_points(tmp_path):
    with pytest.raises(ValueError, match="shape"):
        save_csv(np.array([1.0, 2.0, 3.0]), tmp_path / "bad.csv")
