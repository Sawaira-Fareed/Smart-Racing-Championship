"""
Unit tests for Refuelling DP optimality & backward reconstruction (Section 5.3).
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.refuel_dp import INF, refuel_dp


# ---------------------------------------------------------------------
def test_reconstruction_returns_purchase_amounts():
    # Start with 10 fuel, need 30 + 20 = 50 total -> must buy >= 40 overall
    plan = refuel_dp([30, 20], capacity=100, start_fuel=10, max_buy=40, stop_time=2.0)
    assert plan.feasible is True
    assert plan.min_time == pytest.approx(2.0)
    assert len(plan.purchases) == 2
    assert sum(p > 0 for p in plan.purchases) == 1
    assert plan.purchases[0] == 40
    assert plan.purchases[1] == 0


# ---------------------------------------------------------------------
def test_empty_route_returns_zero_time():
    plan = refuel_dp([], capacity=100, start_fuel=50)
    assert plan.feasible is True
    assert plan.min_time == pytest.approx(0.0)
    assert plan.purchases == []


# ---------------------------------------------------------------------
def test_infeasible_route_returns_inf():
    # Leg requires 60 units, starting with 10 and max_buy=40 -> max 50 < 60 -> infeasible
    plan = refuel_dp([60, 10], capacity=100, start_fuel=10, max_buy=40, stop_time=2.0)
    assert plan.feasible is False
    assert plan.min_time == INF
    assert plan.purchases == [0, 0]


# ---------------------------------------------------------------------
def test_reconstruction_matches_optimal_time():
    legs = [25, 35, 30, 20]
    capacity = 60
    start_fuel = 10
    stop_time = 2.0
    plan = refuel_dp(legs, capacity=capacity, start_fuel=start_fuel,
                     max_buy=40, stop_time=stop_time)

    assert plan.feasible is True
    # Simulated forward fuel execution must stay within [0, capacity] and match min_time
    fuel = start_fuel
    stops = 0
    for leg_need, buy in zip(legs, plan.purchases):
        assert 0 <= buy <= 40
        if buy > 0:
            stops += 1
        assert fuel + buy <= capacity
        fuel = fuel + buy - leg_need
        assert fuel >= 0

    assert stops * stop_time == pytest.approx(plan.min_time)
