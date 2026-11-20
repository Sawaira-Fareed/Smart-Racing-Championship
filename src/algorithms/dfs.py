"""
DFS — traversal, cycle detection, connected components, dead-end analysis
(Act 1, Section 5.1).

Complexity: O(V + E) time, O(V) auxiliary space (recursive) or O(V) explicit stack.

Definition of dead end (from the spec):
    A non-mandatory vertex from which the finish cannot be reached
    without reversing. This module reports dead ends given a finish vertex.

DFS enumerating ALL simple paths is exponential in the worst case; we do
NOT enumerate simple paths here. Alternative-route enumeration lives in
dijkstra (via cost comparison), not in DFS.
"""
from dataclasses import dataclass, field

from src.core.graph import Graph, VertexType


@dataclass
class DFSResult:
    start: int
    order: list[int]                 # discovery order (preorder)
    parent: dict[int, int | None]
    discovery_time: dict[int, int]
    finish_time: dict[int, int]
    components: list[list[int]]      # one list per DFS tree from start
    back_edges: list[tuple[int, int, int]]  # (from, to, edge_id) that close a cycle
    has_cycle: bool
    trace: list[int] = field(default_factory=list)


def dfs(graph: Graph, start: int, trace: bool = False) -> DFSResult:
    if start not in graph.vertices:
        raise ValueError(f"DFS: unknown start vertex {start}")

    parent: dict[int, int | None] = {start: None}
    discovery: dict[int, int] = {}
    finish: dict[int, int] = {}
    order: list[int] = []
    back_edges: list[tuple[int, int, int]] = []
    timer = [0]

    def visit(u: int, path_stack: set[int]) -> None:
        discovery[u] = timer[0]; timer[0] += 1
        order.append(u)
        if trace:
            pass  # trace list mirrors order when trace=True
        path_stack.add(u)
        for nb, eid in graph.neighbors(u):
            if nb not in discovery:
                parent[nb] = u
                visit(nb, path_stack)
            elif nb in path_stack:
                # back edge -> cycle (undirected graph: ignore the edge we came in on)
                if parent.get(u) != nb:
                    back_edges.append((u, nb, eid))
        path_stack.discard(u)
        finish[u] = timer[0]; timer[0] += 1

    visit(start, set())

    # components: all reachable vertices (one connected component from start)
    components = [list(order)]

    return DFSResult(
        start=start,
        order=order,
        parent=parent,
        discovery_time=discovery,
        finish_time=finish,
        components=components,
        back_edges=back_edges,
        has_cycle=len(back_edges) > 0,
        trace=order if trace else [],
    )


def all_components(graph: Graph) -> list[list[int]]:
    """Return connected components over the entire graph (passable edges)."""
    seen: set[int] = set()
    comps: list[list[int]] = []
    for vid in graph.vertices:
        if vid in seen:
            continue
        result = dfs(graph, vid)
        comp = [v for v in result.order if v not in seen]
        seen.update(comp)
        if comp:
            comps.append(comp)
    return comps


def find_dead_ends(graph: Graph, finish_id: int) -> list[int]:
    """Non-mandatory vertices from which finish is unreachable
    without reversing along the edge just travelled.

    Implementation: reverse BFS from finish over passable edges.
    A vertex is a dead end if it has at least one outgoing passable edge
    but is NOT in the reverse-reachable set (and is not a mandatory
    checkpoint / start / finish).
    """
    from collections import deque

    # Build reverse adjacency: for each passable edge u->v, record v->u
    reverse_adj: dict[int, list[int]] = {vid: [] for vid in graph.vertices}
    for edge in graph.edges.values():
        if not edge.is_passable():
            continue
        reverse_adj[edge.to_vertex].append(edge.from_vertex)
        if not edge.directed:
            reverse_adj[edge.from_vertex].append(edge.to_vertex)

    # BFS from finish over the reverse graph
    reverse_reachable: set[int] = {finish_id}
    queue: deque[int] = deque([finish_id])
    while queue:
        u = queue.popleft()
        for prev in reverse_adj[u]:
            if prev not in reverse_reachable:
                reverse_reachable.add(prev)
                queue.append(prev)

    dead_ends: list[int] = []
    for v in graph.vertices.values():
        if v.id == finish_id:
            continue
        if v.type in (VertexType.CHECKPOINT, VertexType.START, VertexType.FINISH):
            continue
        if v.id not in reverse_reachable and graph.neighbors(v.id):
            dead_ends.append(v.id)
    return dead_ends