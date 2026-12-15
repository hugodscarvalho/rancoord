# Sampling semantics

## Which method to use

| I want... | Use | Extra |
|---|---|---|
| Points scattered with no structure, over a box | `sample_uniform` | core |
| Points scattered with no structure, over an exact (possibly concave, holed, multi-part) region | `sample_polygon` | core |
| "Clustered demand" benchmark data (TSP/VRP depots, hotspots) | `sample_clusters` | core |
| A deterministic, evenly-spaced layout | `sample_grid` (`jitter=0`) | core |
| An evenly-spaced layout with controlled randomness | `sample_grid` (`jitter>0`) or `sample_stratified` | core |
| Better 2-D coverage than `sample_uniform` at the same `n`, still randomized | `sample_stratified` | core |
| A hard guarantee that no two points are closer than some distance | `sample_poisson_disk` | `qmc` |
| A space-filling experimental design (each axis stratum hit once) | `sample_latin_hypercube` | `qmc` |
| The lowest achievable discrepancy, and `n` is (or can be) a power of 2 | `sample_sobol` | `qmc` |
| Low discrepancy without a constraint on `n` | `sample_halton` | `qmc` |

These are not interchangeable: `sample_uniform` and `sample_clusters` are genuinely random (independent draws), while `sample_stratified`/`sample_poisson_disk`/the low-discrepancy sequences deliberately trade independence for better coverage. Do not use a low-discrepancy sequence where a statistical test assumes independent samples, and do not describe `sample_uniform` output as "evenly spread" — by construction it isn't, that's what the other methods are for.

## Coordinate-space area, not physical area

`sample_uniform` and `sample_polygon` are **coordinate-system agnostic**: "uniform" means uniform with respect to area measured in the input's own `(x, y)` coordinate space. If you pass geographic `(longitude, latitude)` vertices, a degree of longitude covers a different physical (km) extent at the equator than near the poles, so a polygon that is uniform-in-degrees is *not* uniform-in-km² unless it is small enough, or close enough to the equator, for that distortion to be negligible for your purposes. RanCoord does not implement equal-area geographic sampling (e.g. geodesic-area-correct sampling over large regions); if you need that, pre-project your polygon into an equal-area CRS before calling `sample_polygon`, or treat the result as coordinate-space-uniform and account for the distortion yourself.

## `sample_polygon`: constrained Delaunay triangulation

Naive rejection sampling (draw uniformly in the bounding box, keep points inside the polygon, repeat) is the textbook approach, but its efficiency depends entirely on the polygon's fill ratio within its bounding box — a long thin polygon, or a small polygon inside a huge bounding box, can take arbitrarily many rejected draws per accepted point.

`sample_polygon` instead:

1. Triangulates the polygon (respecting holes) via `shapely.constrained_delaunay_triangles`, which produces triangles whose union exactly covers the polygon's area.
2. Selects a triangle per sample with probability proportional to its area.
3. Draws a point uniformly within the selected triangle via the standard barycentric method (reflecting points that land outside the unit triangle back inside it).

This is exact — not an approximation — for any valid simple polygon, concave or convex, with or without holes, and for `MultiPolygon`. It has no pathological worst case: triangulation cost is `O(n log n)` in the number of polygon vertices, done once regardless of how many samples you request.

## `sample_clusters`

A standard 2-D Gaussian-mixture generator: choose a cluster by `weights` (uniform by default), draw `(x, y)` from an isotropic Normal centered at that cluster with standard deviation `scale`. This is intentionally *not* a physically motivated spatial process (e.g. not a Thomas/Matérn cluster process) — it is the simplest model that produces "clustered demand"-shaped benchmark data. If `bounds` is given, out-of-bounds draws are rejected and redrawn (not clipped, which would distort the tails into spikes at the boundary) up to `max_resample_factor * n` attempts before raising.

## `sample_grid` and `sample_stratified`

`sample_grid` tiles `bounds` into `rows * cols` equal cells and places one point per cell center, optionally jittered by a fraction of the cell size. With `jitter=0` it is fully deterministic (no RNG involved at all).

`sample_stratified` is the "one random point per cell" generalization for arbitrary `n`: it tiles `bounds` into an as-square-as-possible grid with at least `n` cells, picks `n` of them without replacement, and draws one uniform point per selected cell. This gives materially better 2-D coverage than `sample_uniform` for the same `n` — the classic motivation for stratified sampling — at the cost of a slight, bounded anti-correlation (two points can't share a cell).

## `sample_poisson_disk`

Delegates to `scipy.stats.qmc.PoissonDisk`. `radius` is a hard minimum pairwise Euclidean distance, enforced in the same units as `bounds` (not normalized to `[0, 1]`). If you request a specific `n` and the radius/domain combination cannot fit that many points, `sample_poisson_disk` raises `ValueError` naming how many points it *could* place, rather than silently returning fewer. If you don't pass `n`, it fills the domain as densely as `radius` allows via `fill_space()`.

## Low-discrepancy sequences (`qmc` extra)

`sample_latin_hypercube`, `sample_sobol`, and `sample_halton` wrap `scipy.stats.qmc` engines and are quasi-random, not pseudo-random: they are designed to cover the domain more evenly than independent uniform draws, at the cost of losing the "each point is an independent draw" property that statistical tests sometimes assume.

- **Sobol'** sequences are only balanced (achieve their designed discrepancy bound) when `n` is a power of 2; other sizes still produce valid output but emit a `UserWarning`.
- **Halton** sequences have no special required sample size.
- **Latin hypercube** (`strength=1`) balances each axis's 1-D projection; `strength=2` additionally balances 2-D projections but only for select values of `n` (see `scipy.stats.qmc.LatinHypercube`).

## TSPLIB export scope

`save_tsplib` supports exactly two `EDGE_WEIGHT_TYPE`s: `EUC_2D` (planar) and `GEO` (TSPLIB's own geographic degrees-minutes encoding) — the two conventions covering the large majority of published TSP/VRP benchmark instances. It does not support explicit distance matrices, `ATT`, `CEIL_2D`, or other TSPLIB edge-weight types; RanCoord is not attempting full TSPLIB-format coverage, only a tightly scoped, correctly-tested subset useful for generating new benchmark instances.
