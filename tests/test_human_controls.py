"""
Unit tests for Manual Human Player In-Race Controls (Spec §2.3).

Covers:
    1. test_human_nitro_activation_decrements_charges
    2. test_human_nitro_fails_when_empty
    3. test_ai_nitro_unaffected_by_human_controls
    4. test_human_refuel_only_when_at_station
    5. test_human_refuel_does_not_affect_global_clock
    6. test_shortcut_toggle_changes_human_route_preset
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.core.racer import Racer, STRATEGY_HUMAN
from src.game.ai_opponents import create_ai_racers, create_human_racer, update_ai
from src.game.race_engine import RaceEngine
from src.utils import constants as C


def _linear_track_with_station() -> tuple[Graph, dict]:
    """Graph: 0 (START) -> 1 (FUEL_STATION) -> 2 (CP1) -> 3 (FINISH)."""
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=150.0, y=0.0, type=VertexType.FUEL_STATION, active=True))
    g.add_vertex(Vertex(id=2, x=300.0, y=0.0, type=VertexType.CHECKPOINT, checkpoint_order=1))
    g.add_vertex(Vertex(id=3, x=450.0, y=0.0, type=VertexType.FINISH))

    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=150.0,
                    base_time=2.0, fuel_cost=5.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=1, from_vertex=1, to_vertex=2, distance=150.0,
                    base_time=2.0, fuel_cost=5.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=2, from_vertex=2, to_vertex=3, distance=150.0,
                    base_time=2.0, fuel_cost=5.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    config = {
        "start_vertex": 0,
        "finish_vertex": 3,
        "laps": 2,
        "events": [],
    }
    return g, config


def _diamond_shortcut_track() -> tuple[Graph, dict]:
    """
    Track from 0 (START) to 2 (CP1) & 3 (FINISH):
      - Slow balanced path: 0 -> 1 -> 2 (low fuel/distance/risk, slow base_time)
      - Fast shortcut edge: 0 -> 2 (is_shortcut=True, very fast base_time, high distance/fuel/difficulty)
    """
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=100.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=150.0, y=0.0, type=VertexType.INTERSECTION))
    g.add_vertex(Vertex(id=2, x=300.0, y=100.0, type=VertexType.CHECKPOINT, checkpoint_order=1))
    g.add_vertex(Vertex(id=3, x=450.0, y=100.0, type=VertexType.FINISH))

    # Main balanced path: 0 -> 1 -> 2 (short, cheap, safe, but slow base_time)
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=50.0,
                    base_time=10.0, fuel_cost=1.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=1, from_vertex=1, to_vertex=2, distance=50.0,
                    base_time=10.0, fuel_cost=1.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    # Fast shortcut: 0 -> 2 (high fuel/distance/difficulty, huge time advantage)
    g.add_edge(Edge(id=2, from_vertex=0, to_vertex=2, distance=500.0,
                    base_time=0.5, fuel_cost=40.0, difficulty=5,
                    is_shortcut=True, status=EdgeStatus.OPEN, directed=True))
    # Common finish leg: 2 -> 3
    g.add_edge(Edge(id=3, from_vertex=2, to_vertex=3, distance=100.0,
                    base_time=2.0, fuel_cost=2.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))

    config = {
        "start_vertex": 0,
        "finish_vertex": 3,
        "laps": 1,
        "events": [],
    }
    return g, config


# ---------------------------------------------------------------------
# 1. Manual Nitro activation & decrements
# ---------------------------------------------------------------------
def test_human_nitro_activation_decrements_charges():
    g, cfg = _linear_track_with_station()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])
    human.nitro_charges = 2

    ok = engine.request_human_nitro(human.id)
    assert ok is True
    assert human.nitro_charges == 1
    assert human.nitro_remaining_time == pytest.approx(C.NITRO_DURATION)

    # Cannot reactivate while already active
    assert engine.request_human_nitro(human.id) is False
    assert human.nitro_charges == 1

    # Advance half duration, then full expiry
    engine.tick(2.0)
    assert human.nitro_remaining_time == pytest.approx(C.NITRO_DURATION - 2.0)
    engine.tick(2.0)
    assert human.nitro_remaining_time == pytest.approx(0.0)


# ---------------------------------------------------------------------
# 2. Manual Nitro fails cleanly when charges == 0
# ---------------------------------------------------------------------
def test_human_nitro_fails_when_empty():
    g, cfg = _linear_track_with_station()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])
    human.nitro_charges = 0

    assert engine.request_human_nitro(human.id) is False
    assert human.nitro_charges == 0
    assert human.nitro_remaining_time == 0.0
    assert any("No nitro" in e.message for e in engine.log)


# ---------------------------------------------------------------------
# 3. AI nitro remains 100% automatic & unaffected by human controls
# ---------------------------------------------------------------------
def test_ai_nitro_unaffected_by_human_controls():
    g, cfg = _diamond_shortcut_track()
    human = create_human_racer(0)
    ais = create_ai_racers()
    engine = RaceEngine(g, cfg, [human] + ais)

    human.nitro_charges = 2
    # Give AI racers nitro on the final lap so should_fire_nitro returns True
    for ai in ais:
        ai.nitro_charges = 2
        ai.fuel = C.MAX_FUEL

    engine.tick(0.1)
    for ai in ais:
        update_ai(ai, engine)

    # Human must NOT auto-fire nitro (even on final lap!)
    assert human.nitro_charges == 2
    assert human.nitro_remaining_time == 0.0
    # All AI racers fired nitro automatically via update_ai
    for ai in ais:
        assert ai.nitro_charges == 1
        assert ai.nitro_active_until > engine.elapsed


# ---------------------------------------------------------------------
# 4. Manual Refuel only works at active station; unprompted drives past
# ---------------------------------------------------------------------
def test_human_refuel_only_when_at_station():
    g, cfg = _linear_track_with_station()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    # Not at station -> False
    human.current_vertex = 0
    human.fuel = 50.0
    assert engine.request_human_refuel(human.id) is False
    assert human.fuel == pytest.approx(50.0)

    # Inactive station -> False
    human.current_vertex = 1
    g.vertices[1].active = False
    assert engine.request_human_refuel(human.id) is False
    assert human.fuel == pytest.approx(50.0)

    # Re-activate station, tick without pressing R -> pauses 2.0s then auto-resumes without refuel
    g.vertices[1].active = True
    human.fuel = 20.0  # Even below AI 25% threshold, human must not auto-refuel
    engine.tick(0.5)
    assert engine.is_racer_refuelling(human.id) is False
    assert human.station_pause_remaining > 0.0
    engine.tick(2.0)  # Finish 2.0s pause window and advance past station
    assert engine.is_racer_refuelling(human.id) is False
    assert human.station_pause_remaining == 0.0
    assert human.edge_progress > 0.0
    assert human.fuel <= 20.0

    # At active station with edge_progress == 0 and fuel = 50 -> True, increases by <= 40
    human2 = create_human_racer(10)
    engine2 = RaceEngine(g, cfg, [human2])
    human2.current_vertex = 1
    human2.fuel = 50.0
    assert engine2.request_human_refuel(human2.id) is True
    assert 50.0 < human2.fuel <= 50.0 + C.FUEL_STATION_MAX_PURCHASE + 1e-9
    assert human2.fuel == pytest.approx(90.0)


# ---------------------------------------------------------------------
# 5. Human 2.0s refuel stop pauses ONLY human, not the global clock or AIs
# ---------------------------------------------------------------------
def test_human_refuel_does_not_affect_global_clock():
    g, cfg = _linear_track_with_station()
    human = create_human_racer(0)
    ais = create_ai_racers()
    # Start all AI racers on a long edge (id 0 -> 1) so we can verify AI + clock advance
    engine = RaceEngine(g, cfg, [human] + ais)
    human.current_vertex = 1
    human.fuel = 50.0

    t_before = engine.elapsed
    ok = engine.request_human_refuel(human.id)
    assert ok is True
    # Requesting refuel must not mutate global clock
    assert engine.elapsed == pytest.approx(t_before)
    assert engine.is_racer_refuelling(human.id) is True

    ai_verts_before = {ai.id: ai.current_vertex for ai in ais}

    # Advance 2.0 seconds in steps so AI moves smoothly along the 2.0s edge
    engine.tick(1.0)
    assert engine.elapsed == pytest.approx(t_before + 1.0)
    assert human.current_vertex == 1
    assert human.edge_progress == 0.0
    assert engine.is_racer_refuelling(human.id) is True

    engine.tick(1.0)
    assert engine.elapsed == pytest.approx(t_before + C.FUEL_STATION_STOP_TIME)
    assert human.current_vertex == 1
    assert human.edge_progress == 0.0
    assert engine.is_racer_refuelling(human.id) is False

    # AI racers were never frozen by the human's pit stop
    for ai in ais:
        assert ai.total_time == pytest.approx(engine.elapsed)
        assert (ai.current_vertex != ai_verts_before[ai.id] or ai.edge_progress > 0.0)


# ---------------------------------------------------------------------
# 6. Shortcut toggle switches human route preset between balanced & speed
# ---------------------------------------------------------------------
def test_shortcut_toggle_changes_human_route_preset():
    g, cfg = _diamond_shortcut_track()
    human = create_human_racer(0)
    ais = create_ai_racers()
    engine = RaceEngine(g, cfg, [human] + ais)

    # Default: prefer_shortcut is False -> "balanced" preset avoids heavy shortcut
    assert human.prefer_shortcut is False
    assert engine._route_preset_for(human) == "balanced"
    engine._ensure_route(human)
    balanced_route, _ = engine._route_cache[human.id]
    assert balanced_route[1] == 1  # takes main road 0 -> 1 -> 2 -> 3

    # Toggle prefer_shortcut -> True ("speed") invalidates cache and uses shortcut 0 -> 2 -> 3
    assert engine.set_human_prefer_shortcut(human.id, True) is True
    assert human.prefer_shortcut is True
    assert engine._route_preset_for(human) == "speed"
    assert human.id not in engine._route_cache
    engine._ensure_route(human)
    speed_route, _ = engine._route_cache[human.id]
    assert speed_route[1] == 2  # takes fast shortcut 0 -> 2

    # AI opponents' presets stay completely untouched
    ai_presets = [engine._route_preset_for(ai) for ai in ais]
    assert ai_presets == ["balanced", "speed", "shortest_distance"]


# ---------------------------------------------------------------------
# 7. Human racer starts with MAX_NITRO (3) on real game path
# ---------------------------------------------------------------------
def test_human_starts_with_max_nitro():
    from src.core.track_loader import load_track

    g, cfg = load_track("assets/tracks/circuit_1.json")
    human = create_human_racer(0)
    ais = create_ai_racers()
    engine = RaceEngine(g, cfg, [human] + ais)
    assert engine.get_human_racer().nitro_charges == C.MAX_NITRO == 3


# ---------------------------------------------------------------------
# 8. All racers (human + 3 AI) start with MAX_NITRO (3)
# ---------------------------------------------------------------------
def test_all_racers_start_with_max_nitro():
    from src.core.track_loader import load_track

    g, cfg = load_track("assets/tracks/circuit_1.json")
    human = create_human_racer(0)
    ais = create_ai_racers()
    engine = RaceEngine(g, cfg, [human] + ais)
    assert len(engine.racers) == 4
    for r in engine.racers:
        assert r.nitro_charges == C.MAX_NITRO == 3


# ---------------------------------------------------------------------
# 9. Human pauses at active fuel station when fuel < MAX_FUEL
# ---------------------------------------------------------------------
def test_human_pauses_at_station():
    g, cfg = _linear_track_with_station()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    human.current_vertex = 1
    human.fuel = 50.0
    engine.tick(0.1)

    assert human.station_pause_remaining > 0.0
    assert human.current_vertex == 1
    assert human.edge_progress == 0.0


# ---------------------------------------------------------------------
# 10. Human 2.0s pause window times out & auto-resumes advancing
# ---------------------------------------------------------------------
def test_human_refuel_window_timeout_auto_resumes():
    g, cfg = _linear_track_with_station()
    # Short outgoing edge from station (1 -> 2) so 0.1s move reaches vertex 2 cleanly
    g.edges[1].base_time = 0.05
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    human.current_vertex = 1
    human.fuel = 50.0
    for _ in range(21):
        engine.tick(0.1)

    assert human.station_pause_remaining == 0.0
    assert human.current_vertex != 1
    assert human.fuel <= 50.0
    assert engine.is_racer_refuelling(human.id) is False


# ---------------------------------------------------------------------
# 11. Calling request_human_refuel within pause window succeeds & clears pause
# ---------------------------------------------------------------------
def test_human_refuel_within_window_succeeds():
    g, cfg = _linear_track_with_station()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    human.current_vertex = 1
    human.fuel = 50.0
    engine.tick(0.1)
    assert human.station_pause_remaining > 0.0

    ok = engine.request_human_refuel(human.id)
    assert ok is True
    assert human.fuel > 50.0
    assert human.fuel == pytest.approx(90.0)
    assert human.station_pause_remaining == 0.0
    assert engine.is_racer_refuelling(human.id) is True


# ---------------------------------------------------------------------
# 12. AI opponents do not enter human pause window at fuel stations
# ---------------------------------------------------------------------
def test_ai_does_not_use_human_pause_window():
    g, cfg = _linear_track_with_station()
    human = create_human_racer(0)
    ais = create_ai_racers()
    engine = RaceEngine(g, cfg, [human] + ais)

    ai = ais[0]
    ai.current_vertex = 1
    ai.fuel = 20.0  # below 25% threshold -> AI auto-refuels directly
    engine.tick(0.1)

    assert ai.fuel > 20.0
    assert engine.is_racer_refuelling(ai.id) is True
    assert ai.station_pause_remaining == 0.0


def _branch_station_track() -> tuple[Graph, dict]:
    """
    Main loop: 0 (START) -> 1 (CP1) -> 2 (FINISH)
    Off-route side branches:
      - Station 10 off vertex 0 (nearer)
      - Station 11 off vertex 1 (farther from start)
    """
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=200.0, y=0.0, type=VertexType.CHECKPOINT, checkpoint_order=1))
    g.add_vertex(Vertex(id=2, x=400.0, y=0.0, type=VertexType.FINISH))
    g.add_vertex(Vertex(id=10, x=0.0, y=120.0, type=VertexType.FUEL_STATION, active=True))
    g.add_vertex(Vertex(id=11, x=200.0, y=240.0, type=VertexType.FUEL_STATION, active=True))

    # Main road 0 -> 1 -> 2
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=200.0,
                    base_time=2.0, fuel_cost=4.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=1, from_vertex=1, to_vertex=2, distance=200.0,
                    base_time=2.0, fuel_cost=4.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    # Near station branch: 0 <-> 10
    g.add_edge(Edge(id=2, from_vertex=0, to_vertex=10, distance=80.0,
                    base_time=1.0, fuel_cost=2.0, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    # Far station branch: 1 <-> 11
    g.add_edge(Edge(id=3, from_vertex=1, to_vertex=11, distance=300.0,
                    base_time=6.0, fuel_cost=8.0, difficulty=2,
                    status=EdgeStatus.OPEN, directed=False))

    config = {
        "start_vertex": 0,
        "finish_vertex": 2,
        "laps": 1,
        "events": [],
    }
    return g, config


# ---------------------------------------------------------------------
# 13. Detour finds nearest reachable active fuel station
# ---------------------------------------------------------------------
def test_detour_finds_nearest_reachable_station():
    g, cfg = _branch_station_track()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    human.fuel = 50.0
    res = engine.request_human_detour_to_fuel(human.id)
    assert res["ok"] is True
    assert res["reason"] == "detour_set"
    assert res["station_id"] == 10
    assert res["detour_cost"] > 0.0
    assert human.detour_target_station == 10


# ---------------------------------------------------------------------
# 14. Detour fails when tank is already full
# ---------------------------------------------------------------------
def test_detour_fails_when_tank_full():
    g, cfg = _branch_station_track()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    human.fuel = C.MAX_FUEL
    res = engine.request_human_detour_to_fuel(human.id)
    assert res["ok"] is False
    assert res["reason"] == "tank_full"
    assert res["station_id"] is None


# ---------------------------------------------------------------------
# 15. Detour fails cleanly when no fuel station is reachable
# ---------------------------------------------------------------------
def test_detour_fails_when_no_station_reachable():
    g, cfg = _branch_station_track()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    g.block_edge(2)  # blocks 0 <-> 10
    g.block_edge(3)  # blocks 1 <-> 11
    human.fuel = 40.0
    res = engine.request_human_detour_to_fuel(human.id)
    assert res["ok"] is False
    assert res["reason"] == "no_reachable_station"
    assert res["station_id"] is None


# ---------------------------------------------------------------------
# 16. Detour route visits target station BEFORE the next checkpoint
# ---------------------------------------------------------------------
def test_detour_route_visits_station_before_next_checkpoint():
    g, cfg = _branch_station_track()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    human.fuel = 50.0
    human.detour_target_station = 10
    engine._invalidate_racer(human)
    engine._ensure_route(human)

    route, _ = engine._route_cache[human.id]
    assert 10 in route
    assert 1 in route
    assert route.index(10) < route.index(1)


# ---------------------------------------------------------------------
# 17. Detour flag clears on station arrival and pause window triggers
# ---------------------------------------------------------------------
def test_detour_clears_when_arriving_at_station():
    g, cfg = _branch_station_track()
    human = create_human_racer(0)
    engine = RaceEngine(g, cfg, [human])

    human.fuel = 50.0
    res = engine.request_human_detour_to_fuel(human.id)
    assert res["ok"] is True

    # Edge 0 -> 10 has base_time = 1.0s
    for _ in range(12):
        engine.tick(0.1)
        if human.current_vertex == 10:
            break

    assert human.current_vertex == 10
    assert human.detour_target_station is None
    assert human.station_pause_remaining > 0.0
