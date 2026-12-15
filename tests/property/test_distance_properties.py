import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from rancoord import distance_matrix, euclidean_distance, pairwise_distances, sample_uniform

finite_coord = st.floats(
    min_value=-1e5, max_value=1e5, allow_nan=False, allow_infinity=False, width=32
)
point_strategy = st.tuples(finite_coord, finite_coord)


@settings(max_examples=50, deadline=None)
@given(a=point_strategy, b=point_strategy)
def test_euclidean_distance_is_symmetric_and_non_negative(a, b):
    assert euclidean_distance(a, b) >= 0.0
    assert euclidean_distance(a, b) == euclidean_distance(b, a)


@settings(max_examples=50, deadline=None)
@given(point=point_strategy)
def test_euclidean_distance_zero_for_identical_point(point):
    assert euclidean_distance(point, point) == 0.0


@settings(max_examples=30, deadline=None)
@given(
    n=st.integers(min_value=1, max_value=30),
    metric=st.sampled_from(["euclidean", "manhattan"]),
    seed=st.integers(0, 2**31 - 1),
)
def test_distance_matrix_is_symmetric_with_zero_diagonal(n, metric, seed):
    points = sample_uniform(n, bounds=(0.0, 0.0, 1000.0, 1000.0), seed=seed)
    matrix = distance_matrix(points, metric=metric)
    assert matrix.shape == (n, n)
    assert np.allclose(matrix, matrix.T)
    assert np.allclose(np.diag(matrix), 0.0)
    assert np.all(matrix >= 0.0)


@settings(max_examples=30, deadline=None)
@given(n=st.integers(min_value=1, max_value=20), seed=st.integers(0, 2**31 - 1))
def test_distance_matrix_matches_pairwise_distances(n, seed):
    points = sample_uniform(n, bounds=(0.0, 0.0, 100.0, 100.0), seed=seed)
    matrix = distance_matrix(points)
    pairwise = pairwise_distances(points, points)
    # distance_matrix symmetrizes; pairwise_distances does not have to be
    # perfectly symmetric due to floating point, so compare loosely.
    assert np.allclose(matrix, pairwise, atol=1e-9)
