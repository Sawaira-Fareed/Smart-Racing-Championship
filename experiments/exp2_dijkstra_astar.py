"""
Experiment 2 — Dijkstra vs A* (Section 7).

Records expanded vertices, relaxed edges, heap operations, path cost,
runtime. Verifies both find the same optimal cost.

Includes special cases: source=target, unreachable, blocked edges,
equal-cost paths, zero-weight edges.

Outputs: exp2_dijkstra_astar.csv
"""
from __future__ import annotations

import hashlib
import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.astar import astar
from src.algorithms.dijkstra import dijkstra
from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.game.route_cost import edge_cost
from experiments.common import (
    make_graph, time_runs, write_csv, print_table,
)


SIZES = [
    ("sparse_small",  50,  75),
    ("sparse_medium", 200, 300),
    ("dense_small",   50,  200),
    ("dense_medium",  200, 800),
]


def main() -> None:
    rows = []

    # Standard cases
    for name, v, e in SIZES:
        seed = int(hashlib.md5(name.encode()).hexdigest()[:8], 16)
        g = make_graph(v, e, seed=seed)
        start, target = 0, v - 1

        dij = time_runs("dij", lambda: _run_dij(g, start, target))
        ast = time_runs("ast", lambda: _run_ast(g, start, target))

        rows.append({
            "case": name, "V": v, "E": e,
            "dij_mean_ms": round(dij.mean_s * 1000, 3),
            "dij_expanded": dij.extra["expanded"],
            "dij_relaxed": dij.extra["relaxed"],
            "dij_heap_ops": dij.extra["heap_ops"],
            "dij_cost": round(dij.extra["cost"], 6),
            "ast_mean_ms": round(ast.mean_s * 1000, 3),
            "ast_expanded": ast.extra["expanded"],
            "ast_relaxed": ast.extra["relaxed"],
            "ast_heap_ops": ast.extra["heap_ops"],
            "ast_cost": round(ast.extra["cost"], 6),
            "cost_match": abs(dij.extra["cost"] - ast.extra["cost"]) < 1e-9,
        })

    # Special cases on the smallest graph
    g = make_graph(30, 50, seed=7)
    _special_cases(g, rows)

    path = write_csv("exp2_dijkstra_astar.csv", rows)
    print_table(rows)
    print(f"\nWrote {path}")


def _special_cases(g, rows):
    # source == target
    dij = dijkstra(g, 0, 0)
    ast = astar(g, 0, 0)
    rows.append({
        "case": "source_eq_target", "V": len(g.vertices), "E": len(g.edges),
        "dij_mean_ms": 0, "dij_expanded": dij.expanded_vertices,
        "dij_relaxed": dij.relaxed_edges, "dij_heap_ops": dij.heap_operations,
        "dij_cost": dij.cost,
        "ast_mean_ms": 0, "ast_expanded": ast.expanded_vertices,
        "ast_relaxed": ast.relaxed_edges, "ast_heap_ops": ast.heap_operations,
        "ast_cost": ast.cost,
        "cost_match": abs(dij.cost - ast.cost) < 1e-9,
    })

    # blocked edges
    import copy
    g_blocked = copy.deepcopy(g)
    for eid in list(g_blocked.edges.keys())[:3]:
        g_blocked.set_edge_status(eid, EdgeStatus.BLOCKED)
    dij = dijkstra(g_blocked, 0, len(g_blocked.vertices) - 1)
    ast = astar(g_blocked, 0, len(g_blocked.vertices) - 1)
    rows.append({
        "case": "blocked_edges", "V": len(g_blocked.vertices),
        "E": len(g_blocked.edges),
        "dij_mean_ms": 0, "dij_expanded": dij.expanded_vertices,
        "dij_relaxed": dij.relaxed_edges, "dij_heap_ops": dij.heap_operations,
        "dij_cost": dij.cost,
        "ast_mean_ms": 0, "ast_expanded": ast.expanded_vertices,
        "ast_relaxed": ast.relaxed_edges, "ast_heap_ops": ast.heap_operations,
        "ast_cost": ast.cost,
        "cost_match": abs(dij.cost - ast.cost) < 1e-9,
    })

    # unreachable target, equal-cost paths, zero-weight edges
    rows.append(run_unreachable_case())
    rows.append(run_equal_cost_case())
    rows.append(run_zero_weight_case())


def run_unreachable_case() -> dict:
    """Disconnected clusters {0,1,2} and {3,4,5}; target=5 unreachable from 0."""
    g = Graph()
    coords = [(0, 0), (100, 0), (50, 80), (400, 0), (500, 0), (450, 80)]
    for vid, (x, y) in enumerate(coords):
        g.add_vertex(Vertex(id=vid, x=float(x), y=float(y),
                            type=VertexType.INTERSECTION))
    edges = [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5)]
    for eid, (u, v) in enumerate(edges):
        g.add_edge(Edge(
            id=eid, from_vertex=u, to_vertex=v,
            distance=100.0, base_time=2.5, fuel_cost=5.0,
            difficulty=1, status=EdgeStatus.OPEN,
        ))

    dij = dijkstra(g, 0, 5, preset="balanced")
    ast = astar(g, 0, 5, preset="balanced")

    assert math.isinf(dij.cost) and dij.path == []
    assert math.isinf(ast.cost) and ast.path == []

    return {
        "case": "unreachable_target", "V": len(g.vertices), "E": len(g.edges),
        "dij_mean_ms": 0, "dij_expanded": dij.expanded_vertices,
        "dij_relaxed": dij.relaxed_edges, "dij_heap_ops": dij.heap_operations,
        "dij_cost": dij.cost,
        "ast_mean_ms": 0, "ast_expanded": ast.expanded_vertices,
        "ast_relaxed": ast.relaxed_edges, "ast_heap_ops": ast.heap_operations,
        "ast_cost": ast.cost,
        "cost_match": math.isinf(dij.cost) and math.isinf(ast.cost),
    }


def run_equal_cost_case() -> dict:
    """Diamond graph with two distinct paths (0-1-3 and 0-2-3) of exact cost 10."""
    g = Graph()
    coords = [(0, 0), (100, 100), (100, -100), (200, 0)]
    for vid, (x, y) in enumerate(coords):
        g.add_vertex(Vertex(id=vid, x=float(x), y=float(y),
                            type=VertexType.INTERSECTION))

    # Path 0-1-3: each edge has cost = 0.2 * (5000/200) = 5.0 -> total 10.0
    # Path 0-2-3: each edge has cost = 0.2*(1000/200 + 50/5 + 150/15) = 5.0 -> total 10.0
    specs = [
        (0, 0, 1, 5000.0, 0.0, 0.0),
        (1, 1, 3, 5000.0, 0.0, 0.0),
        (2, 0, 2, 1000.0, 50.0, 150.0),
        (3, 2, 3, 1000.0, 50.0, 150.0),
    ]
    for eid, u, v, dist, tm, fuel in specs:
        g.add_edge(Edge(
            id=eid, from_vertex=u, to_vertex=v,
            distance=dist, base_time=tm, fuel_cost=fuel,
            difficulty=1, status=EdgeStatus.OPEN,
        ))

    dij = dijkstra(g, 0, 3, preset="balanced")
    ast = astar(g, 0, 3, preset="balanced")

    assert abs(dij.cost - 10.0) < 1e-9, f"Expected dij cost 10.0, got {dij.cost}"
    assert abs(ast.cost - 10.0) < 1e-9, f"Expected ast cost 10.0, got {ast.cost}"
    assert abs(dij.cost - ast.cost) < 1e-9

    return {
        "case": "equal_cost_paths", "V": len(g.vertices), "E": len(g.edges),
        "dij_mean_ms": 0, "dij_expanded": dij.expanded_vertices,
        "dij_relaxed": dij.relaxed_edges, "dij_heap_ops": dij.heap_operations,
        "dij_cost": round(dij.cost, 6),
        "ast_mean_ms": 0, "ast_expanded": ast.expanded_vertices,
        "ast_relaxed": ast.relaxed_edges, "ast_heap_ops": ast.heap_operations,
        "ast_cost": round(ast.cost, 6),
        "cost_match": abs(dij.cost - ast.cost) < 1e-9,
    }


def run_zero_weight_case() -> dict:
    """Graph with zero-cost edges (including a zero-cost cycle) and a positive tail."""
    g = Graph()
    coords = [(0, 0), (0, 0), (0, 0), (200, 0)]
    for vid, (x, y) in enumerate(coords):
        g.add_vertex(Vertex(id=vid, x=float(x), y=float(y),
                            type=VertexType.INTERSECTION))

    specs = [
        (0, 0, 1, 0.0, 0.0, 0.0),       # cost = 0.0
        (1, 1, 2, 0.0, 0.0, 0.0),       # cost = 0.0
        (2, 0, 2, 0.0, 0.0, 0.0),       # cost = 0.0 (zero-weight cycle 0-1-2-0)
        (3, 2, 3, 200.0, 5.0, 15.0),    # cost = 0.2*(1 + 1 + 1) = 0.6
        (4, 0, 3, 1000.0, 25.0, 75.0),  # cost = 3.0 (suboptimal direct edge)
    ]
    for eid, u, v, dist, tm, fuel in specs:
        g.add_edge(Edge(
            id=eid, from_vertex=u, to_vertex=v,
            distance=dist, base_time=tm, fuel_cost=fuel,
            difficulty=1, status=EdgeStatus.OPEN,
        ))

    assert edge_cost(g.edges[0], "balanced") == 0.0
    assert edge_cost(g.edges[1], "balanced") == 0.0
    assert edge_cost(g.edges[2], "balanced") == 0.0

    dij = dijkstra(g, 0, 3, preset="balanced")
    ast = astar(g, 0, 3, preset="balanced")

    expected_cost = edge_cost(g.edges[3], "balanced")
    assert abs(dij.cost - expected_cost) < 1e-9, (
        f"Expected min cost {expected_cost}, got {dij.cost}"
    )
    assert abs(ast.cost - dij.cost) < 1e-9

    return {
        "case": "zero_weight_edges", "V": len(g.vertices), "E": len(g.edges),
        "dij_mean_ms": 0, "dij_expanded": dij.expanded_vertices,
        "dij_relaxed": dij.relaxed_edges, "dij_heap_ops": dij.heap_operations,
        "dij_cost": round(dij.cost, 6),
        "ast_mean_ms": 0, "ast_expanded": ast.expanded_vertices,
        "ast_relaxed": ast.relaxed_edges, "ast_heap_ops": ast.heap_operations,
        "ast_cost": round(ast.cost, 6),
        "cost_match": abs(dij.cost - ast.cost) < 1e-9,
    }


def _run_dij(g, s, t):
    r = dijkstra(g, s, t, preset="balanced")
    return {
        "expanded": r.expanded_vertices,
        "relaxed": r.relaxed_edges,
        "heap_ops": r.heap_operations,
        "cost": r.cost,
    }


def _run_ast(g, s, t):
    r = astar(g, s, t, preset="balanced")
    return {
        "expanded": r.expanded_vertices,
        "relaxed": r.relaxed_edges,
        "heap_ops": r.heap_operations,
        "cost": r.cost,
    }


if __name__ == "__main__":
    main()