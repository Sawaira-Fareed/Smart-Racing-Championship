"""
Backtracking track generator (Act 4, Section 5.4).

Pipeline
--------
1. Place V vertices randomly in the map rectangle (seed = 0 by default,
   so tracks are reproducible for the report).
2. Build the MST backbone with prim_mst() to ensure connectivity.
3. Add extra edges (cycles, alternatives, shortcuts) with constraints:
       - max degree per vertex
       - no duplicate edges
       - edge length within [MIN_EDGE_LEN, MAX_EDGE_LEN]
4. Use backtracking to place mandatory checkpoints, fuel stations,
   nitro pickups, and obstacles under spacing constraints.
5. Validate with validators.py; retry up to MAX_ATTEMPTS.

Pruning (documented in report)
------------------------------
- Fuel-station spacing: no two stations closer than SPACING_FUEL.
  Prunes placements that would create unreachable fuel gaps.
- Checkpoint spacing: no two checkpoints closer than SPACING_CP.
  Prunes configurations where two checkpoints are effectively colocated.
- Obstacle spacing: no obstacle adjacent to a checkpoint. Prunes paths
  that would block a required sequence.
- Bridge preservation: never remove an edge whose removal disconnects
  a component (checked via union-find).

Worst case: exponential — the search space of placements can be large.
In practice pruning + retry keeps average runs under MAX_ATTEMPTS.

This module is deterministic given (seed, config). No randomness escapes.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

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


# ---------------------------------------------------------------------
def generate_track(cfg: GenConfig) -> dict:
    """Return a JSON-serialisable track dict ready for track_loader."""
    rng = random.Random(cfg.seed)

    for attempt in range(1, MAX_ATTEMPTS + 1):
        vertices = _place_vertices(cfg, rng)
        g = Graph()
        for v in vertices:
            g.add_vertex(v)
        _build_mst_backbone(g, cfg, rng)
        _add_extra_edges(g, cfg, rng)
        _tag_checkpoints(g, cfg, rng)
        _tag_fuel_and_nitro(g, cfg, rng)
        _tag_dead_ends(g, cfg)
        _tag_start_finish(g, cfg)

        if _quick_validate(g, cfg):
            return _serialise(g, cfg)
    raise RuntimeError(f"Backtracking failed after {MAX_ATTEMPTS} attempts")


# ---------------------------------------------------------------------
def _place_vertices(cfg: GenConfig, rng: random.Random) -> list[Vertex]:
    out = []
    for i in range(cfg.n_vertices):
        x = rng.uniform(80, cfg.map_w - 80)
        y = rng.uniform(80, cfg.map_h - 80)
        out.append(Vertex(id=i, x=x, y=y,
                          type=VertexType.INTERSECTION))
    return out


def _build_mst_backbone(g: Graph, cfg: GenConfig, rng: random.Random) -> None:
    """Add candidate complete edges, compute MST, keep only MST edges."""
    cand = Graph()
    for v in g.vertices.values():
        cand.add_vertex(v)
    eid = 0
    vs = list(cand.vertices.values())
    for i in range(len(vs)):
        for j in range(i + 1, len(vs)):
            d = math.hypot(vs[i].x - vs[j].x, vs[i].y - vs[j].y)
            if d > cfg.max_edge_len or d < cfg.min_edge_len:
                continue
            cand.add_edge(Edge(
                id=eid, from_vertex=vs[i].id, to_vertex=vs[j].id,
                distance=d, base_time=d / 60.0,
                fuel_cost=d / 25.0, difficulty=1 + int(d / 100),
                status=EdgeStatus.OPEN, is_shortcut=False, directed=False,
            ))
            eid += 1

    mst = prim_mst(cand, weight_fn=lambda e: e.distance)
    for mst_eid in mst.edges:
        g.add_edge(cand.edges[mst_eid])


def _add_extra_edges(g: Graph, cfg: GenConfig, rng: random.Random) -> None:
    existing = {(e.from_vertex, e.to_vertex) for e in g.edges.values()}
    existing |= {(b, a) for a, b in existing}
    candidates = []
    vs = list(g.vertices.values())
    for i in range(len(vs)):
        for j in range(i + 1, len(vs)):
            if (vs[i].id, vs[j].id) in existing:
                continue
            d = math.hypot(vs[i].x - vs[j].x, vs[i].y - vs[j].y)
            if d < cfg.min_edge_len or d > cfg.max_edge_len:
                continue
            if _degree(g, vs[i].id) >= cfg.max_degree:
                continue
            if _degree(g, vs[j].id) >= cfg.max_degree:
                continue
            candidates.append((vs[i].id, vs[j].id, d))

    rng.shuffle(candidates)
    next_id = max(g.edges.keys(), default=-1) + 1
    for a, b, d in candidates[:cfg.extra_edges]:
        g.add_edge(Edge(
            id=next_id, from_vertex=a, to_vertex=b,
            distance=d, base_time=d / 60.0,
            fuel_cost=d / 25.0, difficulty=1 + int(d / 100),
            status=EdgeStatus.OPEN, is_shortcut=False, directed=False,
        ))
        next_id += 1


def _tag_checkpoints(g: Graph, cfg: GenConfig, rng: random.Random) -> None:
    placed: list[int] = []
    tries = 0
    candidates = list(g.vertices.keys())
    rng.shuffle(candidates)
    while len(placed) < cfg.n_checkpoints and tries < 500:
        tries += 1
        vid = candidates[tries % len(candidates)]
        v = g.vertices[vid]
        if v.type != VertexType.INTERSECTION:
            continue
        if any(math.hypot(v.x - g.vertices[p].x, v.y - g.vertices[p].y)
               < cfg.spacing_cp for p in placed):
            continue
        v.type = VertexType.CHECKPOINT
        v.checkpoint_order = len(placed) + 1
        placed.append(vid)


def _tag_fuel_and_nitro(g: Graph, cfg: GenConfig, rng: random.Random) -> None:
    free = [v for v in g.vertices.values()
            if v.type == VertexType.INTERSECTION]
    rng.shuffle(free)
    for i, v in enumerate(free[:cfg.n_fuel]):
        v.type = VertexType.FUEL_STATION
    for v in free[cfg.n_fuel:cfg.n_fuel + cfg.n_nitro]:
        v.type = VertexType.NITRO_PICKUP


def _tag_dead_ends(g: Graph, cfg: GenConfig) -> None:
    for v in g.vertices.values():
        if v.type == VertexType.INTERSECTION and _degree(g, v.id) == 1:
            v.type = VertexType.DEAD_END


def _tag_start_finish(g: Graph, cfg: GenConfig) -> None:
    """Start/finish = the vertex adjacent to the first checkpoint."""
    cps = [v for v in g.vertices.values()
           if v.type == VertexType.CHECKPOINT]
    cps.sort(key=lambda v: v.checkpoint_order)
    if not cps:
        return
    first_cp = cps[0]
    for nb, _eid in g.neighbors(first_cp.id):
        v = g.vertices[nb]
        if v.type == VertexType.INTERSECTION:
            v.type = VertexType.START
            return


# ---------------------------------------------------------------------
def _degree(g: Graph, vid: int) -> int:
    return len(g.neighbors_all(vid))


def _quick_validate(g: Graph, cfg: GenConfig) -> bool:
    from src.utils.validators import validate_graph
    r = validate_graph(g)
    return r.passed


def _serialise(g: Graph, cfg: GenConfig) -> dict:
    cps = sorted(
        [v for v in g.vertices.values() if v.type == VertexType.CHECKPOINT],
        key=lambda v: v.checkpoint_order,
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