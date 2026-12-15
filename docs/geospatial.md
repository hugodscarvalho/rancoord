# Geographic workflows

## Four different operations, not one

RanCoord supports geographic sampling by giving `sample_polygon`/`sample_uniform` a geographic region as input — it does not implement a dedicated "geographic sampler." This means four distinct operations, each with a different assumption, are easy to conflate:

| Operation | How | Assumption |
|---|---|---|
| Bounding-box sampling | `sample_uniform` over a `(min_lon, min_lat, max_lon, max_lat)` box | Uniform over the box's coordinate-degree area, not physical km² |
| Administrative-boundary sampling | `sample_polygon` over a real municipal/city polygon | Uniform over the polygon's coordinate-degree area, respecting its exact shape and holes |
| Physical-area-uniform sampling | Not implemented | Would require an equal-area projection; see below |
| Road-accessible sampling | Not implemented | `sample_polygon` samples anywhere in the polygon's interior, including rivers, buildings, and restricted land — it does not know about roads, buildings, or population density |

Uniformly sampling latitude and longitude does **not** produce points uniform over physical surface area: a degree of longitude covers less ground near the poles than at the equator. For small regions (a city, a district) this distortion is usually negligible; for country- or continent-scale polygons it is not. RanCoord does not implement equal-area geographic sampling — if you need it, project your polygon into an equal-area CRS (e.g. with `pyproj`/`geopandas`) before calling `sample_polygon`, and project the result back.

Do not treat RanCoord's geographic output as a list of accessible addresses, inhabited locations, or valid road-network positions — it is coordinate-space-uniform over whatever polygon you gave it, nothing more.

## Getting a polygon for a named place

`nominatim_geocoder` queries the public OpenStreetMap Nominatim instance and returns a `BoundingBox`; `polygon_from_boundingbox` turns that into a standard `(longitude, latitude)`-ordered `Polygon`. This requires the `geocoding` extra, a network connection, and is subject to [Nominatim's usage policy](https://operations.osmfoundation.org/policies/nominatim/) (identifying User-Agent, no heavy automation) — do not call it in a loop or in CI.

<!-- doctest: network -->

```python
import rancoord as rc

bbox = rc.nominatim_geocoder("Braga, Portugal")
# BoundingBox(min_lat=41.4637304, max_lat=41.6172027, min_lon=-8.5260855, max_lon=-8.2954703)
polygon = rc.polygon_from_boundingbox(bbox)
points = rc.sample_uniform(100, bounds=polygon.bounds, seed=42)
```

A `BoundingBox` is a rectangle, not the city's real administrative shape (coastlines, exclaves, irregular borders are flattened to their enclosing box). For an exact administrative boundary, fetch its polygon from a source that returns full geometry (e.g. a GeoPandas/OSM boundaries dataset) and pass that `Polygon`/`MultiPolygon` directly to `sample_polygon` — RanCoord's triangulation-based sampler respects holes and disconnected components (`MultiPolygon`) exactly.

## Reusing a boundary offline

Geocode once, save the result, and reuse it without a network call on every subsequent run:

<!-- doctest: network -->

```python
import json
import rancoord as rc

bbox = rc.nominatim_geocoder("Braga, Portugal")
with open("braga_bbox.json", "w") as f:
    json.dump(bbox._asdict(), f)

# Later, or in a test / CI run, with no network access:
with open("braga_bbox.json") as f:
    bbox = rc.BoundingBox(**json.load(f))
polygon = rc.polygon_from_boundingbox(bbox)
```

## Coordinate conventions

- **Sampling functions** (`sample_uniform`, `sample_polygon`, ...) are coordinate-system agnostic: they treat `bounds`/`polygon` vertices as plain `(x, y)` and never reorder them. Pass `(longitude, latitude)` — the standard GIS/Shapely/GeoJSON order — and the output columns are `(longitude, latitude)` in that order.
- **Distance functions** (`haversine_distance`, `geodesic_distance`, `osrm_distance`) take `(latitude, longitude)` — the opposite order, matching how geographic coordinates are conventionally spoken and written (`41.55°N, 8.42°W`).
- **`BoundingBox`** is `(min_lat, max_lat, min_lon, max_lon)`, matching Nominatim's own `boundingbox` field.
- **GeoJSON** (`save_geojson`) follows RFC 7946: `[longitude, latitude]`.

Mixing these up is the single most common source of silently-wrong geographic results; RanCoord does not detect or correct a swapped pair, since a swapped `(lat, lon)` is frequently still a validly-shaped, validly-ranged coordinate.

Use `reorder_coordinates` to convert explicitly between the two column orders — for example, before handing `(latitude, longitude)` points to `save_geojson`, which requires `(longitude, latitude)`:

```python
import rancoord as rc

points = rc.sample_uniform(10, bounds=(38.6, -9.3, 38.9, -9.0), seed=1)  # (lat, lon)
lonlat_points = rc.reorder_coordinates(points, source_order="latlon", target_order="lonlat")
rc.save_geojson(lonlat_points, "points.geojson")
```

This swaps columns only — it never reprojects or changes a coordinate reference system.

## Antimeridian and polar regions

Neither `sample_uniform`/`sample_polygon` nor the bounding-box/polygon helpers have special handling for the antimeridian (±180° longitude) or the poles. A region that crosses the antimeridian (e.g. part of Fiji or the Aleutian Islands) cannot be expressed as a single `min_lon < max_lon` bounding box — splitting it into two boxes (one on each side) and sampling each separately is the correct workaround. `haversine_distance`/`geodesic_distance` handle antimeridian-crossing *pairs* correctly (they compute great-circle/geodesic distance, not a naive longitude difference); it is only *region definition* that needs the split.

## Road distance vs. straight-line distance

`geodesic_distance`/`haversine_distance` are straight-line (great-circle/ellipsoidal) distances. `osrm_distance` (the `routing` extra) is an actual road-network driving distance from a public OSRM instance — always `>=` the straight-line distance between the same two points, and not guaranteed symmetric. See [`docs/distances.md`](distances.md) for the full comparison.

## Visualizing and exporting

`plot_coordinates` (the `visualization` extra) takes `(latitude, longitude)` points and returns an interactive `folium.Map` (never auto-saved — call `.save("map.html")` yourself). `save_geojson` writes an RFC 7946 `FeatureCollection` for any GIS tool (QGIS, GeoPandas, Mapbox, ...) that reads standard GeoJSON.
