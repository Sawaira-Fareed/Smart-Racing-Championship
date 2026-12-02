"""
Tests for TrackExplorer DP & Greedy Resource Planner integration (Spec §2.3).
"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import src.ui.track_explorer as te_mod
from src.algorithms.knapsack_dp import KnapsackResult, PickupItem
from src.algorithms.refuel_dp import RefuelPlan
from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.core.track_loader import load_track
from src.ui.track_explorer import TrackExplorer


def _make_explorer(graph: Graph | None = None, config: dict | None = None) -> TrackExplorer:
    pygame.init()
    screen = pygame.display.set_mode((1280, 800))
    if graph is None or config is None:
        graph, config = load_track("assets/tracks/circuit_1.json")
    return TrackExplorer(screen, graph, config)


def _click_plan_resources(explorer: TrackExplorer) -> None:
    center = explorer.btn_plan_resources.rect.center
    explorer.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=center)
    )
    explorer.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=center)
    )


def test_resource_planner_calls_knapsack_dp(monkeypatch):
    explorer = _make_explorer()
    calls = []
    real_fn = te_mod.knapsack_dp

    def spy_dp(items, budget, keep_table=False):
        calls.append((list(items), budget))
        return real_fn(items, budget, keep_table=keep_table)

    monkeypatch.setattr(te_mod, "knapsack_dp", spy_dp)
    _click_plan_resources(explorer)

    assert len(calls) == 1
    assert explorer.show_resource_modal is True
    assert explorer.resource_plan is not None


def test_resource_planner_calls_knapsack_greedy(monkeypatch):
    explorer = _make_explorer()
    calls = []
    real_fn = te_mod.knapsack_greedy

    def spy_greedy(items, budget):
        calls.append((list(items), budget))
        return real_fn(items, budget)

    monkeypatch.setattr(te_mod, "knapsack_greedy", spy_greedy)
    _click_plan_resources(explorer)

    assert len(calls) == 1
    assert explorer.show_resource_modal is True


def test_resource_planner_calls_refuel_dp(monkeypatch):
    explorer = _make_explorer()
    calls = []
    real_fn = te_mod.refuel_dp

    def spy_refuel(*args, **kwargs):
        calls.append((args, kwargs))
        return real_fn(*args, **kwargs)

    monkeypatch.setattr(te_mod, "refuel_dp", spy_refuel)
    _click_plan_resources(explorer)

    assert len(calls) == 1
    assert isinstance(explorer.resource_plan["refuel_plan"], RefuelPlan)


def test_resource_planner_shows_dp_and_greedy_comparison(monkeypatch):
    # Construct a small circuit where pickups exist and DP vs Greedy can disagree
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=200.0, y=0.0, type=VertexType.FUEL_STATION))
    g.add_vertex(Vertex(id=2, x=400.0, y=0.0, type=VertexType.CHECKPOINT, checkpoint_order=1))
    g.add_vertex(Vertex(id=3, x=100.0, y=120.0, type=VertexType.NITRO_PICKUP))
    g.add_vertex(Vertex(id=4, x=200.0, y=120.0, type=VertexType.NITRO_PICKUP))
    g.add_vertex(Vertex(id=5, x=300.0, y=120.0, type=VertexType.NITRO_PICKUP))
    edges = [
        (0, 1, 200.0, 2.0, 25.0),
        (1, 2, 200.0, 2.0, 25.0),
        (0, 3, 200.0, 2.0, 10.0),
        (3, 2, 320.0, 3.0, 15.0),
        (0, 4, 240.0, 2.5, 12.0),
        (4, 2, 240.0, 2.5, 12.0),
        (0, 5, 320.0, 3.0, 15.0),
        (5, 2, 200.0, 2.0, 10.0),
    ]
    for eid, (u, v, d, t, f) in enumerate(edges):
        g.add_edge(Edge(id=eid, from_vertex=u, to_vertex=v,
                        distance=d, base_time=t, fuel_cost=f,
                        difficulty=1, status=EdgeStatus.OPEN))

    cfg = {"name": "Test", "start_vertex": 0, "finish_vertex": 2,
           "mandatory_checkpoints": [2]}
    explorer = _make_explorer(g, cfg)

    # Stub DP and Greedy with a known divergent pair to confirm both columns render distinctly
    def fake_dp(items, budget, keep_table=False):
        sel = items[1:3] if len(items) >= 3 else items
        return KnapsackResult(selected=sel, total_value=60,
                              total_cost=sum(i.cost for i in sel), feasible=True)

    def fake_greedy(items, budget):
        sel = items[:1]
        return KnapsackResult(selected=sel, total_value=30,
                              total_cost=sum(i.cost for i in sel), feasible=True)

    monkeypatch.setattr(te_mod, "knapsack_dp", fake_dp)
    monkeypatch.setattr(te_mod, "knapsack_greedy", fake_greedy)

    _click_plan_resources(explorer)
    plan = explorer.resource_plan
    assert plan is not None
    rows = plan["nitro_rows"]
    assert len(rows) == 3
    for row in rows:
        assert "dp_selected" in row and "greedy_selected" in row
    assert any(r["dp_selected"] and not r["greedy_selected"] for r in rows)
    assert any(r["greedy_selected"] and not r["dp_selected"] for r in rows)
    assert plan["dp_total_benefit"] == 60
    assert plan["greedy_total_benefit"] == 30
    assert plan["benefit_delta"] == 30

    # Render modal to ensure drawing succeeds cleanly without error
    explorer.draw()
