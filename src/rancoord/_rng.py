"""Reproducible RNG normalization shared by every sampling function."""

from __future__ import annotations

import numpy as np


def resolve_rng(
    seed: int | None = None,
    rng: np.random.Generator | None = None,
) -> np.random.Generator:
    """Resolve a single effective random generator from a seed and/or Generator.

    RanCoord never reads from or mutates NumPy's global RNG state
    (``numpy.random.seed``); every function that needs randomness accepts
    an explicit ``seed`` and/or ``rng`` and threads a local
    `numpy.random.Generator` through its computation instead.

    Args:
        seed: Integer seed used to build a fresh `numpy.random.Generator`.
            Mutually exclusive with `rng`.
        rng: An existing `numpy.random.Generator` to reuse as-is. Mutually
            exclusive with `seed`. Passing the same `rng` instance to two
            calls shares its state and advances it across both calls.

    Returns:
        A `numpy.random.Generator`. If both `seed` and `rng` are `None`,
        the generator is seeded from OS entropy and is therefore not
        reproducible.

    Raises:
        ValueError: If both `seed` and `rng` are provided.
    """
    if seed is not None and rng is not None:
        msg = "Provide either `seed` or `rng`, not both."
        raise ValueError(msg)
    if rng is not None:
        return rng
    return np.random.default_rng(seed)
