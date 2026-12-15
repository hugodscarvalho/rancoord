# Changelog

All notable changes to this project are documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

Releases before 0.1.0 (0.0.4–0.0.6 on PyPI) predate this changelog and are not reconstructed here; see the compatibility notes below for what carried forward from them.

## [0.1.1] — Unreleased

### Added

- A canonical example notebook, `examples/getting_started.ipynb`: a guided, executable
  walkthrough from first generated coordinates through every modern sampling strategy,
  geometry-constrained sampling, a small geographic workflow, distance computation, an
  applied facility-location benchmark, export, and reproducibility. See
  `examples/README.md` for how to run it. Executed end-to-end in CI on its default,
  fully offline path.
- `plot_coordinates` gained `tiles`/`attr` parameters for choosing a custom Folium
  basemap tile provider.
- An `examples` dependency group (`matplotlib`, `nbclient`, `ipykernel`) for executing
  and validating the notebook; not required to install or use the package itself.

### Fixed

- `plot_coordinates`'s default basemap, `"CartoDB positron"`, now requires a registered
  CartoDB API key in current Folium/xyzservices versions and emits a warning without
  one. The default is now `"OpenStreetMap"`, which needs no credentials;
  `rancoord.legacy.plot_coordinates` is updated the same way, since the original default
  no longer renders tiles at all rather than preserving a once-working behavior.
- `haversine_distance` raised `ValueError: math domain error` for a small set of
  near-antipodal point pairs: floating-point rounding could push the formula's
  intermediate value a few ULP past the mathematically valid `[0, 1]` range before
  `asin`, which `pairwise_distances`'/`distance_matrix`'s vectorized path already
  guarded against but the scalar function did not. The scalar path now clamps the same
  way, matching the vectorized behavior.
- `osrm_distance` raised a raw `KeyError` instead of the documented `OSRMError` when
  OSRM returned a syntactically valid but structurally malformed response (e.g. a route
  missing its `distance` field), and silently treated any `unit` other than `"mi"` as
  kilometers instead of raising `ValueError`, unlike every other distance function in
  the package. Both are now consistent with the rest of `rancoord.distances`.

## [0.1.0] — 2026-12-15

### Added

- Modern `pyproject.toml` packaging (PEP 621, `uv_build` backend), replacing `setup.py`.
- Explicit, discoverable public API: `sample_uniform`, `sample_polygon`, `sample_clusters`, `sample_grid`, `sample_stratified`, `sample_poisson_disk`, `sample_latin_hypercube`, `sample_sobol`, `sample_halton`.
- `sample_polygon` now uses constrained Delaunay triangulation (area-weighted triangle sampling) instead of rejection sampling: exact for concave polygons and polygons with holes, with no pathological worst case on low-fill-ratio geometries.
- Explicit, injectable RNG (`seed` / `rng`) on every sampling function; RanCoord never reads or mutates NumPy's global RNG state.
- `geodesic_distance`, using GeographicLib's implementation of Karney's algorithm — robust for all point pairs, including near-antipodal ones where the historical Vincenty implementation could fail to converge.
- `distance_matrix` and `pairwise_distances` with explicit `metric` (`"euclidean"`, `"manhattan"`, `"haversine"`, `"geodesic"`) and `unit` (`"km"`, `"mi"`) parameters; `distance_matrix` is always exactly symmetric with an exactly zero diagonal.
- Explicit, side-effect-free export: `save_csv`, `save_json`, `save_txt`, `save_geojson`, `save_xlsx`, `save_tsplib`. None of these auto-create directories, auto-timestamp filenames, or run as a side effect of a compute function.
- `rc.provenance(...)` for lightweight, deterministic reproducibility metadata.
- `rc.reorder_coordinates(points, source_order=..., target_order=...)`: an explicit `(latitude, longitude)` <-> `(longitude, latitude)` column swap, for converting between RanCoord's distance/visualization convention and the GeoJSON/Shapely convention. Performs no reprojection or CRS transformation.
- `py.typed` marker; the full public API is type-annotated and checked with `mypy --strict`.
- Optional extras: `geocoding`, `routing`, `visualization`, `excel`, `qmc` — none required at `import rancoord` time, each raising an actionable `ImportError` naming itself when its dependency is missing.
- `rancoord.legacy`: deprecated wrappers reproducing the pre-0.1.0 function names and signatures as closely as possible (see Deprecated/Changed below).
- Test suite covering unit, property-based (Hypothesis), integration (mocked network), and smoke layers; CI across the full currently-supported CPython matrix.

### Changed

- **Breaking:** `haversine_distance`, `osrm_distance`, and `distance_matrix` now take `(latitude, longitude)` tuples / a `(n, 2)` points array instead of separate positional lat/lon floats or parallel lists — the old convention made a positional lat/long swap easy to make silently. The pre-0.1.0 calling convention is preserved under `rancoord.legacy.<name>` with a `DeprecationWarning`.
- **Breaking:** `polygon_from_boundingbox` now returns a polygon with standard `(longitude, latitude)`-as-`(x, y)` vertex order (RFC 7946 / Shapely convention), fixing the historical `(latitude, longitude)`-as-`(x, y)` ordering. The old order is preserved under `rancoord.legacy.polygon_from_boundingbox`.
- **Breaking:** `plot_coordinates` no longer saves a file by default; it returns a `folium.Map` and lets you call `.save(...)` explicitly. The old auto-save-by-default behavior is preserved under `rancoord.legacy.plot_coordinates`.
- **Breaking:** `nominatim_geocoder` now returns a `BoundingBox` NamedTuple of `float`, not the raw list of `str` that Nominatim itself returns and that the pre-0.1.0 function returned unchanged. Code that treats the result as strings (string formatting, direct JSON serialization) will behave differently. The original string-returning behavior is preserved under `rancoord.legacy.nominatim_geocoder`.
- `haversine_distance` now defaults to the mean Earth radius (6371.0088 km, IUGG) instead of the equatorial radius (6378.137 km) previously used — a small, deliberate correctness fix. `rancoord.legacy.haversine_distance` keeps the original constant for output parity.
- `vincenty_distance` is deprecated in favor of `geodesic_distance`; the original iterative algorithm (including its known non-convergence failure mode near antipodal points) is preserved under `rancoord.legacy.vincenty_distance`.
- `osrm_distance` and `plot_coordinates` now validate that latitude values fall within `[-90, 90]` (matching `haversine_distance`/`geodesic_distance`), instead of silently sending an out-of-range value to OSRM or plotting it at the wrong location.

### Fixed

- `rancoord/__init__.py` was empty, so none of the package's documented functions were actually reachable as `rancoord.<name>` in the committed source. The full public API is now exported and covered by a smoke test asserting every name in `__all__` is importable.
- `setup.py` declared `version="0.0.1"` while PyPI listed `0.0.6` and `CITATION.cff` declared `1.0.0` — three disagreeing version sources. `pyproject.toml`'s `[project] version` is now the single source of truth; `rancoord.__version__` reads it from installed package metadata rather than duplicating it.
- `README_PYPI.md` (used as the PyPI long description) was committed empty; the README is now the single source for both GitHub and PyPI via `readme = "README.md"`.
- Fixed a module-resolution issue where `rancoord.py` imported `utils.constants` as a bare top-level module, which only worked due to a non-standard `package_dir` mapping in `setup.py` and would not resolve correctly in a normal installed environment.
- CI/release workflows referenced `astral-sh/setup-uv@v10`, a tag that does not exist upstream (that project only publishes bare major tags up to `v7`; later majors are only available as full `vX.Y.Z` tags). Every workflow run would have failed at the action-resolution step. All actions are now pinned to a full commit SHA with a `# vX.Y.Z` comment (verified against the real upstream tags), which also fixes this.
- `save_tsplib(..., edge_weight_type="GEO")` was writing plain decimal-degree coordinates. TSPLIB's `GEO` type encodes coordinates as `DDD.MM` (whole degrees plus minutes-over-100), not decimal degrees; a conforming reader (per the TSPLIB95 reference `GEOM` routine) reinterpreted the old output and computed the wrong position for any coordinate with a non-zero fractional-degree part. Coordinates are now correctly re-encoded before writing, verified by round-tripping through the reference decode formula in tests.

### Verified

- Installed the real, published `rancoord==0.0.6` PyPI distribution in an isolated environment and inspected it directly. It ships as a single flat `rancoord.py` module (not a package) — every historical name (`coordinates_randomizer`, `haversine_distance`, `vincenty_distance`, `osrm_distance`, `distance_matrix`, `plot_coordinates`, `polygon_from_boundingbox`, `nominatim_geocoder`, `create_dir`, `list_average`, `multiple_formats_saver`) is a direct `rancoord.<name>` attribute. There is and was no `rancoord.rancoord` submodule, so removing `src/rancoord/rancoord.py` from the source tree breaks no historical import path. `rancoord.legacy` was compared line-by-line against this real source and corrected where it had drifted (see `nominatim_geocoder` above).

### Deprecated

- `rancoord.legacy.create_dir`, `list_average`, `coordinates_randomizer`, `multiple_formats_saver`, `haversine_distance`, `vincenty_distance`, `osrm_distance`, `distance_matrix`, `plot_coordinates`, `polygon_from_boundingbox`, `nominatim_geocoder` — all emit `DeprecationWarning` and point to their modern replacement.

[0.1.0]: https://github.com/hugodscarvalho/rancoord/releases/tag/v0.1.0
