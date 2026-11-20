"""
Experiment 3 — DP vs Greedy knapsack (Section 7).

Verifies DP matches exhaustive search on small cases, and measures
greedy optimality gap on medium cases. Includes team-created greedy-
suboptimal examples.

Outputs: exp3_dp_greedy.csv
"""
from __future__ import annotations

import itertools
import sys
import os
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.knapsack_dp import PickupItem, knapsack_dp
from src.algorithms.knapsack_greedy import knapsack_greedy
from experiments.common import time_runs, write_csv, print_table


def main() -> None:
    rows = []

    # (a) Correctness: DP == exhaustive on small cases
    for n in (4, 6, 8):
        for seed in range(3):
            items = _random_items(n, seed)
            budget = 20
            dp = knapsack_dp(items, budget)
            greedy = knapsack_greedy(items, budget)
            brute = _exhaustive(items, budget)
            rows.append({
                "case": f"correctness_n{n}_s{seed}",
                "n": n, "budget": budget,
                "dp_value": dp.total_value,
                "greedy_value": greedy.total_value,
                "exhaustive_value": brute,
                "dp_optimal": dp.total_value == brute,
                "greedy_optimal": greedy.total_value == brute,
                "dp_time_ms": 0, "greedy_time_ms": 0,
                "gap_pct": _gap(greedy.total_value, dp.total_value),
            })

    # (b) Team-created greedy-suboptimal case (spec example + 2 more)
    rows.extend(_team_examples())

    # (c) Performance on larger instances
    for n, budget in [(50, 100), (100, 500), (200, 1000)]:
        items = _random_items(n, seed=n)
        dp_t = time_runs("dp", lambda: _dp_run(items, budget))
        gr_t = time_runs("gr", lambda: _gr_run(items, budget))
        rows.append({
            "case": f"perf_n{n}_B{budget}",
            "n": n, "budget": budget,
            "dp_value": dp_t.extra["value"],
            "greedy_value": gr_t.extra["value"],
            "exhaustive_value": "N/A",
            "dp_optimal": "N/A",
            "greedy_optimal": "N/A",
            "dp_time_ms": round(dp_t.mean_s * 1000, 3),
            "greedy_time_ms": round(gr_t.mean_s * 1000, 3),
            "gap_pct": _gap(gr_t.extra["value"], dp_t.extra["value"]),
        })

    path = write_csv("exp3_dp_greedy.csv", rows)
    print_table(rows)
    print(f"\nWrote {path}")


def _team_examples() -> list[dict]:
    """Three cases where greedy is strictly worse than DP."""
    cases = [
        # Spec example: items A/B/C, budget 10
        ("spec_ABC", [
            PickupItem(0, 6, 30),
            PickupItem(1, 5, 24),
            PickupItem(2, 5, 24),
        ], 10),
        # Greedy picks item with highest ratio but loses on combination
        ("team_1", [
            PickupItem(0, 3, 9),   # ratio 3.0
            PickupItem(1, 4, 11),  # ratio 2.75
            PickupItem(2, 4, 11),  # ratio 2.75
            PickupItem(3, 1, 2),   # ratio 2.0
        ], 8),
        # Zero-cost item present, then budget squeezed
        ("team_2", [
            PickupItem(0, 0, 5),   # zero-cost, +5
            PickupItem(1, 6, 24),  # ratio 4.0
            PickupItem(2, 5, 18),  # ratio 3.6
            PickupItem(3, 5, 18),  # ratio 3.6
        ], 10),
    ]
    out = []
    for name, items, budget in cases:
        dp = knapsack_dp(items, budget)
        gr = knapsack_greedy(items, budget)
        brute = _exhaustive(items, budget)
        out.append({
            "case": name,
            "n": len(items), "budget": budget,
            "dp_value": dp.total_value,
            "greedy_value": gr.total_value,
            "exhaustive_value": brute,
            "dp_optimal": dp.total_value == brute,
            "greedy_optimal": gr.total_value == brute,
            "dp_time_ms": 0, "greedy_time_ms": 0,
            "gap_pct": _gap(gr.total_value, dp.total_value),
        })
    return out


def _random_items(n: int, seed: int) -> list[PickupItem]:
    rng = random.Random(seed)
    return [
        PickupItem(i, rng.randint(1, 10), rng.randint(1, 40))
        for i in range(n)
    ]


def _exhaustive(items: list[PickupItem], budget: int) -> int:
    best = 0
    for r in range(len(items) + 1):
        for combo in itertools.combinations(items, r):
            c = sum(it.cost for it in combo)
            if c <= budget:
                v = sum(it.value for it in combo)
                best = max(best, v)
    return best


def _dp_run(items, budget):
    r = knapsack_dp(items, budget)
    return {"value": r.total_value}


def _gr_run(items, budget):
    r = knapsack_greedy(items, budget)
    return {"value": r.total_value}


def _gap(greedy: int, dp: int) -> float:
    if dp == 0:
        return 0.0
    return round(100.0 * (dp - greedy) / dp, 2)


if __name__ == "__main__":
    main()