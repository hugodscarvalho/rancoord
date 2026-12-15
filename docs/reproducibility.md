# Reproducibility

## RNG contract

Every sampling function in `rancoord` accepts two mutually exclusive, keyword-only parameters:

- `seed: int | None` — builds a fresh `numpy.random.Generator` via `numpy.random.default_rng(seed)`.
- `rng: numpy.random.Generator | None` — reuses an existing `Generator` as-is, advancing its state.

If neither is given, a `Generator` seeded from OS entropy is used and the call is **not** reproducible. RanCoord never reads or mutates `numpy.random.seed()`'s global state, so calling a RanCoord function cannot change the behavior of unrelated code that uses NumPy's legacy global RNG, and vice versa.

```python
import numpy as np
import rancoord as rc

# Two independent, reproducible calls:
a = rc.sample_uniform(100, bounds=(0, 0, 10, 10), seed=42)
b = rc.sample_uniform(100, bounds=(0, 0, 10, 10), seed=42)
assert (a == b).all()

# Sharing one Generator across calls advances its state between them
# (the two point sets are different, but the *pair* is reproducible):
rng = np.random.default_rng(42)
c = rc.sample_uniform(50, bounds=(0, 0, 10, 10), rng=rng)
d = rc.sample_clusters(50, clusters=3, bounds=(0, 0, 10, 10), rng=rng)
```

## What is and isn't guaranteed

**Guaranteed, within one installed environment:** calling the same function with the same `seed` and the same other parameters, on the same RanCoord + NumPy + SciPy versions, on the same platform, produces identical output.

**Not guaranteed:**

- **Across RanCoord versions.** A future release may change an algorithm's internal draw order (e.g. to fix a bug, as happened with the triangulation-based `sample_polygon`, or to improve performance) without changing its public contract (still uniform-by-area, still the same shape/dtype). Pin your RanCoord version if you need long-term bit-for-bit reproduction of a specific benchmark instance, and consider saving the generated points themselves (see below), not just the seed.
- **Across NumPy/SciPy versions.** `numpy.random.Generator`'s `PCG64` bit generator is stable across NumPy versions by design, but `scipy.stats.qmc` engines (used by `sample_poisson_disk`, `sample_latin_hypercube`, `sample_sobol`, `sample_halton`) are not covered by the same guarantee.
- **Across CPU architectures**, for floating-point edge cases (sub-ULP differences in transcendental functions).

## Recording provenance

For anything you intend to reuse or publish, save the generated points themselves, plus enough metadata to explain how they were made:

```python
from shapely.geometry import Polygon

region = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
points = rc.sample_polygon(region, n=250, seed=42)
meta = rc.provenance("sample_polygon", seed=42, n=250)
rc.save_json(points, "instance.json", provenance=meta)
```

`rc.provenance(...)` records the generator name, seed, RanCoord version, and any parameters you pass it — enough to explain *how* an instance was made, intentionally not enough to promise exact regeneration across versions (see above). It does not include a timestamp: RanCoord does not consider a generation time part of an instance's scientific identity, and omits it to keep provenance records deterministic byte-for-byte for the same inputs.
