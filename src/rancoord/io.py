"""Explicit, no-hidden-side-effects export and provenance helpers.

Every function here writes exactly the file you asked for, at the path
you asked for — there is no automatic directory creation, timestamped
filename, or implicit save triggered by a compute function. Parent
directories must already exist; if they don't, the underlying
`FileNotFoundError` is raised as-is.
"""

from __future__ import annotations

import csv
import json
from importlib.metadata import version
from pathlib import Path
from typing import Any, Literal

from numpy.typing import ArrayLike

from ._validation import as_point_array


def provenance(generator: str, *, seed: int | None = None, **parameters: Any) -> dict[str, Any]:
    """Build a reproducibility-metadata record for a generated sample.

    Args:
        generator: Name of the generating function, e.g. `"sample_polygon"`.
        seed: The integer seed used, if any. `None` if an unseeded `rng`
            (or no RNG at all) was used; `seed` alone does not guarantee
            reproducibility across RanCoord/NumPy versions, see
            `docs/reproducibility.md`.
        **parameters: Any additional generator parameters worth recording
            (e.g. `n`, `bounds`, `radius`).

    Returns:
        A JSON-serializable `dict` with keys `generator`, `seed`,
        `rancoord_version`, and `parameters`.

    Example:
        >>> import rancoord as rc
        >>> meta = rc.provenance("sample_uniform", seed=42, n=100, bounds=(0, 0, 10, 10))
        >>> meta["generator"]
        'sample_uniform'
    """
    return {
        "generator": generator,
        "seed": seed,
        "rancoord_version": version("rancoord"),
        "parameters": parameters,
    }


def save_csv(points: ArrayLike, path: str | Path, *, columns: tuple[str, str] = ("x", "y")) -> None:
    """Save points as a two-column CSV file.

    Args:
        points: `(n, 2)` array-like of points.
        path: Destination file path. Its parent directory must exist.
        columns: Header names for the two columns.

    Raises:
        ValueError: If `points` is malformed.
        FileNotFoundError: If the parent directory of `path` does not exist.
    """
    arr = as_point_array(points)
    with Path(path).open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(arr.tolist())


def save_txt(points: ArrayLike, path: str | Path, *, columns: tuple[str, str] = ("x", "y")) -> None:
    """Save points as a tab-separated plain-text file.

    Args:
        points: `(n, 2)` array-like of points.
        path: Destination file path. Its parent directory must exist.
        columns: Header names for the two columns.

    Raises:
        ValueError: If `points` is malformed.
        FileNotFoundError: If the parent directory of `path` does not exist.
    """
    arr = as_point_array(points)
    with Path(path).open("w") as handle:
        handle.write(f"{columns[0]}\t{columns[1]}\n")
        for x, y in arr:
            handle.write(f"{x}\t{y}\n")


def save_json(
    points: ArrayLike,
    path: str | Path,
    *,
    columns: tuple[str, str] = ("x", "y"),
    provenance: dict[str, Any] | None = None,
) -> None:
    """Save points as JSON: a list of `{column: value}` records.

    Args:
        points: `(n, 2)` array-like of points.
        path: Destination file path. Its parent directory must exist.
        columns: Field names for the two coordinate values.
        provenance: Optional reproducibility metadata (see
            `rancoord.provenance`) embedded under a top-level
            `"provenance"` key alongside `"points"`. If omitted, the file
            is just the bare list of points (preserving the simplest
            possible schema).

    Raises:
        ValueError: If `points` is malformed.
        FileNotFoundError: If the parent directory of `path` does not exist.
    """
    arr = as_point_array(points)
    records = [{columns[0]: float(x), columns[1]: float(y)} for x, y in arr]
    payload: list[dict[str, float]] | dict[str, Any] = records
    if provenance is not None:
        payload = {"provenance": provenance, "points": records}
    with Path(path).open("w") as handle:
        json.dump(payload, handle)


def save_geojson(
    points: ArrayLike,
    path: str | Path,
    *,
    provenance: dict[str, Any] | None = None,
) -> None:
    """Save points as a GeoJSON `FeatureCollection` of `Point` features.

    Args:
        points: `(n, 2)` array-like of points whose columns are already
            `(longitude, latitude)`, per RFC 7946 — RanCoord does not
            reorder coordinates for you.
        path: Destination file path. Its parent directory must exist.
        provenance: Optional reproducibility metadata (see
            `rancoord.provenance`), embedded in the `FeatureCollection`'s
            top-level `"properties"` member.

    Raises:
        ValueError: If `points` is malformed.
        FileNotFoundError: If the parent directory of `path` does not exist.
    """
    arr = as_point_array(points)
    feature_collection: dict[str, Any] = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [float(lon), float(lat)]},
                "properties": {},
            }
            for lon, lat in arr
        ],
    }
    if provenance is not None:
        feature_collection["properties"] = provenance
    with Path(path).open("w") as handle:
        json.dump(feature_collection, handle)


def save_xlsx(
    points: ArrayLike,
    path: str | Path,
    *,
    columns: tuple[str, str] = ("x", "y"),
) -> None:
    """Save points as a two-column Excel workbook.

    Requires the optional `excel` extra (`pip install rancoord[excel]`).

    Args:
        points: `(n, 2)` array-like of points.
        path: Destination file path. Its parent directory must exist.
        columns: Header names for the two columns.

    Raises:
        ImportError: If `xlsxwriter` is not installed.
        ValueError: If `points` is malformed.
    """
    try:
        import xlsxwriter
    except ImportError as exc:
        msg = (
            "`save_xlsx` requires the optional 'excel' extra. "
            "Install it with `pip install rancoord[excel]`."
        )
        raise ImportError(msg) from exc

    arr = as_point_array(points)
    workbook = xlsxwriter.Workbook(str(path))
    worksheet = workbook.add_worksheet()
    worksheet.write_row(0, 0, columns)
    worksheet.write_column(1, 0, arr[:, 0].tolist())
    worksheet.write_column(1, 1, arr[:, 1].tolist())
    workbook.close()


EdgeWeightType = Literal["EUC_2D", "GEO"]


def _to_tsplib_geo(value: float) -> float:
    """Encode a decimal-degree value into TSPLIB's `DDD.MM` GEO convention.

    TSPLIB's `GEO` edge-weight type does not store decimal degrees: by
    convention (see TSPLIB95's reference `GEOM` distance routine), the
    integer part is whole degrees and the fractional part is minutes over
    100, e.g. 38 degrees 58 minutes is written `38.58`, not `38.966667`.
    Writing raw decimal degrees under `GEO` is silently misinterpreted by
    any conforming reader.
    """
    degrees = float(int(value))
    minutes = (value - degrees) * 60.0
    return degrees + minutes / 100.0


def save_tsplib(
    points: ArrayLike,
    path: str | Path,
    *,
    name: str = "rancoord",
    comment: str | None = None,
    edge_weight_type: EdgeWeightType = "EUC_2D",
) -> None:
    """Save points as a minimal TSPLIB `.tsp` instance file.

    Supports the `EUC_2D` (planar Euclidean, `points` columns are
    `(x, y)`) and `GEO` (TSPLIB's geographic encoding, `points` columns
    are `(latitude, longitude)` in decimal degrees) edge-weight types
    only — the two conventions covering the overwhelming majority of
    published TSP/VRP benchmark instances. Other TSPLIB edge-weight types
    (`ATT`, `CEIL_2D`, explicit matrices, ...) are not supported.

    For `GEO`, each decimal-degree coordinate is re-encoded into TSPLIB's
    own `DDD.MM` convention (whole degrees plus minutes-over-100, per the
    TSPLIB95 reference `GEOM` distance routine) before being written; a
    conforming TSPLIB reader recovers the original decimal degrees. Do
    not pass already-`DDD.MM`-encoded values — they are interpreted as
    plain decimal degrees and double-converted.

    Args:
        points: `(n, 2)` array-like of points; see `edge_weight_type` for
            the expected column order.
        path: Destination file path. Its parent directory must exist.
        name: `NAME` field.
        comment: Optional `COMMENT` field.
        edge_weight_type: `"EUC_2D"` or `"GEO"`.

    Raises:
        ValueError: If `points` is malformed or `edge_weight_type` is
            unsupported.
        FileNotFoundError: If the parent directory of `path` does not exist.

    Example:
        >>> import rancoord as rc
        >>> points = rc.sample_uniform(10, bounds=(0.0, 0.0, 100.0, 100.0), seed=42)
        >>> rc.save_tsplib(points, "instance.tsp")  # doctest: +SKIP
    """
    arr = as_point_array(points)
    if edge_weight_type not in ("EUC_2D", "GEO"):
        msg = f"`edge_weight_type` must be 'EUC_2D' or 'GEO', got {edge_weight_type!r}."
        raise ValueError(msg)

    lines = [
        f"NAME: {name}",
        f"COMMENT: {comment}" if comment else "COMMENT: Generated by rancoord",
        "TYPE: TSP",
        f"DIMENSION: {arr.shape[0]}",
        f"EDGE_WEIGHT_TYPE: {edge_weight_type}",
        "NODE_COORD_SECTION",
    ]
    convert = _to_tsplib_geo if edge_weight_type == "GEO" else float
    for i, (a, b) in enumerate(arr, start=1):
        lines.append(f"{i} {convert(a):.6f} {convert(b):.6f}")
    lines.append("EOF")

    with Path(path).open("w") as handle:
        handle.write("\n".join(lines) + "\n")
