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

At the destination (j=m), no purchase allowed:
    if f >= d_{m-1}: arrival is feasible with dp[m][f - d_{m-1}].

Start state: dp[0][f0] = 0 where f0 = racer's actual starting fuel.

Fuel scaling
------------
If fuel costs are fractional, define a scaling unit (e.g. tenths) and
scale all distances, capacities, and starting fuel by the same factor.
The report must document this choice. Here FUEL_SCALE = 1 (integer units)
for simplicity; callers scale before invoking.

Complexity
----------
    O(m * C * MAX_BUY) time   (since a ranges up to MAX_BUY)
    O(m * C) space
With MAX_BUY fixed (40) this is O(m*C), but the constant matters for
report — this matches the spec's "O(mC²) in the straightforward
implementation".
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from src.utils import constants as C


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

    # dp[j][f]
    dp = [[INF] * (capacity + 1) for _ in range(m + 1)]
    choice = [[0] * (capacity + 1) for _ in range(m + 1)]  # amount bought at each step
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
                    if cost < dp[j + 1][nf]:
                        dp[j + 1][nf] = cost
                        choice[j][f] = a
            else:
                if f >= d_j:
                    cost = base
                    nf = f - d_j
                    if cost < dp[j + 1][nf]:
                        dp[j + 1][nf] = cost
                        choice[j][f] = 0

    # find best terminal state at destination m
    best_f = -1
    best_time = INF
    for f in range(capacity + 1):
        if dp[m][f] < best_time:
            best_time = dp[m][f]
            best_f = f

    if best_time == INF:
        return RefuelPlan(feasible=False, min_time=INF,
                          purchases=[0] * m)

    # reconstruct purchases backwards
    purchases = [0] * m
    f = best_f
    for j in range(m - 1, -1, -1):
        # We need the previous fuel level f_prev such that
        # f_prev + choice[j][f_prev] - d_j = f. choice[j][f_prev] is
        # what we stored, so try every f_prev consistent with dp.
        d_j = stations_fuel_to_next[j]
        # Search f_prev that minimizes dp[j][f_prev] + stop_time(a) subject to
        # f = f_prev + a - d_j and dp[j][f_prev] + (stop or 0) == dp[j+1][f]
        found = False
        for f_prev in range(capacity + 1):
            if dp[j][f_prev] == INF:
                continue
            a = choice[j][f_prev]
            if f_prev + a - d_j != f:
                continue
            expected = dp[j][f_prev] + (stop_time if a > 0 else 0.0)
            if expected == dp[j + 1][f]:
                purchases[j] = a
                f = f_prev
                found = True
                break
        if not found:
            # shouldn't happen unless INF arithmetic kicked in
            purchases[j] = 0

    return RefuelPlan(feasible=True, min_time=best_time,
                      purchases=purchases)