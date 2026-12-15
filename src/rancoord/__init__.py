"""RanCoord: reproducible spatial coordinate and benchmark-instance generation.

RanCoord generates reproducible spatial coordinate sets and
benchmark-ready instances for routing, location, simulation and spatial
research, with explicit RNG control, validated geometry and distance
semantics, and lightweight interoperable export (CSV/JSON/GeoJSON/
TSPLIB/XLSX).

See the project README and `docs/` for sampling, reproducibility and
distance semantics. `rancoord.legacy` holds deprecated wrappers for the
pre-0.1.0 API.
"""

from __future__ import annotations

from importlib.metadata import version as _version

from . import legacy
from .coordinates import reorder_coordinates
from .distances import (
    distance_matrix,
    euclidean_distance,
    geodesic_distance,
    haversine_distance,
    manhattan_distance,
    pairwise_distances,
)
from .geocoding import BoundingBox, nominatim_geocoder, polygon_from_boundingbox
from .io import provenance, save_csv, save_geojson, save_json, save_tsplib, save_txt, save_xlsx
from .routing import OSRMError, osrm_distance
from .sampling import (
    sample_clusters,
    sample_grid,
    sample_halton,
    sample_latin_hypercube,
    sample_poisson_disk,
    sample_polygon,
    sample_sobol,
    sample_stratified,
    sample_uniform,
)
from .visualization import plot_coordinates

__version__ = _version("rancoord")

__all__ = [
    "BoundingBox",
    "OSRMError",
    "__version__",
    "distance_matrix",
    "euclidean_distance",
    "geodesic_distance",
    "haversine_distance",
    "legacy",
    "manhattan_distance",
    "nominatim_geocoder",
    "osrm_distance",
    "pairwise_distances",
    "plot_coordinates",
    "polygon_from_boundingbox",
    "provenance",
    "reorder_coordinates",
    "sample_clusters",
    "sample_grid",
    "sample_halton",
    "sample_latin_hypercube",
    "sample_poisson_disk",
    "sample_polygon",
    "sample_sobol",
    "sample_stratified",
    "sample_uniform",
    "save_csv",
    "save_geojson",
    "save_json",
    "save_tsplib",
    "save_txt",
    "save_xlsx",
]
