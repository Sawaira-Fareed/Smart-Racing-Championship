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


def test_championship_comparator_uses_points_first():
    # Racer A: 90 points, 0 wins
    # Racer B: 25 points, 1 win
    # A should rank HIGHER than B (90 > 25)
    from functools import cmp_to_key
    a = ChampionshipEntry(racer_id=1, total_points=90, wins=0,
                          sum_of_finish_positions=5, best_fastest_lap=20.0)
    b = ChampionshipEntry(racer_id=2, total_points=25, wins=1,
                          sum_of_finish_positions=2, best_fastest_lap=19.0)
    sorted_list = sorted([b, a], key=cmp_to_key(championship_comparator))
    assert sorted_list[0].racer_id == 1  # A first (more points)
    for name, fn in SORTS.items():
        out, _ = fn([b, a], championship_comparator)
        assert _ids(out) == [1, 2], f"{name}: points must rank before wins"


def test_championship_comparator_tie_breaks():
    # When points tie -> wins -> sum_of_finish_positions -> best_fastest_lap -> racer_id
    from functools import cmp_to_key
    e_wins = _entry(10, 100, 3, 12, 45.0)       # 100 pts, 3 wins -> 1st
    e_sum = _entry(11, 100, 2, 4, 45.0)         # 100 pts, 2 wins, sum 4 -> 2nd
    e_lap = _entry(12, 100, 2, 6, 38.0)         # 100 pts, 2 wins, sum 6, lap 38 -> 3rd
    e_id1 = _entry(1, 100, 2, 6, 40.0)          # 100 pts, 2 wins, sum 6, lap 40, id 1 -> 4th
    e_id2 = _entry(2, 100, 2, 6, 40.0)          # 100 pts, 2 wins, sum 6, lap 40, id 2 -> 5th

    shuffled = [e_id2, e_lap, e_id1, e_wins, e_sum]
    ordered = sorted(shuffled, key=cmp_to_key(championship_comparator))
    assert _ids(ordered) == [10, 11, 12, 1, 2]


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