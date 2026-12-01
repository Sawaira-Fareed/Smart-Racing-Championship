"""
Three deterministic AI opponents (Section 4.4).

Strategy 1 — FIXED_MAIN
    Precomputes and follows a fixed main checkpoint-ordered route ("balanced").
    If an edge on its fixed route becomes BLOCKED, computes a deterministic
    detour around the blockage to rejoin the fixed route (or waits if none).
    Refuels at the first eligible active station when fuel < 25%.

Strategy 2 — SHORTCUT_PREFER
    Actively prefers open, legal shortcuts (is_shortcut=True) along each leg;
    falls back to the main ("speed") route whenever a shortcut is BLOCKED;
    refuels when fuel < 25%.

Strategy 3 — SHORTEST_DISTANCE
    Dynamically computes minimum total distance route ("shortest_distance":
    w_d=1.0, others 0.0), recomputing immediately when blocked; refuels at the
    nearest reachable active station when fuel < 25%.

All three share deterministic nitro and refuel rules.
"""
from __future__ import annotations

from typing import Optional

from src.algorithms.dijkstra import dijkstra, dijkstra_multi_leg
from src.core.graph import Graph, VertexType
from src.core.racer import (
    Racer, STRATEGY_FIXED_MAIN, STRATEGY_SHORTCUT_PREFER,
    STRATEGY_SHORTEST_DISTANCE, STRATEGY_HUMAN,
)
from src.utils import constants as C


# Preset each strategy uses for route planning.
STRATEGY_PRESET = {
    STRATEGY_FIXED_MAIN:        "balanced",
    STRATEGY_SHORTCUT_PREFER:   "speed",
    STRATEGY_SHORTEST_DISTANCE: "shortest_distance",
}


def preset_for(racer: Racer) -> str:
    return STRATEGY_PRESET.get(racer.strategy_type, "balanced")


# ---------------------------------------------------------------------
# Nitro policy
# ---------------------------------------------------------------------
def should_fire_nitro(racer: Racer, engine, edge_is_shortcut: bool) -> bool:
    if racer.nitro_charges <= 0:
        return False
    if racer.nitro_active_until > engine.elapsed:
        return False
    if racer.fuel < 0.4 * C.MAX_FUEL:
        return False
    return edge_is_shortcut or racer.lap == engine.laps_total - 1


def maybe_fire_nitro(racer: Racer, engine) -> None:
    if not should_fire_nitro(racer, engine, _on_shortcut(racer, engine)):
        return
    engine.activate_nitro(racer.id)


def _on_shortcut(racer: Racer, engine) -> bool:
    eid = racer.current_edge_id
    if eid < 0:
        return False
    edge = engine.graph.edges.get(eid)
    return bool(edge and edge.is_shortcut)


# ---------------------------------------------------------------------
# Refuel policy
# ---------------------------------------------------------------------
def should_refuel(racer: Racer, engine, station_vertex_id: int) -> bool:
    if racer.fuel >= C.AI_REFUEL_THRESHOLD * C.MAX_FUEL:
        return False
    v = engine.graph.vertices.get(station_vertex_id)
    if v is None:
        return False
    return v.type == VertexType.FUEL_STATION and v.active


# ---------------------------------------------------------------------
# Preset used for route planning
# ---------------------------------------------------------------------
def engine_preset_for(racer: Racer) -> str:
    return STRATEGY_PRESET.get(racer.strategy_type, "balanced")


# ---------------------------------------------------------------------
# Strategy-specific deterministic route planners
# ---------------------------------------------------------------------
def compute_fixed_main_route(graph: Graph, start_vertex: int,
                             waypoints: list[int]) -> list[int]:
    """Precompute the fixed main 1-lap route using balanced preset."""
    res = dijkstra_multi_leg(graph, start_vertex, waypoints, preset="balanced")
    return list(res.full_path) if res.feasible else []


def plan_route_for_racer(
    racer: Racer,
    graph: Graph,
    waypoints: list[int],
    default_preset: str = "balanced",
    fixed_main_route: Optional[list[int]] = None,
    avoid_vertex: Optional[int] = None,
) -> tuple[list[int], float]:
    """Return (path, estimated_cost) using the racer's exact strategy."""
    if not waypoints:
        return [racer.current_vertex], 0.0

    strat = racer.strategy_type

    if strat == STRATEGY_FIXED_MAIN and fixed_main_route:
        route = _follow_fixed_or_detour(
            graph, racer.current_vertex, waypoints, fixed_main_route
        )
        if route is not None:
            return route, 0.0

    if strat == STRATEGY_SHORTCUT_PREFER:
        return _plan_shortcut_prefer(
            graph, racer.current_vertex, waypoints, avoid_vertex=avoid_vertex
        )

    preset = default_preset if strat == STRATEGY_HUMAN else engine_preset_for(racer)
    res = dijkstra_multi_leg(graph, racer.current_vertex, waypoints, preset=preset)
    if not res.feasible or len(res.full_path) < 2:
        return [], float("inf")
    return res.full_path, res.total_cost


def _follow_fixed_or_detour(
    graph: Graph,
    current_v: int,
    waypoints: list[int],
    fixed_main_route: list[int],
) -> Optional[list[int]]:
    """Follow fixed_main_route segment unless an edge is blocked, then detour."""
    # Find suffix of fixed_main_route matching current_v and remaining waypoints
    target_cp = waypoints[0]
    if current_v not in fixed_main_route or target_cp not in fixed_main_route:
        return None

    # Locate earliest index of current_v whose suffix reaches waypoints in order
    start_idx = fixed_main_route.index(current_v)
    suffix = fixed_main_route[start_idx:]
    if not _contains_in_order(suffix, waypoints):
        return None

    # Check if the immediate suffix edge is open; if blocked, detour around it
    # to the earliest subsequent vertex on suffix that is reachable.
    if len(suffix) < 2:
        return None

    out_path = [suffix[0]]
    i = 0
    while i < len(suffix) - 1:
        u = suffix[i]
        v = suffix[i + 1]
        edge = graph.get_edge_between(u, v)
        if edge is not None and edge.is_passable():
            out_path.append(v)
            i += 1
        else:
            # Detour deterministically to the earliest reachable rejoin vertex
            rejoined = False
            for j in range(i + 1, len(suffix)):
                cand_rejoin = suffix[j]
                detour = dijkstra(graph, u, cand_rejoin, preset="balanced")
                if detour.cost < float("inf") and len(detour.path) >= 2:
                    out_path.extend(detour.path[1:])
                    i = j
                    rejoined = True
                    break
            if not rejoined:
                return [], float("inf") if False else None
    return out_path if len(out_path) >= 2 else None


def _contains_in_order(seq: list[int], targets: list[int]) -> bool:
    it = iter(seq)
    return all(t in it for t in targets)


def _plan_shortcut_prefer(
    graph: Graph,
    start: int,
    waypoints: list[int],
    avoid_vertex: Optional[int] = None,
) -> tuple[list[int], float]:
    """Leg-by-leg speed routing that actively takes open incident shortcuts."""
    full_path: list[int] = []
    total_cost = 0.0
    cur = start

    for leg_idx, w in enumerate(waypoints):
        if cur == w:
            if not full_path:
                full_path.append(cur)
            continue

        chosen_leg: Optional[list[int]] = None
        chosen_cost = float("inf")

        # Check open, legal shortcut edges directly accessible from cur
        sc_candidates = []
        for nb, eid in graph.neighbors(cur):
            if leg_idx == 0 and avoid_vertex is not None and nb == avoid_vertex:
                continue
            edge = graph.edges[eid]
            if edge.is_shortcut and edge.is_passable():
                sc_candidates.append((nb, edge))
        # Deterministic ordering by edge id
        sc_candidates.sort(key=lambda item: item[1].id)

        for nb, sc_edge in sc_candidates:
            if nb == w:
                chosen_leg = [cur, nb]
                chosen_cost = sc_edge.base_time
                break
            tail = dijkstra(graph, nb, w, preset="speed")
            if tail.cost < float("inf") and tail.path and cur not in tail.path:
                chosen_leg = [cur] + tail.path
                chosen_cost = tail.cost
                break

        if chosen_leg is None:
            main_leg = dijkstra(graph, cur, w, preset="speed")
            if main_leg.cost == float("inf") or not main_leg.path:
                return [], float("inf")
            chosen_leg = main_leg.path
            chosen_cost = main_leg.cost

        if full_path and chosen_leg:
            full_path.extend(chosen_leg[1:])
        else:
            full_path.extend(chosen_leg)
        total_cost += chosen_cost
        cur = w

    if len(full_path) < 2:
        return [], float("inf")
    return full_path, total_cost


# ---------------------------------------------------------------------
# Per-frame AI update
# ---------------------------------------------------------------------
def update_ai(racer: Racer, engine) -> None:
    if racer.finished or racer.dnf:
        return
    if racer.strategy_type == STRATEGY_HUMAN:
        return
    maybe_fire_nitro(racer, engine)


# ---------------------------------------------------------------------
# Factories
# ---------------------------------------------------------------------
def create_ai_racers() -> list[Racer]:
    """Three deterministic opponents."""
    return [
        Racer(id=1, name="Apex (Main Route)", is_human=False,
              strategy_type=STRATEGY_FIXED_MAIN, current_vertex=0),
        Racer(id=2, name="Blaze (Shortcut)",  is_human=False,
              strategy_type=STRATEGY_SHORTCUT_PREFER, current_vertex=0),
        Racer(id=3, name="Cinder (Shortest)", is_human=False,
              strategy_type=STRATEGY_SHORTEST_DISTANCE, current_vertex=0),
    ]


def create_human_racer(racer_id: int = 0) -> Racer:
    return Racer(id=racer_id, name="You", is_human=True,
                 strategy_type=STRATEGY_HUMAN, current_vertex=0)
