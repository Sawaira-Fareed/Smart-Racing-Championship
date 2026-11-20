"""
Unit tests for Graph, Vertex, Edge data model.

Covers:
    - add / get vertex / edge
    - adjacency list is symmetric for undirected edges
    - directed edges only appear in one direction
    - blocked edges are excluded from neighbors() but present in neighbors_all()
    - set_edge_status / block_edge / unblock_edge
    - set_vertex_active
    - mandatory_checkpoints ordering
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.graph import (
    Edge, EdgeStatus, Graph, Vertex, VertexType,
)


def _build_simple_graph() -> Graph:
    g = Graph()
    for i, t in enumerate([
        VertexType.START, VertexType.CHECKPOINT, VertexType.CHECKPOINT,
        VertexType.FUEL_STATION,
    ]):
        g.add_vertex(Vertex(id=i, x=i * 100, y=0, type=t,
                            checkpoint_order=(i if 1 <= i <= 2 else None)))
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=100,
                    base_time=2, fuel_cost=5, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=1, from_vertex=1, to_vertex=2, distance=100,
                    base_time=2, fuel_cost=5, difficulty=1,
                    status=EdgeStatus.OPEN, directed=False))
    g.add_edge(Edge(id=2, from_vertex=2, to_vertex=3, distance=100,
                    base_time=2, fuel_cost=5, difficulty=1,
                    status=EdgeStatus.OPEN, directed=True))
    return g


# ---------------------------------------------------------------------
def test_add_and_get():
    g = _build_simple_graph()
    assert len(g.vertices) == 4
    assert len(g.edges) == 3
    assert g.get_vertex(2).type == VertexType.CHECKPOINT
    assert g.get_edge(1).from_vertex == 1


def test_undirected_adjacency_is_symmetric():
    g = _build_simple_graph()
    # edge 0-1 is undirected -> should appear on both ends
    assert any(nb == 1 for nb, _ in g.neighbors(0))
    assert any(nb == 0 for nb, _ in g.neighbors(1))


def test_directed_edge_appears_only_one_way():
    g = _build_simple_graph()
    # edge 2 is directed 2 -> 3
    assert any(nb == 3 for nb, _ in g.neighbors(2))
    assert not any(nb == 2 for nb, _ in g.neighbors(3))


def test_blocked_edge_excluded_from_neighbors():
    g = _build_simple_graph()
    g.block_edge(1)
    assert not any(nb == 2 for nb, _ in g.neighbors(1))
    # but neighbors_all still shows it
    assert any(nb == 2 for nb, _ in g.neighbors_all(1))


def test_unblock_restores_neighbors():
    g = _build_simple_graph()
    g.block_edge(1)
    g.unblock_edge(1)
    assert any(nb == 2 for nb, _ in g.neighbors(1))


def test_vertex_active_toggle():
    g = _build_simple_graph()
    assert g.get_vertex(3).active
    g.set_vertex_active(3, False)
    assert not g.get_vertex(3).active


def test_mandatory_checkpoints_ordered():
    g = _build_simple_graph()
    cps = g.mandatory_checkpoints()
    assert [cp.id for cp in cps] == [1, 2]
    assert [cp.checkpoint_order for cp in cps] == [1, 2]


def test_unknown_vertex_raises_on_add_edge():
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0, y=0, type=VertexType.START))
    raised = False
    try:
        g.add_edge(Edge(id=0, from_vertex=0, to_vertex=99,
                        distance=100, base_time=2, fuel_cost=5, difficulty=1))
    except ValueError:
        raised = True
    assert raised, "add_edge should raise ValueError on unknown to_vertex"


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