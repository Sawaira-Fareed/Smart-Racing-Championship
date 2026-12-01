"""
Route cost + normalization (Section 3.3).

    cost(e) = w_d*D + w_t*T + w_f*F + w_r*R + w_o*O

D, T, F, R, O are normalized to [0, 1] using documented reference values
from constants.py, then combined with non-negative preset weights.

The cost displayed to the player MUST be the same cost optimized by
Dijkstra/A* — the UI calls this exact function.

For A* admissibility, we expose min_cost_per_distance(), the smallest
possible cost per unit distance across any edge, computed from the
normalized reference values. The heuristic multiplies straight-line
distance by this ratio.
"""
from __future__ import annotations

from src.core.graph import Edge, EdgeStatus
from src.utils import constants as C


# ---------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------
def _norm_distance(d: float) -> float:
    return max(0.0, d) / C.REF_DISTANCE


def _norm_time(t: float) -> float:
    return max(0.0, t) / C.REF_TIME


def _norm_fuel(f: float) -> float:
    return max(0.0, f) / C.REF_FUEL


def _norm_difficulty(difficulty: int) -> float:
    # difficulty 1..5 -> 0..1
    return max(0.0, min(1.0, (difficulty - 1) / 4.0))


def _norm_obstacle(status: EdgeStatus) -> float:
    # restricted edges pay a small penalty; open pay 0; blocked never traversed
    return 1.0 if status == EdgeStatus.RESTRICTED else 0.0


# Additional engine presets that must not alter frozen constants.COST_PRESETS
_EXTRA_PRESETS = {
    "shortest_distance": {"w_d": 1.0, "w_t": 0.0, "w_f": 0.0, "w_r": 0.0, "w_o": 0.0},
}


def _weights_for(preset: str) -> dict[str, float]:
    if preset in C.COST_PRESETS:
        return C.COST_PRESETS[preset]
    if preset in _EXTRA_PRESETS:
        return _EXTRA_PRESETS[preset]
    return C.COST_PRESETS["balanced"]


# ---------------------------------------------------------------
# Effective attributes (accounts for temporary effects)
# Temporary effects are attached by event_scheduler on the Edge
# via .difficulty_delta / .speed_multiplier attributes that we read
# defensively here (getattr with defaults). This keeps route_cost
# decoupled from the event module.
# ---------------------------------------------------------------
def effective_difficulty(edge: Edge) -> float:
    delta = getattr(edge, "difficulty_delta", 0.0)
    return min(5.0, max(1.0, edge.difficulty + delta))


def effective_speed_multiplier(edge: Edge) -> float:
    return max(0.1, getattr(edge, "speed_multiplier", 1.0))


# ---------------------------------------------------------------
# Public API
# ---------------------------------------------------------------
def edge_cost(edge: Edge, preset: str = "balanced") -> float:
    """Non-negative scalar cost used by Dijkstra/A*. Clamped to >= 0."""
    weights = _weights_for(preset)

    D = _norm_distance(edge.distance)
    T = _norm_time(edge.base_time / effective_speed_multiplier(edge))
    F = _norm_fuel(edge.fuel_cost)
    R = _norm_difficulty(int(round(effective_difficulty(edge))))
    O = _norm_obstacle(edge.status)

    cost = (weights["w_d"] * D
            + weights["w_t"] * T
            + weights["w_f"] * F
            + weights["w_r"] * R
            + weights["w_o"] * O)
    return max(0.0, cost)


def path_cost(path_vertex_ids: list[int],
              graph,
              preset: str = "balanced") -> float:
    """Sum edge_cost along a vertex path. Returns inf if any edge missing."""
    if len(path_vertex_ids) < 2:
        return 0.0
    total = 0.0
    for a, b in zip(path_vertex_ids, path_vertex_ids[1:]):
        edge = graph.get_edge_between(a, b)
        if edge is None:
            return float("inf")
        total += edge_cost(edge, preset)
    return total


# ---------------------------------------------------------------
# Admissible A* heuristic support
# ---------------------------------------------------------------
def min_cost_per_distance(preset: str = "balanced") -> float:
    """Lower bound on edge_cost / edge.distance for any edge.

    Each normalized term is non-negative; the smallest possible cost for
    a given physical distance occurs when time=fuel=difficulty=obstacle
    are all zero. In that case
        cost = w_d * (distance / REF_DISTANCE)
    so cost/distance = w_d / REF_DISTANCE.

    This is a valid lower bound for any edge, which makes
    h(u) = min_cost_per_distance * euclidean(u, goal)
    admissible (assuming edge.distance >= straight-line distance,
    as required by the spec).
    """
    weights = _weights_for(preset)
    return weights["w_d"] / C.REF_DISTANCE