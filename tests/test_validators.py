"""
Unit tests for track validators (Section 5.4).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.core.track_loader import list_tracks, load_track
from src.utils import constants as C
from src.utils.validators import validate_graph


def _valid_base_graph() -> Graph:
    """Valid graph satisfying every requirement in validate_graph."""
    g = Graph()
    g.add_vertex(Vertex(id=0, x=0.0, y=0.0, type=VertexType.START))
    g.add_vertex(Vertex(id=1, x=100.0, y=0.0, type=VertexType.CHECKPOINT, checkpoint_order=1))
    g.add_vertex(Vertex(id=2, x=200.0, y=0.0, type=VertexType.CHECKPOINT, checkpoint_order=2))
    g.add_vertex(Vertex(id=3, x=100.0, y=100.0, type=VertexType.INTERSECTION))
    g.add_vertex(Vertex(id=4, x=0.0, y=120.0, type=VertexType.DEAD_END))

    # Main loop: 0 -> 1 -> 2 -> 3 -> 0 (plus two shortcuts so total shortcuts = 2)
    g.add_edge(Edge(id=0, from_vertex=0, to_vertex=1, distance=100.0, base_time=2.0,
                    fuel_cost=5.0, difficulty=1, status=EdgeStatus.OPEN, is_shortcut=False, directed=False))
    g.add_edge(Edge(id=1, from_vertex=1, to_vertex=2, distance=100.0, base_time=2.0,
                    fuel_cost=5.0, difficulty=1, status=EdgeStatus.OPEN, is_shortcut=False, directed=False))
    g.add_edge(Edge(id=2, from_vertex=2, to_vertex=3, distance=100.0, base_time=2.0,
                    fuel_cost=5.0, difficulty=1, status=EdgeStatus.OPEN, is_shortcut=True, directed=False))
    g.add_edge(Edge(id=3, from_vertex=3, to_vertex=0, distance=100.0, base_time=2.0,
                    fuel_cost=5.0, difficulty=1, status=EdgeStatus.OPEN, is_shortcut=True, directed=False))
    # Dead-end leaf off vertex 0
    g.add_edge(Edge(id=4, from_vertex=0, to_vertex=4, distance=120.0, base_time=2.0,
                    fuel_cost=5.0, difficulty=1, status=EdgeStatus.OPEN, is_shortcut=False, directed=False))
    return g


# ---------------------------------------------------------------------
def test_reject_missing_checkpoint():
    g = _valid_base_graph()
    # Replace all checkpoints with intersections -> no checkpoints found
    for v in g.vertices.values():
        if v.type == VertexType.CHECKPOINT:
            v.type = VertexType.INTERSECTION
            v.checkpoint_order = None

    rep = validate_graph(g)
    assert rep.passed is False
    assert any("checkpoint" in e.lower() for e in rep.errors)


# ---------------------------------------------------------------------
def test_reject_insufficient_shortcuts():
    g = _valid_base_graph()
    for e in g.edges.values():
        e.is_shortcut = False

    rep = validate_graph(g)
    assert rep.passed is False
    assert any("shortcut" in e.lower() for e in rep.errors)


# ---------------------------------------------------------------------
def test_reject_disconnected_directed():
    g = _valid_base_graph()
    # Make 0 -> 1 one-way backward (1 -> 0) and cut alternative 0 <-> 3 so CP1 (1) isn't reachable
    g.edges[0].directed = True
    g.edges[0].from_vertex = 1
    g.edges[0].to_vertex = 0
    # Also make 3 -> 0 directed into 0 only, and 2 -> 3 directed away from 2
    g.edges[3].directed = True
    g.edges[2].directed = True
    # Rebuild adjacency maps safely via new Graph with same modified edges
    dg = Graph()
    for v in g.vertices.values():
        dg.add_vertex(v)
    for e in g.edges.values():
        dg.add_edge(e)

    rep = validate_graph(dg)
    assert rep.passed is False
    assert any("unreachable" in e.lower() for e in rep.errors)


# ---------------------------------------------------------------------
def test_reject_fuel_plan_infeasible():
    g = _valid_base_graph()
    # Exceed MAX_FUEL * 20 sanity threshold along mandatory leg 0 -> 1
    g.edges[0].fuel_cost = C.MAX_FUEL * 25.0

    rep = validate_graph(g, require_alternatives=False, require_fuel_plan=True)
    assert rep.passed is False
    assert any("fuel plan" in e.lower() for e in rep.errors)


# ---------------------------------------------------------------------
def test_accept_valid_circuit_1_2_3():
    paths = list_tracks(C.TRACKS_DIR)
    assert len(paths) == 3
    for path in paths:
        g, _cfg = load_track(path)
        rep = validate_graph(g)
        assert rep.passed is True, f"{path} failed validation: {rep.errors}"
