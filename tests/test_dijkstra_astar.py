"""
Unit tests for Dijkstra and A*.

Covers:
    - Dijkstra optimal on non-negative graphs
    - Dijkstra returns inf for unreachable
    - Dijkstra source=target
    - Blocked edges excluded
    - A* returns same cost as Dijkstra (admissibility)
    - A* heuristic admissible (never overestimates)
    - Checkpoint-aware multi-leg routing preserves order
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.astar import astar, astar_multi_leg, make_heuristic
from src.algorithms.dijkstra import dijkstra, dijkstra_multi_leg
from src.core.graph import (
    Edge, EdgeStatus, Graph, Vertex, VertexType,
)


def _make_graph(vertices: int, edges: list[tuple[int, int, float]]) -> Graph:
    g = Graph()
    for i in range(vertices):
        g.add_vertex(Vertex(id=i, x=i * 100, y=0,
                            type=VertexType.INTERSECTION))
    for eid, (a, b, d) in enumerate(edges):
        g.add_edge(Edge(id=eid, from_vertex=a, to_vertex=b,
                        distance=d, base_time=d / 50,
                        fuel_cost=d / 20, difficulty=1,
                        status=EdgeStatus.OPEN, directed=False))
    return g


# ---------------------------------------------------------------------
def test_dijkstra_optimal_path():
    # 0-1 (1), 1-2 (1), 0-2 (10) -> optimal is 0-1-2
    g = _make_graph(3, [(0, 1, 100), (1, 2, 100), (0, 2, 1000)])
    r = dijkstra(g, 0, 2, preset="balanced")
    assert r.path == [0, 1, 2]
    assert r.cost < 2.0


def test_dijkstra_prefers_shortcut():
    # direct 0-2 (short) vs 0-1-2 (long)
    g = _make_graph(3, [(0, 1, 500), (1, 2, 500), (0, 2, 100)])
    r = dijkstra(g, 0, 2, preset="balanced")
    assert r.path == [0, 2]


def test_dijkstra_source_equals_target():
    g = _make_graph(3, [(0, 1, 100)])
    r = dijkstra(g, 0, 0)
    assert r.cost == 0.0
    assert r.path == [0]


def test_dijkstra_unreachable():
    # 0-1, 2-3 disconnected
    g = _make_graph(4, [(0, 1, 100), (2, 3, 100)])
    r = dijkstra(g, 0, 3)
    assert r.cost == float("inf")
    assert r.path == []


def test_dijkstra_excludes_blocked():
    # 0-1-2 vs direct 0-2; block direct
    g = _make_graph(3, [(0, 1, 500), (1, 2, 500), (0, 2, 100)])
    g.block_edge(2)
    r = dijkstra(g, 0, 2)
    assert r.path == [0, 1, 2], f"blocked edge should not be used: got {r.path}"


def test_astar_matches_dijkstra_cost():
    # Same graph, both must find same optimal cost
    g = _make_graph(6, [
        (0, 1, 100), (1, 2, 100), (2, 5, 100),
        (0, 3, 50), (3, 4, 50), (4, 5, 50),  # shorter path
    ])
    d = dijkstra(g, 0, 5, preset="balanced")
    a = astar(g, 0, 5, preset="balanced")
    assert abs(d.cost - a.cost) < 1e-9
    assert d.path == a.path  # both find the shorter path


def test_astar_heuristic_admissible():
    g = _make_graph(4, [(0, 1, 100), (1, 2, 100), (2, 3, 100)])
    h = make_heuristic(g, target=3, preset="balanced")
    # h(3) should be 0
    assert h(3) == 0.0
    # h(u) for any u must not exceed the true optimal cost from u to 3
    true_cost = dijkstra(g, 0, 3).cost
    assert h(0) <= true_cost + 1e-9
    true_cost_1 = dijkstra(g, 1, 3).cost
    assert h(1) <= true_cost_1 + 1e-9


def test_astar_source_equals_target():
    g = _make_graph(3, [(0, 1, 100)])
    r = astar(g, 0, 0)
    assert r.cost == 0.0


def test_astar_unreachable():
    g = _make_graph(4, [(0, 1, 100)])
    r = astar(g, 0, 3)
    assert r.cost == float("inf")


def test_multi_leg_preserves_checkpoint_order():
    # Chain: 0 -> 1 -> 2 -> 3
    g = _make_graph(4, [(0, 1, 100), (1, 2, 100), (2, 3, 100)])
    # Waypoints 1 and 2 must be visited in order
    r = dijkstra_multi_leg(g, 0, [1, 2, 3])
    assert r.feasible
    assert r.full_path == [0, 1, 2, 3]


def test_multi_leg_astar_matches():
    g = _make_graph(4, [(0, 1, 100), (1, 2, 100), (2, 3, 100)])
    d = dijkstra_multi_leg(g, 0, [2, 3])
    a = astar_multi_leg(g, 0, [2, 3])
    assert d.feasible and a.feasible
    assert abs(d.total_cost - a.total_cost) < 1e-9


# ---------------------------------------------------------------------
if __name__ == "__main__":
    import traceback
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"  PASS  {name}")
            except Exception:
                failed += 1
                print(f"  FAIL  {name}")
                traceback.print_exc()
    print(f"\n{'-'*40}\n{'FAILED' if failed else 'ALL PASSED'} ({failed} failures)")
    sys.exit(1 if failed else 0)