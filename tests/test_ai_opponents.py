"""
Unit tests for deterministic AI opponent strategies (Section 4.4).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.core.racer import (
    Racer, STRATEGY_FIXED_MAIN, STRATEGY_SHORTCUT_PREFER,
    STRATEGY_SHORTEST_DISTANCE,
)
from src.game.ai_opponents import (
    create_ai_racers, engine_preset_for, plan_route_for_racer,
    preset_for, should_refuel,
)
from src.game.race_engine import RaceEngine


def _strategy_graph() -> tuple[Graph, dict]:
    """
    Graph distinguishing balanced, speed/shortcut, and shortest_distance strategies:
      - 0 -> 1 -> 3: short distance (100 total), slow base_time (20)
      - 0 -> 2 -> 3: balanced/medium distance (240 total), medium base_time (6), low risk
      - 0 -> 3 (shortcut): long distance (450), fastest base_time (1.0), high difficulty
    """
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=50.0, y=50.0, type=VertexType.INTERSECTION))
    g.add_vertex(Vertex(id=2, x=120.0, y=-50.0, type=VertexType.INTERSECTION))
    g.add_vertex(Vertex(id=3, x=250.0, y=0.0, type=VertexType.FINISH))
    g.add_vertex(Vertex(id=4, x=250.0, y=100.0, type=VertexType.FUEL_STATION, active=True))

    # Shortest distance (50+50=100) but slow
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=50.0,
                    base_time=10.0, fuel_cost=10.0, difficulty=4,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=1, from_vertex=1, to_vertex=3, distance=50.0,
                    base_time=10.0, fuel_cost=10.0, difficulty=4,
                    status=EdgeStatus.OPEN, directed=False))
    # Balanced road
    g.add_edge(Edge(id=2, from_vertex=0, to_vertex=2, distance=120.0,
                    base_time=3.0, fuel_cost=2.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=3, from_vertex=2, to_vertex=3, distance=120.0,
                    base_time=3.0, fuel_cost=2.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    # Direct fast shortcut
    g.add_edge(Edge(id=4, from_vertex=0, to_vertex=3, distance=450.0,
                    base_time=1.0, fuel_cost=30.0, difficulty=5,
                    is_shortcut=True, status=EdgeStatus.OPEN, directed=True))
    # Fuel station connected to finish
    g.add_edge(Edge(id=5, from_vertex=3, to_vertex=4, distance=100.0,
                    base_time=2.0, fuel_cost=2.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))

    cfg = {"start_vertex": 0, "finish_vertex": 3, "mandatory_checkpoints": [], "laps": 1, "events": []}
    return g, cfg


# ---------------------------------------------------------------------
def test_fixed_main_uses_balanced_or_main_preset():
    r = Racer(id=1, name="Apex", is_human=False, strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0)
    assert preset_for(r) == "balanced"
    assert engine_preset_for(r) == "balanced"

    g, _ = _strategy_graph()
    path, _ = plan_route_for_racer(r, g, [3])
    assert path == [0, 2, 3]


# ---------------------------------------------------------------------
def test_shortcut_prefer_uses_speed_preset():
    r = Racer(id=2, name="Blaze", is_human=False, strategy_type=STRATEGY_SHORTCUT_PREFER, current_vertex=0)
    assert preset_for(r) == "speed"
    assert engine_preset_for(r) == "speed"

    g, _ = _strategy_graph()
    path, _ = plan_route_for_racer(r, g, [3])
    assert path == [0, 3]  # takes shortcut edge id=4


# ---------------------------------------------------------------------
def test_shortest_distance_uses_distance_only_preset():
    r = Racer(id=3, name="Cinder", is_human=False, strategy_type=STRATEGY_SHORTEST_DISTANCE, current_vertex=0)
    assert preset_for(r) == "shortest_distance"
    assert engine_preset_for(r) == "shortest_distance"

    g, _ = _strategy_graph()
    path, _ = plan_route_for_racer(r, g, [3])
    assert path == [0, 1, 3]  # min total physical distance (50 + 50 = 100)


# ---------------------------------------------------------------------
def test_all_opponents_refuel_below_25_percent():
    g, cfg = _strategy_graph()
    ais = create_ai_racers()
    engine = RaceEngine(g, cfg, ais)

    for ai in ais:
        ai.fuel = 24.9
        assert should_refuel(ai, engine, 4) is True
        ai.fuel = 25.0
        assert should_refuel(ai, engine, 4) is False


# ---------------------------------------------------------------------
def test_ai_deterministic_given_same_inputs():
    g1, cfg1 = _strategy_graph()
    g2, cfg2 = _strategy_graph()
    ais1 = create_ai_racers()
    ais2 = create_ai_racers()
    e1 = RaceEngine(g1, cfg1, ais1)
    e2 = RaceEngine(g2, cfg2, ais2)

    for _ in range(30):
        e1.tick(0.1)
        e2.tick(0.1)

    res1 = e1.build_result()
    res2 = e2.build_result()
    assert res1.finished_order == res2.finished_order
    for r1, r2 in zip(ais1, ais2):
        assert r1.current_vertex == r2.current_vertex
        assert r1.fuel == r2.fuel
        assert r1.total_time == r2.total_time
