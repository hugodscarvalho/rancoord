# Cookbook

Task-oriented recipes. Each is directly executable against the installed package. `rc` is `import rancoord as rc` throughout.

New to RanCoord? [`examples/getting_started.ipynb`](../examples/getting_started.ipynb) is a guided, narrative introduction; come back here once you know which task you're solving.

## Operations research and logistics

### Generate a uniform TSP instance

```python
points = rc.sample_uniform(50, bounds=(0.0, 0.0, 1000.0, 1000.0), seed=42)
matrix = rc.distance_matrix(points, metric="euclidean")
rc.save_tsplib(points, "uniform_50.tsp", name="uniform-50")
```

### Generate a clustered TSP/VRP instance (demand clusters)

```python
points = rc.sample_clusters(100, clusters=6, bounds=(0.0, 0.0, 1000.0, 1000.0), scale=30.0, seed=42)
```

`scale` controls how tight each cluster is; `clusters` and `bounds` control how spread out the clusters themselves are. See [`docs/sampling.md`](sampling.md) for the underlying mixture model.

### Generate depot + customer coordinates for a VRP

```python
import numpy as np

rng = np.random.default_rng(42)
depot = rc.sample_uniform(1, bounds=(0.0, 0.0, 1000.0, 1000.0), rng=rng)
customers = rc.sample_clusters(80, clusters=5, bounds=(0.0, 0.0, 1000.0, 1000.0), rng=rng)
fleet_points = np.vstack([depot, customers])  # row 0 is the depot
```

Sharing one `rng` across calls keeps the whole scenario reproducible from a single seed without the depot and customers coming from statistically coupled draws of the *same* distribution.

### Generate a collection of independent benchmark instances

```python
instances = [rc.sample_uniform(30, bounds=(0.0, 0.0, 100.0, 100.0), seed=s) for s in range(20)]
```

Each `seed` gives a fully independent, individually reproducible instance — the standard pattern for an experiment that needs many comparable problem instances.

### Generate facility-location inputs

```python
candidate_sites = rc.sample_grid(bounds=(0.0, 0.0, 100.0, 100.0), shape=(5, 5))
demand_points = rc.sample_clusters(200, clusters=8, bounds=(0.0, 0.0, 100.0, 100.0), seed=1)
cost_matrix = rc.pairwise_distances(demand_points, candidate_sites)  # (200, 25)
```

`cost_matrix[i, j]` is the cost of serving demand point `i` from candidate site `j` — the standard input to a p-median/p-center/facility-location formulation. RanCoord does not solve the facility-location problem itself.

### Export a cost/distance matrix to OR-Tools

<!-- doctest: integration -->

```python
from ortools.constraint_solver import pywrapcp

points = rc.sample_uniform(20, bounds=(0.0, 0.0, 1000.0, 1000.0), seed=1)
matrix = rc.distance_matrix(points)
scaled = (matrix * 1000).astype(int)  # OR-Tools requires integer costs

manager = pywrapcp.RoutingIndexManager(len(points), 1, 0)  # 1 vehicle, depot = node 0
routing = pywrapcp.RoutingModel(manager)


def distance_callback(from_index, to_index):
    return int(scaled[manager.IndexToNode(from_index)][manager.IndexToNode(to_index)])


transit_index = routing.RegisterTransitCallback(distance_callback)
routing.SetArcCostEvaluatorOfAllVehicles(transit_index)
solution = routing.SolveWithParameters(pywrapcp.DefaultRoutingSearchParameters())
```

Requires `pip install ortools` (not a RanCoord dependency). RanCoord supplies the coordinates and cost matrix; OR-Tools solves the routing problem.

### Read a RanCoord TSPLIB file back with an independent parser

<!-- doctest: integration -->

```python
import tsplib95

points = rc.sample_uniform(8, bounds=(0.0, 0.0, 100.0, 100.0), seed=1)
rc.save_tsplib(points, "instance.tsp", name="demo")
problem = tsplib95.load("instance.tsp")
problem.get_weight(1, 2)  # matches rc.distance_matrix(points)[0, 1], rounded per EUC_2D
```

Requires `pip install tsplib95`. Confirms the file is read correctly by a consumer other than RanCoord itself — verified in this repository's own test suite for both `EUC_2D` and `GEO`.

## Geospatial applications

See [`docs/geospatial.md`](geospatial.md) for the full treatment (bounding boxes vs. administrative boundaries, coordinate conventions, antimeridian handling). Representative recipes:

### Sample within a named city, then reuse the boundary offline

<!-- doctest: network -->

```python
bbox = rc.nominatim_geocoder("Braga, Portugal")  # one network call
polygon = rc.polygon_from_boundingbox(bbox)
points = rc.sample_polygon(polygon, n=100, seed=1)
```

See [`docs/geospatial.md`](geospatial.md#reusing-a-boundary-offline) for saving `bbox` so this network call only happens once.

### Sample within a polygon with holes or disconnected regions

```python
from shapely.geometry import MultiPolygon, Polygon

region = Polygon(
    [(0, 0), (10, 0), (10, 10), (0, 10)],
    holes=[[(4, 4), (6, 4), (6, 6), (4, 6)]],  # e.g. a lake or restricted zone
)
points = rc.sample_polygon(region, n=500, seed=1)  # none fall inside the hole

archipelago = MultiPolygon(
    [Polygon([(0, 0), (1, 0), (1, 1), (0, 1)]), Polygon([(10, 10), (12, 10), (12, 12), (10, 12)])]
)
points = rc.sample_polygon(
    archipelago, n=500, seed=1
)  # split across both components, weighted by area
```

### Export to GeoPandas / QGIS

<!-- doctest: integration -->

```python
import geopandas as gpd

points = rc.sample_uniform(5, bounds=(-9.3, 38.6, -9.0, 38.9), seed=1)
gdf = gpd.GeoDataFrame(geometry=gpd.points_from_xy(points[:, 0], points[:, 1]), crs="EPSG:4326")
```

Or skip the dependency entirely and hand any GIS tool, including QGIS, a standard file via `rc.save_geojson(points, "points.geojson")`.

### Compute geographic distances

```python
# bounds ordered (min_lat, min_lon, max_lat, max_lon) so the output columns are (lat, lon),
# matching distance_matrix's geographic-metric convention (see docs/geospatial.md).
points = rc.sample_uniform(5, bounds=(38.6, -9.3, 38.9, -9.0), seed=1)
matrix = rc.distance_matrix(points, metric="haversine")
```

## Machine learning and computational geometry

### Generate a clustered synthetic dataset for clustering evaluation

<!-- doctest: integration -->

```python
import pandas as pd
from sklearn.cluster import KMeans

points = rc.sample_clusters(300, clusters=5, bounds=(0.0, 0.0, 100.0, 100.0), scale=3.0, seed=1)
df = pd.DataFrame(points, columns=["x", "y"])
model = KMeans(n_clusters=5, n_init="auto", random_state=0).fit(points)
```

`rc.sample_clusters` gives you ground-truth-clustered data with a known generative model (number of clusters, centers, spread) to evaluate a clustering algorithm against — RanCoord does not itself cluster or label the output with the generating component index.

### Build a NetworkX graph from a distance matrix

<!-- doctest: integration -->

```python
import networkx as nx

points = rc.sample_uniform(10, bounds=(0.0, 0.0, 10.0, 10.0), seed=1)
matrix = rc.distance_matrix(points)
graph = nx.from_numpy_array(matrix)
```

### Benchmark a geometric algorithm across sample sizes

```python
for n in (100, 1_000, 10_000):
    points = rc.sample_uniform(n, bounds=(0.0, 0.0, 1.0, 1.0), seed=1)
    # time or exercise your algorithm on `points` here
```

## Scientific computing and experimental design

### Compare sampling methods under a controlled configuration

```python
bounds = (0.0, 0.0, 1.0, 1.0)
uniform = rc.sample_uniform(256, bounds=bounds, seed=1)
stratified = rc.sample_stratified(256, bounds=bounds, seed=1)
lhs = rc.sample_latin_hypercube(256, bounds=bounds, seed=1)
sobol = rc.sample_sobol(256, bounds=bounds, seed=1)  # 256 = 2**8: balanced
halton = rc.sample_halton(256, bounds=bounds, seed=1)
```

Same `n`, same `bounds`, same `seed` across methods isolates the *sampling method* as the only varying factor — see [`docs/sampling.md`](sampling.md) for which method to pick and why they are not interchangeable.

### Prepare a quasi-Monte Carlo integration design

```python
nodes = rc.sample_sobol(1024, bounds=(0.0, 0.0, 1.0, 1.0), seed=1)  # 1024 = 2**10
# evaluate your integrand at `nodes` and average, scaled by the domain area
```

## Engineering and education

### Generate a minimum-separation sensor/waypoint layout

```python
sensors = rc.sample_poisson_disk(bounds=(0.0, 0.0, 50.0, 50.0), radius=5.0, seed=1)
```

Guarantees every pair of sensors is at least `radius` apart, in the same units as `bounds`. Not linear-time in `n` — see the performance note on `sample_poisson_disk` in [`docs/sampling.md`](sampling.md) before using it for large `n`.

### Generate a reproducible spatial test fixture

```python
import pytest


@pytest.fixture
def sample_points():
    return rc.sample_uniform(20, bounds=(0.0, 0.0, 10.0, 10.0), seed=42)
```

A fixed `seed` makes the fixture's data identical on every test run without committing a data file.

## Reproducible research

### Generate independent reproducible random streams

```python
import numpy as np

parent = np.random.SeedSequence(42)
streams = [
    rc.sample_uniform(10, bounds=(0.0, 0.0, 10.0, 10.0), rng=np.random.default_rng(s))
    for s in parent.spawn(3)
]
```

`SeedSequence.spawn` is NumPy's documented mechanism for deriving statistically independent child streams from one root seed — preferred over reusing one `Generator` sequentially when the streams must be demonstrably independent (e.g. parallel workers).

### Record and reconstruct provenance

```python
from shapely.geometry import Polygon

region = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
points = rc.sample_polygon(region, n=250, seed=42)
meta = rc.provenance("sample_polygon", seed=42, n=250)
rc.save_json(points, "instance.json", provenance=meta)
```

See [`docs/reproducibility.md`](reproducibility.md) for exactly what provenance does and does not guarantee across versions.
