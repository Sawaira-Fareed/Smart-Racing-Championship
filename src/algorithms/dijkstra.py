"""
Dijkstra — optimal path for non-negative edge costs (Act 2, Section 5.2).

Complexity: O((V + E) log V) with a binary heap.

The cost function is imported from route_cost.py — the SAME function the
UI uses to display cost to the player. Checkpoint-aware routing is handled
by dijkstra_multi_leg(), which runs one Dijkstra per leg in checkpoint order.

Counters (expanded_vertices, relaxed_edges, heap_operations) are exposed
for Experiment 2.
"""
import heapq
from dataclasses import dataclass, field
from typing import Optional

from src.core.graph import Graph, VertexType
from src.game.route_cost import edge_cost


@dataclass
class DijkstraResult:
    start: int
    target: int
    path: list[int]
    cost: float
    distances: dict[int, float]
    parent: dict[int, tuple[int | None, int | None]]
    expanded_vertices: int = 0
    relaxed_edges: int = 0
    heap_operations: int = 0
    trace: list[tuple[int, float]] = field(default_factory=list)


def dijkstra(graph: Graph, start: int, target: int,
             preset: str = "balanced",
             trace: bool | list | None = False,
             cost_fn=None) -> DijkstraResult:
    if start not in graph.vertices:
        raise ValueError(f"Dijkstra: unknown start {start}")
    if target not in graph.vertices:
        raise ValueError(f"Dijkstra: unknown target {target}")

    if callable(preset) and cost_fn is None:
        cost_fn, preset = preset, "balanced"

    record_list = isinstance(trace, list)
    record_bool = bool(trace) and not record_list

    distances: dict[int, float] = {v: float("inf") for v in graph.vertices}
    distances[start] = 0.0
    parent: dict[int, tuple[int | None, int | None]] = {start: (None, None)}
    settled: set[int] = set()
    expanded = 0
    relaxed = 0

    heap: list[tuple[float, int]] = [(0.0, start)]
    heap_ops = 1
    trace_list: list[tuple[int, float]] = [(start, 0.0)] if record_bool else []
    if record_list:
        trace.append(("init", {start: 0.0}, set()))

    while heap:
        cur_cost, cur = heapq.heappop(heap)
        heap_ops += 1
        if cur in settled:
            continue
        settled.add(cur)
        expanded += 1
        if record_bool:
            trace_list.append((cur, cur_cost))
        elif record_list:
            trace.append(("pop", cur, cur_cost, set(settled)))
        if cur == target:
            break
        for nb, eid in graph.neighbors(cur):
            if nb in settled:
                continue
            edge = graph.edges[eid]
            w = cost_fn(edge) if cost_fn is not None else edge_cost(edge, preset)
            new_cost = cur_cost + w
            if new_cost < distances[nb]:
                distances[nb] = new_cost
                parent[nb] = (cur, eid)
                heapq.heappush(heap, (new_cost, nb))
                heap_ops += 1
                relaxed += 1
                if record_list:
                    trace.append(("relax", cur, nb, new_cost))

    # reconstruct
    path: list[int] = []
    if target in settled:
        node: int | None = target
        while node is not None:
            path.append(node)
            node, _ = parent[node]
        path.reverse()

    final_cost = distances[target] if target in settled else float("inf")
    if record_list:
        trace.append(("done", list(path), final_cost))

    return DijkstraResult(
        start=start,
        target=target,
        path=path,
        cost=final_cost,
        distances=distances,
        parent=parent,
        expanded_vertices=expanded,
        relaxed_edges=relaxed,
        heap_operations=heap_ops,
        trace=trace_list,
    )


# ---------------------------------------------------------------
# Checkpoint-aware multi-leg routing
# ---------------------------------------------------------------
@dataclass
class MultiLegResult:
    full_path: list[int]
    total_cost: float
    legs: list[DijkstraResult]
    feasible: bool


def dijkstra_multi_leg(graph: Graph,
                       start: int,
                       waypoints: list[int],
                       preset: str = "balanced") -> MultiLegResult:
    """Route start -> waypoints[0] -> waypoints[1] -> ... -> last waypoint.

    The spec requires routing in CHECKPOINT ORDER. Callers pass the
    mandatory checkpoints in order (plus optionally the finish vertex at
    the end). Each leg uses Dijkstra independently on the current graph
    state, so blocked edges are respected per leg.
    """
    if not waypoints:
        return MultiLegResult(full_path=[start], total_cost=0.0,
                              legs=[], feasible=True)

    legs: list[DijkstraResult] = []
    full_path: list[int] = []
    total_cost = 0.0
    current = start

    for w in waypoints:
        leg = dijkstra(graph, current, w, preset=preset)
        if leg.cost == float("inf"):
            return MultiLegResult(full_path=full_path,
                                  total_cost=float("inf"),
                                  legs=legs,
                                  feasible=False)
        if full_path and leg.path:
            full_path.extend(leg.path[1:])
        else:
            full_path.extend(leg.path)
        total_cost += leg.cost
        legs.append(leg)
        current = w

    return MultiLegResult(full_path=full_path, total_cost=total_cost,
                          legs=legs, feasible=True)


def next_waypoint_for_racer(graph: Graph, next_checkpoint_index: int,
                            finish_vertex: int) -> tuple[Optional[int], int]:
    """Return (waypoint_id, new_index) for a racer at checkpoint progress index.

    If all mandatory checkpoints are visited, the waypoint becomes the
    finish vertex and index stays at len(checkpoints).
    """
    cps = graph.mandatory_checkpoints()
    if next_checkpoint_index < len(cps):
        return cps[next_checkpoint_index].id, next_checkpoint_index + 1
    return finish_vertex, next_checkpoint_index