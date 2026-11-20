"""
Unit tests for Knapsack DP, Refuel DP, and Greedy.

Covers:
    - DP matches exhaustive search on small cases
    - DP reconstructs correct items
    - Greedy is feasible but not always optimal (spec_ABC + team_2)
    - Zero-cost items handled correctly
    - Refuel DP feasible / infeasible cases
"""
from __future__ import annotations

import itertools
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.knapsack_dp import PickupItem, knapsack_dp
from src.algorithms.knapsack_greedy import knapsack_greedy
from src.algorithms.refuel_dp import refuel_dp


def _exhaustive(items, budget):
    best = 0
    for r in range(len(items) + 1):
        for combo in itertools.combinations(items, r):
            c = sum(it.cost for it in combo)
            if c <= budget:
                v = sum(it.value for it in combo)
                best = max(best, v)
    return best


# ---------------------------------------------------------------------
def test_dp_matches_exhaustive_small():
    items = [
        PickupItem(0, 2, 5),
        PickupItem(1, 3, 8),
        PickupItem(2, 4, 10),
        PickupItem(3, 5, 12),
    ]
    for budget in range(0, 20):
        dp = knapsack_dp(items, budget)
        brute = _exhaustive(items, budget)
        assert dp.total_value == brute, \
            f"budget={budget}: DP={dp.total_value} brute={brute}"


def test_dp_reconstruction_cost_within_budget():
    items = [
        PickupItem(0, 5, 10),
        PickupItem(1, 4, 8),
        PickupItem(2, 6, 12),
    ]
    r = knapsack_dp(items, budget=10)
    assert r.total_cost <= 10
    assert sum(it.value for it in r.selected) == r.total_value


def test_dp_empty_budget():
    items = [PickupItem(0, 3, 5)]
    r = knapsack_dp(items, 0)
    assert r.total_value == 0
    assert r.selected == []


def test_greedy_feasible():
    items = [
        PickupItem(0, 3, 9),
        PickupItem(1, 4, 11),
        PickupItem(2, 4, 11),
    ]
    r = knapsack_greedy(items, budget=8)
    assert r.total_cost <= 8


def test_greedy_suboptimal_on_spec_ABC():
    # Spec example: budget 10; A(6,30), B(5,24), C(5,24)
    # Greedy picks A (ratio 5.0), DP picks B+C (value 48)
    items = [
        PickupItem(0, 6, 30),
        PickupItem(1, 5, 24),
        PickupItem(2, 5, 24),
    ]
    g = knapsack_greedy(items, budget=10)
    d = knapsack_dp(items, budget=10)
    assert g.total_value == 30
    assert d.total_value == 48
    assert g.total_value < d.total_value


def test_greedy_suboptimal_team_2():
    # team_2 from exp3: zero-cost item then budget squeeze
    items = [
        PickupItem(0, 0, 5),
        PickupItem(1, 6, 24),
        PickupItem(2, 5, 18),
        PickupItem(3, 5, 18),
    ]
    g = knapsack_greedy(items, budget=10)
    d = knapsack_dp(items, budget=10)
    assert d.total_value > g.total_value


def test_greedy_zero_cost_handled():
    # zero-cost item should always be taken (free value)
    items = [
        PickupItem(0, 0, 5),
        PickupItem(1, 10, 100),
    ]
    g = knapsack_greedy(items, budget=5)
    assert any(it.item_id == 0 for it in g.selected)


def test_greedy_deterministic_tie_break():
    # equal ratios -> lower id first
    items = [
        PickupItem(2, 5, 10),
        PickupItem(1, 5, 10),
        PickupItem(0, 5, 10),
    ]
    g = knapsack_greedy(items, budget=10)
    ids = [it.item_id for it in g.selected]
    # Only 2 fit in budget 10
    assert ids == [0, 1], f"deterministic tie-break failed: {ids}"


# ---------------------------------------------------------------------
def test_refuel_dp_feasible_simple():
    # 2 stations, fuel-to-next: [30, 20]; capacity 100, start fuel 100
    # Should not need to buy anything.
    plan = refuel_dp(stations_fuel_to_next=[30, 20],
                     capacity=100, start_fuel=100)
    assert plan.feasible
    assert plan.min_time == 0.0


def test_refuel_dp_requires_purchase():
    # capacity 100, start 10, need 30 to station 1, then 20 to dest
    plan = refuel_dp(stations_fuel_to_next=[30, 20],
                     capacity=100, start_fuel=10)
    assert plan.feasible
    assert plan.min_time > 0.0


def test_refuel_dp_infeasible():
    # fuel need > capacity, impossible
    plan = refuel_dp(stations_fuel_to_next=[200],
                     capacity=100, start_fuel=100)
    assert not plan.feasible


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