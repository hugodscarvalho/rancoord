"""Reproducible spatial sampling.

Uniform, polygon, clustered, grid and quasi-Monte Carlo coordinate
generation. All functions here are coordinate-system agnostic: they
operate on plain `(x, y)` pairs and do not know or enforce any
geographic meaning. If your `bounds` or `polygon` represent
`(longitude, latitude)`, the returned array's columns are `(longitude,
latitude)` in that same order, and area uniformity is with respect to
coordinate-space area, not physical Earth-surface area. Geographic
semantics (latitude validity, distance units, ...) are enforced in
`rancoord.distances` and `rancoord.geocoding`, not here.
"""

from __future__ import annotations

import warnings
from types import ModuleType
from typing import cast

import numpy as np
from numpy.typing import ArrayLike, NDArray
from shapely import constrained_delaunay_triangles
from shapely.geometry import MultiPolygon, Polygon

from ._rng import resolve_rng
from ._validation import validate_bounds, validate_n


def sample_uniform(
    n: int,
    bounds: tuple[float, float, float, float],
    *,
    seed: int | None = None,
    rng: np.random.Generator | None = None,
) -> NDArray[np.float64]:
    """Sample `n` points uniformly at random within an axis-aligned rectangle.

    Args:
        n: Number of points to generate. Must be non-negative.
        bounds: `(min_x, min_y, max_x, max_y)` of the rectangular domain.
        seed: Integer seed for reproducible generation. Mutually exclusive
            with `rng`.
        rng: An existing `numpy.random.Generator` to draw from. Mutually
            exclusive with `seed`.

    Returns:
        A `(n, 2)` `float64` array of `(x, y)` points, each independently
        and uniformly distributed over `bounds`.

    Raises:
        ValueError: If `bounds` is invalid, or `n` is negative.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_uniform(100, bounds=(0.0, 0.0, 10.0, 10.0), seed=42)
        >>> points.shape
        (100, 2)
    """
    validate_n(n)
    min_x, min_y, max_x, max_y = validate_bounds(bounds)
    generator = resolve_rng(seed, rng)
    if n == 0:
        return np.empty((0, 2), dtype=np.float64)
    x = generator.uniform(min_x, max_x, size=n)
    y = generator.uniform(min_y, max_y, size=n)
    return np.column_stack((x, y))


def _triangulate(geometry: Polygon | MultiPolygon) -> list[Polygon]:
    """Constrained-Delaunay-triangulate a polygon into non-degenerate triangles."""
    collection = constrained_delaunay_triangles(geometry)
    triangles = [geom for geom in collection.geoms if geom.area > 0.0]
    if not triangles:
        msg = (
            "Could not triangulate `polygon`; it may be degenerate "
            "(near-zero area or invalid topology)."
        )
        raise ValueError(msg)
    return triangles


def sample_polygon(
    polygon: Polygon | MultiPolygon,
    n: int,
    *,
    seed: int | None = None,
    rng: np.random.Generator | None = None,
) -> NDArray[np.float64]:
    """Sample `n` points uniformly by area within a (multi)polygon.

    Uniformity is with respect to planar area in the polygon's own
    coordinate space, not physical Earth-surface area: if `polygon` holds
    geographic `(longitude, latitude)` vertices, treat the result as
    uniform-in-coordinate-space rather than uniform-in-km^2.

    Implementation: the polygon (respecting holes) is decomposed into a
    constrained Delaunay triangulation, a triangle is selected per sample
    with probability proportional to its area, and the point is drawn
    uniformly within that triangle via the standard barycentric method.
    This is exact for concave polygons and polygons with holes, and avoids
    the arbitrarily poor runtime of plain rejection sampling on
    low-fill-ratio geometries.

    Args:
        polygon: A valid, non-empty `shapely.Polygon` or `MultiPolygon`
            with a positive area.
        n: Number of points to generate. Must be non-negative.
        seed: Integer seed for reproducible generation. Mutually exclusive
            with `rng`.
        rng: An existing `numpy.random.Generator` to draw from. Mutually
            exclusive with `seed`.

    Returns:
        A `(n, 2)` `float64` array of `(x, y)` points.

    Raises:
        TypeError: If `polygon` is not a `Polygon` or `MultiPolygon`.
        ValueError: If `polygon` is empty, invalid, has zero area, or `n`
            is negative.

    Example:
        >>> from shapely.geometry import Polygon
        >>> import rancoord as rc
        >>> region = Polygon([(0, 0), (4, 0), (4, 3), (0, 3)])
        >>> points = rc.sample_polygon(region, n=250, seed=42)
        >>> points.shape
        (250, 2)
    """
    validate_n(n)
    if not isinstance(polygon, (Polygon, MultiPolygon)):
        msg = f"`polygon` must be a shapely Polygon or MultiPolygon, got {type(polygon).__name__}."
        raise TypeError(msg)
    if polygon.is_empty:
        msg = "`polygon` must not be empty."
        raise ValueError(msg)
    if not polygon.is_valid:
        msg = "`polygon` is not a valid geometry (self-intersecting or malformed)."
        raise ValueError(msg)
    if polygon.area <= 0.0:  # pragma: no cover
        # In practice GEOS flags zero-area (collinear/degenerate) rings as
        # invalid before this point; kept as a defensive guard in case that
        # changes, or a future GEOS version validates such a ring.
        msg = "`polygon` must have a positive area."
        raise ValueError(msg)

    if n == 0:
        return np.empty((0, 2), dtype=np.float64)

    generator = resolve_rng(seed, rng)
    triangles = _triangulate(polygon)

    areas = np.array([t.area for t in triangles], dtype=np.float64)
    total_area = areas.sum()
    if total_area <= 0.0:  # pragma: no cover
        # Unreachable given `_triangulate`'s own area > 0.0 filter on each
        # triangle; kept as a defensive guard against float64 summation
        # underflow on pathological inputs.
        msg = "Triangulation of `polygon` produced zero total area; the geometry may be degenerate."
        raise ValueError(msg)
    weights = areas / total_area

    triangle_indices = generator.choice(len(triangles), size=n, p=weights)
    vertices = np.array(
        [np.asarray(t.exterior.coords)[:3] for t in triangles],
        dtype=np.float64,
    )
    a = vertices[triangle_indices, 0]
    b = vertices[triangle_indices, 1]
    c = vertices[triangle_indices, 2]

    u = generator.random(n)
    v = generator.random(n)
    outside = (u + v) > 1.0
    u[outside] = 1.0 - u[outside]
    v[outside] = 1.0 - v[outside]

    return np.asarray(a + u[:, None] * (b - a) + v[:, None] * (c - a), dtype=np.float64)


def sample_clusters(
    n: int,
    *,
    clusters: int = 5,
    bounds: tuple[float, float, float, float] | None = None,
    centers: ArrayLike | None = None,
    scale: float | ArrayLike = 1.0,
    weights: ArrayLike | None = None,
    seed: int | None = None,
    rng: np.random.Generator | None = None,
    max_resample_factor: int = 1000,
) -> NDArray[np.float64]:
    """Sample `n` points from a mixture of isotropic 2-D Gaussian clusters.

    Each point is generated by choosing a cluster index according to
    `weights` (uniform by default), then drawing `(x, y)` from an
    isotropic Normal distribution centered at that cluster's center with
    standard deviation `scale`. This is a standard Gaussian-mixture
    benchmark generator, not a physically motivated spatial process.

    Args:
        n: Number of points to generate. Must be non-negative.
        clusters: Number of clusters to generate when `centers` is not
            given. Ignored (and inferred from `centers`) otherwise.
        bounds: `(min_x, min_y, max_x, max_y)` domain. Required when
            `centers` is `None` (centers are then drawn uniformly within
            `bounds`). If given together with `centers`, every sampled
            point is rejected and redrawn until it falls within `bounds`.
        centers: Explicit `(k, 2)` array-like of cluster centers.
        scale: Standard deviation of each cluster's isotropic Gaussian:
            either one float shared by every cluster, or an array-like of
            length `clusters`.
        weights: Per-cluster selection probability, array-like of length
            `clusters`. Defaults to uniform. Must be non-negative with a
            positive sum (normalized internally).
        seed: Integer seed for reproducible generation. Mutually exclusive
            with `rng`.
        rng: An existing `numpy.random.Generator` to draw from. Mutually
            exclusive with `seed`.
        max_resample_factor: Safety cap, as a multiple of `n`, on how many
            candidate points may be drawn while rejecting points outside
            `bounds` before raising `ValueError`.

    Returns:
        A `(n, 2)` `float64` array of `(x, y)` points.

    Raises:
        ValueError: If neither `bounds` nor `centers` is given, `n` is
            negative, `centers`/`scale`/`weights` have the wrong shape, or
            bounds-constrained rejection sampling cannot produce `n`
            points within `max_resample_factor * n` draws.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_clusters(n=500, clusters=5, bounds=(0.0, 0.0, 100.0, 100.0), seed=42)
        >>> points.shape
        (500, 2)
    """
    validate_n(n)
    generator = resolve_rng(seed, rng)

    if centers is None:
        if bounds is None:
            msg = "Provide `bounds` (to generate cluster centers) and/or explicit `centers`."
            raise ValueError(msg)
        min_x, min_y, max_x, max_y = validate_bounds(bounds)
        if clusters < 1:
            msg = f"`clusters` must be a positive integer, got {clusters}."
            raise ValueError(msg)
        centers_arr = np.column_stack(
            (
                generator.uniform(min_x, max_x, size=clusters),
                generator.uniform(min_y, max_y, size=clusters),
            )
        )
    else:
        centers_arr = np.asarray(centers, dtype=np.float64)
        if centers_arr.ndim != 2 or centers_arr.shape[1] != 2:
            msg = f"`centers` must have shape (k, 2), got {centers_arr.shape}."
            raise ValueError(msg)
        clusters = centers_arr.shape[0]
        if bounds is not None:
            validate_bounds(bounds)

    scale_arr = np.broadcast_to(np.asarray(scale, dtype=np.float64), (clusters,))
    if np.any(scale_arr <= 0.0):
        msg = "`scale` must be strictly positive."
        raise ValueError(msg)

    if weights is None:
        weights_arr = np.full(clusters, 1.0 / clusters)
    else:
        weights_arr = np.asarray(weights, dtype=np.float64)
        if weights_arr.shape != (clusters,):
            msg = f"`weights` must have shape ({clusters},), got {weights_arr.shape}."
            raise ValueError(msg)
        if np.any(weights_arr < 0.0) or weights_arr.sum() <= 0.0:
            msg = "`weights` must be non-negative with a positive sum."
            raise ValueError(msg)
        weights_arr = weights_arr / weights_arr.sum()

    if n == 0:
        return np.empty((0, 2), dtype=np.float64)

    if bounds is None:
        assignments = generator.choice(clusters, size=n, p=weights_arr)
        return generator.normal(
            loc=centers_arr[assignments],
            scale=scale_arr[assignments, None],
        )

    min_x, min_y, max_x, max_y = validate_bounds(bounds)
    collected: list[NDArray[np.float64]] = []
    remaining = n
    draws = 0
    max_draws = max(n, 1) * max_resample_factor
    while remaining > 0:
        if draws >= max_draws:
            msg = (
                f"Could not draw {n} points within `bounds` after {draws} attempts; "
                "the requested `scale`/`bounds` combination may put most mass "
                "outside the domain. Enlarge `bounds`, reduce `scale`, or raise "
                "`max_resample_factor`."
            )
            raise ValueError(msg)
        batch = max(remaining, 16)
        assignments = generator.choice(clusters, size=batch, p=weights_arr)
        candidates = generator.normal(
            loc=centers_arr[assignments],
            scale=scale_arr[assignments, None],
        )
        draws += batch
        inside = (
            (candidates[:, 0] >= min_x)
            & (candidates[:, 0] <= max_x)
            & (candidates[:, 1] >= min_y)
            & (candidates[:, 1] <= max_y)
        )
        accepted = candidates[inside]
        take = min(len(accepted), remaining)
        if take:
            collected.append(accepted[:take])
            remaining -= take

    return np.concatenate(collected, axis=0)


def sample_grid(
    bounds: tuple[float, float, float, float],
    shape: tuple[int, int],
    *,
    jitter: float = 0.0,
    seed: int | None = None,
    rng: np.random.Generator | None = None,
) -> NDArray[np.float64]:
    """Generate a regular, optionally jittered grid of points.

    Points are placed at the centers of `shape[0] * shape[1]` equal-size
    cells tiling `bounds`. With `jitter=0.0` the grid is fully
    deterministic and no RNG is used. With `jitter > 0.0`, each point is
    displaced by a uniform random offset within a fraction `jitter` of its
    cell's half-width/half-height (`jitter=1.0` lets a point land anywhere
    within its own cell).

    Args:
        bounds: `(min_x, min_y, max_x, max_y)` of the domain to tile.
        shape: `(rows, cols)`; the grid has `rows * cols` points.
        jitter: Fraction, in `[0.0, 1.0]`, of a cell's half-size by which
            each point may be randomly displaced from its cell center.
        seed: Integer seed, used only if `jitter > 0.0`. Mutually exclusive
            with `rng`.
        rng: An existing `numpy.random.Generator`, used only if
            `jitter > 0.0`. Mutually exclusive with `seed`.

    Returns:
        A `(rows * cols, 2)` `float64` array of `(x, y)` points, in
        row-major order.

    Raises:
        ValueError: If `bounds` is invalid, `shape` elements are not
            positive integers, or `jitter` is outside `[0.0, 1.0]`.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_grid(bounds=(0.0, 0.0, 10.0, 10.0), shape=(4, 4))
        >>> points.shape
        (16, 2)
    """
    min_x, min_y, max_x, max_y = validate_bounds(bounds)
    rows, cols = shape
    if rows < 1 or cols < 1:
        msg = f"`shape` must contain positive integers, got {shape}."
        raise ValueError(msg)
    if not 0.0 <= jitter <= 1.0:
        msg = f"`jitter` must be within [0.0, 1.0], got {jitter}."
        raise ValueError(msg)

    cell_w = (max_x - min_x) / cols
    cell_h = (max_y - min_y) / rows
    xs = min_x + cell_w * (np.arange(cols) + 0.5)
    ys = min_y + cell_h * (np.arange(rows) + 0.5)
    grid_x, grid_y = np.meshgrid(xs, ys)
    points = np.column_stack((grid_x.ravel(), grid_y.ravel()))

    if jitter > 0.0:
        generator = resolve_rng(seed, rng)
        offsets = np.column_stack(
            (
                generator.uniform(-jitter * cell_w / 2, jitter * cell_w / 2, size=points.shape[0]),
                generator.uniform(-jitter * cell_h / 2, jitter * cell_h / 2, size=points.shape[0]),
            )
        )
        points = points + offsets

    return points


def sample_stratified(
    n: int,
    bounds: tuple[float, float, float, float],
    *,
    seed: int | None = None,
    rng: np.random.Generator | None = None,
) -> NDArray[np.float64]:
    """Sample `n` points with one uniform draw per equal-area grid cell.

    `bounds` is tiled into an as-square-as-possible grid with at least `n`
    cells; `n` of those cells are selected without replacement, and
    exactly one point is drawn uniformly at random within each selected
    cell. This gives better spatial coverage than `sample_uniform` for the
    same `n`, at the cost of a slight, bounded anti-correlation between
    nearby points (two samples cannot share a cell).

    Args:
        n: Number of points to generate. Must be non-negative.
        bounds: `(min_x, min_y, max_x, max_y)` of the domain.
        seed: Integer seed for reproducible generation. Mutually exclusive
            with `rng`.
        rng: An existing `numpy.random.Generator` to draw from. Mutually
            exclusive with `seed`.

    Returns:
        A `(n, 2)` `float64` array of `(x, y)` points.

    Raises:
        ValueError: If `bounds` is invalid or `n` is negative.
    """
    validate_n(n)
    min_x, min_y, max_x, max_y = validate_bounds(bounds)
    generator = resolve_rng(seed, rng)
    if n == 0:
        return np.empty((0, 2), dtype=np.float64)

    cols = int(np.ceil(np.sqrt(n)))
    rows = int(np.ceil(n / cols))
    cell_w = (max_x - min_x) / cols
    cell_h = (max_y - min_y) / rows

    cell_indices = generator.choice(rows * cols, size=n, replace=False)
    row_idx, col_idx = np.divmod(cell_indices, cols)

    x = min_x + (col_idx + generator.random(n)) * cell_w
    y = min_y + (row_idx + generator.random(n)) * cell_h
    return np.column_stack((x, y))


def _import_qmc() -> ModuleType:
    """Import `scipy.stats.qmc`, raising an actionable error if unavailable."""
    try:
        from scipy.stats import qmc
    except ImportError as exc:
        msg = (
            "This function requires the optional 'qmc' extra. "
            "Install it with `pip install rancoord[qmc]`."
        )
        raise ImportError(msg) from exc
    return cast(ModuleType, qmc)


def sample_poisson_disk(
    bounds: tuple[float, float, float, float],
    radius: float,
    *,
    n: int | None = None,
    seed: int | None = None,
    rng: np.random.Generator | None = None,
) -> NDArray[np.float64]:
    """Sample points with a guaranteed minimum pairwise separation.

    Delegates to `scipy.stats.qmc.PoissonDisk`. Requires the optional
    `qmc` extra (`pip install rancoord[qmc]`).

    Note:
        `PoissonDisk`'s dart-throwing algorithm is not linear in `n`: as
        the domain fills up, placing each additional point gets more
        expensive. Measured on one machine, `n=1_000` took ~0.3 s and
        `n=10_000` took ~3.5 s for the same `radius`-to-`bounds` ratio
        (see `benchmarks/bench.py`). For large point counts where strict
        minimum separation is not required, `sample_stratified` or
        `sample_latin_hypercube` give comparable spatial coverage at a
        fraction of the cost.

    Args:
        bounds: `(min_x, min_y, max_x, max_y)` of the domain.
        radius: Minimum Euclidean distance, in the same units as `bounds`,
            guaranteed between any two returned points.
        n: If given, the number of points to request; raises if that many
            cannot be placed at `radius`. If `None`, the domain is filled
            as densely as `radius` allows.
        seed: Integer seed for reproducible generation. Mutually exclusive
            with `rng`.
        rng: An existing `numpy.random.Generator` to draw from. Mutually
            exclusive with `seed`.

    Returns:
        A `(m, 2)` `float64` array of `(x, y)` points with pairwise
        distance `>= radius`. `m == n` when `n` is given and satisfiable;
        otherwise `m` is however many points could be placed.

    Raises:
        ImportError: If `scipy` is not installed.
        ValueError: If `bounds`/`radius` are invalid, or `n` points could
            not be placed at the requested `radius`.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_poisson_disk(bounds=(0.0, 0.0, 1.0, 1.0), radius=0.05, seed=42)
    """
    qmc = _import_qmc()
    min_x, min_y, max_x, max_y = validate_bounds(bounds)
    if radius <= 0.0:
        msg = f"`radius` must be positive, got {radius}."
        raise ValueError(msg)
    generator = resolve_rng(seed, rng)

    engine = qmc.PoissonDisk(
        d=2,
        radius=radius,
        rng=generator,
        l_bounds=[min_x, min_y],
        u_bounds=[max_x, max_y],
    )
    if n is None:
        return np.asarray(engine.fill_space(), dtype=np.float64)

    validate_n(n)
    if n == 0:
        return np.empty((0, 2), dtype=np.float64)
    points = np.asarray(engine.random(n), dtype=np.float64)
    if points.shape[0] < n:
        msg = (
            f"Could only place {points.shape[0]} of {n} requested points with "
            f"radius={radius} in bounds={bounds}. Reduce `n`, reduce `radius`, "
            "or enlarge `bounds`."
        )
        raise ValueError(msg)
    return points


def sample_latin_hypercube(
    n: int,
    bounds: tuple[float, float, float, float],
    *,
    seed: int | None = None,
    rng: np.random.Generator | None = None,
    strength: int = 1,
) -> NDArray[np.float64]:
    """Sample `n` points via 2-D Latin hypercube sampling.

    A space-filling design: conceptually, `bounds` is divided into `n`
    equal strata along each axis and exactly one point falls in each
    stratum per axis, giving more even axis-wise coverage than
    `sample_uniform` for the same `n`. Requires the optional `qmc` extra.

    Args:
        n: Number of points to generate. Must be non-negative.
        bounds: `(min_x, min_y, max_x, max_y)` of the domain.
        seed: Integer seed. Mutually exclusive with `rng`.
        rng: An existing `numpy.random.Generator`. Mutually exclusive with
            `seed`.
        strength: `1` for standard LHS, or `2` for an orthogonal-array
            LHS that also balances 2-D projections (only supported for
            select values of `n`; see `scipy.stats.qmc.LatinHypercube`).

    Returns:
        A `(n, 2)` `float64` array of `(x, y)` points.

    Raises:
        ImportError: If `scipy` is not installed.
        ValueError: If `bounds` is invalid or `n` is negative.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_latin_hypercube(64, bounds=(0.0, 0.0, 1.0, 1.0), seed=42)
    """
    qmc = _import_qmc()
    validate_n(n)
    min_x, min_y, max_x, max_y = validate_bounds(bounds)
    generator = resolve_rng(seed, rng)
    if n == 0:
        return np.empty((0, 2), dtype=np.float64)
    engine = qmc.LatinHypercube(d=2, strength=strength, rng=generator)
    unit_sample = engine.random(n)
    return np.asarray(qmc.scale(unit_sample, [min_x, min_y], [max_x, max_y]), dtype=np.float64)


def sample_sobol(
    n: int,
    bounds: tuple[float, float, float, float],
    *,
    seed: int | None = None,
    rng: np.random.Generator | None = None,
    scramble: bool = True,
) -> NDArray[np.float64]:
    """Sample `n` points from a (scrambled) 2-D Sobol' low-discrepancy sequence.

    Sobol' sequences achieve their designed low-discrepancy guarantees
    only when `n` is a power of 2; other sample sizes still work but emit
    a `UserWarning` about reduced uniformity. Requires the optional `qmc`
    extra.

    Args:
        n: Number of points to generate. Must be non-negative.
        bounds: `(min_x, min_y, max_x, max_y)` of the domain.
        seed: Integer seed. Mutually exclusive with `rng`.
        rng: An existing `numpy.random.Generator`. Mutually exclusive with
            `seed`.
        scramble: Whether to randomize the sequence (recommended).

    Returns:
        A `(n, 2)` `float64` array of `(x, y)` points.

    Raises:
        ImportError: If `scipy` is not installed.
        ValueError: If `bounds` is invalid or `n` is negative.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_sobol(64, bounds=(0.0, 0.0, 1.0, 1.0), seed=42)
    """
    qmc = _import_qmc()
    validate_n(n)
    min_x, min_y, max_x, max_y = validate_bounds(bounds)
    generator = resolve_rng(seed, rng)
    if n == 0:
        return np.empty((0, 2), dtype=np.float64)
    if n & (n - 1) != 0:
        warnings.warn(
            f"Sobol' sequences are only balanced when n is a power of 2; n={n} "
            "will have degraded discrepancy.",
            stacklevel=2,
        )
    engine = qmc.Sobol(d=2, scramble=scramble, rng=generator)
    unit_sample = engine.random(n)
    return np.asarray(qmc.scale(unit_sample, [min_x, min_y], [max_x, max_y]), dtype=np.float64)


def sample_halton(
    n: int,
    bounds: tuple[float, float, float, float],
    *,
    seed: int | None = None,
    rng: np.random.Generator | None = None,
    scramble: bool = True,
) -> NDArray[np.float64]:
    """Sample `n` points from a (scrambled) 2-D Halton low-discrepancy sequence.

    Unlike Sobol', Halton sequences have no special required sample size.
    Requires the optional `qmc` extra.

    Args:
        n: Number of points to generate. Must be non-negative.
        bounds: `(min_x, min_y, max_x, max_y)` of the domain.
        seed: Integer seed. Mutually exclusive with `rng`.
        rng: An existing `numpy.random.Generator`. Mutually exclusive with
            `seed`.
        scramble: Whether to randomize the sequence.

    Returns:
        A `(n, 2)` `float64` array of `(x, y)` points.

    Raises:
        ImportError: If `scipy` is not installed.
        ValueError: If `bounds` is invalid or `n` is negative.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_halton(100, bounds=(0.0, 0.0, 1.0, 1.0), seed=42)
    """
    qmc = _import_qmc()
    validate_n(n)
    min_x, min_y, max_x, max_y = validate_bounds(bounds)
    generator = resolve_rng(seed, rng)
    if n == 0:
        return np.empty((0, 2), dtype=np.float64)
    engine = qmc.Halton(d=2, scramble=scramble, rng=generator)
    unit_sample = engine.random(n)
    return np.asarray(qmc.scale(unit_sample, [min_x, min_y], [max_x, max_y]), dtype=np.float64)
