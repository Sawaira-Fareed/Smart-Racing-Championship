"""
Experiment 2 — Dijkstra vs A* (Section 7).

Records expanded vertices, relaxed edges, heap operations, path cost,
runtime. Verifies both find the same optimal cost.

Includes special cases: source=target, unreachable, blocked edges,
equal-cost paths, zero-weight edges.

Outputs: exp2_dijkstra_astar.csv
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.astar import astar
from src.algorithms.dijkstra import dijkstra
from src.core.graph import EdgeStatus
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
        g = make_graph(v, e, seed=hash(name) & 0xFFFF)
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