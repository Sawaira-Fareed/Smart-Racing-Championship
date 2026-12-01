"""
Unit tests for top_k and top_k_by_heapify (Section 5.5).
"""
from __future__ import annotations

import os
import sys
from functools import cmp_to_key

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.topk import top_k, top_k_by_heapify
from src.game.scoring import ChampionshipEntry, championship_comparator


def _entry(rid: int, pts: int, wins: int, sumpos: int, lap: float) -> ChampionshipEntry:
    e = ChampionshipEntry(racer_id=rid)
    e.total_points = pts
    e.wins = wins
    e.sum_of_finish_positions = sumpos
    e.best_fastest_lap = lap
    return e


def _sample_entries() -> list[ChampionshipEntry]:
    return [
        _entry(1, 50, 1, 10, 42.0),
        _entry(2, 120, 4, 5, 36.5),
        _entry(3, 85, 2, 7, 39.0),
        _entry(4, 120, 4, 4, 37.0),   # beats 2 on sum_of_finish_positions
        _entry(5, 10, 0, 18, 45.0),
        _entry(6, 95, 3, 6, 38.0),
    ]


# ---------------------------------------------------------------------
def test_top_k_matches_sort_first_k():
    items = _sample_entries()
    expected = sorted(items, key=cmp_to_key(championship_comparator))[:3]
    out = top_k(items, 3, championship_comparator)
    assert [e.racer_id for e in out] == [e.racer_id for e in expected]


# ---------------------------------------------------------------------
def test_top_k_by_heapify_matches_top_k_REGRESSION():
    items = _sample_entries()
    for k in (1, 2, 3, 4, 6):
        res_heap = top_k(items, k, championship_comparator)
        res_heapify = top_k_by_heapify(items, k, championship_comparator)
        assert [e.racer_id for e in res_heapify] == [e.racer_id for e in res_heap]

    # Also test plain numeric descending comparator to ensure no inverted comparator bug
    desc_cmp = lambda a, b: (-1 if a > b else (1 if a < b else 0))
    nums = [10, 99, 42, 7, 105, 64, 3]
    assert top_k_by_heapify(nums, 3, desc_cmp) == top_k(nums, 3, desc_cmp) == [105, 99, 64]


# ---------------------------------------------------------------------
def test_top_k_k_equals_n():
    items = _sample_entries()
    expected = [e.racer_id for e in sorted(items, key=cmp_to_key(championship_comparator))]
    assert [e.racer_id for e in top_k(items, len(items), championship_comparator)] == expected
    assert [e.racer_id for e in top_k_by_heapify(items, len(items), championship_comparator)] == expected


# ---------------------------------------------------------------------
def test_top_k_k_equals_one():
    items = _sample_entries()
    best_id = sorted(items, key=cmp_to_key(championship_comparator))[0].racer_id
    assert [e.racer_id for e in top_k(items, 1, championship_comparator)] == [best_id]
    assert [e.racer_id for e in top_k_by_heapify(items, 1, championship_comparator)] == [best_id]


# ---------------------------------------------------------------------
def test_top_k_k_zero_returns_empty():
    items = _sample_entries()
    assert top_k(items, 0, championship_comparator) == []
    assert top_k_by_heapify(items, 0, championship_comparator) == []
