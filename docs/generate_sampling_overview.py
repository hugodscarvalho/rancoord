"""Generate `images/sampling_overview.png` from real RanCoord output.

Not part of the installed package or its dependencies. Run with:

    uv run --with matplotlib docs/generate_sampling_overview.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

import rancoord as rc

BOUNDS = (0.0, 0.0, 10.0, 10.0)
N = 300
SEED = 42

PANELS = [
    ("sample_uniform", lambda: rc.sample_uniform(N, bounds=BOUNDS, seed=SEED)),
    (
        "sample_polygon",
        lambda: rc.sample_polygon(
            __import__("shapely.geometry", fromlist=["Polygon"]).Polygon(
                [(1, 1), (9, 2), (9, 8), (5, 9), (1, 6)]
            ),
            N,
            seed=SEED,
        ),
    ),
    (
        "sample_clusters",
        lambda: rc.sample_clusters(N, clusters=5, bounds=BOUNDS, scale=0.4, seed=SEED),
    ),
    (
        "sample_grid (jittered)",
        lambda: rc.sample_grid(bounds=BOUNDS, shape=(17, 17), jitter=0.6, seed=SEED),
    ),
    ("sample_stratified", lambda: rc.sample_stratified(N, bounds=BOUNDS, seed=SEED)),
    ("sample_poisson_disk", lambda: rc.sample_poisson_disk(bounds=BOUNDS, radius=0.4, seed=SEED)),
    ("sample_sobol", lambda: rc.sample_sobol(256, bounds=BOUNDS, seed=SEED)),
    ("sample_halton", lambda: rc.sample_halton(N, bounds=BOUNDS, seed=SEED)),
]


def main() -> None:
    fig, axes = plt.subplots(2, 4, figsize=(14, 8.2), layout="constrained")
    for ax, (title, generate) in zip(axes.ravel(), PANELS, strict=True):
        points = generate()
        ax.scatter(points[:, 0], points[:, 1], s=8, c="#c0392b", linewidths=0)
        ax.set_title(title, fontsize=10, pad=8)
        ax.set_xlim(BOUNDS[0], BOUNDS[2])
        ax.set_ylim(BOUNDS[1], BOUNDS[3])
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color("#cccccc")
    fig.suptitle(f"RanCoord sampling methods (n={N}, seed={SEED})", fontsize=13)
    fig.get_layout_engine().set(h_pad=0.35, hspace=0.08)

    out_path = Path(__file__).resolve().parent.parent / "images" / "sampling_overview.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
