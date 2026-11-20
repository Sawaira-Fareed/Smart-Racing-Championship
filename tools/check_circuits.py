"""Validate all circuit JSONs in assets/tracks/."""
from __future__ import annotations
import os
import sys

_THIS_FILE = os.path.abspath(__file__)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_THIS_FILE))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src.core.track_loader import load_track
from src.utils.validators import validate_graph


def main() -> None:
    tracks_dir = os.path.join(_PROJECT_ROOT, "assets", "tracks")
    files = sorted(f for f in os.listdir(tracks_dir) if f.endswith(".json"))
    if not files:
        print(f"No JSON tracks found in {tracks_dir}")
        return
    for fname in files:
        path = os.path.join(tracks_dir, fname)
        g, cfg = load_track(path)
        report = validate_graph(g)
        status = "OK" if report.passed else "FAIL"
        print(f"{fname}: {status}  V={len(g.vertices)}  E={len(g.edges)}  "
              f"checkpoints={len(cfg['mandatory_checkpoints'])}  "
              f"shortcuts={sum(1 for e in g.edges.values() if e.is_shortcut)}")
        for err in report.errors:
            print(f"  - {err}")


if __name__ == "__main__":
    main()