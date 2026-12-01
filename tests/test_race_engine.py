"""
Unit and integration tests for RaceEngine (Section 4.2 / 4.3).
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.core.racer import Racer, STRATEGY_FIXED_MAIN, STRATEGY_HUMAN, STRATEGY_SHORTEST_DISTANCE
from src.game.ai_opponents import create_ai_racers, create_human_racer, update_ai
from src.game.race_engine import RaceEngine
from src.utils import constants as C


def _loop_circuit(laps: int = 2, time_per_edge: float = 1.0,
                  fuel_per_edge: float = 2.0) -> tuple[Graph, dict]:
    """Simple 4-vertex closed circuit: 0 (START/FINISH) -> 1 (CP1) -> 2 (CP2) -> 3 -> 0."""
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=100.0, y=0.0, type=VertexType.CHECKPOINT, checkpoint_order=1))
    g.add_vertex(Vertex(id=2, x=100.0, y=100.0, type=VertexType.CHECKPOINT, checkpoint_order=2))
    g.add_vertex(Vertex(id=3, x=0.0, y=100.0, type=VertexType.INTERSECTION))

    for eid, (u, v) in enumerate([(0, 1), (1, 2), (2, 3), (3, 0)]):
        g.add_edge(Edge(id=eid, from_vertex=u, to_vertex=v, distance=100.0,
                        base_time=time_per_edge, fuel_cost=fuel_per_edge, difficulty=1,
                        status=EdgeStatus.OPEN, directed=False))

    cfg = {
        "start_vertex": 0,
        "finish_vertex": 0,
        "mandatory_checkpoints": [1, 2],
        "laps": laps,
        "events": [],
    }
    return g, cfg


# ---------------------------------------------------------------------
def test_full_race_all_racers_finish():
    g, cfg = _loop_circuit(laps=2, time_per_edge=1.0, fuel_per_edge=2.0)
    human = create_human_racer(0)
    ais = create_ai_racers()
    racers = [human] + ais
    engine = RaceEngine(g, cfg, racers)

    for _ in range(300):
        engine.tick(0.1)
        for r in ais:
            update_ai(r, engine)
        if engine.is_over():
            break

    assert engine.is_over()
    assert len(engine.finished_order) == 4
    assert engine.dnf_ids == []
    for r in racers:
        assert r.finished is True
        assert r.lap == 2


# ---------------------------------------------------------------------
def test_multi_lap_counts_only_after_all_checkpoints():
    g, cfg = _loop_circuit(laps=2, time_per_edge=1.0, fuel_per_edge=2.0)
    # Add direct shortcut edge between start (0) and CP2 (2) bypassing CP1 (1)
    g.add_edge(Edge(id=10, from_vertex=0, to_vertex=2, distance=10.0,
                    base_time=0.5, fuel_cost=1.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    racer = Racer(id=0, name="Tester", is_human=False,
                  strategy_type=STRATEGY_SHORTEST_DISTANCE, current_vertex=0)
    engine = RaceEngine(g, cfg, [racer])

    # Cross finish (0) repeatedly if next_checkpoint != 2 must NOT increment lap
    racer.next_checkpoint = 0
    racer.lap = 0
    # Force an arrival directly at vertex 0 via edge 10 (2 -> 0) before CP1 is visited
    engine._active_edge[0] = (2, 0, 10)
    racer.edge_progress = 0.9
    engine.tick(0.2)
    assert racer.current_vertex == 0
    assert racer.lap == 0


# ---------------------------------------------------------------------
def test_skipped_checkpoint_requires_return():
    g, cfg = _loop_circuit(laps=1, time_per_edge=1.0, fuel_per_edge=2.0)
    racer = Racer(id=0, name="AI", is_human=False,
                  strategy_type=STRATEGY_SHORTEST_DISTANCE, current_vertex=2)
    engine = RaceEngine(g, cfg, [racer])
    # Place racer at CP2 (2) with next_checkpoint still 0 (CP1 not yet passed)
    racer.current_vertex = 2
    racer.next_checkpoint = 0
    engine._invalidate_racer(racer)
    engine._ensure_route(racer)

    route, _ = engine._route_cache[0]
    assert 1 in route
    assert route.index(1) < len(route) - 1  # goes to CP1 before finish (0)


# ---------------------------------------------------------------------
def test_insufficient_fuel_triggers_dnf_no_station():
    g, cfg = _loop_circuit(laps=2, time_per_edge=1.0, fuel_per_edge=60.0)
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    for _ in range(50):
        engine.tick(0.2)
        if engine.is_over():
            break

    assert human.dnf is True
    assert human.id in engine.dnf_ids
    assert engine.is_over() is True


# ---------------------------------------------------------------------
def test_blocked_edge_triggers_reroute_not_dnf():
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=100.0, y=0.0, type=VertexType.CHECKPOINT, checkpoint_order=1))
    g.add_vertex(Vertex(id=2, x=50.0, y=80.0, type=VertexType.INTERSECTION))
    g.add_vertex(Vertex(id=3, x=200.0, y=0.0, type=VertexType.FINISH))

    # Main direct edge 0 -> 1 blocked at t=0.5, alternate path 0 -> 2 -> 1 open
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=100.0,
                    base_time=2.0, fuel_cost=3.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=1, from_vertex=0, to_vertex=2, distance=90.0,
                    base_time=2.0, fuel_cost=3.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=2, from_vertex=2, to_vertex=1, distance=90.0,
                    base_time=2.0, fuel_cost=3.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=3, from_vertex=1, to_vertex=3, distance=100.0,
                    base_time=2.0, fuel_cost=3.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))

    cfg = {
        "start_vertex": 0,
        "finish_vertex": 3,
        "mandatory_checkpoints": [1],
        "laps": 1,
        "events": [
            {"event_id": 1, "type": "road_blockage", "trigger_time": 0.2,
             "target_id": 0, "duration": 0.0}
        ],
    }
    ai = Racer(id=1, name="Fixed", is_human=False,
               strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0)
    engine = RaceEngine(g, cfg, [ai])

    for _ in range(120):
        engine.tick(0.1)
        if engine.is_over():
            break

    assert ai.finished is True
    assert ai.dnf is False


# ---------------------------------------------------------------------
def test_race_time_limit_ranking_by_lap_checkpoint_elapsed_id():
    g, cfg = _loop_circuit(laps=3, time_per_edge=100.0, fuel_per_edge=1.0)
    r0 = Racer(id=0, name="R0", is_human=False, strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0)
    r1 = Racer(id=1, name="R1", is_human=False, strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0)
    r2 = Racer(id=2, name="R2", is_human=False, strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0)
    r3 = Racer(id=3, name="R3", is_human=False, strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0)
    r4 = Racer(id=4, name="R4", is_human=False, strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0)

    engine = RaceEngine(g, cfg, [r4, r1, r2, r3, r0])
    # Assign distinct progress before invoking time-limit finalization
    r2.lap, r2.next_checkpoint, r2.total_time = 2, 0, 70.0   # highest lap -> 1st among unfinished
    r3.lap, r3.next_checkpoint, r3.total_time = 1, 2, 55.0   # lap 1, cp 2, earlier elapsed than r1/r4
    r1.lap, r1.next_checkpoint, r1.total_time = 1, 2, 60.0   # ties r4 on lap/cp/time, smaller id (1 < 4)
    r4.lap, r4.next_checkpoint, r4.total_time = 1, 2, 60.0   # ties r1 on lap/cp/time, larger id
    r0.lap, r0.next_checkpoint, r0.total_time = 1, 0, 50.0   # fewest checkpoints -> last

    engine._finalize()
    assert engine.dnf_ids == [2, 3, 1, 4, 0]

    # Also verify tick() triggers time-limit finalization automatically
    g2, cfg2 = _loop_circuit(laps=3, time_per_edge=100.0, fuel_per_edge=1.0)
    ra = Racer(id=2, name="A", is_human=False, strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0)
    rb = Racer(id=1, name="B", is_human=False, strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0)
    e2 = RaceEngine(g2, cfg2, [ra, rb])
    e2.elapsed = C.RACE_TIME_LIMIT - 0.1
    e2.tick(0.2)
    assert e2.is_over() is True
    assert e2.dnf_ids == [1, 2]  # equal lap/cp/elapsed -> sorted by racer id


# ---------------------------------------------------------------------
def test_simultaneous_finish_tiebreak_by_racer_id():
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=100.0, y=0.0, type=VertexType.FINISH))
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=100.0,
                    base_time=1.0, fuel_cost=2.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    cfg = {"start_vertex": 0, "finish_vertex": 1, "mandatory_checkpoints": [], "laps": 1, "events": []}

    # Place racer id=5 before racer id=2 in list to ensure sorting is by (total_time, id)
    r5 = Racer(id=5, name="R5", is_human=False, strategy_type=STRATEGY_SHORTEST_DISTANCE, current_vertex=0)
    r2 = Racer(id=2, name="R2", is_human=False, strategy_type=STRATEGY_SHORTEST_DISTANCE, current_vertex=0)
    engine = RaceEngine(g, cfg, [r5, r2])

    engine.tick(1.0)
    assert engine.is_over()
    assert engine.finished_order == [2, 5]


# ---------------------------------------------------------------------
def test_pitstop_pauses_only_refuelling_racer():
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=100.0, y=0.0, type=VertexType.FUEL_STATION, active=True))
    g.add_vertex(Vertex(id=2, x=200.0, y=0.0, type=VertexType.FINISH))
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=100.0,
                    base_time=2.0, fuel_cost=2.0, difficulty=1, status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=1, from_vertex=1, to_vertex=2, distance=100.0,
                    base_time=2.0, fuel_cost=2.0, difficulty=1, status=EdgeStatus.OPEN, directed=False))
    cfg = {"start_vertex": 0, "finish_vertex": 2, "mandatory_checkpoints": [], "laps": 1, "events": []}

    ai_refuel = Racer(id=1, name="RefuelAI", is_human=False,
                      strategy_type=STRATEGY_SHORTEST_DISTANCE, current_vertex=1)
    ai_other = Racer(id=2, name="MovingAI", is_human=False,
                     strategy_type=STRATEGY_SHORTEST_DISTANCE, current_vertex=0)
    engine = RaceEngine(g, cfg, [ai_refuel, ai_other])

    ai_refuel.current_vertex = 1
    ai_refuel.fuel = 10.0  # < 25% -> triggers 2.0s pit stop at vertex 1

    t0 = engine.elapsed
    engine.tick(1.0)
    assert engine.elapsed == pytest.approx(t0 + 1.0)
    assert ai_refuel.current_vertex == 1
    assert ai_refuel.edge_progress == 0.0
    assert ai_other.edge_progress == pytest.approx(0.5)
