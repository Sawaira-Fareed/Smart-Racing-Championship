"""
Unit tests for route_cost scalarization, normalization, and preset weights (Section 3.3).
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.graph import Edge, EdgeStatus
from src.game.route_cost import (
    _norm_difficulty, _norm_distance, _norm_fuel, _norm_time,
    edge_cost, min_cost_per_distance,
)
from src.utils import constants as C


# ---------------------------------------------------------------------
def test_all_costs_non_negative():
    for preset in list(C.COST_PRESETS.keys()) + ["shortest_distance"]:
        for status in (EdgeStatus.OPEN, EdgeStatus.RESTRICTED):
            for diff in range(1, 6):
                e = Edge(id=0, from_vertex=0, to_vertex=1, distance=0.0,
                         base_time=0.0, fuel_cost=0.0, difficulty=diff, status=status)
                assert edge_cost(e, preset=preset) >= 0.0


# ---------------------------------------------------------------------
def test_preset_weights_diverge_on_known_pair():
    # Edge A: fast, heavy fuel consumption, higher difficulty
    fast_greedy = Edge(id=0, from_vertex=0, to_vertex=1, distance=300.0,
                       base_time=1.0, fuel_cost=30.0, difficulty=5, status=EdgeStatus.OPEN)
    # Edge B: slow, fuel-efficient, easy
    slow_econ = Edge(id=1, from_vertex=0, to_vertex=1, distance=150.0,
                     base_time=12.0, fuel_cost=2.0, difficulty=1, status=EdgeStatus.OPEN)

    assert edge_cost(fast_greedy, "speed") < edge_cost(slow_econ, "speed")
    assert edge_cost(slow_econ, "economy") < edge_cost(fast_greedy, "economy")


# ---------------------------------------------------------------------
def test_normalization_reference_values_documented():
    assert C.REF_DISTANCE == pytest.approx(200.0)
    assert C.REF_TIME == pytest.approx(5.0)
    assert C.REF_FUEL == pytest.approx(15.0)

    assert _norm_distance(C.REF_DISTANCE) == pytest.approx(1.0)
    assert _norm_time(C.REF_TIME) == pytest.approx(1.0)
    assert _norm_fuel(C.REF_FUEL) == pytest.approx(1.0)
    assert _norm_difficulty(1) == pytest.approx(0.0)
    assert _norm_difficulty(5) == pytest.approx(1.0)
    assert min_cost_per_distance("balanced") == pytest.approx(
        C.COST_PRESETS["balanced"]["w_d"] / C.REF_DISTANCE
    )


# ---------------------------------------------------------------------
def test_difficulty_penalty_monotonic():
    costs = [
        edge_cost(
            Edge(id=d, from_vertex=0, to_vertex=1, distance=100.0,
                 base_time=5.0, fuel_cost=10.0, difficulty=d, status=EdgeStatus.OPEN),
            preset="balanced",
        )
        for d in range(1, 6)
    ]
    assert all(costs[i] < costs[i + 1] for i in range(len(costs) - 1))
