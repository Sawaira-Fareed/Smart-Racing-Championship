"""
Experiment 1 — BFS vs DFS (Section 7).

Varies V/E; records runtime, visited vertices, examined edges.
Verifies BFS returns minimum edge count and DFS detects cycles/components.

Outputs: exp1_bfs_dfs.csv
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.bfs import bfs
from src.algorithms.dfs import dfs
from experiments.common import (
    make_graph, time_runs, write_csv, print_table,
)


SIZES = [
    ("sparse_small",  50,  75),
    ("sparse_medium", 200, 300),
    ("sparse_large",  500, 750),
    ("dense_small",   50,  200),
    ("dense_medium",  200, 800),
    ("dense_large",   500, 2000),
]


def main() -> None:
    rows = []
    for name, v, e in SIZES:
        g = make_graph(v, e, seed=hash(name) & 0xFFFF)
        start = 0
        target = v - 1

        bfs_t = time_runs(
            f"BFS_{name}",
            lambda: _run_bfs(g, start, target),
        )
        dfs_t = time_runs(
            f"DFS_{name}",
            lambda: _run_dfs(g, start),
        )
        rows.append({
            "graph": name, "V": v, "E": e,
            "bfs_mean_ms": round(bfs_t.mean_s * 1000, 3),
            "bfs_stddev_ms": round(bfs_t.stddev_s * 1000, 3),
            "bfs_visited": bfs_t.extra.get("visited", 0),
            "bfs_examined_edges": bfs_t.extra.get("examined_edges", 0),
            "bfs_edge_count": bfs_t.extra.get("edge_count", 0),
            "dfs_mean_ms": round(dfs_t.mean_s * 1000, 3),
            "dfs_stddev_ms": round(dfs_t.stddev_s * 1000, 3),
            "dfs_visited": dfs_t.extra.get("visited", 0),
            "dfs_has_cycle": dfs_t.extra.get("has_cycle", False),
            "dfs_back_edges": dfs_t.extra.get("back_edges", 0),
        })

    # correctness on a tiny graph with known answers
    _verify_correctness()

    path = write_csv("exp1_bfs_dfs.csv", rows)
    print_table(rows)
    print(f"\nWrote {path}")


def _run_bfs(g, s, t):
    r = bfs(g, s, t)
    return {
        "visited": r.visited_count,
        "examined_edges": r.examined_edges,
        "edge_count": r.edge_count,
    }


def _run_dfs(g, s):
    r = dfs(g, s)
    return {
        "visited": len(r.order),
        "has_cycle": r.has_cycle,
        "back_edges": len(r.back_edges),
    }


def _verify_correctness() -> None:
    from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
    # Triangle: 0-1-2-0 plus a long tail 2-3-4
    g = Graph()
    for i in range(5):
        g.add_vertex(Vertex(id=i, x=i * 100, y=0,
                            type=VertexType.INTERSECTION))
    for eid, (a, b) in enumerate([(0, 1), (1, 2), (2, 0), (2, 3), (3, 4)]):
        g.add_edge(Edge(id=eid, from_vertex=a, to_vertex=b,
                        distance=100, base_time=2, fuel_cost=5, difficulty=1,
                        status=EdgeStatus.OPEN))
    r_bfs = bfs(g, 0, 4)
    assert r_bfs.reachable
    assert r_bfs.edge_count == 3, f"BFS edge count {r_bfs.edge_count} != 3"
    r_dfs = dfs(g, 0)
    assert r_dfs.has_cycle, "DFS should detect cycle"
    print("[exp1] correctness checks passed")


if __name__ == "__main__":
    main()