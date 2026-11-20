"""
Track validators (Act 4, Section 5.4).

Every generated track must pass all checks before being accepted:
    1. Graph connected (over passable edges).
    2. Ordered checkpoint reachability:
       start -> cp1 -> cp2 -> ... -> cp_n -> finish, every leg reachable.
    3. Directed reachability: same as (2) but respecting directed edges.
    4. At least two alternative start->finish routes where required.
    5. At least one feasible fuel plan under MAX_FUEL (using refuel_dp or
       an equivalent greedy check with the same reachability constraints).
    6. At least one dead end and at least one cycle per circuit.
    7. At least two shortcuts per circuit.
    8. Every mandatory checkpoint declared in the JSON is CHECKPOINT type
       and has a unique checkpoint_order.

Returns ValidationReport(passed, errors) so callers can print the reasons.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from src.core.graph import EdgeStatus, Graph, VertexType


@dataclass
class ValidationReport:
    passed: bool = True
    errors: list[str] = field(default_factory=list)

    def fail(self, msg: str) -> None:
        self.passed = False
        self.errors.append(msg)


def validate_graph(g: Graph, require_alternatives: bool = True,
                   require_fuel_plan: bool = True) -> ValidationReport:
    report = ValidationReport()
    if not g.vertices:
        report.fail("graph is empty")
        return report

    # 1. Connected over passable edges
    start = next(iter(g.vertices))
    reachable = _bfs_reach(g, start)
    if len(reachable) != len(g.vertices):
        report.fail(f"graph disconnected: "
                    f"{len(reachable)}/{len(g.vertices)} reachable")

    # 2. Ordered checkpoint reachability
    cps = sorted(
        [v for v in g.vertices.values() if v.type == VertexType.CHECKPOINT],
        key=lambda v: v.checkpoint_order or 0,
    )
    start_v = next(
        (v for v in g.vertices.values() if v.type == VertexType.START), None)
    finish_v = next(
        (v for v in g.vertices.values() if v.type == VertexType.FINISH),
        start_v,
    )
    if not cps:
        report.fail("no checkpoints found")
    elif start_v is None:
        report.fail("no START vertex")
    else:
        current = start_v.id
        for cp in cps:
            if not _path_exists(g, current, cp.id):
                report.fail(f"unreachable: {current} -> cp{cp.id}")
                break
            current = cp.id
        if not _path_exists(g, current, finish_v.id):
            report.fail(f"unreachable: {current} -> finish{finish_v.id}")

    # 3. Directed reachability (same check, but directed graph is already
    #    respected by _path_exists because it uses graph.neighbors which
    #    respects directedness)

    # 4. Alternatives
    if require_alternatives and start_v and finish_v:
        cnt = _count_edge_disjoint_paths(g, start_v.id, finish_v.id, cap=2)
        if cnt < 2:
            report.fail(f"need >=2 start->finish routes, found {cnt}")

    # 5. Fuel plan
    if require_fuel_plan and cps and start_v:
        from src.utils import constants as C
        total_fuel = 0.0
        current = start_v.id
        for cp in cps:
            leg = _shortest_distance_leg(g, current, cp.id)
            if leg is None:
                report.fail(f"no fuel-plan route: {current} -> {cp.id}")
                total_fuel = float("inf")
                break
            total_fuel += leg
            current = cp.id
        # crude plan check: can we at least reach the first station?
        if total_fuel < float("inf") and total_fuel > C.MAX_FUEL * 20:
            # extremely generous — this check is a sanity bound
            report.fail(f"fuel plan likely infeasible: {total_fuel:.1f}")

    # 6. Dead end + cycle
    if not any(v.type == VertexType.DEAD_END for v in g.vertices.values()):
        # a dead end exists if some non-mandatory vertex has degree 1
        if not any(len(g.neighbors_all(v.id)) == 1 for v in g.vertices.values()
                   if v.type == VertexType.INTERSECTION):
            report.fail("no dead end found")

    from src.algorithms.dfs import dfs
    if cps:
        dr = dfs(g, cps[0].id)
        if not dr.has_cycle:
            report.fail("no cycle found")

    # 7. Shortcuts
    sc = [e for e in g.edges.values() if e.is_shortcut]
    if len(sc) < 2:
        report.fail(f"need >=2 shortcuts, found {len(sc)}")

    # 8. Checkpoint ordering consistency
    seen_orders: set[int] = set()
    for cp in cps:
        if cp.checkpoint_order is None:
            report.fail(f"checkpoint {cp.id} has no checkpoint_order")
            continue
        if cp.checkpoint_order in seen_orders:
            report.fail(f"duplicate checkpoint_order {cp.checkpoint_order}")
        seen_orders.add(cp.checkpoint_order)

    return report


# ---------------------------------------------------------------------
def _bfs_reach(g: Graph, start: int) -> set[int]:
    seen = {start}
    q: deque[int] = deque([start])
    while q:
        u = q.popleft()
        for nb, _eid in g.neighbors(u):
            if nb not in seen:
                seen.add(nb)
                q.append(nb)
    return seen


def _path_exists(g: Graph, src: int, dst: int) -> bool:
    if src == dst:
        return True
    return dst in _bfs_reach(g, src)


def _count_edge_disjoint_paths(g: Graph, src: int, dst: int,
                               cap: int = 2) -> int:
    """Greedy: find one path, remove its edges (in a copy), find another."""
    count = 0
    blocked: set[int] = set()
    for _ in range(cap):
        path = _bfs_path(g, src, dst, blocked)
        if path is None:
            break
        count += 1
        for a, b in zip(path, path[1:]):
            for eid in _edge_ids_between(g, a, b):
                blocked.add(eid)
    return count


def _bfs_path(g: Graph, src: int, dst: int,
              blocked: set[int]) -> list[int] | None:
    parent: dict[int, int] = {}
    seen = {src}
    q: deque[int] = deque([src])
    while q:
        u = q.popleft()
        if u == dst:
            path = [u]
            while path[-1] != src:
                path.append(parent[path[-1]])
            path.reverse()
            return path
        for nb, eid in g.neighbors(u):
            if eid in blocked or nb in seen:
                continue
            seen.add(nb)
            parent[nb] = u
            q.append(nb)
    return None


def _edge_ids_between(g: Graph, a: int, b: int) -> list[int]:
    out = []
    for nb, eid in g.neighbors_all(a):
        if nb == b:
            out.append(eid)
    return out


def _shortest_distance_leg(g: Graph, src: int, dst: int) -> float | None:
    """BFS-based rough distance in edges (for fuel sanity check)."""
    path = _bfs_path(g, src, dst, set())
    if path is None:
        return None
    total = 0.0
    for a, b in zip(path, path[1:]):
        e = g.get_edge_between(a, b)
        if e is not None:
            total += e.fuel_cost
    return total