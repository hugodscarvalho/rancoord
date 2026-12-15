"""Lightweight timing benchmarks for RanCoord.

Not a dependency of the package or its dev group. Run with:

    uv run --with scipy python3 benchmarks/bench.py

Reports wall-clock time per call, median of several repetitions, on
whatever machine it is run on. These numbers are environment-specific;
treat them as orders of magnitude, not guarantees.
"""

from __future__ import annotations

import statistics
import time
from collections.abc import Callable

import numpy as np

import rancoord as rc

BOUNDS = (0.0, 0.0, 1000.0, 1000.0)
REPEATS = 5


def timed(label: str, fn: Callable[[], object], repeats: int = REPEATS) -> None:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - start)
    median = statistics.median(samples)
    print(f"{label:<48} median={median * 1000:9.3f} ms  (n={repeats})")


def main() -> None:
    for n in (1_000, 10_000, 100_000):
        timed(f"sample_uniform(n={n})", lambda n=n: rc.sample_uniform(n, bounds=BOUNDS, seed=1))

    region = rc.polygon_from_boundingbox(rc.BoundingBox(0.0, 10.0, 0.0, 10.0))
    for n in (1_000, 10_000, 100_000):
        timed(
            f"sample_polygon(n={n}) [incl. triangulation]",
            lambda n=n: rc.sample_polygon(region, n, seed=1),
        )

    for n in (1_000, 10_000):
        timed(
            f"sample_poisson_disk(n={n})",
            lambda n=n: rc.sample_poisson_disk(
                bounds=(0.0, 0.0, 1000.0, 1000.0), radius=1.0, n=n, seed=1
            ),
        )

    geo_points = np.column_stack(
        (
            np.random.default_rng(1).uniform(-60, 60, 2000),
            np.random.default_rng(2).uniform(-150, 150, 2000),
        )
    )
    for n in (100, 500, 2000):
        pts = geo_points[:n]
        timed(f"distance_matrix euclidean (n={n})", lambda pts=pts: rc.distance_matrix(pts))
        timed(
            f"distance_matrix haversine (n={n})",
            lambda pts=pts: rc.distance_matrix(pts, metric="haversine"),
        )

    for n in (50, 200):
        pts = geo_points[:n]
        timed(
            f"distance_matrix geodesic (n={n}) [O(n^2) geographiclib loop]",
            lambda pts=pts: rc.distance_matrix(pts, metric="geodesic"),
        )

    timed("single geodesic_distance call", lambda: rc.geodesic_distance((38.7, -9.1), (41.1, -8.6)))
    timed(
        "single haversine_distance call", lambda: rc.haversine_distance((38.7, -9.1), (41.1, -8.6))
    )

    import importlib
    import sys

    for mod in [m for m in sys.modules if m.startswith("rancoord")]:
        del sys.modules[mod]
    start = time.perf_counter()
    importlib.import_module("rancoord")
    print(
        f"{'import rancoord (cold, deps already imported)':<48} {((time.perf_counter() - start) * 1000):9.3f} ms"
    )


if __name__ == "__main__":
    main()
