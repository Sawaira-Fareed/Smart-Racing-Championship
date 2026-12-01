"""
Unit tests for Prim's MST / Minimum Spanning Forest algorithm (Section 5.4).
"""
from __future__ import annotations

import itertools
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.mst import prim_mst
from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType


def _bruteforce_mst_weight(g: Graph) -> float:
    """Exact minimum spanning tree weight over V vertices by brute-force subsets."""
    edges = list(g.edges.values())
    n = len(g.vertices)
    best = float("inf")
    vids = set(g.vertices.keys())
    for combo in itertools.combinations(edges, n - 1):
        # Union-Find connectivity check
        parent = {v: v for v in vids}

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        ok = True
        w_sum = 0.0
        for e in combo:
            ra, rb = find(e.from_vertex), find(e.to_vertex)
            if ra == rb:
                ok = False
                break
            parent[ra] = rb
            w_sum += e.distance
        if ok and len({find(v) for v in vids}) == 1:
            best = min(best, w_sum)
    return best


# ---------------------------------------------------------------------
def test_prim_matches_bruteforce_small():
    g = Graph()
    for vid in range(5):
        g.add_vertex(Vertex(id=vid, x=float(vid * 50), y=0.0, type=VertexType.INTERSECTION))

    weighted_edges = [
        (0, 1, 10.0), (0, 2, 6.0), (0, 3, 5.0),
        (1, 3, 15.0), (2, 3, 4.0), (1, 4, 8.0), (3, 4, 7.0),
    ]
    for eid, (u, v, d) in enumerate(weighted_edges):
        g.add_edge(Edge(id=eid, from_vertex=u, to_vertex=v, distance=d,
                        base_time=1.0, fuel_cost=1.0, difficulty=1,
                        status=EdgeStatus.OPEN, directed=False))

    res = prim_mst(g)
    assert res.is_spanning_tree is True
    assert len(res.edges) == 4
    assert res.total_weight == pytest.approx(_bruteforce_mst_weight(g))


# ---------------------------------------------------------------------
def test_disconnected_forest_handled():
    g = Graph()
    for vid in range(5):
        g.add_vertex(Vertex(id=vid, x=float(vid * 50), y=0.0, type=VertexType.INTERSECTION))

    # Component A: 0-1-2
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=5.0,
                    base_time=1.0, fuel_cost=1.0, difficulty=1, status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=1, from_vertex=1, to_vertex=2, distance=7.0,
                    base_time=1.0, fuel_cost=1.0, difficulty=1, status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=2, from_vertex=0, to_vertex=2, distance=20.0,
                    base_time=1.0, fuel_cost=1.0, difficulty=1, status=EdgeStatus.OPEN, directed=False))
    # Component B: 3-4
    g.add_edge(Edge(id=3, from_vertex=3, to_vertex=4, distance=9.0,
                    base_time=1.0, fuel_cost=1.0, difficulty=1, status=EdgeStatus.OPEN, directed=False))

    res = prim_mst(g)
    assert res.is_spanning_tree is False
    assert len(res.components) == 2
    assert sorted(res.components) == [[0, 1, 2], [3, 4]]
    assert len(res.edges) == 3
    assert res.total_weight == pytest.approx(5.0 + 7.0 + 9.0)


# ---------------------------------------------------------------------
def test_single_vertex_returns_empty_mst():
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))

    res = prim_mst(g)
    assert res.edges == []
    assert res.total_weight == 0.0
    assert res.is_spanning_tree is True
    assert res.components == [[0]]
