# Contributing

Thanks for considering a contribution to RanCoord. Participation is governed by the [Code of Conduct](CODE_OF_CONDUCT.md).

## Setup

```sh
git clone https://github.com/hugodscarvalho/rancoord.git
cd rancoord
uv sync --all-groups --all-extras
```

## Before opening a pull request

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest --cov=rancoord
```

All four must pass. `pytest` also runs the doctests embedded in every public function's docstring (`--doctest-modules`), so keep examples accurate and runnable.

## Scope

RanCoord is a small, focused library for reproducible spatial coordinate and benchmark-instance generation. It is deliberately **not** a TSP/VRP solver, a general GIS framework, a routing engine, or an optimization platform — new features should fit that scope. If you're proposing something larger, please open an issue first to discuss the design before writing code.

## Design conventions

- **Reproducibility:** any function that uses randomness takes `seed: int | None` and/or `rng: numpy.random.Generator | None` (mutually exclusive), and must never touch NumPy's global RNG state.
- **No hidden side effects:** sampling/compute functions don't write files, plot, or print by default. Saving and plotting are explicit, separate calls.
- **Explicit coordinate semantics:** document whether a function treats its input as `(x, y)` planar or `(latitude, longitude)` geographic, and never silently reorder either. `reorder_coordinates` is the one sanctioned, explicit axis swap; do not add ad hoc reordering logic elsewhere.
- **`ValueError`/`TypeError` for invalid input**, not `assert` (assertions can be stripped by `-O`).
- **Optional dependencies stay optional:** anything behind an extra must be imported lazily, inside the function that needs it, with an `ImportError` naming the extra to install.
- **Google-style docstrings** on every public function: `Args`, `Returns`, `Raises`, and an `Example` with real, verified output (it's run as a doctest).

## Tests

New functionality needs tests in the matching layer:

- `tests/unit/` — input validation, error paths, exact small cases.
- `tests/property/` — Hypothesis-based invariants (shape, bounds, symmetry, reproducibility) over randomized inputs, with a fixed `deadline=None` and a bounded `max_examples`.
- `tests/integration/` — optional-extra boundaries; mock network calls, never depend on a live external service.
- `tests/smoke/` — package-level import/metadata checks.
- `tests/docs/` — executes every fenced Python example in `README.md`/`docs/*.md`. Examples are standalone by default; mark one with a `<!-- doctest: integration -->` comment on the line before its fence if it needs a third-party package that isn't a RanCoord dependency (skipped if not installed, run for real in CI's `docs-examples` job), or `<!-- doctest: network -->` if it makes a real network call (skipped unless `pytest --run-network`). Keep every other example runnable with only `rc` (`import rancoord as rc`) already bound.

Statistical tests must use a fixed seed and a tolerance wide enough to be non-flaky — don't assert on an exact p-value or an exact random draw.

## Example notebook

`examples/getting_started.ipynb` is executed end-to-end in CI (offline, deterministic path
only). After changing it, regenerate its outputs and check it still runs clean:

```sh
uv sync --group examples --all-extras
uv run jupyter execute --timeout=120 examples/getting_started.ipynb --inplace
```

## Commit / PR style

Keep commits focused. Describe *why* a change was made in the PR description, not just what changed (the diff already shows that).
