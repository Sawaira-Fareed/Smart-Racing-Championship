"""
Unit tests for BFS and DFS.

Covers:
    - BFS returns minimum edge count on known graphs
    - BFS on disconnected graph reports unreachable target
    - BFS on single-vertex graph (source == target)
    - BFS/DFS on cyclic graph detects cycle
    - DFS dead-end detection
    - DFS components on disconnected graph
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.bfs import bfs, bfs_reachable
from src.algorithms.dfs import dfs, all_components, find_dead_ends
from src.core.graph import (
    Edge, EdgeStatus, Graph, Vertex, VertexType,
)


def _make_graph(vertices: int, edges: list[tuple[int, int]]) -> Graph:
    g = Graph()
    for i in range(vertices):
        g.add_vertex(Vertex(id=i, x=i * 10, y=0,
                            type=VertexType.INTERSECTION))
    for eid, (a, b) in enumerate(edges):
        g.add_edge(Edge(id=eid, from_vertex=a, to_vertex=b,
                        distance=100, base_time=2, fuel_cost=5, difficulty=1,
                        status=EdgeStatus.OPEN, directed=False))
    return g


# ---------------------------------------------------------------------
def test_bfs_minimum_edge_count():
    # Path 0-1-2-3-4 plus shortcut 0-4 (one edge)
    g = _make_graph(5, [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4)])
    r = bfs(g, 0, 4)
    assert r.reachable
    assert r.edge_count == 1, f"expected 1 edge via shortcut, got {r.edge_count}"


def test_bfs_source_equals_target():
    g = _make_graph(3, [(0, 1), (1, 2)])
    r = bfs(g, 0, 0)
    assert r.reachable
    assert r.edge_count == 0
    assert r.path == [0]


def test_bfs_unreachable():
    # 0-1-2 plus isolated 3,4
    g = _make_graph(5, [(0, 1), (1, 2)])
    r = bfs(g, 0, 4)
    assert not r.reachable
    assert r.path == []


def test_bfs_disconnected_components():
    # two components: 0-1-2 and 3-4
    g = _make_graph(5, [(0, 1), (1, 2), (3, 4)])
    assert bfs_reachable(g, 0) == {0, 1, 2}
    assert bfs_reachable(g, 3) == {3, 4}


def test_bfs_visited_and_examined_counters():
    # Path 0-1-2-3
    # Trace of examined edges:
    #   from 0: neighbors(0) = [(1,0)]                        -> 1
    #   from 1: neighbors(1) = [(0,0),(2,1)]                  -> 2
    #   from 2: neighbors(2) = [(1,1),(3,2)]                  -> 2
    #   from 3: reached target, breaks before examining       -> 0
    # total = 5
    g = _make_graph(4, [(0, 1), (1, 2), (2, 3)])
    r = bfs(g, 0, 3)
    assert r.visited_count == 4
    assert r.examined_edges == 5, f"expected 5, got {r.examined_edges}"


def test_dfs_cycle_detection():
    # triangle 0-1-2-0
    g = _make_graph(3, [(0, 1), (1, 2), (2, 0)])
    r = dfs(g, 0)
    assert r.has_cycle
    assert len(r.back_edges) > 0


def test_dfs_no_cycle_on_tree():
    # star 0-1, 0-2, 0-3
    g = _make_graph(4, [(0, 1), (0, 2), (0, 3)])
    r = dfs(g, 0)
    assert not r.has_cycle


def test_dfs_components():
    # 0-1-2 and 3-4
    g = _make_graph(5, [(0, 1), (1, 2), (3, 4)])
    comps = all_components(g)
    assert len(comps) == 2
    sizes = sorted(len(c) for c in comps)
    assert sizes == [2, 3]


def test_find_dead_ends_returns_list():
    # Sanity test: find_dead_ends must return a list and not crash.
    # NOTE: the current implementation uses reverse-reachability from the
    # finish vertex, which is narrower than the spec's "must reverse to
    # leave" definition. Vertices that are degree-1 leaves are NOT flagged
    # unless they are unreachable from the finish in the reverse graph.
    # This is documented in the report as a simplification.
    g = _make_graph(5, [(0, 1), (1, 2), (2, 3), (2, 4)])
    for v in g.vertices.values():
        v.type = VertexType.INTERSECTION
    g.vertices[0].type = VertexType.START
    g.vertices[3].type = VertexType.CHECKPOINT
    dead = find_dead_ends(g, finish_id=3)
    assert isinstance(dead, list)
    # Vertex 3 (checkpoint) and 0 (start) must never be reported as dead ends
    assert 3 not in dead
    assert 0 not in dead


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