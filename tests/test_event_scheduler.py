"""
Unit tests for EventScheduler (expiry, overlapping effects, invalid/cancelled events).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.event import Event, EventType
from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.game.event_scheduler import EventScheduler
from src.game.route_cost import effective_difficulty, effective_speed_multiplier


def _sample_graph() -> Graph:
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=100.0, y=0.0, type=VertexType.FINISH))
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=100.0,
                    base_time=2.0, fuel_cost=4.0, difficulty=2,
                    status=EdgeStatus.OPEN, directed=False))
    return g


# ---------------------------------------------------------------------
def test_expiry_removes_effect_not_reapply():
    g = _sample_graph()
    events = [
        {"event_id": 1, "type": "oil_spill", "trigger_time": 2.0,
         "target_id": 0, "duration": 3.0, "difficulty_delta": 2.0,
         "speed_multiplier": 0.7}
    ]
    sched = EventScheduler(g, events)

    sched.tick(2.0)
    assert g.edges[0].status == EdgeStatus.RESTRICTED
    assert effective_difficulty(g.edges[0]) == 4.0
    assert effective_speed_multiplier(g.edges[0]) == 0.7

    # Advance past trigger + duration (5.0): expiry removes effect, does NOT re-apply
    sched.tick(5.0)
    assert g.edges[0].status == EdgeStatus.OPEN
    assert effective_difficulty(g.edges[0]) == 2.0
    assert effective_speed_multiplier(g.edges[0]) == 1.0
    assert sched.stats.effects_expired == 1
    assert not sched.active_effects


# ---------------------------------------------------------------------
def test_overlapping_effects_tracked_independently():
    g = _sample_graph()
    events = [
        {"event_id": 1, "type": "oil_spill", "trigger_time": 1.0,
         "target_id": 0, "duration": 4.0, "difficulty_delta": 2.0,
         "speed_multiplier": 0.8},
        {"event_id": 2, "type": "speed_restriction", "trigger_time": 2.0,
         "target_id": 0, "duration": 5.0, "difficulty_delta": 1.0,
         "speed_multiplier": 0.5},
    ]
    sched = EventScheduler(g, events)

    sched.tick(2.0)
    assert len(sched.active_effects[0]) == 2
    # Strictest effect wins: difficulty +2 -> 4, speed_multiplier min(0.8, 0.5) -> 0.5
    assert effective_difficulty(g.edges[0]) == 4.0
    assert effective_speed_multiplier(g.edges[0]) == 0.5


# ---------------------------------------------------------------------
def test_expiring_one_effect_preserves_other():
    g = _sample_graph()
    events = [
        {"event_id": 1, "type": "oil_spill", "trigger_time": 1.0,
         "target_id": 0, "duration": 3.0, "difficulty_delta": 2.0,
         "speed_multiplier": 0.8},
        {"event_id": 2, "type": "speed_restriction", "trigger_time": 2.0,
         "target_id": 0, "duration": 5.0, "difficulty_delta": 1.0,
         "speed_multiplier": 0.5},
    ]
    sched = EventScheduler(g, events)

    sched.tick(2.0)
    assert len(sched.active_effects[0]) == 2

    # At t=4.0, oil_spill expires; speed_restriction remains until t=7.0
    sched.tick(4.0)
    assert len(sched.active_effects[0]) == 1
    assert g.edges[0].status == EdgeStatus.RESTRICTED
    assert effective_difficulty(g.edges[0]) == 3.0
    assert effective_speed_multiplier(g.edges[0]) == 0.5

    # At t=7.0, both have expired cleanly
    sched.tick(7.0)
    assert g.edges[0].status == EdgeStatus.OPEN
    assert effective_difficulty(g.edges[0]) == 2.0
    assert effective_speed_multiplier(g.edges[0]) == 1.0


# ---------------------------------------------------------------------
def test_invalid_target_event_rejected():
    g = _sample_graph()
    sched = EventScheduler(g, [])

    bad_edge_ev = Event(event_id=99, type=EventType.ROAD_BLOCKAGE,
                        trigger_time=1.0, target_id=999)
    bad_vertex_ev = Event(event_id=100, type=EventType.FUEL_STATION_TOGGLE,
                          trigger_time=1.0, target_id=999)

    assert sched.schedule_event(bad_edge_ev) is False
    assert sched.schedule_event(bad_vertex_ev) is False
    assert sched.has_pending() is False


# ---------------------------------------------------------------------
def test_cancelled_event_not_applied():
    g = _sample_graph()
    events = [
        {"event_id": 10, "type": "road_blockage", "trigger_time": 2.0,
         "target_id": 0, "duration": 4.0},
    ]
    sched = EventScheduler(g, events)
    assert sched.cancel_event(10) is True

    fired = sched.tick(3.0)
    assert fired == []
    assert g.edges[0].status == EdgeStatus.OPEN
    assert sched.stats.events_fired == 0
