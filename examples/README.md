# Examples

[`getting_started.ipynb`](getting_started.ipynb) is RanCoord's canonical practical introduction: sampling strategies, geometry-constrained sampling, a small geographic workflow, distance computation, an applied facility-location benchmark, export, and reproducibility — in one coherent walkthrough.

## Running it

```sh
pip install "rancoord[qmc,visualization,excel]" matplotlib jupyterlab
jupyter lab examples/getting_started.ipynb
```

From a local development checkout, install the package itself in editable mode first:

```sh
pip install -e ".[qmc,visualization,excel]"
```

The notebook's default path is fully offline and deterministic; two cells make an explicitly optional, clearly marked live network call (Nominatim geocoding, OSRM routing) and are skipped unless you opt in within the notebook itself.
