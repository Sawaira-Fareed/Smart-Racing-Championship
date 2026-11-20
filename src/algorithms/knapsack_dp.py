"""
0/1 Knapsack DP for pickup selection (Act 3, Section 5.3, Problem A).

Model
-----
Each candidate pickup i has:
    cost  c_i  (integer, in scaled fuel-detour units)
    value v_i  (integer, scaled benefit: nitro worth + time saved worth)
    id    i_id (stable tie-breaker)
Select a subset S with sum(c_i) <= B maximizing sum(v_i).
Each item taken at most once.

Recurrence
----------
    dp[i][b] = dp[i-1][b]                                  if c_i > b
    dp[i][b] = max(dp[i-1][b], dp[i-1][b-c_i] + v_i)       otherwise
Base: dp[0][b] = 0 for all b.

Complexity: O(m * B) time, O(m * B) space with reconstruction
            (O(B) if only the value is needed).

Scaled budget interpretation (documented in the report)
--------------------------------------------------------
The single scalar B represents a combined *detour penalty*. Fuel, time,
and nitro are distinct physical resources — this DP does not treat them
as interchangeable. The caller chooses the scalarization (e.g. cost = fuel
detour + 0.5 * time detour + 1 * difficulty penalty) and must document it.

Greedy suboptimality is demonstrated in knapsack_greedy.py and tested in
tests/test_dp_greedy.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PickupItem:
    item_id: int
    cost: int
    value: int


@dataclass
class KnapsackResult:
    selected: list[PickupItem]
    total_value: int
    total_cost: int
    feasible: bool
    dp_table: list[list[int]] = field(default_factory=list)  # optional for Lab


def knapsack_dp(items: list[PickupItem], budget: int,
                keep_table: bool = False) -> KnapsackResult:
    """Classic 0/1 knapsack with reconstruction."""
    if budget < 0:
        raise ValueError("budget must be >= 0")
    m = len(items)
    if m == 0 or budget == 0:
        return KnapsackResult(selected=[], total_value=0, total_cost=0,
                              feasible=True)

    # dp[i][b] = best value using first i items with capacity b
    dp = [[0] * (budget + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        item = items[i - 1]
        ci, vi = item.cost, item.value
        for b in range(budget + 1):
            # skip item
            dp[i][b] = dp[i - 1][b]
            if ci <= b:
                take = dp[i - 1][b - ci] + vi
                if take > dp[i][b]:
                    dp[i][b] = take

    # reconstruct
    selected: list[PickupItem] = []
    b = budget
    for i in range(m, 0, -1):
        if dp[i][b] != dp[i - 1][b]:
            item = items[i - 1]
            selected.append(item)
            b -= item.cost
    selected.reverse()

    total_cost = sum(it.cost for it in selected)
    result = KnapsackResult(
        selected=selected,
        total_value=dp[m][budget],
        total_cost=total_cost,
        feasible=(total_cost <= budget),
    )
    if keep_table:
        result.dp_table = dp
    return result


# ---------------------------------------------------------------------
# Scalarization helper (documented rule for callers)
# ---------------------------------------------------------------------
def detour_cost_scalar(fuel_detour: float,
                       time_detour: float,
                       difficulty_penalty: float,
                       w_fuel: float = 1.0,
                       w_time: float = 0.5,
                       w_diff: float = 1.0) -> int:
    """Combine a detour into one integer budget unit.

    Default weights: fuel=1.0, time=0.5, difficulty=1.0.
    The output is in *whole units* — fractional detours are rounded up
    (conservative: never underestimates the cost).
    """
    raw = w_fuel * fuel_detour + w_time * time_detour + w_diff * difficulty_penalty
    return max(0, int(-(-raw // 1)))  # ceil