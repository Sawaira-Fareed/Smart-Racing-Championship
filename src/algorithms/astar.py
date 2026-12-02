"""
A* — heuristic-guided optimal path search (Act 2, Section 5.2).

Heuristic: h(u) = min_cost_per_distance(preset) * euclidean(u, goal)

Why this is admissible:
  The minimum possible cost of any single edge is achieved when only the
  distance term contributes (time=fuel=difficulty=obstacle = 0):
      cost_min(e) = w_d * (distance(e) / REF_DISTANCE)
  Because the spec guarantees edge.distance >= straight-line distance
  between its endpoints, multiplying straight-line distance by
  min_cost_per_distance never overestimates the remaining cost.
  A straight-line chain of edges therefore lower-bounds any real path.

Consistency: with straight-line distance and a scalar lower-bound ratio,
the triangle inequality gives
    h(u) <= cost(u,v) + h(v)
so we can use standard graph-search A* WITHOUT reopening closed vertices.

Counters (expanded_vertices, relaxed_edges, heap_operations) are exposed
for Experiment 2. A* may expand fewer, equal, or more vertices than
Dijkstra depending on the graph and heuristic — the experiment records this.
"""
import heapq
import math
from dataclasses import dataclass, field

from src.core.graph import Graph
from src.game.route_cost import edge_cost, min_cost_per_distance


@dataclass
class AStarResult:
    start: int
    target: int
    path: list[int]
    cost: float
    parent: dict[int, tuple[int | None, int | None]]
    g_score: dict[int, float]
    expanded_vertices: int = 0
    relaxed_edges: int = 0
    heap_operations: int = 0
    trace: list[tuple[int, float]] = field(default_factory=list)


def _euclidean(graph: Graph, a: int, b: int) -> float:
    va, vb = graph.vertices[a], graph.vertices[b]
    return math.hypot(va.x - vb.x, va.y - vb.y)


def make_heuristic(graph: Graph, target: int, preset: str):
    ratio = min_cost_per_distance(preset)
    def h(u: int) -> float:
        return ratio * _euclidean(graph, u, target)
    return h


def astar(graph: Graph, start: int, target: int,
          preset: str = "balanced",
          trace: bool | list | None = False,
          cost_fn=None,
          heuristic_fn=None) -> AStarResult:
    if start not in graph.vertices:
        raise ValueError(f"A*: unknown start {start}")
    if target not in graph.vertices:
        raise ValueError(f"A*: unknown target {target}")

    if callable(preset) and cost_fn is None:
        cost_fn, preset = preset, "balanced"

    record_list = isinstance(trace, list)
    record_bool = bool(trace) and not record_list

    h = heuristic_fn if heuristic_fn is not None else make_heuristic(graph, target, preset)

    g_score: dict[int, float] = {v: float("inf") for v in graph.vertices}
    g_score[start] = 0.0
    parent: dict[int, tuple[int | None, int | None]] = {start: (None, None)}
    closed: set[int] = set()
    expanded = 0
    relaxed = 0

    open_heap: list[tuple[float, int]] = [(h(start), start)]   # (f, vertex)
    heap_ops = 1
    trace_list: list[tuple[int, float]] = [(start, h(start))] if record_bool else []
    if record_list:
        trace.append(("init", {start: 0.0}, set()))

    while open_heap:
        _f, cur = heapq.heappop(open_heap)
        heap_ops += 1
        if cur in closed:
            continue
        closed.add(cur)
        expanded += 1
        if record_bool:
            trace_list.append((cur, _f))
        elif record_list:
            trace.append(("pop", cur, g_score[cur], h(cur), _f, set(closed)))

        if cur == target:
            break

        for nb, eid in graph.neighbors(cur):
            if nb in closed:
                continue
            edge = graph.edges[eid]
            w = cost_fn(edge) if cost_fn is not None else edge_cost(edge, preset)
            tentative_g = g_score[cur] + w
            if tentative_g < g_score[nb]:
                g_score[nb] = tentative_g
                parent[nb] = (cur, eid)
                f = tentative_g + h(nb)
                heapq.heappush(open_heap, (f, nb))
                heap_ops += 1
                relaxed += 1
                if record_list:
                    trace.append(("relax", cur, nb, tentative_g, f))

    path: list[int] = []
    if target in closed:
        node: int | None = target
        while node is not None:
            path.append(node)
            node, _ = parent[node]
        path.reverse()

    final_cost = g_score[target] if target in closed else float("inf")
    if record_list:
        trace.append(("done", list(path), final_cost))

    return AStarResult(
        start=start,
        target=target,
        path=path,
        cost=final_cost,
        parent=parent,
        g_score=g_score,
        expanded_vertices=expanded,
        relaxed_edges=relaxed,
        heap_operations=heap_ops,
        trace=trace_list,
    )


# ---------------------------------------------------------------
# Checkpoint-aware multi-leg A* (mirrors dijkstra_multi_leg)
# ---------------------------------------------------------------
@dataclass
class MultiLegAStarResult:
    full_path: list[int]
    total_cost: float
    legs: list[AStarResult]
    feasible: bool


def astar_multi_leg(graph: Graph, start: int, waypoints: list[int],
                    preset: str = "balanced") -> MultiLegAStarResult:
    if not waypoints:
        return MultiLegAStarResult(full_path=[start], total_cost=0.0,
                                   legs=[], feasible=True)
    legs: list[AStarResult] = []
    full_path: list[int] = []
    total_cost = 0.0
    current = start
    for w in waypoints:
        leg = astar(graph, current, w, preset=preset)
        if leg.cost == float("inf"):
            return MultiLegAStarResult(full_path=full_path,
                                       total_cost=float("inf"),
                                       legs=legs, feasible=False)
        if full_path and leg.path:
            full_path.extend(leg.path[1:])
        else:
            full_path.extend(leg.path)
        total_cost += leg.cost
        legs.append(leg)
        current = w
    return MultiLegAStarResult(full_path=full_path, total_cost=total_cost,
                               legs=legs, feasible=True)