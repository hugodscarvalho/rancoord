import numpy as np
import pytest

from rancoord.coordinates import reorder_coordinates


def test_reorder_coordinates_swaps_columns():
    out = reorder_coordinates([(41.5, -8.4)], source_order="latlon", target_order="lonlat")
    assert out.tolist() == [[-8.4, 41.5]]


def test_reorder_coordinates_is_its_own_inverse():
    points = [(41.5, -8.4), (38.7, -9.1)]
    swapped = reorder_coordinates(points, source_order="latlon", target_order="lonlat")
    back = reorder_coordinates(swapped, source_order="lonlat", target_order="latlon")
    assert back.tolist() == [list(p) for p in points]


def test_reorder_coordinates_same_order_is_noop():
    points = [(41.5, -8.4)]
    out = reorder_coordinates(points, source_order="latlon", target_order="latlon")
    assert out.tolist() == [list(p) for p in points]


def test_reorder_coordinates_does_not_mutate_input():
    points = np.array([(41.5, -8.4)])
    reorder_coordinates(points, source_order="latlon", target_order="lonlat")
    assert points.tolist() == [[41.5, -8.4]]


def test_reorder_coordinates_rejects_invalid_source_order():
    with pytest.raises(ValueError, match="source_order"):
        reorder_coordinates([(0.0, 0.0)], source_order="xy", target_order="latlon")  # type: ignore[arg-type]


def test_reorder_coordinates_rejects_invalid_target_order():
    with pytest.raises(ValueError, match="target_order"):
        reorder_coordinates([(0.0, 0.0)], source_order="latlon", target_order="xy")  # type: ignore[arg-type]


def test_reorder_coordinates_rejects_malformed_points():
    with pytest.raises(ValueError, match="shape"):
        reorder_coordinates([(0.0, 0.0, 0.0)], source_order="latlon", target_order="lonlat")


def test_reorder_coordinates_accepts_empty():
    out = reorder_coordinates(np.empty((0, 2)), source_order="latlon", target_order="lonlat")
    assert out.shape == (0, 2)
