"""
Experiment 5 — Sorting + Top-k (Section 7).

Verifies all 3 sorts agree, top-k equals prefix of full sort, and
measures runtime across random / sorted / reverse / duplicate / single
inputs. Includes a case requiring the racer-ID tie-breaker.

Outputs: exp5_sorting.csv
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.heap_sort import heap_sort
from src.algorithms.merge_sort import merge_sort
from src.algorithms.quick_sort import quick_sort
from src.algorithms.topk import top_k
from src.game.scoring import (
    ChampionshipEntry, championship_comparator, standings_sorted,
)
from experiments.common import (
    make_entries, time_runs, write_csv, print_table,
)


SORTS = {
    "merge": merge_sort,
    "quick": quick_sort,
    "heap":  heap_sort,
}


def main() -> None:
    rows = []

    # --- (a) Correctness: all 3 sorts agree ------------------------------
    for shape in ("random", "sorted", "reverse", "duplicates"):
        entries = make_entries(500, shape=shape, seed=1)
        ref = standings_sorted(entries)
        for name, fn in SORTS.items():
            result, _ = fn(entries, championship_comparator)
            rows.append({
                "case": f"agree_{shape}_{name}",
                "n": 500,
                "method": name,
                "mean_ms": 0, "stddev_ms": 0,
                "top_k": 0,
                "matches_ref": [e.racer_id for e in result] ==
                               [e.racer_id for e in ref],
            })

    # --- (b) Tie-breaker test --------------------------------------------
    tie_entries = _tie_entries()
    ref = standings_sorted(tie_entries)
    rows.append({
        "case": "tie_breaker",
        "n": len(tie_entries),
        "method": "reference",
        "mean_ms": 0, "stddev_ms": 0,
        "top_k": 0,
        "matches_ref": ref[0].racer_id == 1,  # racer 1 wins by ID
    })

    # --- (c) Top-k correctness -------------------------------------------
    big = make_entries(1000, shape="random", seed=3)
    ref_sorted = standings_sorted(big)
    for k in (5, 10, 50):
        topk = top_k(big, k, championship_comparator)
        rows.append({
            "case": f"topk_{k}",
            "n": 1000,
            "method": "topk_size_k",
            "mean_ms": 0, "stddev_ms": 0,
            "top_k": k,
            "matches_ref": [e.racer_id for e in topk] ==
                           [e.racer_id for e in ref_sorted[:k]],
        })

    # --- (d) Performance -------------------------------------------------
    for n in (1000, 10000):
        entries = make_entries(n, shape="random", seed=2)
        for name, fn in SORTS.items():
            t = time_runs(name,
                          lambda fn=fn: _sort_run(fn, entries))
            rows.append({
                "case": f"perf_{name}_n{n}",
                "n": n,
                "method": name,
                "mean_ms": round(t.mean_s * 1000, 3),
                "stddev_ms": round(t.stddev_s * 1000, 3),
                "top_k": 0,
                "matches_ref": True,
            })
        # top-k performance
        for k in (10, 100):
            t = time_runs("topk",
                          lambda k=k: _topk_run(big, k))
            rows.append({
                "case": f"perf_topk_k{k}_n{n}",
                "n": n,
                "method": "topk",
                "mean_ms": round(t.mean_s * 1000, 3),
                "stddev_ms": round(t.stddev_s * 1000, 3),
                "top_k": k,
                "matches_ref": True,
            })

    path = write_csv("exp5_sorting.csv", rows)
    print_table(rows)
    print(f"\nWrote {path}")


def _tie_entries() -> list[ChampionshipEntry]:
    """Multiple entries identical except racer_id -> tie-break by id."""
    out = []
    for rid in (1, 3, 2):
        e = ChampionshipEntry(racer_id=rid)
        e.total_points = 100
        e.wins = 2
        e.sum_of_finish_positions = 5
        e.best_fastest_lap = 45.0
        out.append(e)
    return out


def _sort_run(fn, entries):
    fn(entries, championship_comparator)
    return {}


def _topk_run(entries, k):
    top_k(entries, k, championship_comparator)
    return {}


if __name__ == "__main__":
    main()