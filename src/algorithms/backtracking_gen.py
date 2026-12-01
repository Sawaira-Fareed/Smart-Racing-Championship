"""
Backtracking track generator (Act 4, Section 5.4).

Pipeline
--------
1. Place V vertices in the map rectangle with minimum separation (seeded).
2. Build connected candidate graph -> compute Prim's MST backbone (prim_mst()).
3. Add extra cycle/alternative edges + n_shortcuts shortcut edges
   (is_shortcut=True, lower base_time, higher difficulty), and orient 1-2
   non-bridge cycle edges as directed=True while preserving reachability.
4. Recursive backtracking (_backtrack_place_elements) with pruning:
       - Checkpoint spacing pruning (spacing_cp) & directed reachability
       - Fuel-station spacing pruning (spacing_fuel)
       - Obstacle spacing & Tarjan bridge-edge protection
       - Dead-end leaf preservation
5. Validate with src/utils/validators.py; record rejected candidates & reasons.

Deterministic given (seed, config).
"""
from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import dataclass, field

from src.algorithms.mst import prim_mst
from src.core.graph import (
    Edge, EdgeStatus, Graph, Vertex, VertexType,
)


MAX_ATTEMPTS = 40


@dataclass
class GenConfig:
    n_vertices: int = 20
    n_checkpoints: int = 10
    n_shortcuts: int = 2
    n_fuel: int = 2
    n_nitro: int = 2
    extra_edges: int = 8
    map_w: int = 1200
    map_h: int = 700
    min_edge_len: float = 60.0
    max_edge_len: float = 420.0
    max_degree: int = 4
    spacing_cp: float = 90.0
    spacing_fuel: float = 200.0
    seed: int = 0


@dataclass
class GenerationReport:
    attempts: int = 0
    succeeded: bool = False
    rejected_placements: list[tuple[str, int]] = field(default_factory=list)
    rejected_candidates: list[tuple[int, list[str]]] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)


LAST_GEN_REPORT = GenerationReport()


def generate_track_with_report(cfg: GenConfig) -> tuple[dict, GenerationReport]:
    """Run generate_track(cfg) and return (track_dict, GenerationReport)."""
    track = generate_track(cfg)
    return track, LAST_GEN_REPORT


# ---------------------------------------------------------------------
def generate_track(cfg: GenConfig) -> dict:
    """Return a JSON-serialisable track dict ready for track_loader."""
    global LAST_GEN_REPORT
    rng = random.Random(cfg.seed)
    report = GenerationReport()

    for attempt in range(1, MAX_ATTEMPTS + 1):
        report.attempts = attempt
        vertices = _place_vertices(cfg, rng)
        g = Graph()
        for v in vertices:
            g.add_vertex(v)

        _build_mst_backbone(g, cfg, rng)
        _add_extra_edges(g, cfg, rng)
        placed = _backtrack_place_elements(g, cfg, rng, report)
        if not placed:
            report.rejected_candidates.append((attempt, ["backtracking_placement_failed"]))
            report.rejected.append({
                "stage": "placement",
                "reason": "backtracking_placement_failed",
                "data": {"attempt": attempt},
            })
            continue

        from src.utils.validators import validate_graph
        vr = validate_graph(g)
        if vr.passed:
            report.succeeded = True
            LAST_GEN_REPORT = report
            return _serialise(g, cfg)
        report.rejected_candidates.append((attempt, list(vr.errors)))
        report.rejected.append({
            "stage": "validation",
            "reason": "; ".join(vr.errors),
            "data": {"attempt": attempt, "errors": list(vr.errors)},
        })

    LAST_GEN_REPORT = report
    raise RuntimeError(f"Backtracking failed after {MAX_ATTEMPTS} attempts")


# ---------------------------------------------------------------------
def _place_vertices(cfg: GenConfig, rng: random.Random) -> list[Vertex]:
    """Place vertices with spacing preference to reduce degenerate crowding."""
    out: list[Vertex] = []
    min_sep = min(cfg.spacing_cp * 0.95, 95.0) if cfg.n_vertices <= 28 else 45.0
    for i in range(cfg.n_vertices):
        best_pt = (rng.uniform(80, cfg.map_w - 80), rng.uniform(80, cfg.map_h - 80))
        best_min_d = -1.0
        for _ in range(35):
            x = rng.uniform(80, cfg.map_w - 80)
            y = rng.uniform(80, cfg.map_h - 80)
            if not out:
                best_pt = (x, y)
                break
            d_min = min(math.hypot(x - v.x, y - v.y) for v in out)
            if d_min >= min_sep:
                best_pt = (x, y)
                break
            if d_min > best_min_d:
                best_min_d = d_min
                best_pt = (x, y)
        out.append(Vertex(id=i, x=best_pt[0], y=best_pt[1],
                          type=VertexType.INTERSECTION))
    return out


def _make_edge(eid: int, a: Vertex, b: Vertex,
               is_shortcut: bool = False,
               directed: bool = False) -> Edge:
    d = max(1.0, math.hypot(a.x - b.x, a.y - b.y))
    dist = math.ceil(d)
    if is_shortcut:
        base_time = max(1.0, round((dist / 60.0) * 0.65, 2))
        diff = min(5, max(3, 1 + int(dist / 90)))
    else:
        base_time = max(1.0, round(dist / 55.0, 2))
        diff = min(4, max(1, 1 + int(dist / 120)))
    fuel = max(2.0, round(dist / 26.0, 1))
    return Edge(
        id=eid,
        from_vertex=a.id,
        to_vertex=b.id,
        distance=float(dist),
        base_time=base_time,
        fuel_cost=fuel,
        difficulty=diff,
        status=EdgeStatus.OPEN,
        is_shortcut=is_shortcut,
        directed=directed,
    )


def _build_mst_backbone(g: Graph, cfg: GenConfig, rng: random.Random) -> None:
    """Add candidate edges, compute Prim's MST, guarantee full connectivity."""
    cand = Graph()
    for v in g.vertices.values():
        cand.add_vertex(v)

    eid = 0
    vs = list(cand.vertices.values())
    for i in range(len(vs)):
        for j in range(i + 1, len(vs)):
            d = math.hypot(vs[i].x - vs[j].x, vs[i].y - vs[j].y)
            if cfg.min_edge_len <= d <= cfg.max_edge_len:
                cand.add_edge(_make_edge(eid, vs[i], vs[j]))
                eid += 1

    mst = prim_mst(cand, weight_fn=lambda e: e.distance)
    if not mst.is_spanning_tree:
        # Connect disconnected components with shortest inter-component edges
        comp_id: dict[int, int] = {}
        for cid, comp in enumerate(mst.components):
            for vid in comp:
                comp_id[vid] = cid
        for cid_a in range(len(mst.components)):
            for cid_b in range(cid_a + 1, len(mst.components)):
                best_pair = None
                best_d = float("inf")
                for va_id in mst.components[cid_a]:
                    va = cand.vertices[va_id]
                    for vb_id in mst.components[cid_b]:
                        vb = cand.vertices[vb_id]
                        d = math.hypot(va.x - vb.x, va.y - vb.y)
                        if d < best_d:
                            best_d = d
                            best_pair = (va, vb)
                if best_pair is not None:
                    cand.add_edge(_make_edge(eid, best_pair[0], best_pair[1]))
                    eid += 1
        mst = prim_mst(cand, weight_fn=lambda e: e.distance)

    for mst_eid in mst.edges:
        g.add_edge(cand.edges[mst_eid])


def _reserved_dead_end_id(g: Graph) -> int | None:
    """Pick one degree-1 leaf from the MST to keep as the circuit's dead end."""
    leaves = [v.id for v in g.vertices.values() if _degree(g, v.id) == 1]
    if not leaves:
        return None
    # Prefer the leaf with smallest id that leaves enough non-leaf vertices
    return leaves[-1]


def _add_extra_edges(g: Graph, cfg: GenConfig, rng: random.Random) -> None:
    """Add cycle edges, designated shortcuts, and optional one-way roads."""
    reserved_de = _reserved_dead_end_id(g)

    existing = {(e.from_vertex, e.to_vertex) for e in g.edges.values()}
    existing |= {(b, a) for a, b in existing}

    vs = [v for v in g.vertices.values() if v.id != reserved_de]
    candidates: list[tuple[float, int, int]] = []
    fallback_candidates: list[tuple[float, int, int]] = []

    for i in range(len(vs)):
        for j in range(i + 1, len(vs)):
            a, b = vs[i], vs[j]
            if (a.id, b.id) in existing:
                continue
            d = math.hypot(a.x - b.x, a.y - b.y)
            if cfg.min_edge_len <= d <= cfg.max_edge_len:
                candidates.append((d, a.id, b.id))
            else:
                fallback_candidates.append((d, a.id, b.id))

    rng.shuffle(candidates)
    fallback_candidates.sort(key=lambda item: item[0])

    # Target edge count = max(cfg.extra_edges, cfg.n_shortcuts)
    target_extra = max(cfg.extra_edges, cfg.n_shortcuts)
    added_edges: list[Edge] = []
    next_id = max(g.edges.keys(), default=-1) + 1

    for pool in (candidates, fallback_candidates):
        for _d, a_id, b_id in pool:
            if len(added_edges) >= target_extra:
                break
            if _degree(g, a_id) >= cfg.max_degree or _degree(g, b_id) >= cfg.max_degree:
                continue
            if (a_id, b_id) in existing:
                continue
            is_sc = len(added_edges) < cfg.n_shortcuts
            edge = _make_edge(next_id, g.vertices[a_id], g.vertices[b_id], is_shortcut=is_sc)
            g.add_edge(edge)
            added_edges.append(edge)
            existing.add((a_id, b_id))
            existing.add((b_id, a_id))
            next_id += 1

    # Guarantee at least cfg.n_shortcuts exist even on small/dense graphs
    sc_count = sum(1 for e in g.edges.values() if e.is_shortcut)
    if sc_count < cfg.n_shortcuts:
        bridges = _find_bridges(g)
        non_bridges = [
            e for e in g.edges.values()
            if not e.is_shortcut and e.id not in bridges
            and e.from_vertex != reserved_de and e.to_vertex != reserved_de
        ]
        for e in non_bridges:
            if sc_count >= cfg.n_shortcuts:
                break
            e.is_shortcut = True
            e.base_time = max(1.0, round(e.base_time * 0.65, 2))
            e.difficulty = min(5, max(3, e.difficulty + 1))
            sc_count += 1

    # Optionally orient 1 non-bridge cycle edge as directed=True while keeping connectivity
    bridges = _find_bridges(g)
    for e in added_edges:
        if e.id in bridges:
            continue
        if e.from_vertex == reserved_de or e.to_vertex == reserved_de:
            continue
        # Test setting directed=True by verifying all non-DE nodes stay strongly connected
        old_adj_to = list(g.adj[e.to_vertex])
        g.adj[e.to_vertex] = [(nb, eid) for nb, eid in g.adj[e.to_vertex] if eid != e.id]
        e.directed = True
        if _is_strongly_connected_excluding(g, reserved_de):
            break
        # Revert if it broke reachability
        e.directed = False
        g.adj[e.to_vertex] = old_adj_to


def _is_strongly_connected_excluding(g: Graph, exclude_vid: int | None) -> bool:
    nodes = [vid for vid in g.vertices if vid != exclude_vid]
    if not nodes:
        return True
    start = nodes[0]
    fwd = _bfs_reach(g, start)
    if any(v not in fwd for v in nodes):
        return False
    # Reverse reachability
    rev: dict[int, list[int]] = {v: [] for v in g.vertices}
    for e in g.edges.values():
        if e.is_passable():
            rev[e.to_vertex].append(e.from_vertex)
            if not e.directed:
                rev[e.from_vertex].append(e.to_vertex)
    seen = {start}
    q = deque([start])
    while q:
        u = q.popleft()
        for prev in rev[u]:
            if prev not in seen:
                seen.add(prev)
                q.append(prev)
    return all(v in seen for v in nodes)


# ---------------------------------------------------------------------
# Genuine Recursive Backtracking Placement + Pruning
# ---------------------------------------------------------------------
def _backtrack_place_elements(
    g: Graph,
    cfg: GenConfig,
    rng: random.Random,
    report: GenerationReport | None = None,
) -> bool:
    """Place dead-end, start, checkpoints, fuel, nitro, and obstacles using backtracking."""
    if report is None:
        report = GenerationReport()

    # Reset all vertex types before tagging
    for v in g.vertices.values():
        v.type = VertexType.INTERSECTION
        v.checkpoint_order = None
        v.active = True

    # 1. Tag 1 degree-1 dead end
    _tag_dead_ends(g, cfg)
    dead_ends = {v.id for v in g.vertices.values() if v.type == VertexType.DEAD_END}
    if not dead_ends:
        return False
    # Keep at most 1 explicit dead end if multiple leaves exist so enough vertices remain
    non_de = [v for v in g.vertices.values() if v.id not in dead_ends]
    if len(non_de) < cfg.n_checkpoints + 1:
        # Restore extra leaves if needed, keeping 1 dead end
        de_list = sorted(dead_ends)
        for extra_de in de_list[1:]:
            g.vertices[extra_de].type = VertexType.INTERSECTION
        dead_ends = {de_list[0]}

    # 2. Choose Start/Finish on a cycle (highest degree non-dead-end vertex)
    cycle_nodes = sorted(
        [v for v in g.vertices.values() if v.id not in dead_ends],
        key=lambda v: (-_degree(g, v.id), v.id),
    )
    if not cycle_nodes:
        return False
    start_v = cycle_nodes[0]
    start_v.type = VertexType.START

    # 3. Order remaining vertices angularly around map centroid for clean racing loop
    pool = [v for v in g.vertices.values() if v.id not in dead_ends and v.id != start_v.id]
    cx = sum(v.x for v in g.vertices.values()) / max(1, len(g.vertices))
    cy = sum(v.y for v in g.vertices.values()) / max(1, len(g.vertices))
    start_ang = math.atan2(start_v.y - cy, start_v.x - cx)
    pool.sort(key=lambda v: ((math.atan2(v.y - cy, v.x - cx) - start_ang) % (2 * math.pi), v.id))

    needed_services = cfg.n_fuel + cfg.n_nitro
    if len(pool) < cfg.n_checkpoints + min(needed_services, len(pool) - cfg.n_checkpoints):
        return False

    # Precompute reachability matrix for fast pruning inside backtracking
    reach_map = {vid: _bfs_reach(g, vid) for vid in g.vertices}

    # Recursive backtracking for mandatory checkpoints
    chosen_cps: list[Vertex] = []
    used_ids: set[int] = set()
    steps = [0]
    max_steps = 2500

    # Adaptive spacing fallback if graph is tight
    spacing_levels = [cfg.spacing_cp, cfg.spacing_cp * 0.65, 0.0]
    cp_success = False

    for eff_cp_spacing in spacing_levels:
        chosen_cps.clear()
        used_ids.clear()
        steps[0] = 0

        def _bt_cp(depth: int, prev_vid: int, min_pool_idx: int) -> bool:
            if steps[0] >= max_steps:
                return False
            steps[0] += 1

            if depth == cfg.n_checkpoints:
                # Loop closure check: last checkpoint must reach start/finish
                if start_v.id not in reach_map[prev_vid]:
                    report.rejected_placements.append(("loop_closure_unreachable", prev_vid))
                    pv = g.vertices[prev_vid]
                    report.rejected.append({
                        "stage": "checkpoints",
                        "reason": "loop_closure_unreachable",
                        "data": {"vertex_id": prev_vid, "x": pv.x, "y": pv.y},
                    })
                    return False
                return True

            rem_needed = cfg.n_checkpoints - depth
            # Try candidates roughly in loop order, prioritizing unused vertices
            for idx in range(len(pool)):
                cand = pool[(min_pool_idx + idx) % len(pool)]
                if cand.id in used_ids:
                    continue

                # Reserve enough vertices for remaining checkpoints + fuel/nitro
                if len(pool) - len(used_ids) - 1 < (rem_needed - 1) + min(needed_services, 2):
                    continue

                # Pruning 1: Directed reachability from previous checkpoint
                if cand.id not in reach_map[prev_vid]:
                    report.rejected_placements.append(("cp_unreachable", cand.id))
                    report.rejected.append({
                        "stage": "checkpoints",
                        "reason": "cp_unreachable",
                        "data": {"vertex_id": cand.id, "x": cand.x, "y": cand.y},
                    })
                    continue

                # Pruning 2: Checkpoint spacing constraint
                if eff_cp_spacing > 0 and any(
                    math.hypot(cand.x - p.x, cand.y - p.y) < eff_cp_spacing
                    for p in chosen_cps
                ):
                    report.rejected_placements.append(("cp_spacing", cand.id))
                    report.rejected.append({
                        "stage": "checkpoints",
                        "reason": "cp_spacing",
                        "data": {"vertex_id": cand.id, "x": cand.x, "y": cand.y},
                    })
                    continue

                chosen_cps.append(cand)
                used_ids.add(cand.id)
                if _bt_cp(depth + 1, cand.id, (min_pool_idx + idx + 1) % len(pool)):
                    return True
                used_ids.remove(cand.id)
                chosen_cps.pop()

            return False

        if _bt_cp(0, start_v.id, 0):
            cp_success = True
            break

    if not cp_success:
        return False

    for order_idx, cp in enumerate(chosen_cps, start=1):
        cp.type = VertexType.CHECKPOINT
        cp.checkpoint_order = order_idx

    # 4. Backtrack Fuel Stations & Nitro Pickups on free intersection vertices
    free = [v for v in g.vertices.values() if v.type == VertexType.INTERSECTION]
    rng.shuffle(free)

    fuel_placed: list[Vertex] = []
    for eff_fuel_sp in (cfg.spacing_fuel, cfg.spacing_fuel * 0.5, 0.0):
        fuel_placed.clear()
        fuel_used: set[int] = set()

        def _bt_fuel(idx_start: int) -> bool:
            if len(fuel_placed) == min(cfg.n_fuel, len(free)):
                return True
            for k in range(idx_start, len(free)):
                cand = free[k]
                if cand.id in fuel_used:
                    continue
                if eff_fuel_sp > 0 and any(
                    math.hypot(cand.x - f.x, cand.y - f.y) < eff_fuel_sp
                    for f in fuel_placed
                ):
                    report.rejected_placements.append(("fuel_spacing", cand.id))
                    report.rejected.append({
                        "stage": "fuel_stations",
                        "reason": "fuel_spacing",
                        "data": {"vertex_id": cand.id, "x": cand.x, "y": cand.y},
                    })
                    continue
                fuel_placed.append(cand)
                fuel_used.add(cand.id)
                if _bt_fuel(k + 1):
                    return True
                fuel_used.remove(cand.id)
                fuel_placed.pop()
            return False

        if _bt_fuel(0):
            break

    for fv in fuel_placed:
        fv.type = VertexType.FUEL_STATION

    rem_free = [v for v in free if v.type == VertexType.INTERSECTION]
    for nv in rem_free[:cfg.n_nitro]:
        nv.type = VertexType.NITRO_PICKUP

    # 5. Backtracking Obstacles (RESTRICTED) respecting Bridge Protection & Obstacle Spacing
    bridges = _find_bridges(g)
    restricted_vertices: set[int] = set()
    cp_ids = {cp.id for cp in chosen_cps}
    obstacles_placed = 0
    for e in g.edges.values():
        if obstacles_placed >= 1:
            break
        if e.id in bridges:
            report.rejected_placements.append(("bridge_protection", e.id))
            report.rejected.append({
                "stage": "obstacles",
                "reason": "bridge_protection",
                "data": {"edge_id": e.id},
            })
            continue
        if e.is_shortcut:
            continue
        if e.from_vertex in restricted_vertices or e.to_vertex in restricted_vertices:
            report.rejected_placements.append(("obstacle_spacing", e.id))
            report.rejected.append({
                "stage": "obstacles",
                "reason": "obstacle_spacing",
                "data": {"edge_id": e.id},
            })
            continue
        if e.from_vertex in cp_ids and e.to_vertex in cp_ids:
            # Avoid restricting main direct checkpoint-to-checkpoint edge if only 1 route
            continue
        e.status = EdgeStatus.RESTRICTED
        restricted_vertices.add(e.from_vertex)
        restricted_vertices.add(e.to_vertex)
        obstacles_placed += 1

    return True


# ---------------------------------------------------------------------
# Compatibility Helpers (used by src/ui/algorithm_lab.py)
# ---------------------------------------------------------------------
def _tag_checkpoints(g: Graph, cfg: GenConfig, rng: random.Random) -> None:
    """Tag mandatory checkpoints using recursive backtracking with spacing pruning."""
    _tag_dead_ends(g, cfg)
    _tag_start_finish(g, cfg)
    dead_ends = {v.id for v in g.vertices.values() if v.type == VertexType.DEAD_END}
    start_v = next((v for v in g.vertices.values() if v.type == VertexType.START), None)
    pool = [v for v in g.vertices.values() if v.id not in dead_ends and v is not start_v]
    rng.shuffle(pool)

    placed: list[Vertex] = []
    used: set[int] = set()

    def _bt(eff_sp: float) -> bool:
        if len(placed) >= cfg.n_checkpoints:
            return True
        for cand in pool:
            if cand.id in used:
                continue
            if eff_sp > 0 and any(math.hypot(cand.x - p.x, cand.y - p.y) < eff_sp for p in placed):
                continue
            placed.append(cand)
            used.add(cand.id)
            if _bt(eff_sp):
                return True
            used.remove(cand.id)
            placed.pop()
        return False

    for sp in (cfg.spacing_cp, cfg.spacing_cp * 0.5, 0.0):
        placed.clear()
        used.clear()
        if _bt(sp):
            break

    for i, cp in enumerate(placed, start=1):
        cp.type = VertexType.CHECKPOINT
        cp.checkpoint_order = i


def _tag_fuel_and_nitro(g: Graph, cfg: GenConfig, rng: random.Random) -> None:
    free = [v for v in g.vertices.values() if v.type == VertexType.INTERSECTION]
    rng.shuffle(free)
    fuel_placed: list[Vertex] = []
    for cand in free:
        if len(fuel_placed) >= cfg.n_fuel:
            break
        if all(math.hypot(cand.x - f.x, cand.y - f.y) >= cfg.spacing_fuel for f in fuel_placed):
            fuel_placed.append(cand)
    for cand in free:
        if len(fuel_placed) >= cfg.n_fuel:
            break
        if cand not in fuel_placed:
            fuel_placed.append(cand)
    for fv in fuel_placed:
        fv.type = VertexType.FUEL_STATION
    rem = [v for v in free if v.type == VertexType.INTERSECTION]
    for nv in rem[:cfg.n_nitro]:
        nv.type = VertexType.NITRO_PICKUP


def _tag_dead_ends(g: Graph, cfg: GenConfig) -> None:
    for v in g.vertices.values():
        if v.type == VertexType.INTERSECTION and _degree(g, v.id) == 1:
            v.type = VertexType.DEAD_END


def _tag_start_finish(g: Graph, cfg: GenConfig) -> None:
    """Start/finish = non-dead-end intersection adjacent to first checkpoint or highest degree."""
    if any(v.type == VertexType.START for v in g.vertices.values()):
        return
    cps = sorted(
        [v for v in g.vertices.values() if v.type == VertexType.CHECKPOINT],
        key=lambda v: v.checkpoint_order or 0,
    )
    if cps:
        for nb, _eid in g.neighbors(cps[0].id):
            v = g.vertices[nb]
            if v.type == VertexType.INTERSECTION:
                v.type = VertexType.START
                return
    for v in sorted(g.vertices.values(), key=lambda x: (-_degree(g, x.id), x.id)):
        if v.type == VertexType.INTERSECTION:
            v.type = VertexType.START
            return


# ---------------------------------------------------------------------
# Graph utilities & serialization
# ---------------------------------------------------------------------
def _degree(g: Graph, vid: int) -> int:
    return len(g.neighbors_all(vid))


def _bfs_reach(g: Graph, start: int) -> set[int]:
    seen = {start}
    q = deque([start])
    while q:
        u = q.popleft()
        for nb, _eid in g.neighbors(u):
            if nb not in seen:
                seen.add(nb)
                q.append(nb)
    return seen


def _find_bridges(g: Graph) -> set[int]:
    """Tarjan's O(V + E) bridge-finding algorithm on underlying undirected edges."""
    tin: dict[int, int] = {}
    low: dict[int, int] = {}
    bridges: set[int] = set()
    timer = [0]

    def dfs_b(u: int, parent_eid: int | None) -> None:
        tin[u] = low[u] = timer[0]
        timer[0] += 1
        for nb, eid in g.neighbors_all(u):
            if eid == parent_eid:
                continue
            if nb in tin:
                low[u] = min(low[u], tin[nb])
            else:
                dfs_b(nb, eid)
                low[u] = min(low[u], low[nb])
                if low[nb] > tin[u]:
                    bridges.add(eid)

    for vid in g.vertices:
        if vid not in tin:
            dfs_b(vid, None)
    return bridges


def _quick_validate(g: Graph, cfg: GenConfig) -> bool:
    from src.utils.validators import validate_graph
    r = validate_graph(g)
    return r.passed


def _serialise(g: Graph, cfg: GenConfig) -> dict:
    cps = sorted(
        [v for v in g.vertices.values() if v.type == VertexType.CHECKPOINT],
        key=lambda v: v.checkpoint_order or 0,
    )
    start_v = next(
        (v for v in g.vertices.values() if v.type == VertexType.START), None)
    return {
        "name": f"Generated Circuit (seed={cfg.seed})",
        "laps": 2,
        "start_vertex": start_v.id if start_v else 0,
        "finish_vertex": start_v.id if start_v else 0,
        "mandatory_checkpoints": [v.id for v in cps],
        "vertices": [
            {"id": v.id, "x": v.x, "y": v.y, "type": v.type.value,
             "checkpoint_order": v.checkpoint_order, "active": v.active}
            for v in g.vertices.values()
        ],
        "edges": [
            {"id": e.id, "from": e.from_vertex, "to": e.to_vertex,
             "distance": e.distance, "base_time": e.base_time,
             "fuel_cost": e.fuel_cost, "difficulty": e.difficulty,
             "status": e.status.value, "is_shortcut": e.is_shortcut,
             "directed": e.directed}
            for e in g.edges.values()
        ],
        "events": [],
    }
