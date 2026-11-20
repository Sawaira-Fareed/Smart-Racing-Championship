"""
Generate circuit_2.json and circuit_3.json using the backtracking generator.

Run from the project root (smart-racing-championship/):
    python tools/generate_circuits.py

Or from anywhere:
    python smart-racing-championship/tools/generate_circuits.py
"""
from __future__ import annotations

import json
import os
import sys

# --- Robustly find the PROJECT ROOT no matter where we're called from ---
_THIS_FILE = os.path.abspath(__file__)
# tools/generate_circuits.py -> tools/ -> project root
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_THIS_FILE))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# Sanity check: make sure src/ is importable from here
if not os.path.isdir(os.path.join(_PROJECT_ROOT, "src")):
    raise SystemExit(
        f"Could not find src/ under {_PROJECT_ROOT}. "
        f"Run this script from inside the project folder."
    )

from src.algorithms.backtracking_gen import GenConfig, generate_track
from src.core.track_loader import build_graph_from_dict
from src.utils.validators import validate_graph


CONFIGS = [
    (2, GenConfig(n_vertices=22, n_checkpoints=10, n_shortcuts=2,
                  n_fuel=2, n_nitro=2, extra_edges=10, seed=17)),
    (3, GenConfig(n_vertices=24, n_checkpoints=10, n_shortcuts=2,
                  n_fuel=3, n_nitro=2, extra_edges=12, seed=42)),
]


def try_generate(cfg: GenConfig, max_seeds: int = 100) -> dict:
    start_seed = cfg.seed
    for seed in range(start_seed, start_seed + max_seeds):
        cfg.seed = seed
        try:
            track = generate_track(cfg)
        except RuntimeError:
            continue
        g, _ = build_graph_from_dict(track)
        report = validate_graph(g)
        if report.passed:
            print(f"  seed={seed}: VALID "
                  f"(V={len(g.vertices)}, E={len(g.edges)})")
            return track
        print(f"  seed={seed}: FAIL -> {report.errors[:2]}")
    raise RuntimeError(f"No valid seed in [{start_seed}, {start_seed+max_seeds})")


def main() -> None:
    # Write to the project root's assets/tracks/ regardless of cwd
    out_dir = os.path.join(_PROJECT_ROOT, "assets", "tracks")
    os.makedirs(out_dir, exist_ok=True)

    for num, cfg in CONFIGS:
        print(f"Generating circuit_{num}.json ...")
        track = try_generate(cfg)
        assert len(track["mandatory_checkpoints"]) == 10, \
            f"circuit_{num} needs 10 checkpoints, got " \
            f"{len(track['mandatory_checkpoints'])}"
        path = os.path.join(out_dir, f"circuit_{num}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(track, fh, indent=2)
        print(f"  wrote {path}")


if __name__ == "__main__":
    main()