"""
Greedy pickup selection (Act 3, Section 5.3).

Rule
----
1. First take every zero-cost, positive-value item (they're free).
2. Sort remaining items by value/cost DESC, tie-break by lower item_id.
3. Iterate in that order, taking any item that still fits.

Not guaranteed optimal — the report and test suite must show at least
two cases where Greedy returns strictly less value than DP.

Signature matches knapsack_dp's result shape so the two can be compared
side-by-side in the Algorithm Lab and in Experiment 3.
"""
from __future__ import annotations

from dataclasses import dataclass

from src.algorithms.knapsack_dp import PickupItem, KnapsackResult


def knapsack_greedy(items: list[PickupItem],
                    budget: int) -> KnapsackResult:
    if budget < 0:
        raise ValueError("budget must be >= 0")

    selected: list[PickupItem] = []
    remaining_budget = budget

    # 1. zero-cost positive items first
    rest: list[PickupItem] = []
    for it in items:
        if it.cost == 0 and it.value > 0:
            selected.append(it)
        elif it.cost > 0:
            rest.append(it)
        # zero cost, zero value items: skipped (no benefit)

    # 2. sort by ratio desc, then item_id asc for determinism
    rest.sort(key=lambda it: (-(it.value / it.cost), it.item_id))

    # 3. take while it fits
    for it in rest:
        if it.cost <= remaining_budget:
            selected.append(it)
            remaining_budget -= it.cost

    total_value = sum(it.value for it in selected)
    total_cost = sum(it.cost for it in selected)
    return KnapsackResult(
        selected=selected,
        total_value=total_value,
        total_cost=total_cost,
        feasible=(total_cost <= budget),
    )