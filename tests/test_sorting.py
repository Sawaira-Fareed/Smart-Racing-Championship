"""
Unit tests for Merge Sort, Quick Sort, Heap Sort, and top-k.

Covers:
    - all 3 sorts agree on every input shape
    - stable sorts preserve order of equal elements
    - top-k equals first k of full sort
    - tie-breaker falls through to racer_id
    - single-element and empty inputs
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


SORTS = {
    "merge": merge_sort,
    "quick": quick_sort,
    "heap":  heap_sort,
}


def _entry(rid, pts, wins, sumpos, lap):
    e = ChampionshipEntry(racer_id=rid)
    e.total_points = pts
    e.wins = wins
    e.sum_of_finish_positions = sumpos
    e.best_fastest_lap = lap
    return e


def _ids(entries):
    return [e.racer_id for e in entries]


# ---------------------------------------------------------------------
def test_all_sorts_agree_on_simple_list():
    entries = [
        _entry(0, 100, 3, 10, 40.0),
        _entry(1, 200, 4, 5, 38.0),
        _entry(2, 150, 2, 8, 42.0),
        _entry(3, 250, 5, 3, 35.0),
    ]
    ref = _ids(standings_sorted(entries))
    for name, fn in SORTS.items():
        out, _ = fn(entries, championship_comparator)
        assert _ids(out) == ref, f"{name} disagrees with reference"


def test_empty_input():
    for name, fn in SORTS.items():
        out, _ = fn([], championship_comparator)
        assert out == [], f"{name} on empty"


def test_single_element():
    entries = [_entry(0, 100, 1, 3, 40.0)]
    for name, fn in SORTS.items():
        out, _ = fn(entries, championship_comparator)
        assert _ids(out) == [0], f"{name} on single"


def test_duplicate_heavy():
    entries = [_entry(i, 100, 2, 10, 40.0) for i in range(50)]
    ref = _ids(standings_sorted(entries))
    for name, fn in SORTS.items():
        out, _ = fn(entries, championship_comparator)
        assert _ids(out) == ref, f"{name} on duplicates"


def test_tie_breaker_racer_id():
    # All identical except racer_id -> tie-break by lower id
    entries = [_entry(3, 100, 2, 5, 40.0),
               _entry(1, 100, 2, 5, 40.0),
               _entry(2, 100, 2, 5, 40.0)]
    for name, fn in SORTS.items():
        out, _ = fn(entries, championship_comparator)
        assert _ids(out) == [1, 2, 3], f"{name} tie-break failed: {_ids(out)}"


def test_wins_dominate():
    # entries with more wins rank higher regardless of other fields
    entries = [
        _entry(0, 100, 3, 5, 30.0),   # 3 wins
        _entry(1, 90, 1, 3, 25.0),    # 1 win, better other stats
    ]
    for name, fn in SORTS.items():
        out, _ = fn(entries, championship_comparator)
        assert _ids(out)[0] == 0, f"{name}: wins should dominate"


def test_sum_positions_breaks_tie():
    # same wins, different sum_positions
    entries = [
        _entry(0, 100, 2, 10, 40.0),  # sum 10
        _entry(1, 100, 2, 5, 40.0),   # sum 5 -> should win
    ]
    for name, fn in SORTS.items():
        out, _ = fn(entries, championship_comparator)
        assert _ids(out)[0] == 1, f"{name}: lower sum_positions should win"


def test_fastest_lap_breaks_tie():
    # same wins and sum_positions, different lap
    entries = [
        _entry(0, 100, 2, 5, 45.0),   # slower
        _entry(1, 100, 2, 5, 40.0),   # faster -> should win
    ]
    for name, fn in SORTS.items():
        out, _ = fn(entries, championship_comparator)
        assert _ids(out)[0] == 1, f"{name}: lower lap should win"


# ---------------------------------------------------------------------
def test_topk_matches_full_sort_prefix():
    entries = [_entry(i, i * 10, i % 5, 10 - (i % 5), 40.0 - i * 0.1)
               for i in range(100)]
    ref = _ids(standings_sorted(entries))
    for k in (1, 5, 10, 50):
        top = top_k(entries, k, championship_comparator)
        assert _ids(top) == ref[:k], f"topk k={k} disagrees"


def test_topk_handles_k_greater_than_n():
    entries = [_entry(0, 100, 1, 1, 40.0)]
    top = top_k(entries, 100, championship_comparator)
    assert len(top) == 1


def test_topk_zero_k():
    entries = [_entry(0, 100, 1, 1, 40.0)]
    top = top_k(entries, 0, championship_comparator)
    assert top == []


# ---------------------------------------------------------------------
if __name__ == "__main__":
    import traceback
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"  PASS  {name}")
            except Exception:
                failed += 1
                print(f"  FAIL  {name}")
                traceback.print_exc()
    print(f"\n{'-'*40}\n{'FAILED' if failed else 'ALL PASSED'} ({failed} failures)")
    sys.exit(1 if failed else 0)