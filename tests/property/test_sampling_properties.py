import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from rancoord import sample_grid, sample_stratified, sample_uniform

finite_coord = st.floats(
    min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False, width=32
)


@st.composite
def bounds_strategy(draw):
    x0 = draw(finite_coord)
    y0 = draw(finite_coord)
    width = draw(st.floats(min_value=1e-3, max_value=1e6, allow_nan=False, allow_infinity=False))
    height = draw(st.floats(min_value=1e-3, max_value=1e6, allow_nan=False, allow_infinity=False))
    return (x0, y0, x0 + width, y0 + height)


@settings(max_examples=50, deadline=None)
@given(
    bounds=bounds_strategy(),
    n=st.integers(min_value=0, max_value=200),
    seed=st.integers(0, 2**31 - 1),
)
def test_sample_uniform_always_within_bounds(bounds, n, seed):
    points = sample_uniform(n, bounds=bounds, seed=seed)
    assert points.shape == (n, 2)
    min_x, min_y, max_x, max_y = bounds
    if n > 0:
        assert np.all(points[:, 0] >= min_x)
        assert np.all(points[:, 0] <= max_x)
        assert np.all(points[:, 1] >= min_y)
        assert np.all(points[:, 1] <= max_y)


@settings(max_examples=50, deadline=None)
@given(bounds=bounds_strategy(), seed=st.integers(0, 2**31 - 1))
def test_sample_uniform_reproducible_for_same_seed(bounds, seed):
    a = sample_uniform(25, bounds=bounds, seed=seed)
    b = sample_uniform(25, bounds=bounds, seed=seed)
    assert np.array_equal(a, b)


@settings(max_examples=30, deadline=None)
@given(
    bounds=bounds_strategy(),
    n=st.integers(min_value=1, max_value=100),
    seed=st.integers(0, 2**31 - 1),
)
def test_sample_stratified_within_bounds(bounds, n, seed):
    points = sample_stratified(n, bounds=bounds, seed=seed)
    min_x, min_y, max_x, max_y = bounds
    assert points.shape == (n, 2)
    assert np.all(points[:, 0] >= min_x)
    assert np.all(points[:, 0] <= max_x)
    assert np.all(points[:, 1] >= min_y)
    assert np.all(points[:, 1] <= max_y)


@settings(max_examples=30, deadline=None)
@given(
    bounds=bounds_strategy(),
    rows=st.integers(min_value=1, max_value=10),
    cols=st.integers(min_value=1, max_value=10),
)
def test_sample_grid_deterministic_shape_and_bounds(bounds, rows, cols):
    points = sample_grid(bounds=bounds, shape=(rows, cols))
    min_x, min_y, max_x, max_y = bounds
    assert points.shape == (rows * cols, 2)
    assert np.all(points[:, 0] >= min_x)
    assert np.all(points[:, 0] <= max_x)
    assert np.all(points[:, 1] >= min_y)
    assert np.all(points[:, 1] <= max_y)
