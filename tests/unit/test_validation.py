import numpy as np
import pytest

from rancoord._validation import (
    as_point_array,
    as_single_point,
    validate_bounds,
    validate_latitude,
    validate_longitude,
    validate_n,
)


def test_validate_n_rejects_negative():
    with pytest.raises(ValueError, match="non-negative"):
        validate_n(-1)


def test_validate_n_rejects_non_int():
    with pytest.raises(TypeError):
        validate_n(1.5)  # type: ignore[arg-type]


def test_validate_n_rejects_bool():
    with pytest.raises(TypeError):
        validate_n(True)  # type: ignore[arg-type]


def test_validate_bounds_rejects_wrong_length():
    with pytest.raises(ValueError, match="4 elements"):
        validate_bounds((0.0, 0.0, 1.0))  # type: ignore[arg-type]


def test_validate_bounds_rejects_non_finite():
    with pytest.raises(ValueError, match="finite"):
        validate_bounds((0.0, 0.0, float("nan"), 1.0))


@pytest.mark.parametrize("bounds", [(1.0, 0.0, 0.0, 1.0), (0.0, 1.0, 1.0, 0.0)])
def test_validate_bounds_rejects_inverted(bounds):
    with pytest.raises(ValueError, match="bounds"):
        validate_bounds(bounds)


def test_as_point_array_rejects_wrong_shape():
    with pytest.raises(ValueError, match="shape"):
        as_point_array([[0.0, 1.0, 2.0]])


def test_as_point_array_rejects_non_finite():
    with pytest.raises(ValueError, match="finite"):
        as_point_array([[0.0, float("inf")]])


def test_as_point_array_accepts_empty():
    arr = as_point_array(np.empty((0, 2)))
    assert arr.shape == (0, 2)


def test_as_single_point_rejects_wrong_shape():
    with pytest.raises(ValueError, match="2 elements"):
        as_single_point((1.0, 2.0, 3.0))  # type: ignore[arg-type]


def test_validate_latitude_rejects_out_of_range():
    with pytest.raises(ValueError, match="-90, 90"):
        validate_latitude([91.0])


def test_validate_longitude_accepts_unwrapped_values():
    # RanCoord deliberately does not normalize longitude.
    arr = validate_longitude([200.0, -400.0])
    assert arr.tolist() == [200.0, -400.0]


def test_as_single_point_rejects_non_finite():
    with pytest.raises(ValueError, match="finite"):
        as_single_point((float("nan"), 1.0))


def test_validate_latitude_rejects_non_finite():
    with pytest.raises(ValueError, match="finite"):
        validate_latitude([float("nan")])


def test_validate_longitude_rejects_non_finite():
    with pytest.raises(ValueError, match="finite"):
        validate_longitude([float("inf")])
