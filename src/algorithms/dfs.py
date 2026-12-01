"""
DFS — traversal, cycle detection, connected components, dead-end analysis,
and bounded simple alternative-path enumeration (Act 1, Section 5.1).

Complexity: O(V + E) time, O(V) auxiliary space for DFS, cycle detection,
components, and dead-end analysis.

Bounded simple alternative-path enumeration enforces explicit max_paths and
max_depth bounds to prevent exponential blowup on cyclic graphs.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Optional

from src.core.graph import Graph, VertexType
from src.game.route_cost import edge_cost, path_cost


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


@dataclass
class AlternativePathsResult:
    start: int
    goal: int
    paths: list[list[int]]
    costs: list[float]
    visited_states: int
    pruned_depth: int
    max_paths: int
    max_depth: int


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
    """Identify non-mandatory, non-Start/Finish vertices from which finish_id
    cannot be reached without reversing along an already-visited edge.

    Detects both:
      1. Vertices from which finish_id is unreachable over passable edges
         (directed sinks / trapped components).
      2. Degree-1 cul-de-sac leaves (and explicit DEAD_END cul-de-sacs) where
         entering forces immediate reversal along the sole passable connection.
    """
    if finish_id not in graph.vertices:
        return []

    # Build reverse passable adjacency to find vertices that can reach finish_id
    reverse_adj: dict[int, list[int]] = {vid: [] for vid in graph.vertices}
    for edge in graph.edges.values():
        if not edge.is_passable():
            continue
        reverse_adj[edge.to_vertex].append(edge.from_vertex)
        if not edge.directed:
            reverse_adj[edge.from_vertex].append(edge.to_vertex)

    can_reach_finish: set[int] = {finish_id}
    queue: deque[int] = deque([finish_id])
    while queue:
        u = queue.popleft()
        for prev in reverse_adj[u]:
            if prev not in can_reach_finish:
                can_reach_finish.add(prev)
                queue.append(prev)

    dead_ends: list[int] = []
    for v in graph.vertices.values():
        if v.id == finish_id:
            continue
        if v.type in (VertexType.CHECKPOINT, VertexType.START, VertexType.FINISH):
            continue

        distinct_passable_out = {nb for nb, _ in graph.neighbors(v.id)}
        distinct_passable_in = set(reverse_adj[v.id])
        all_connected = distinct_passable_out | distinct_passable_in
        has_any_incident = bool(graph.neighbors_all(v.id) or reverse_adj[v.id])

        # 1. Cannot reach finish at all (directed sink / disconnected trapped node)
        if v.id not in can_reach_finish and has_any_incident:
            dead_ends.append(v.id)
            continue

        # 2. Cul-de-sac (only 1 neighbor total in+out -> must reverse to exit)
        if has_any_incident and len(all_connected) <= 1:
            dead_ends.append(v.id)
            continue

        # 3. No outgoing passable exit distinct from a sole undirected link
        if has_any_incident and len(distinct_passable_out) == 0:
            dead_ends.append(v.id)
            continue

    return sorted(dead_ends)


def find_alternative_paths(
    graph: Graph,
    start: int,
    goal: int,
    main_path: Optional[list[int]] = None,
    max_paths: int = 5,
    max_depth: Optional[int] = None,
    preset: str = "balanced",
) -> AlternativePathsResult:
    """Bounded DFS enumerating simple start -> goal paths that differ from main_path.

    Excludes BLOCKED edges, enforces max_depth (default V) and max_paths bounds
    to avoid exponential blowup, and returns paths sorted by scalar cost then
    edge count.
    """
    if start not in graph.vertices:
        raise ValueError(f"DFS alternatives: unknown start vertex {start}")
    if goal not in graph.vertices:
        raise ValueError(f"DFS alternatives: unknown goal vertex {goal}")
    if max_paths <= 0:
        return AlternativePathsResult(
            start=start, goal=goal, paths=[], costs=[],
            visited_states=0, pruned_depth=0, max_paths=max_paths,
            max_depth=0 if max_depth is None else max_depth,
        )

    if max_depth is None:
        max_depth = graph.num_vertices() if hasattr(graph, "num_vertices") else len(graph.vertices)
    max_depth = max(0, int(max_depth))

    main_tuple = tuple(main_path) if main_path else None
    candidates: list[tuple[float, int, list[int]]] = []
    seen_paths: set[tuple[int, ...]] = set()
    visited_states = 0
    pruned_depth = 0
    # Bound candidate pool & search states to guarantee polynomial UI latency
    candidate_cap = max(max_paths * 4, 20)
    state_cap = 5000

    # Pre-sort neighbors deterministically by scalar edge cost
    sorted_adj: dict[int, list[int]] = {}
    for vid in graph.vertices:
        nbs = []
        seen_nb = set()
        for nb, eid in sorted(
            graph.neighbors(vid),
            key=lambda item: (edge_cost(graph.edges[item[1]], preset), item[0]),
        ):
            if nb not in seen_nb:
                seen_nb.add(nb)
                nbs.append(nb)
        sorted_adj[vid] = nbs

    path: list[int] = [start]
    in_path: set[int] = {start}

    def _dfs(u: int, depth: int) -> None:
        nonlocal visited_states, pruned_depth
        if len(candidates) >= candidate_cap or visited_states >= state_cap:
            return
        visited_states += 1

        if u == goal and depth > 0:
            pt = tuple(path)
            if main_tuple is None or pt != main_tuple:
                if pt not in seen_paths:
                    seen_paths.add(pt)
                    c = path_cost(path, graph, preset=preset)
                    candidates.append((c, len(path) - 1, list(path)))
            return

        if depth >= max_depth:
            pruned_depth += 1
            return

        for nb in sorted_adj.get(u, []):
            if nb in in_path:
                continue
            path.append(nb)
            in_path.add(nb)
            _dfs(nb, depth + 1)
            in_path.remove(nb)
            path.pop()
            if len(candidates) >= candidate_cap or visited_states >= state_cap:
                break

    if start == goal:
        # Look for simple non-trivial cycles returning to start/goal
        for nb in sorted_adj.get(start, []):
            path = [start, nb]
            in_path = {start, nb}
            # Allow closing back to goal once depth >= 2
            def _dfs_cycle(u: int, depth: int) -> None:
                nonlocal visited_states, pruned_depth
                if len(candidates) >= candidate_cap or visited_states >= state_cap:
                    return
                visited_states += 1
                if depth >= max_depth:
                    pruned_depth += 1
                    return
                for nxt in sorted_adj.get(u, []):
                    if nxt == goal and depth >= 2:
                        pt = tuple(path + [goal])
                        if main_tuple is None or pt != main_tuple:
                            if pt not in seen_paths:
                                seen_paths.add(pt)
                                full = list(pt)
                                candidates.append((path_cost(full, graph, preset=preset), len(full) - 1, full))
                    elif nxt not in in_path:
                        path.append(nxt)
                        in_path.add(nxt)
                        _dfs_cycle(nxt, depth + 1)
                        in_path.remove(nxt)
                        path.pop()
            _dfs_cycle(nb, 1)
    else:
        _dfs(start, 0)

    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    top = candidates[:max_paths]
    return AlternativePathsResult(
        start=start,
        goal=goal,
        paths=[p for _, _, p in top],
        costs=[c for c, _, _ in top],
        visited_states=visited_states,
        pruned_depth=pruned_depth,
        max_paths=max_paths,
        max_depth=max_depth,
    )
