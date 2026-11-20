"""
Minimum Spanning Tree — Prim's algorithm with binary heap (Act 4, Section 5.4).

Complexity: O(E log V) with a binary heap.

Only used for undirected candidate graphs. If the candidate graph is
disconnected, this returns a Minimum Spanning FOREST (one tree per
component). The report documents this.

Signature:
    prim_mst(graph, vertex_filter=None) -> MSTResult

For one-way roads, callers construct an undirected view before invoking
(this is documented in the track-generation pipeline).
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from src.core.graph import Graph


@dataclass
class MSTResult:
    edges: list[int] = field(default_factory=list)   # edge ids in the tree
    total_weight: float = 0.0
    components: list[list[int]] = field(default_factory=list)
    is_spanning_tree: bool = False                   # True iff one component


def prim_mst(graph: Graph,
             weight_fn=None) -> MSTResult:
    """Prim's MST over undirected edges.

    For directed edges, only the from->to direction is considered; if you
    need symmetric behaviour, add the reverse edge to the graph first.
    """
    if weight_fn is None:
        weight_fn = lambda e: e.distance

    n = len(graph.vertices)
    if n == 0:
        return MSTResult()

    in_tree: set[int] = set()
    edges_used: list[int] = []
    total = 0.0
    components: list[list[int]] = []

    # Prim from every remaining vertex; each call yields one component
    remaining = set(graph.vertices.keys())
    while remaining:
        start = next(iter(remaining))
        heap: list[tuple[float, int, int]] = []  # (weight, edge_id, to_vertex)
        in_tree.add(start)
        remaining.discard(start)
        comp = [start]
        for nb, eid in graph.neighbors_all(start):
            edge = graph.edges[eid]
            w = weight_fn(edge)
            heapq.heappush(heap, (w, eid, nb))

        while heap:
            w, eid, to_v = heapq.heappop(heap)
            if to_v in in_tree:
                continue
            in_tree.add(to_v)
            remaining.discard(to_v)
            comp.append(to_v)
            edges_used.append(eid)
            total += w
            for nb, neid in graph.neighbors_all(to_v):
                if nb not in in_tree:
                    nedge = graph.edges[neid]
                    heapq.heappush(heap, (weight_fn(nedge), neid, nb))

        components.append(sorted(comp))

    return MSTResult(
        edges=edges_used,
        total_weight=total,
        components=components,
        is_spanning_tree=(len(components) == 1),
    )