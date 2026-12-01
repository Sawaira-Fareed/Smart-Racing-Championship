"""
Refuelling DP (Act 3, Section 5.3, Problem B).

Model
-----
Fixed ordered route: stations 0..m-1 followed by destination m.
Let d_j be the fuel required to travel from station j to j+1.
Tank capacity C. Max purchase per stop = MAX_BUY (=40 per constants).

State
-----
    dp[j][f] = minimum extra stop time on arrival at station j
               with f discrete fuel units.

Transition at an available station j:
    For a in [0, min(C-f, MAX_BUY)]:
        if f + a >= d_j:
            dp[j+1][f+a-d_j] = min(..., dp[j][f] + stop_time(a))
where stop_time(0)=0 and stop_time(a>0)=FUEL_STATION_STOP_TIME.

Parent pointers keyed by destination state (j+1, nf) -> (prev_f, purchase_a)
guarantee exact backward reconstruction of the optimal purchase sequence.

At the destination (j=m), no purchase allowed:
    if f >= d_{m-1}: arrival is feasible with dp[m][f - d_{m-1}].

Start state: dp[0][f0] = 0 where f0 = racer's actual starting fuel.

Complexity
----------
    O(m * C * MAX_BUY) time
    O(m * C) space
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


INF = float("inf")


@dataclass
class RefuelPlan:
    feasible: bool
    min_time: float
    # For each station j, the amount to buy (0 if pass through)
    purchases: list[int] = field(default_factory=list)


def refuel_dp(stations_fuel_to_next: list[int],
              capacity: int,
              start_fuel: int,
              station_available: Optional[list[bool]] = None,
              max_buy: int = 40,
              stop_time: float = 2.0) -> RefuelPlan:
    """Compute the minimum extra stop time plan.

    Parameters
    ----------
    stations_fuel_to_next : d[j] = fuel needed from station j to j+1
                            length m; destination is implicitly at index m
    capacity              : tank capacity C
    start_fuel            : f0, racer's starting fuel (0 <= f0 <= C)
    station_available     : optional list of length m; True if station open
    max_buy               : per-stop purchase cap (matches constants)
    stop_time             : fixed stop time for any positive purchase

    Returns
    -------
    RefuelPlan with feasible flag, total stop time, and the purchase
    sequence (length m).
    """
    if start_fuel > capacity or start_fuel < 0:
        raise ValueError("start_fuel out of [0, capacity]")
    m = len(stations_fuel_to_next)
    if m == 0:
        return RefuelPlan(feasible=True, min_time=0.0, purchases=[])
    if station_available is None:
        station_available = [True] * m

    # dp[j][f] = minimum total stop time upon arriving at station j with fuel f
    dp = [[INF] * (capacity + 1) for _ in range(m + 1)]
    # parent[(j + 1, nf)] = (prev_f, purchase_a)
    parent: dict[tuple[int, int], tuple[int, int]] = {}
    dp[0][start_fuel] = 0.0

    for j in range(m):
        d_j = stations_fuel_to_next[j]
        for f in range(capacity + 1):
            base = dp[j][f]
            if base == INF:
                continue
            if station_available[j]:
                upper = min(capacity - f, max_buy)
                for a in range(0, upper + 1):
                    if f + a < d_j:
                        continue
                    cost = base + (stop_time if a > 0 else 0.0)
                    nf = f + a - d_j
                    if 0 <= nf <= capacity and cost < dp[j + 1][nf]:
                        dp[j + 1][nf] = cost
                        parent[(j + 1, nf)] = (f, a)
            else:
                if f >= d_j:
                    cost = base
                    nf = f - d_j
                    if 0 <= nf <= capacity and cost < dp[j + 1][nf]:
                        dp[j + 1][nf] = cost
                        parent[(j + 1, nf)] = (f, 0)

    # find best terminal state at destination m
    best_f = -1
    best_time = INF
    for f in range(capacity + 1):
        if dp[m][f] < best_time:
            best_time = dp[m][f]
            best_f = f

    if best_time == INF or best_f < 0:
        return RefuelPlan(feasible=False, min_time=INF,
                          purchases=[0] * m)

    # reconstruct purchases backwards using destination-keyed parent pointers
    purchases = [0] * m
    cur_f = best_f
    for j in range(m - 1, -1, -1):
        entry = parent.get((j + 1, cur_f))
        if entry is None:
            return RefuelPlan(feasible=False, min_time=INF, purchases=[0] * m)
        prev_f, a = entry
        purchases[j] = a
        cur_f = prev_f

    return RefuelPlan(feasible=True, min_time=best_time,
                      purchases=purchases)
