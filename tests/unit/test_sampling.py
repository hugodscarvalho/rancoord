import numpy as np
import pytest
from shapely.geometry import MultiPolygon, Point, Polygon

from rancoord import (
    sample_clusters,
    sample_grid,
    sample_halton,
    sample_latin_hypercube,
    sample_poisson_disk,
    sample_polygon,
    sample_sobol,
    sample_stratified,
    sample_uniform,
)
from rancoord._rng import resolve_rng

BOUNDS = (0.0, 0.0, 10.0, 20.0)


def test_sample_uniform_shape_and_bounds():
    points = sample_uniform(500, bounds=BOUNDS, seed=42)
    assert points.shape == (500, 2)
    assert np.all(points[:, 0] >= BOUNDS[0])
    assert np.all(points[:, 0] <= BOUNDS[2])
    assert np.all(points[:, 1] >= BOUNDS[1])
    assert np.all(points[:, 1] <= BOUNDS[3])


def test_sample_uniform_zero_points():
    points = sample_uniform(0, bounds=BOUNDS, seed=1)
    assert points.shape == (0, 2)


def test_sample_uniform_reproducible_with_seed():
    a = sample_uniform(50, bounds=BOUNDS, seed=123)
    b = sample_uniform(50, bounds=BOUNDS, seed=123)
    assert np.array_equal(a, b)


def test_sample_uniform_reproducible_with_rng():
    a = sample_uniform(50, bounds=BOUNDS, rng=resolve_rng(seed=7))
    b = sample_uniform(50, bounds=BOUNDS, rng=resolve_rng(seed=7))
    assert np.array_equal(a, b)


def test_resolve_rng_rejects_both_seed_and_rng():
    with pytest.raises(ValueError, match="either"):
        resolve_rng(seed=1, rng=np.random.default_rng(1))


def test_sample_uniform_rejects_negative_n():
    with pytest.raises(ValueError, match="non-negative"):
        sample_uniform(-1, bounds=BOUNDS)


def test_sample_uniform_rejects_degenerate_bounds():
    with pytest.raises(ValueError, match="bounds"):
        sample_uniform(10, bounds=(1.0, 0.0, 0.0, 1.0))


def test_sample_polygon_convex_containment():
    region = Polygon([(0, 0), (4, 0), (4, 3), (0, 3)])
    points = sample_polygon(region, n=300, seed=1)
    assert points.shape == (300, 2)
    assert all(region.covers(Point(p)) for p in points)


def test_sample_polygon_concave_containment():
    # "C"-shaped concave polygon.
    region = Polygon([(0, 0), (4, 0), (4, 1), (1, 1), (1, 3), (4, 3), (4, 4), (0, 4)])
    points = sample_polygon(region, n=400, seed=2)
    assert all(region.covers(Point(p)) for p in points)


def test_sample_polygon_respects_holes():
    exterior = [(0, 0), (10, 0), (10, 10), (0, 10)]
    hole = [(4, 4), (6, 4), (6, 6), (4, 6)]
    region = Polygon(exterior, holes=[hole])
    hole_polygon = Polygon(hole)

    points = sample_polygon(region, n=2000, seed=3)
    assert all(region.covers(Point(p)) for p in points)
    assert not any(hole_polygon.covers(Point(p)) for p in points)


def test_sample_polygon_multipolygon():
    region = MultiPolygon(
        [
            Polygon([(0, 0), (1, 0), (1, 1), (0, 1)]),
            Polygon([(10, 10), (12, 10), (12, 12), (10, 12)]),
        ]
    )
    points = sample_polygon(region, n=500, seed=4)
    assert all(region.covers(Point(p)) for p in points)
    # Both components should get samples roughly proportional to area (equal here).
    left = np.sum(points[:, 0] < 5)
    right = np.sum(points[:, 0] >= 5)
    assert left > 0
    assert right > 0


def test_sample_polygon_rejects_empty_geometry():
    with pytest.raises(ValueError, match="empty"):
        sample_polygon(Polygon(), n=1)


def test_sample_polygon_rejects_non_polygon_type():
    with pytest.raises(TypeError):
        sample_polygon(Point(0, 0), n=1)  # type: ignore[arg-type]


def test_sample_polygon_rejects_invalid_geometry():
    # Self-intersecting "bowtie" polygon.
    bowtie = Polygon([(0, 0), (4, 4), (4, 0), (0, 4)])
    with pytest.raises(ValueError, match="not a valid geometry"):
        sample_polygon(bowtie, n=1)


def test_triangulate_raises_when_no_triangles_produced(monkeypatch):
    from shapely.geometry import GeometryCollection

    from rancoord import sampling

    monkeypatch.setattr(
        sampling, "constrained_delaunay_triangles", lambda geometry: GeometryCollection()
    )
    region = Polygon([(0, 0), (4, 0), (4, 3), (0, 3)])
    with pytest.raises(ValueError, match="Could not triangulate"):
        sampling._triangulate(region)


def test_sample_clusters_requires_bounds_or_centers():
    with pytest.raises(ValueError, match="bounds"):
        sample_clusters(10)


def test_sample_clusters_shape():
    points = sample_clusters(n=300, clusters=4, bounds=BOUNDS, seed=5)
    assert points.shape == (300, 2)


def test_sample_clusters_explicit_centers_concentrated():
    centers = np.array([[0.0, 0.0], [100.0, 100.0]])
    points = sample_clusters(n=200, centers=centers, scale=0.01, seed=6)
    close_to_first = np.linalg.norm(points - centers[0], axis=1) < 1.0
    close_to_second = np.linalg.norm(points - centers[1], axis=1) < 1.0
    assert np.all(close_to_first | close_to_second)


def test_sample_clusters_bounds_constrained_stays_inside():
    points = sample_clusters(
        n=200, clusters=3, bounds=BOUNDS, scale=50.0, seed=8, max_resample_factor=5000
    )
    assert np.all(points[:, 0] >= BOUNDS[0])
    assert np.all(points[:, 0] <= BOUNDS[2])
    assert np.all(points[:, 1] >= BOUNDS[1])
    assert np.all(points[:, 1] <= BOUNDS[3])


def test_sample_clusters_impossible_bounds_raises():
    with pytest.raises(ValueError, match="Could not draw"):
        sample_clusters(
            n=50,
            centers=np.array([[1000.0, 1000.0]]),
            bounds=BOUNDS,
            scale=0.001,
            seed=9,
            max_resample_factor=2,
        )


def test_sample_grid_deterministic_without_jitter():
    a = sample_grid(bounds=BOUNDS, shape=(3, 4))
    b = sample_grid(bounds=BOUNDS, shape=(3, 4))
    assert np.array_equal(a, b)
    assert a.shape == (12, 2)


def test_sample_grid_jitter_stays_in_bounds():
    points = sample_grid(bounds=BOUNDS, shape=(5, 5), jitter=1.0, seed=10)
    assert np.all(points[:, 0] >= BOUNDS[0])
    assert np.all(points[:, 0] <= BOUNDS[2])
    assert np.all(points[:, 1] >= BOUNDS[1])
    assert np.all(points[:, 1] <= BOUNDS[3])


def test_sample_grid_rejects_bad_jitter():
    with pytest.raises(ValueError, match="jitter"):
        sample_grid(bounds=BOUNDS, shape=(2, 2), jitter=1.5)


def test_sample_stratified_shape_and_bounds():
    points = sample_stratified(37, bounds=BOUNDS, seed=11)
    assert points.shape == (37, 2)
    assert np.all(points[:, 0] >= BOUNDS[0])
    assert np.all(points[:, 0] <= BOUNDS[2])


def test_sample_poisson_disk_minimum_separation():
    points = sample_poisson_disk(bounds=(0.0, 0.0, 1.0, 1.0), radius=0.1, seed=12)
    assert points.shape[0] > 0
    if points.shape[0] > 1:
        diff = points[:, None, :] - points[None, :, :]
        dist = np.sqrt(np.sum(diff**2, axis=-1))
        np.fill_diagonal(dist, np.inf)
        assert np.min(dist) >= 0.1 - 1e-9


def test_sample_poisson_disk_raises_when_n_unsatisfiable():
    with pytest.raises(ValueError, match="Could only place"):
        sample_poisson_disk(bounds=(0.0, 0.0, 1.0, 1.0), radius=0.3, n=1000, seed=13)


def test_sample_latin_hypercube_shape():
    points = sample_latin_hypercube(64, bounds=BOUNDS, seed=14)
    assert points.shape == (64, 2)


def test_sample_sobol_warns_on_non_power_of_two():
    with pytest.warns(UserWarning, match="power of 2"):
        sample_sobol(10, bounds=BOUNDS, seed=15)


def test_sample_sobol_no_warning_for_power_of_two():
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        sample_sobol(16, bounds=BOUNDS, seed=16)


def test_sample_halton_shape():
    points = sample_halton(100, bounds=BOUNDS, seed=17)
    assert points.shape == (100, 2)


def test_sample_polygon_zero_points():
    region = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    points = sample_polygon(region, n=0)
    assert points.shape == (0, 2)


def test_sample_clusters_rejects_zero_clusters():
    with pytest.raises(ValueError, match="clusters"):
        sample_clusters(10, clusters=0, bounds=BOUNDS)


def test_sample_clusters_rejects_bad_centers_shape():
    with pytest.raises(ValueError, match="centers"):
        sample_clusters(10, centers=np.array([1.0, 2.0, 3.0]))


def test_sample_clusters_rejects_non_positive_scale():
    with pytest.raises(ValueError, match="scale"):
        sample_clusters(10, bounds=BOUNDS, scale=0.0)


def test_sample_clusters_rejects_negative_weights():
    with pytest.raises(ValueError, match="weights"):
        sample_clusters(10, clusters=2, bounds=BOUNDS, weights=[-1.0, 2.0])


def test_sample_clusters_rejects_wrong_length_weights():
    with pytest.raises(ValueError, match="weights"):
        sample_clusters(10, clusters=2, bounds=BOUNDS, weights=[1.0, 1.0, 1.0])


def test_sample_clusters_accepts_valid_custom_weights():
    points = sample_clusters(n=300, clusters=2, bounds=BOUNDS, weights=[0.2, 0.8], seed=20)
    assert points.shape == (300, 2)


def test_sample_clusters_zero_points():
    points = sample_clusters(n=0, clusters=3, bounds=BOUNDS, seed=21)
    assert points.shape == (0, 2)


def test_sample_grid_rejects_non_positive_shape():
    with pytest.raises(ValueError, match="shape"):
        sample_grid(bounds=BOUNDS, shape=(0, 2))


def test_sample_stratified_zero_points():
    points = sample_stratified(0, bounds=BOUNDS, seed=22)
    assert points.shape == (0, 2)


def test_sample_poisson_disk_zero_points():
    points = sample_poisson_disk(bounds=BOUNDS, radius=0.5, n=0, seed=23)
    assert points.shape == (0, 2)


def test_sample_poisson_disk_satisfiable_n_matches_request():
    points = sample_poisson_disk(bounds=(0.0, 0.0, 1.0, 1.0), radius=0.05, n=20, seed=24)
    assert points.shape == (20, 2)


def test_sample_poisson_disk_rejects_non_positive_radius():
    with pytest.raises(ValueError, match="radius"):
        sample_poisson_disk(bounds=BOUNDS, radius=0.0)


@pytest.mark.parametrize(
    "sampler",
    [sample_latin_hypercube, sample_sobol, sample_halton],
)
def test_qmc_samplers_zero_points(sampler):
    points = sampler(0, bounds=BOUNDS, seed=1)
    assert points.shape == (0, 2)
