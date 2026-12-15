import numpy as np
import pytest

from rancoord import (
    distance_matrix,
    euclidean_distance,
    geodesic_distance,
    haversine_distance,
    manhattan_distance,
    pairwise_distances,
    sample_uniform,
)
from rancoord.distances import EARTH_RADIUS_KM

LISBON = (38.7223, -9.1393)
PORTO = (41.1579, -8.6291)


def test_euclidean_distance():
    assert euclidean_distance((0.0, 0.0), (3.0, 4.0)) == 5.0


def test_manhattan_distance():
    assert manhattan_distance((0.0, 0.0), (3.0, 4.0)) == 7.0


def test_haversine_distance_zero_for_identical_points():
    assert haversine_distance(LISBON, LISBON) == 0.0


def test_haversine_rejects_invalid_latitude():
    with pytest.raises(ValueError, match="-90, 90"):
        haversine_distance((91.0, 0.0), (0.0, 0.0))


def test_haversine_distance_handles_near_antipodal_points():
    # For this pair, the haversine intermediate value `a` overshoots 1.0 by a
    # few ULP due to floating-point rounding; `sqrt(a)` does not always
    # round back down, so an unclamped `asin(sqrt(a))` raises "math domain
    # error" instead of returning the (correct, near-half-circumference)
    # distance.
    point1 = (58.771134607318544, -141.40613226929068)
    point2 = (-58.77113460724238, 38.593867730423845)
    result = haversine_distance(point1, point2)
    assert result == pytest.approx(20015.114, abs=0.01)


def test_haversine_distance_exactly_antipodal_points():
    result = haversine_distance((0.0, 0.0), (0.0, 180.0))
    assert result == pytest.approx(np.pi * EARTH_RADIUS_KM, abs=0.01)


def test_haversine_unit_conversion_consistent():
    km = haversine_distance(LISBON, PORTO, unit="km")
    mi = haversine_distance(LISBON, PORTO, unit="mi")
    assert mi < km
    assert mi == pytest.approx(km * 0.621371, abs=1e-2)


def test_geodesic_distance_zero_for_identical_points():
    assert geodesic_distance(LISBON, LISBON) == 0.0


def test_geodesic_distance_close_to_haversine_for_moderate_distance():
    h = haversine_distance(LISBON, PORTO)
    g = geodesic_distance(LISBON, PORTO)
    # Spherical vs. ellipsoidal should agree to within a fraction of a percent
    # for a ~300km mid-latitude distance.
    assert g == pytest.approx(h, rel=0.01)


def test_geodesic_distance_handles_near_antipodal_points():
    # The historical Vincenty implementation fails to converge (returns
    # None) for this near-antipodal pair (see test_legacy.py); geographiclib
    # must not.
    result = geodesic_distance((0.0, 0.0), (0.1, 179.9))
    assert result > 0.0


@pytest.mark.parametrize("metric", ["euclidean", "manhattan"])
def test_distance_matrix_planar_properties(metric):
    points = sample_uniform(20, bounds=(0.0, 0.0, 100.0, 100.0), seed=1)
    matrix = distance_matrix(points, metric=metric)
    assert matrix.shape == (20, 20)
    assert np.allclose(np.diag(matrix), 0.0)
    assert np.allclose(matrix, matrix.T)
    assert np.all(matrix >= 0.0)


def test_distance_matrix_geographic_properties():
    points = np.array([LISBON, PORTO, (37.0194, -7.9304)])
    matrix = distance_matrix(points, metric="haversine")
    assert matrix.shape == (3, 3)
    assert np.allclose(np.diag(matrix), 0.0)
    assert np.allclose(matrix, matrix.T)


def test_pairwise_distances_rectangular_shape():
    a = sample_uniform(5, bounds=(0.0, 0.0, 10.0, 10.0), seed=2)
    b = sample_uniform(3, bounds=(0.0, 0.0, 10.0, 10.0), seed=3)
    matrix = pairwise_distances(a, b, metric="euclidean")
    assert matrix.shape == (5, 3)


def test_distance_matrix_rejects_invalid_metric():
    points = sample_uniform(5, bounds=(0.0, 0.0, 10.0, 10.0), seed=4)
    with pytest.raises(ValueError, match="metric"):
        distance_matrix(points, metric="not-a-metric")  # type: ignore[arg-type]


def test_haversine_rejects_invalid_unit():
    with pytest.raises(ValueError, match="unit"):
        haversine_distance(LISBON, PORTO, unit="parsecs")  # type: ignore[arg-type]


def test_pairwise_distances_geodesic_matches_haversine_closely():
    a = np.array([LISBON])
    b = np.array([PORTO])
    geodesic_matrix = pairwise_distances(a, b, metric="geodesic")
    haversine_matrix = pairwise_distances(a, b, metric="haversine")
    assert geodesic_matrix.shape == (1, 1)
    assert geodesic_matrix[0, 0] == pytest.approx(haversine_matrix[0, 0], rel=0.01)


def test_pairwise_distances_geodesic_rejects_invalid_latitude():
    with pytest.raises(ValueError, match="-90, 90"):
        pairwise_distances(np.array([[91.0, 0.0]]), np.array([LISBON]), metric="geodesic")
