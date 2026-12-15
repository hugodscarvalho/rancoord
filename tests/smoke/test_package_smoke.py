"""Smoke tests for the installed package: import, metadata, public surface."""

from __future__ import annotations

import importlib.resources

import rancoord as rc


def test_version_is_importable_and_nonempty():
    assert isinstance(rc.__version__, str)
    assert rc.__version__


def test_all_exports_are_importable_attributes():
    for name in rc.__all__:
        assert hasattr(rc, name), f"`{name}` is listed in __all__ but not importable"


def test_py_typed_marker_is_shipped():
    marker = importlib.resources.files("rancoord").joinpath("py.typed")
    assert marker.is_file()


def test_legacy_namespace_is_separate_from_modern_api():
    assert rc.legacy is not rc
    assert hasattr(rc.legacy, "coordinates_randomizer")
    assert hasattr(rc.legacy, "haversine_distance")
    # Modern and legacy haversine_distance are deliberately different callables.
    assert rc.haversine_distance is not rc.legacy.haversine_distance
