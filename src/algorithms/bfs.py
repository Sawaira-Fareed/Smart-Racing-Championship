"""
BFS — reachability and minimum-edge-count path (Act 1, Section 5.1).

Complexity: O(V + E) time, O(V) auxiliary space.
BFS minimizes the NUMBER OF EDGES, not distance/time/weighted cost.
Blocked edges are excluded via graph.neighbors().

The Algorithm Lab calls this exact function with trace=True; gameplay
calls it with trace=False. Same implementation, different output.
"""
from collections import deque
from dataclasses import dataclass, field

from src.core.graph import Graph


@dataclass
class BFSResult:
    start: int
    target: int | None
    visited: set                       # set[int]
    parent: dict                       # {vid: (parent_vid, edge_id)}
    path: list[int]                    # vertex ids from start to target
    edge_count: int                    # len(path) - 1 (0 if no path)
    visited_count: int
    examined_edges: int
    reachable: bool
    # trace for Algorithm Lab: ordered list of (vid, depth)
    trace: list[tuple[int, int]] = field(default_factory=list)


def bfs(graph: Graph, start: int, target: int | None = None,
        trace: bool | list | None = False) -> BFSResult:
    if start not in graph.vertices:
        raise ValueError(f"BFS: unknown start vertex {start}")
    if target is not None and target not in graph.vertices:
        raise ValueError(f"BFS: unknown target vertex {target}")

    record_list = isinstance(trace, list)
    record_bool = bool(trace) and not record_list

    visited: set[int] = {start}
    depth: dict[int, int] = {start: 0}
    parent: dict[int, tuple[int | None, int | None]] = {start: (None, None)}
    queue: deque[int] = deque([start])
    examined_edges = 0
    trace_list: list[tuple[int, int]] = [(start, 0)] if record_bool else []
    if record_list:
        trace.append(("init", {start: 0}, set()))

    while queue:
        current = queue.popleft()
        if record_list:
            trace.append(("pop", current, depth[current], set(visited), list(queue)))
        if target is not None and current == target:
            break
        for nb, eid in graph.neighbors(current):
            examined_edges += 1
            if nb not in visited:
                visited.add(nb)
                depth[nb] = depth[current] + 1
                parent[nb] = (current, eid)
                queue.append(nb)
                if record_bool:
                    trace_list.append((nb, depth[nb]))
                elif record_list:
                    trace.append(("relax", current, nb, depth[nb]))

    # reconstruct path if target given and reached
    path: list[int] = []
    reachable = False
    if target is not None and target in visited:
        reachable = True
        node: int | None = target
        while node is not None:
            path.append(node)
            node, _ = parent[node]
        path.reverse()

    edge_count = max(0, len(path) - 1) if path else 0
    if record_list:
        final_dist = (
            depth[target]
            if (target is not None and reachable)
            else (max(depth.values(), default=0) if target is None else float("inf"))
        )
        trace.append(("done", list(path), final_dist))

    return BFSResult(
        start=start,
        target=target,
        visited=visited,
        parent=parent,
        path=path,
        edge_count=edge_count,
        visited_count=len(visited),
        examined_edges=examined_edges,
        reachable=reachable,
        trace=trace_list,
    )


def bfs_reachable(graph: Graph, start: int) -> set[int]:
    """Convenience: return all vertices reachable from start (passable edges)."""
    return bfs(graph, start).visited