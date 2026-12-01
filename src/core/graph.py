"""
Graph data model — the foundation of every algorithm.

Vertex types and Edge fields match the project spec (Section 3.1).
Adjacency list representation: O(V+E) memory.

Dynamic updates (block/unblock edges, activate/deactivate vertices)
happen in place — no graph rebuild required.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------
# Enums
# ---------------------------------------------------------------
class VertexType(Enum):
    START        = "start"
    FINISH       = "finish"
    CHECKPOINT   = "checkpoint"
    INTERSECTION = "intersection"
    FUEL_STATION = "fuel_station"
    NITRO_PICKUP = "nitro_pickup"
    DEAD_END     = "dead_end"


class EdgeStatus(Enum):
    OPEN       = "open"
    BLOCKED    = "blocked"
    RESTRICTED = "restricted"


# ---------------------------------------------------------------
# Records
# ---------------------------------------------------------------
@dataclass
class Vertex:
    id: int
    x: float
    y: float
    type: VertexType
    checkpoint_order: Optional[int] = None  # 1-based order for mandatory checkpoints
    active: bool = True                     # service vertices only


@dataclass
class Edge:
    id: int
    from_vertex: int
    to_vertex: int
    distance: float
    base_time: float
    fuel_cost: float
    difficulty: int                          # 1 (easy) .. 5 (hard)
    status: EdgeStatus = EdgeStatus.OPEN
    is_shortcut: bool = False
    directed: bool = False

    def is_passable(self) -> bool:
        return self.status != EdgeStatus.BLOCKED


# ---------------------------------------------------------------
# Graph
# ---------------------------------------------------------------
class Graph:
    """Adjacency list. O(V+E) memory, O(deg(v)) neighbour iteration."""

    def __init__(self):
        self.vertices: dict[int, Vertex] = {}
        self.edges:    dict[int, Edge]   = {}
        # adj[v_id] = list of (neighbour_id, edge_id)
        self.adj:      dict[int, list[tuple[int, int]]] = {}

    # ----- mutation -----
    def add_vertex(self, v: Vertex) -> None:
        self.vertices[v.id] = v
        self.adj.setdefault(v.id, [])

    def add_edge(self, e: Edge) -> None:
        if e.from_vertex not in self.vertices:
            raise ValueError(f"Edge {e.id}: unknown from_vertex {e.from_vertex}")
        if e.to_vertex not in self.vertices:
            raise ValueError(f"Edge {e.id}: unknown to_vertex {e.to_vertex}")
        self.edges[e.id] = e
        self.adj[e.from_vertex].append((e.to_vertex, e.id))
        if not e.directed:
            self.adj[e.to_vertex].append((e.from_vertex, e.id))

    # ----- queries -----
    def get_vertex(self, vid: int) -> Vertex:
        return self.vertices[vid]

    def get_edge(self, edge_id: int) -> Edge:
        return self.edges[edge_id]

    def get_edge_between(self, a: int, b: int) -> Optional[Edge]:
        """Return the first edge connecting a->b (respecting directedness)."""
        for nb, eid in self.adj.get(a, []):
            if nb == b:
                return self.edges[eid]
        return None

    def neighbors(self, vid: int) -> list[tuple[int, int]]:
        """Return (neighbour_id, edge_id) for passable edges only."""
        out = []
        for nb, eid in self.adj.get(vid, []):
            if self.edges[eid].is_passable():
                out.append((nb, eid))
        return out

    def neighbors_all(self, vid: int) -> list[tuple[int, int]]:
        """Return all (neighbour_id, edge_id) regardless of status."""
        return list(self.adj.get(vid, []))

    # ----- dynamic updates (no rebuild) -----
    def set_edge_status(self, edge_id: int, status: EdgeStatus) -> None:
        if edge_id not in self.edges:
            raise ValueError(f"Unknown edge {edge_id}")
        self.edges[edge_id].status = status

    def block_edge(self, edge_id: int) -> None:
        self.set_edge_status(edge_id, EdgeStatus.BLOCKED)

    def unblock_edge(self, edge_id: int) -> None:
        self.set_edge_status(edge_id, EdgeStatus.OPEN)

    def set_vertex_active(self, vid: int, active: bool) -> None:
        if vid not in self.vertices:
            raise ValueError(f"Unknown vertex {vid}")
        self.vertices[vid].active = active

    # ----- convenience -----
    def vertices_of_type(self, vtype: VertexType) -> list[Vertex]:
        return [v for v in self.vertices.values() if v.type == vtype]

    def mandatory_checkpoints(self) -> list[Vertex]:
        """Sorted by checkpoint_order (which must be 1-based, unique)."""
        cps = [v for v in self.vertices.values()
               if v.type == VertexType.CHECKPOINT and v.checkpoint_order is not None]
        cps.sort(key=lambda v: v.checkpoint_order)
        return cps

    def num_vertices(self) -> int:
        return len(self.vertices)

    def __repr__(self) -> str:
        return f"Graph(V={len(self.vertices)}, E={len(self.edges)})"