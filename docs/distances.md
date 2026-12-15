# Distance semantics

## Selecting a metric

| Metric | Coordinates | Use when |
|---|---|---|
| `"euclidean"` | planar `(x, y)` | synthetic/abstract coordinates, most TSP/VRP benchmark work |
| `"manhattan"` | planar `(x, y)` | grid-constrained movement (warehouse aisles, city blocks) |
| `"haversine"` | geographic `(lat, lon)` | real-world geographic distance, large matrices, spherical approximation is acceptable |
| `"geodesic"` | geographic `(lat, lon)` | sub-meter ellipsoidal accuracy needed, or points may be near-antipodal |
| `osrm_distance` (`rancoord.routing`) | geographic `(lat, lon)` | actual road-network driving distance, not straight-line |

`euclidean_distance`, `manhattan_distance`, `haversine_distance`, and `geodesic_distance` each compute one pair. `pairwise_distances(a, b)` computes every distance between two point sets (an `(m, k)` matrix, `a` and `b` need not be the same set or size). `distance_matrix(points)` is the square, symmetric special case (`pairwise_distances(points, points)` with floating-point asymmetry corrected and the diagonal forced to exactly zero).

## Accuracy

- **Haversine** treats the Earth as a sphere of mean radius 6371.0088 km (IUGG). Error versus the true ellipsoid is typically under 0.5%, growing near the poles.
- **Geodesic** uses GeographicLib's implementation of Karney's algorithm on the WGS84 ellipsoid — accurate to round-off for any pair of points, including near-antipodal ones (the classical iterative Vincenty formula, still shipped for historical parity in `rancoord.legacy`, can fail to converge there).
- Haversine and geodesic are **not interchangeable in accuracy**; do not substitute one for the other in a result you intend to publish without stating which you used.
- `osrm_distance` is a real road-network distance, not a straight-line approximation — it will always be `>=` the geodesic distance between the same two points, and is **not necessarily symmetric** (one-way streets, asymmetric routing restrictions).

## Performance

`euclidean`, `manhattan`, and `haversine` are fully vectorized (NumPy broadcasting). `geodesic` is not — no closed-form vectorization exists for the ellipsoidal geodesic, so `pairwise_distances`/`distance_matrix` fall back to one `geographiclib` call per pair, which is substantially slower at scale. Measured on one machine (`benchmarks/bench.py`): a `200 x 200` geodesic matrix took ~2.8 s, versus ~0.15 s for an `2000 x 2000` haversine matrix. Prefer `"haversine"` for large matrices where ellipsoidal precision is not required.

An `(n, n)` `float64` distance matrix needs `8 * n**2` bytes for the output alone (`n=10_000` is already 800 MB) — RanCoord does not provide a condensed (upper-triangle-only) or blockwise/chunked matrix representation; for `n` beyond a few thousand, compute distances for the subset you actually need via `pairwise_distances`, or use `scipy.spatial.distance.pdist` on the same points directly.

## Units

Every distance function other than `euclidean_distance`/`manhattan_distance` takes `unit: "km" | "mi"` (default `"km"`). Planar metrics have no inherent unit — the result is in whatever units your input coordinates use.

## Example

```python
import rancoord as rc

lisbon = (38.7223, -9.1393)
porto = (41.1579, -8.6291)

rc.haversine_distance(lisbon, porto)  # spherical approximation, km
rc.geodesic_distance(lisbon, porto)  # ellipsoidal, km
rc.geodesic_distance(lisbon, porto, unit="mi")  # ellipsoidal, miles

points = rc.sample_uniform(100, bounds=(0.0, 0.0, 100.0, 100.0), seed=42)
matrix = rc.distance_matrix(points, metric="euclidean")  # (100, 100), symmetric, zero diagonal
```
