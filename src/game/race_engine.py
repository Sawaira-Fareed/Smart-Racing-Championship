"""
Race engine — tick loop, fuel, nitro, laps, checkpoint progression, DNF.

The engine owns:
    - a list of Racer objects
    - a Graph (possibly mutated by EventScheduler)
    - an EventScheduler
    - a checkpoint-aware route per racer (recomputed after events)
    - elapsed race time

Race rules implemented (Section 4.2 / 4.3):
    * Cars start at start_vertex with full fuel and 0 nitro.
    * Multiple laps; a lap only counts after all mandatory checkpoints
      visited in order, then crossing the finish (start_vertex).
    * Checkpoints must be visited in order — the routing helper ensures
      each racer's next waypoint is the next mandatory checkpoint.
    * Fuel per edge = fuelCost * (1.0 + 0.1*(difficulty-1)).
    * Nitro: 1.5x speed for 4s, 2x fuel penalty, +1 charge from pickups.
    * A car without enough fuel for the next edge must stop. If no fuel
      station reachable, DNF.
    * Finish order by total_time; ties -> lower racer_id.

Design note:
    This engine is deliberately framework-agnostic: no pygame imports.
    The Racing Screen renders whatever the engine exposes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from src.algorithms.dijkstra import dijkstra_multi_leg
from src.core.graph import EdgeStatus, Graph, VertexType
from src.core.racer import (
    Racer, RaceResult, STRATEGY_HUMAN,
)
from src.game.event_scheduler import EventScheduler
from src.game.route_cost import edge_cost
from src.utils import constants as C


@dataclass
class EngineEvent:
    """UI-facing log line for the racing screen."""
    t: float
    message: str


@dataclass
class EngineResult:
    finished_order: list[int]        # racer ids in finish order
    results: dict[int, RaceResult]   # racer_id -> result
    elapsed: float
    dnf_ids: list[int]


class RaceEngine:
    def __init__(self, graph: Graph, config: dict, racers: list[Racer],
                 preset: str = "balanced"):
        self.graph = graph
        self.config = config
        self.racers = racers
        self.preset = preset
        self.laps_total: int = int(config.get("laps", C.DEFAULT_LAPS))
        self.start_vertex: int = int(config.get("start_vertex", 0))
        self.finish_vertex: int = int(config.get("finish_vertex", 0))
        self.mandatory_checkpoints: list[int] = list(
            config.get("mandatory_checkpoints", []))

        self.scheduler = EventScheduler(graph, config.get("events", []))
        self.elapsed = 0.0
        self.log: list[EngineEvent] = []
        self.finished_order: list[int] = []
        self.dnf_ids: list[int] = []

        # Per-racer route cache: {racer_id: (path, cost)}
        self._route_cache: dict[int, tuple[list[int], float]] = {}

        # Per-racer nitro activation until time
        self._nitro_until: dict[int, float] = {}

        for r in racers:
            r.reset_for_race(self.start_vertex, C.MAX_FUEL)
            r.position_x = graph.vertices[self.start_vertex].x
            r.position_y = graph.vertices[self.start_vertex].y

        self._log("Race started.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def tick(self, dt: float) -> None:
        if self.is_over():
            return
        self.elapsed += dt

        # 1. Fire scheduled events (may mutate the graph).
        fired = self.scheduler.tick(self.elapsed)
        for ev in fired:
            self._log(f"Event fired: {ev.type.value} on target {ev.target_id}")
        if fired:
            self._invalidate_routes()

        # 2. Advance each racer.
        for racer in self.racers:
            if racer.finished or racer.dnf:
                continue
            self._advance_racer(racer, dt)

        # 3. Check race end (all racers finished / DNF, or time limit).
        if (len(self.finished_order) + len(self.dnf_ids) >= len(self.racers)
                or (C.RACE_TIME_LIMIT and self.elapsed >= C.RACE_TIME_LIMIT)):
            self._finalize()

    def is_over(self) -> bool:
        return (len(self.finished_order) + len(self.dnf_ids) >= len(self.racers))

    def build_result(self) -> EngineResult:
        results: dict[int, RaceResult] = {}
        points_by_pos = C.POINTS_TABLE
        for i, rid in enumerate(self.finished_order, start=1):
            pts = points_by_pos.get(i, 0)
            racer = self._racer_by_id(rid)
            results[rid] = RaceResult(
                race_id=0, racer_id=rid,
                finish_position=i,
                finish_time=racer.total_time,
                fastest_lap=racer.total_time,  # single lap granularity for now
                points_awarded=pts,
            )
        # DNF racers get position = len(finished_order) + idx, 0 points
        base = len(self.finished_order) + 1
        for j, rid in enumerate(self.dnf_ids):
            racer = self._racer_by_id(rid)
            results[rid] = RaceResult(
                race_id=0, racer_id=rid,
                finish_position=base + j,
                finish_time=float("inf"),
                fastest_lap=float("inf"),
                points_awarded=0,
            )
        return EngineResult(
            finished_order=list(self.finished_order),
            results=results,
            elapsed=self.elapsed,
            dnf_ids=list(self.dnf_ids),
        )

    # ------------------------------------------------------------------
    # Per-racer advance
    # ------------------------------------------------------------------
    def _advance_racer(self, racer: Racer, dt: float) -> None:
        if racer.current_vertex == self.start_vertex and \
                racer.next_checkpoint == 0 and \
                racer.lap == 0 and racer.edge_progress == 0.0:
            # at start, kick off the first move
            self._ensure_route(racer)

        route, _ = self._route_cache.get(racer.id, ([], float("inf")))
        if len(route) < 2:
            self._log(f"{racer.name}: no route -> DNF")
            racer.dnf = True
            self.dnf_ids.append(racer.id)
            return

        from_v = route[0]
        to_v = route[1]
        edge = self.graph.get_edge_between(from_v, to_v)
        if edge is None or not edge.is_passable():
            # edge got blocked mid-flight? recalc.
            self._invalidate_racer(racer)
            self._ensure_route(racer)
            return

        # ----- fuel check -----
        mult = C.fuel_difficulty_multiplier(edge.difficulty)
        fuel_needed = edge.fuel_cost * mult
        if racer.nitro_active_until > self.elapsed:
            fuel_needed *= C.NITRO_FUEL_PENALTY

        if racer.fuel < fuel_needed:
            # Try to refuel: is there a reachable fuel station?
            if self._try_refuel(racer):
                return
            if self._try_pickup_service(racer):
                return
            self._log(f"{racer.name}: out of fuel -> DNF")
            racer.dnf = True
            self.dnf_ids.append(racer.id)
            return

        # ----- move along the edge -----
        base_time = edge.base_time
        speed_mult = 1.0
        if racer.nitro_active_until > self.elapsed:
            speed_mult = C.NITRO_SPEED_MULTIPLIER
        else:
            speed_mult = getattr(edge, "speed_multiplier", 1.0)
        travel_time = base_time / speed_mult
        progress_delta = dt / max(travel_time, 1e-6)

        racer.edge_progress += progress_delta
        racer.current_edge_id = edge.id

        # interpolate position for rendering
        va = self.graph.vertices[from_v]
        vb = self.graph.vertices[to_v]
        t = min(1.0, racer.edge_progress)
        racer.position_x = va.x + (vb.x - va.x) * t
        racer.position_y = va.y + (vb.y - va.y) * t

        if racer.edge_progress < 1.0:
            return

        # ----- arrived at to_v -----
        racer.fuel -= fuel_needed
        racer.fuel = max(0.0, racer.fuel)
        racer.edge_progress = 0.0
        racer.current_vertex = to_v
        racer.total_time = self.elapsed

        # pickup services at arrival
        self._maybe_collect_nitro(racer, to_v)

        # checkpoint progression
        if (racer.next_checkpoint < len(self.mandatory_checkpoints)
                and self.mandatory_checkpoints[racer.next_checkpoint] == to_v):
            racer.next_checkpoint += 1
            self._log(f"{racer.name}: checkpoint "
                      f"{racer.next_checkpoint}/{len(self.mandatory_checkpoints)}")

        # lap completion
        if (racer.next_checkpoint == len(self.mandatory_checkpoints)
                and to_v == self.finish_vertex):
            racer.lap += 1
            racer.next_checkpoint = 0
            self._log(f"{racer.name}: lap {racer.lap}/{self.laps_total}")
            if racer.lap >= self.laps_total:
                racer.finished = True
                self.finished_order.append(racer.id)
                self._log(f"{racer.name}: FINISHED at t={self.elapsed:.1f}s")
                return

        self._invalidate_racer(racer)
        self._ensure_route(racer)

    # ------------------------------------------------------------------
    # Routing
    # ------------------------------------------------------------------
    def _ensure_route(self, racer: Racer) -> None:
        if racer.id in self._route_cache:
            return
        waypoints = self._waypoints_for(racer)
        result = dijkstra_multi_leg(self.graph, racer.current_vertex,
                                    waypoints, preset=self.preset)
        if not result.feasible or len(result.full_path) < 2:
            self._route_cache[racer.id] = ([], float("inf"))
            return
        # shorten: full_path[0] is current_vertex; if equal to current, skip
        path = result.full_path
        if path and path[0] == racer.current_vertex and len(path) > 1:
            path = path  # keep as-is; _advance uses path[0..1]
        self._route_cache[racer.id] = (path, result.total_cost)

    def _waypoints_for(self, racer: Racer) -> list[int]:
        remaining = self.mandatory_checkpoints[racer.next_checkpoint:]
        if not remaining:
            return [self.finish_vertex]
        return list(remaining) + [self.finish_vertex]

    def _invalidate_routes(self) -> None:
        self._route_cache.clear()

    def _invalidate_racer(self, racer: Racer) -> None:
        self._route_cache.pop(racer.id, None)

    # ------------------------------------------------------------------
    # Services
    # ------------------------------------------------------------------
    def _maybe_collect_nitro(self, racer: Racer, vid: int) -> None:
        v = self.graph.vertices[vid]
        if v.type == VertexType.NITRO_PICKUP and v.active:
            if racer.nitro_charges < C.MAX_NITRO:
                racer.nitro_charges += 1
                v.active = False
                self._log(f"{racer.name}: +1 nitro ({racer.nitro_charges})")

    def _try_refuel(self, racer: Racer) -> bool:
        # If racer is currently AT a fuel station, buy.
        v = self.graph.vertices[racer.current_vertex]
        if v.type == VertexType.FUEL_STATION and v.active:
            needed = C.MAX_FUEL - racer.fuel
            if needed <= 0:
                return False
            purchase = min(needed, C.FUEL_STATION_MAX_PURCHASE)
            racer.fuel += purchase
            # charge stop time
            self.elapsed += C.FUEL_STATION_STOP_TIME
            racer.total_time = self.elapsed
            self._log(f"{racer.name}: refuelled +{purchase:.1f} "
                      f"(stop {C.FUEL_STATION_STOP_TIME}s)")
            return True
        return False

    def _try_pickup_service(self, racer: Racer) -> bool:
        # Placeholder: try to reroute to nearest reachable fuel station.
        # For now, refuse (no active station routing yet).
        return False

    # ------------------------------------------------------------------
    # Nitro activation (public — UI button or AI can call)
    # ------------------------------------------------------------------
    def activate_nitro(self, racer_id: int) -> bool:
        racer = self._racer_by_id(racer_id)
        if racer.nitro_charges <= 0 or racer.nitro_active_until > self.elapsed:
            return False
        racer.nitro_charges -= 1
        racer.nitro_active_until = self.elapsed + C.NITRO_DURATION
        self._log(f"{racer.name}: NITRO!")
        return True

    # ------------------------------------------------------------------
    # Finalization + helpers
    # ------------------------------------------------------------------
    def _finalize(self) -> None:
        # Sort remaining non-finished racers by progress
        pending = [r for r in self.racers
                   if not r.finished and not r.dnf]
        pending.sort(key=lambda r: (r.lap, r.next_checkpoint, -r.total_time))
        for r in pending:
            self.dnf_ids.append(r.id)
            r.dnf = True
        self._log("Race over.")

    def _racer_by_id(self, rid: int) -> Racer:
        for r in self.racers:
            if r.id == rid:
                return r
        raise KeyError(rid)

    def _log(self, msg: str) -> None:
        self.log.append(EngineEvent(t=self.elapsed, message=msg))
        if len(self.log) > 400:
            self.log = self.log[-400:]