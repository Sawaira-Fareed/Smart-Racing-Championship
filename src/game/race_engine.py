"""
Race engine — tick loop, fuel, nitro, laps, checkpoint progression, DNF.

The engine owns:
    - a list of Racer objects
    - a Graph (possibly mutated by EventScheduler)
    - an EventScheduler
    - a checkpoint-aware route per racer (recomputed cleanly after events)
    - elapsed race time

Race rules implemented (Section 4.2 / 4.3):
    * Cars start at start_vertex with full fuel and 0 nitro.
    * Multiple laps; a lap only counts after all mandatory checkpoints
      visited in exact order, then crossing the finish (finish_vertex).
    * Fuel per edge = fuelCost * (1.0 + 0.1 * (effective_difficulty - 1)).
    * Nitro: 1.5x speed for 4s, 2x fuel penalty on nitro-active traversal,
      +1 charge from active pickups (with deterministic respawn cooldown).
    * Refuelling stop (2.0s) pauses ONLY the refuelling racer without mutating
      the global race clock self.elapsed.
    * Proactive low-fuel rerouting routes to the nearest reachable active fuel
      station when fuel < 25% or insufficient to reach a station after the next
      edge. Only marks DNF if out of fuel with no reachable active station or
      when the race time limit expires.
    * Temporary road closures put disconnected racers into WAITING recovery state
      until a scheduled reopening/clearing event restores connectivity.
    * Simultaneous finishes sorted deterministically by (total_time, racer.id).
    * Time-limit rankings sorted by (-lap, -next_checkpoint, total_time, racer.id).
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Optional

from src.algorithms.dijkstra import dijkstra, dijkstra_multi_leg
from src.core.graph import Graph, VertexType
from src.core.racer import (
    Racer, RaceResult, STRATEGY_FIXED_MAIN, STRATEGY_HUMAN,
)
from src.game.ai_opponents import (
    compute_fixed_main_route, engine_preset_for, plan_route_for_racer,
    should_refuel,
)
from src.game.event_scheduler import EventScheduler
from src.game.route_cost import effective_difficulty, effective_speed_multiplier
from src.utils import constants as C


NITRO_RESPAWN_COOLDOWN = 15.0  # deterministic seconds until pickup respawns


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
        # Active mid-edge traversal: {racer_id: (from_v, to_v, edge_id)}
        self._active_edge: dict[int, tuple[int, int, int]] = {}
        # Per-racer refuel pit-stop wait remaining (seconds)
        self._pit_wait_remaining: dict[int, float] = {}
        # Active fuel station detour target
        self._refuel_target: dict[int, int] = {}
        # Racers temporarily blocked without reachable path
        self._waiting_racers: set[int] = set()
        # Per-racer lap timing
        self._lap_start_time: dict[int, float] = {r.id: 0.0 for r in racers}
        self._fastest_lap: dict[int, float] = {r.id: float("inf") for r in racers}
        # Last visited vertex (prevents U-turn bounce across shortcuts on replan)
        self._prev_vertex: dict[int, Optional[int]] = {r.id: None for r in racers}
        # Precomputed fixed main route for Opponent 1 (STRATEGY_FIXED_MAIN)
        self._fixed_main_routes: dict[int, list[int]] = {}
        # Per-racer nitro activation until time (kept for backward compatibility)
        self._nitro_until: dict[int, float] = {}
        # Human-only manual control state
        self._human_refuel_requested: dict[int, bool] = {}
        self._human_last_prefer_shortcut: dict[int, bool] = {}
        self._at_station_for: dict[int, int] = {}
        self._station_dismissed: dict[int, int] = {}

        for r in racers:
            r.reset_for_race(self.start_vertex, C.MAX_FUEL)
            r.detour_target_station = None
            r.position_x = graph.vertices[self.start_vertex].x
            r.position_y = graph.vertices[self.start_vertex].y
            if r.is_human:
                self._human_last_prefer_shortcut[r.id] = r.prefer_shortcut
            if r.strategy_type == STRATEGY_FIXED_MAIN:
                wps = list(self.mandatory_checkpoints) + [self.finish_vertex]
                self._fixed_main_routes[r.id] = compute_fixed_main_route(
                    self.graph, self.start_vertex, wps
                )

        for r in self.racers:
            # Ensure initial nitro allocation per spec Section 4.1
            if r.nitro_charges == 0:
                r.nitro_charges = C.MAX_NITRO

        self._log("Race started.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def tick(self, dt: float) -> None:
        if self.is_over():
            return
        self.elapsed += dt

        for r in self.racers:
            if not r.finished and not r.dnf:
                r.nitro_remaining_time = max(0.0, r.nitro_active_until - self.elapsed)
                if r.is_human and self._human_last_prefer_shortcut.get(r.id) != r.prefer_shortcut:
                    self._human_last_prefer_shortcut[r.id] = r.prefer_shortcut
                    self._invalidate_racer(r)

        # 1. Fire scheduled events (may mutate the graph).
        fired = self.scheduler.tick(self.elapsed)
        for ev in fired:
            is_exp = bool((ev.payload or {}).get("is_expiry")
                          or (ev.payload or {}).get("restore_of") is not None)
            tag = "expired" if is_exp else "fired"
            self._log(f"Event {tag}: {ev.type.value} on target {ev.target_id}")
        if fired:
            self._invalidate_routes()

        # 2. Advance each racer, collecting simultaneous finishers.
        finished_this_tick: list[Racer] = []
        for racer in self.racers:
            if racer.finished or racer.dnf:
                continue
            self._advance_racer(racer, dt)
            if racer.finished and racer.id not in self.finished_order:
                finished_this_tick.append(racer)

        if finished_this_tick:
            finished_this_tick.sort(key=lambda r: (r.total_time, r.id))
            for r in finished_this_tick:
                self.finished_order.append(r.id)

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
            best_lap = self._fastest_lap.get(rid, float("inf"))
            if best_lap == float("inf"):
                best_lap = racer.total_time
            results[rid] = RaceResult(
                race_id=0, racer_id=rid,
                finish_position=i,
                finish_time=racer.total_time,
                fastest_lap=best_lap,
                points_awarded=pts,
            )
        # Unfinished/DNF racers ranked after finishers in dnf_ids order
        base = len(self.finished_order) + 1
        for j, rid in enumerate(self.dnf_ids):
            results[rid] = RaceResult(
                race_id=0, racer_id=rid,
                finish_position=base + j,
                finish_time=float("inf"),
                fastest_lap=self._fastest_lap.get(rid, float("inf")),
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
        # ----- 1. Per-racer pit-stop refuel delay -----
        wait_rem = self._pit_wait_remaining.get(racer.id, 0.0)
        if wait_rem > 0.0:
            consumed = min(wait_rem, dt)
            new_wait = wait_rem - consumed
            racer.total_time = self.elapsed
            if new_wait > 1e-9:
                self._pit_wait_remaining[racer.id] = new_wait
                return
            self._pit_wait_remaining.pop(racer.id, None)
            self._human_refuel_requested.pop(racer.id, None)
            dt -= consumed
            if dt <= 1e-9:
                return

        # ----- 1b. Human 2.0s decision pause window at active fuel station -----
        if racer.is_human and racer.id not in self._active_edge:
            cur_v = self.graph.vertices[racer.current_vertex]
            if racer.station_pause_remaining > 0.0:
                if not cur_v.active:
                    racer.station_pause_remaining = 0.0
                    self._at_station_for.pop(racer.id, None)
                else:
                    consumed = min(racer.station_pause_remaining, dt)
                    new_pause = racer.station_pause_remaining - consumed
                    racer.total_time = self.elapsed
                    if new_pause > 1e-9:
                        racer.station_pause_remaining = new_pause
                        return
                    racer.station_pause_remaining = 0.0
                    st_id = self._at_station_for.pop(racer.id, cur_v.id)
                    self._station_dismissed[racer.id] = st_id
                    dt -= consumed
                    if dt <= 1e-9:
                        return
            elif (cur_v.type == VertexType.FUEL_STATION
                    and cur_v.active
                    and racer.fuel < C.MAX_FUEL
                    and racer.id not in self._at_station_for
                    and self._station_dismissed.get(racer.id) != cur_v.id):
                pause = max(0.0, 2.0 - dt)
                racer.total_time = self.elapsed
                if pause > 1e-9:
                    racer.station_pause_remaining = pause
                    self._at_station_for[racer.id] = cur_v.id
                    return
                self._station_dismissed[racer.id] = cur_v.id
                dt -= 2.0
                if dt <= 1e-9:
                    return

        # ----- 2. Check active mid-edge traversal -----
        if racer.id in self._active_edge and racer.edge_progress > 0.0:
            from_v, to_v, eid = self._active_edge[racer.id]
            edge = self.graph.edges.get(eid)
            if edge is None or not edge.is_passable():
                # Edge blocked mid-flight: return cleanly to from_v and reroute
                va = self.graph.vertices[from_v]
                racer.edge_progress = 0.0
                racer.current_edge_id = -1
                racer.current_vertex = from_v
                racer.position_x = va.x
                racer.position_y = va.y
                self._active_edge.pop(racer.id, None)
                self._invalidate_racer(racer)
                self._refuel_target.pop(racer.id, None)

        # ----- 3. At-vertex routing & proactive refuel checks -----
        if racer.id not in self._active_edge:
            cur_v = self.graph.vertices[racer.current_vertex]

            # AI-only auto-refuel when at an active fuel station and targeted or fuel < 25%.
            # Human racers ONLY refuel via request_human_refuel() (R key).
            if (not racer.is_human
                    and cur_v.type == VertexType.FUEL_STATION and cur_v.active
                    and (self._refuel_target.get(racer.id) == racer.current_vertex
                         or should_refuel(racer, self, racer.current_vertex))):
                if self._try_refuel(racer):
                    self._refuel_target.pop(racer.id, None)
                    self._invalidate_racer(racer)
                    return

            # Validate active refuel detour target still active
            ref_tgt = self._refuel_target.get(racer.id)
            if ref_tgt is not None:
                tv = self.graph.vertices.get(ref_tgt)
                if tv is None or not tv.active:
                    self._refuel_target.pop(racer.id, None)
                    self._invalidate_racer(racer)

            self._ensure_route(racer)
            route, _ = self._route_cache.get(racer.id, ([], float("inf")))
            if len(route) < 2:
                # Documented recovery rule: WAITING state if disconnected by road closure
                if racer.id not in self._waiting_racers:
                    self._waiting_racers.add(racer.id)
                    self._log(f"{racer.name}: WAITING for road clearance")
                racer.total_time = self.elapsed
                return

            if racer.id in self._waiting_racers:
                self._waiting_racers.discard(racer.id)
                self._log(f"{racer.name}: route restored, resuming")

            from_v, to_v = route[0], route[1]
            edge = self.graph.get_edge_between(from_v, to_v)
            if edge is None or not edge.is_passable():
                self._invalidate_racer(racer)
                self._ensure_route(racer)
                route, _ = self._route_cache.get(racer.id, ([], float("inf")))
                if len(route) < 2:
                    if racer.id not in self._waiting_racers:
                        self._waiting_racers.add(racer.id)
                        self._log(f"{racer.name}: WAITING for road clearance")
                    racer.total_time = self.elapsed
                    return
                from_v, to_v = route[0], route[1]
                edge = self.graph.get_edge_between(from_v, to_v)
                if edge is None or not edge.is_passable():
                    racer.total_time = self.elapsed
                    return

            # Fuel cost estimation for the upcoming edge
            eff_diff = effective_difficulty(edge)
            edge_base_fuel = edge.fuel_cost * C.fuel_difficulty_multiplier(eff_diff)
            nitro_mult = C.NITRO_FUEL_PENALTY if racer.nitro_active_until > self.elapsed else 1.0
            fuel_needed_now = edge_base_fuel * nitro_mult

            # Check whether racer needs proactive fuel detour
            is_final_hop = (
                racer.lap == self.laps_total - 1
                and racer.next_checkpoint == len(self.mandatory_checkpoints)
                and to_v == self.finish_vertex
            )
            min_station_after = (
                0.0 if (is_final_hop or self.graph.vertices[to_v].type == VertexType.FUEL_STATION)
                else self._min_fuel_to_nearest_station(to_v)
            )
            low_fuel = (
                racer.fuel < fuel_needed_now
                or racer.fuel < C.AI_REFUEL_THRESHOLD * C.MAX_FUEL
                or (racer.fuel - fuel_needed_now) < min_station_after
            )

            # Turn off fuel-doubling nitro whenever an AI racer needs/seeks fuel
            if (not racer.is_human
                    and (low_fuel or racer.id in self._refuel_target)
                    and racer.nitro_active_until > self.elapsed):
                racer.nitro_active_until = self.elapsed
                racer.nitro_remaining_time = 0.0
                nitro_mult = 1.0
                fuel_needed_now = edge_base_fuel

            if not racer.is_human and low_fuel and racer.id not in self._refuel_target:
                # If currently standing at an active fuel station and still < MAX_FUEL, top up
                if cur_v.type == VertexType.FUEL_STATION and cur_v.active and racer.fuel < C.MAX_FUEL:
                    if self._try_refuel(racer):
                        self._invalidate_racer(racer)
                        return

                if self._try_pickup_service(racer):
                    route, _ = self._route_cache.get(racer.id, ([], float("inf")))
                    if len(route) >= 2:
                        from_v, to_v = route[0], route[1]
                        edge = self.graph.get_edge_between(from_v, to_v)
                        if edge is None or not edge.is_passable():
                            racer.total_time = self.elapsed
                            return
                        eff_diff = effective_difficulty(edge)
                        edge_base_fuel = edge.fuel_cost * C.fuel_difficulty_multiplier(eff_diff)
                        fuel_needed_now = edge_base_fuel * nitro_mult
                elif racer.fuel < fuel_needed_now:
                    # Out of fuel with no reachable active fuel station -> DNF
                    self._log(f"{racer.name}: out of fuel -> DNF")
                    racer.dnf = True
                    self.dnf_ids.append(racer.id)
                    return

            if racer.fuel < fuel_needed_now:
                self._log(f"{racer.name}: out of fuel -> DNF")
                racer.dnf = True
                self.dnf_ids.append(racer.id)
                return

            self._active_edge[racer.id] = (from_v, to_v, edge.id)

        # ----- 4. Move along active edge -----
        from_v, to_v, eid = self._active_edge[racer.id]
        edge = self.graph.edges[eid]

        tick_start = self.elapsed - dt
        nitro_active_frac = 0.0
        if racer.nitro_active_until > tick_start and dt > 1e-9:
            overlap = max(0.0, min(self.elapsed, racer.nitro_active_until) - tick_start)
            nitro_active_frac = overlap / dt

        edge_speed_mult = effective_speed_multiplier(edge)
        nitro_speed_mult = C.NITRO_SPEED_MULTIPLIER if nitro_active_frac > 0.0 else 1.0
        # Blend speed over partial nitro tick smoothly
        effective_nitro = 1.0 + (nitro_speed_mult - 1.0) * nitro_active_frac
        speed_mult = max(0.05, edge_speed_mult * effective_nitro)

        travel_time = edge.base_time / speed_mult
        old_progress = racer.edge_progress
        new_progress = min(1.0, old_progress + dt / max(travel_time, 1e-6))
        delta_progress = new_progress - old_progress

        # Consume fuel proportionally using effective_difficulty and nitro portion
        eff_diff = effective_difficulty(edge)
        nitro_fuel_mult = 1.0 + (C.NITRO_FUEL_PENALTY - 1.0) * nitro_active_frac
        fuel_step = (
            edge.fuel_cost
            * C.fuel_difficulty_multiplier(eff_diff)
            * delta_progress
            * nitro_fuel_mult
        )
        racer.fuel = max(0.0, racer.fuel - fuel_step)

        racer.edge_progress = new_progress
        racer.current_edge_id = edge.id

        va = self.graph.vertices[from_v]
        vb = self.graph.vertices[to_v]
        racer.position_x = va.x + (vb.x - va.x) * new_progress
        racer.position_y = va.y + (vb.y - va.y) * new_progress
        racer.total_time = self.elapsed

        if new_progress < 1.0:
            return

        # ----- 5. Arrived at to_v -----
        self._prev_vertex[racer.id] = from_v
        racer.edge_progress = 0.0
        racer.current_edge_id = -1
        racer.current_vertex = to_v
        self._active_edge.pop(racer.id, None)
        if racer.is_human and self._station_dismissed.get(racer.id) != to_v:
            self._station_dismissed.pop(racer.id, None)

        # Nitro pickup at arrival
        self._maybe_collect_nitro(racer, to_v)

        # AI-only fuel station arrival auto-refuel; human enters 2.0s pause window
        dest_v = self.graph.vertices[to_v]
        if (not racer.is_human
                and dest_v.type == VertexType.FUEL_STATION and dest_v.active
                and (self._refuel_target.get(racer.id) == to_v
                     or should_refuel(racer, self, to_v)
                     or (racer.fuel < 60.0 and self._refuel_target.get(racer.id) == to_v))):
            self._refuel_target.pop(racer.id, None)
            self._try_refuel(racer)
            # If still below 60% fuel and next sector requires higher reserve, top up once more
            if racer.fuel < 55.0:
                self._try_refuel(racer)
            self._invalidate_racer(racer)
        elif self._refuel_target.get(racer.id) == to_v:
            self._refuel_target.pop(racer.id, None)

        if racer.is_human and getattr(racer, "detour_target_station", None) == to_v:
            racer.detour_target_station = None

        if (racer.is_human
                and dest_v.type == VertexType.FUEL_STATION and dest_v.active
                and racer.fuel < C.MAX_FUEL
                and racer.id not in self._at_station_for
                and self._station_dismissed.get(racer.id) != to_v):
            racer.station_pause_remaining = 2.0
            self._at_station_for[racer.id] = to_v
            self._invalidate_racer(racer)
            self._log(f"{racer.name}: at fuel station {to_v} (press R to refuel)")
            return

        # Checkpoint progression (strict sequential order)
        if (racer.next_checkpoint < len(self.mandatory_checkpoints)
                and self.mandatory_checkpoints[racer.next_checkpoint] == to_v):
            racer.next_checkpoint += 1
            self._log(f"{racer.name}: checkpoint "
                      f"{racer.next_checkpoint}/{len(self.mandatory_checkpoints)}")

        # Lap completion
        if (racer.next_checkpoint == len(self.mandatory_checkpoints)
                and to_v == self.finish_vertex):
            lap_time = self.elapsed - self._lap_start_time.get(racer.id, 0.0)
            if lap_time < self._fastest_lap.get(racer.id, float("inf")):
                self._fastest_lap[racer.id] = lap_time
            self._lap_start_time[racer.id] = self.elapsed

            racer.lap += 1
            racer.next_checkpoint = 0
            self._log(f"{racer.name}: lap {racer.lap}/{self.laps_total} ({lap_time:.2f}s)")
            if racer.lap >= self.laps_total:
                racer.finished = True
                self._log(f"{racer.name}: FINISHED at t={self.elapsed:.2f}s")
                return

        # Advance cached path if still aligned, else recompute
        cached = self._route_cache.get(racer.id)
        if (cached and len(cached[0]) >= 3
                and cached[0][0] == from_v and cached[0][1] == to_v):
            self._route_cache[racer.id] = (cached[0][1:], cached[1])
        else:
            self._invalidate_racer(racer)
            self._ensure_route(racer)

    # ------------------------------------------------------------------
    # Routing
    # ------------------------------------------------------------------
    def _ensure_route(self, racer: Racer) -> None:
        if racer.is_human and self._human_last_prefer_shortcut.get(racer.id) != racer.prefer_shortcut:
            self._human_last_prefer_shortcut[racer.id] = racer.prefer_shortcut
            self._invalidate_racer(racer)

        if racer.id in self._route_cache:
            return

        # Respect active fuel station detour target across intermediate vertices
        ref_tgt = self._refuel_target.get(racer.id)
        if ref_tgt is not None:
            st_v = self.graph.vertices.get(ref_tgt)
            if st_v is not None and st_v.active and ref_tgt != racer.current_vertex:
                preset = self._route_preset_for(racer)
                res = dijkstra(self.graph, racer.current_vertex, ref_tgt, preset=preset)
                if res.cost < float("inf") and len(res.path) >= 2:
                    if self._path_fuel_cost(res.path) <= racer.fuel + 1e-9:
                        self._route_cache[racer.id] = (res.path, res.cost)
                        return
                path, fcost = self._min_fuel_path(racer.current_vertex, ref_tgt)
                if len(path) >= 2 and fcost <= racer.fuel + 1e-9:
                    self._route_cache[racer.id] = (path, fcost)
                    return
            self._refuel_target.pop(racer.id, None)

        waypoints = self._waypoints_for(racer)
        detour_st = getattr(racer, "detour_target_station", None) if racer.is_human else None
        if detour_st is not None:
            st_v = self.graph.vertices.get(detour_st)
            if st_v is not None and st_v.active and detour_st != racer.current_vertex:
                preset = self._route_preset_for(racer)
                detour_res = dijkstra_multi_leg(
                    self.graph, racer.current_vertex, [detour_st] + waypoints, preset=preset
                )
                if detour_res.feasible and len(detour_res.full_path) >= 2:
                    self._route_cache[racer.id] = (detour_res.full_path, detour_res.total_cost)
                    return
                leg1 = dijkstra(self.graph, racer.current_vertex, detour_st, preset=preset)
                if leg1.cost < float("inf") and len(leg1.path) >= 2:
                    self._route_cache[racer.id] = (leg1.path, leg1.cost)
                    return
            racer.detour_target_station = None

        fixed = self._fixed_main_routes.get(racer.id)
        path, cost = plan_route_for_racer(
            racer, self.graph, waypoints,
            default_preset=self._route_preset_for(racer),
            fixed_main_route=fixed,
            avoid_vertex=self._prev_vertex.get(racer.id),
        )
        if not path or len(path) < 2:
            self._route_cache[racer.id] = ([], float("inf"))
            return
        self._route_cache[racer.id] = (path, cost)

    def _waypoints_for(self, racer: Racer) -> list[int]:
        remaining = self.mandatory_checkpoints[racer.next_checkpoint:]
        if not remaining:
            return [self.finish_vertex]
        return list(remaining) + [self.finish_vertex]

    def _invalidate_routes(self) -> None:
        self._route_cache.clear()

    def _invalidate_racer(self, racer: Racer) -> None:
        self._route_cache.pop(racer.id, None)

    def _route_preset_for(self, racer: Racer) -> str:
        if racer.is_human or racer.strategy_type == STRATEGY_HUMAN:
            return "speed" if racer.prefer_shortcut else "balanced"
        return engine_preset_for(racer)

    # ------------------------------------------------------------------
    # Services & Fuel Planning
    # ------------------------------------------------------------------
    def _maybe_collect_nitro(self, racer: Racer, vid: int) -> None:
        v = self.graph.vertices[vid]
        if v.type == VertexType.NITRO_PICKUP and v.active:
            if racer.nitro_charges < C.MAX_NITRO:
                racer.nitro_charges += 1
                v.active = False
                self.scheduler.schedule_nitro_respawn(vid, self.elapsed + NITRO_RESPAWN_COOLDOWN)
                self._log(f"{racer.name}: +1 nitro ({racer.nitro_charges})")

    def _try_refuel(self, racer: Racer) -> bool:
        """Refuel racer at current active station with individual 2.0s pit stop."""
        v = self.graph.vertices[racer.current_vertex]
        if v.type == VertexType.FUEL_STATION and v.active:
            needed = C.MAX_FUEL - racer.fuel
            if needed <= 0.0:
                return False
            purchase = min(needed, C.FUEL_STATION_MAX_PURCHASE)
            racer.fuel = min(C.MAX_FUEL, racer.fuel + purchase)
            # Pause ONLY this racer for FUEL_STATION_STOP_TIME without mutating self.elapsed
            self._pit_wait_remaining[racer.id] = (
                self._pit_wait_remaining.get(racer.id, 0.0) + C.FUEL_STATION_STOP_TIME
            )
            racer.total_time = self.elapsed
            self._log(f"{racer.name}: refuelled +{purchase:.1f} "
                      f"(pit stop {C.FUEL_STATION_STOP_TIME}s)")
            return True
        return False

    def _try_pickup_service(self, racer: Racer) -> bool:
        """Route racer proactively to the nearest reachable active FuelStation."""
        stations = [
            v for v in self.graph.vertices.values()
            if v.type == VertexType.FUEL_STATION and v.active and v.id != racer.current_vertex
        ]
        if not stations:
            return False

        preset = self._route_preset_for(racer)
        fuel_dists = self._min_fuel_map(racer.current_vertex)

        best_choice: Optional[tuple[float, int, list[int], float]] = None
        for st in stations:
            fuel_req = fuel_dists.get(st.id, float("inf"))
            if fuel_req > racer.fuel + 1e-9:
                continue
            res = dijkstra(self.graph, racer.current_vertex, st.id, preset=preset)
            if res.cost == float("inf") or len(res.path) < 2:
                continue
            # Ensure path edges actually stay within fuel budget
            path_fuel = self._path_fuel_cost(res.path)
            if path_fuel <= racer.fuel + 1e-9:
                score = res.cost
                if best_choice is None or (score, st.id) < (best_choice[0], best_choice[1]):
                    best_choice = (score, st.id, res.path, res.cost)

        # Fallback: if preset path exceeded fuel budget, pick minimum-fuel path directly
        if best_choice is None:
            for st in stations:
                path, fuel_req = self._min_fuel_path(racer.current_vertex, st.id)
                if len(path) >= 2 and fuel_req <= racer.fuel + 1e-9:
                    if best_choice is None or (fuel_req, st.id) < (best_choice[0], best_choice[1]):
                        best_choice = (fuel_req, st.id, path, fuel_req)

        if best_choice is None:
            return False

        _, st_id, path, cost = best_choice
        self._refuel_target[racer.id] = st_id
        self._route_cache[racer.id] = (path, cost)
        return True

    def _min_fuel_map(self, src: int) -> dict[int, float]:
        """Minimum fuel required from src to every reachable vertex."""
        dist: dict[int, float] = {vid: float("inf") for vid in self.graph.vertices}
        dist[src] = 0.0
        pq: list[tuple[float, int]] = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for nb, eid in self.graph.neighbors(u):
                e = self.graph.edges[eid]
                step_f = e.fuel_cost * C.fuel_difficulty_multiplier(effective_difficulty(e))
                nd = d + step_f
                if nd < dist[nb]:
                    dist[nb] = nd
                    heapq.heappush(pq, (nd, nb))
        return dist

    def _min_fuel_path(self, src: int, dst: int) -> tuple[list[int], float]:
        dist: dict[int, float] = {vid: float("inf") for vid in self.graph.vertices}
        parent: dict[int, Optional[int]] = {src: None}
        dist[src] = 0.0
        pq: list[tuple[float, int]] = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if u == dst:
                break
            if d > dist[u]:
                continue
            for nb, eid in self.graph.neighbors(u):
                e = self.graph.edges[eid]
                step_f = e.fuel_cost * C.fuel_difficulty_multiplier(effective_difficulty(e))
                nd = d + step_f
                if nd < dist[nb]:
                    dist[nb] = nd
                    parent[nb] = u
                    heapq.heappush(pq, (nd, nb))
        if dist[dst] == float("inf"):
            return [], float("inf")
        path = []
        cur: Optional[int] = dst
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        path.reverse()
        return path, dist[dst]

    def _min_fuel_to_nearest_station(self, vid: int) -> float:
        stations = [
            v.id for v in self.graph.vertices.values()
            if v.type == VertexType.FUEL_STATION and v.active
        ]
        if not stations:
            return 0.0
        fmap = self._min_fuel_map(vid)
        return min(fmap.get(sid, float("inf")) for sid in stations)

    def _path_fuel_cost(self, path: list[int]) -> float:
        total = 0.0
        for a, b in zip(path, path[1:]):
            e = self.graph.get_edge_between(a, b)
            if e is None:
                return float("inf")
            total += e.fuel_cost * C.fuel_difficulty_multiplier(effective_difficulty(e))
        return total

    # ------------------------------------------------------------------
    # Nitro & Human Manual Controls (Spec §2.3)
    # ------------------------------------------------------------------
    def activate_nitro(self, racer_id: int) -> bool:
        racer = self._racer_by_id(racer_id)
        if racer.nitro_charges <= 0 or racer.nitro_active_until > self.elapsed:
            return False
        racer.nitro_charges -= 1
        racer.nitro_active_until = self.elapsed + C.NITRO_DURATION
        racer.nitro_remaining_time = C.NITRO_DURATION
        self._log(f"{racer.name}: NITRO!")
        return True

    def request_human_nitro(self, racer_id: int) -> bool:
        """Activate nitro ONLY when explicitly requested by the human racer."""
        racer = self._racer_by_id(racer_id)
        if not racer.is_human or racer.finished or racer.dnf:
            return False
        if racer.nitro_charges <= 0:
            self._log(f"{racer.name}: No nitro charges")
            return False
        if racer.nitro_active_until > self.elapsed or racer.nitro_remaining_time > 0.0:
            return False
        racer.nitro_charges -= 1
        racer.nitro_active_until = self.elapsed + C.NITRO_DURATION
        racer.nitro_remaining_time = C.NITRO_DURATION
        self._log(f"{racer.name}: NITRO!")
        return True

    def get_racer(self, racer_id: int) -> Racer:
        return self._racer_by_id(racer_id)

    def get_human_racer(self) -> Optional[Racer]:
        for r in self.racers:
            if r.is_human:
                return r
        return None

    def can_human_refuel(self, racer_id: int) -> bool:
        """True if the human racer is currently eligible to refuel via R."""
        racer = self._racer_by_id(racer_id)
        if not racer.is_human or racer.finished or racer.dnf:
            return False
        if self._pit_wait_remaining.get(racer.id, 0.0) > 0.0:
            return False
        if racer.fuel >= C.MAX_FUEL:
            return False
        if racer.id in self._at_station_for:
            st = self.graph.vertices.get(self._at_station_for[racer.id])
            if st is not None and st.type == VertexType.FUEL_STATION and st.active:
                return True
        if racer.id in self._active_edge and racer.edge_progress > 0.15:
            return False
        v = self.graph.vertices.get(racer.current_vertex)
        return bool(v is not None and v.type == VertexType.FUEL_STATION and v.active)

    def request_human_refuel(self, racer_id: int) -> bool:
        """Refuel human racer ONLY when explicitly requested (R key) at an active station."""
        if not self.can_human_refuel(racer_id):
            return False
        racer = self._racer_by_id(racer_id)
        st_id = self._at_station_for.pop(racer.id, racer.current_vertex)
        racer.station_pause_remaining = 0.0
        self._station_dismissed[racer.id] = st_id
        if racer.id in self._active_edge:
            cur_v = self.graph.vertices[racer.current_vertex]
            racer.edge_progress = 0.0
            racer.current_edge_id = -1
            racer.position_x = cur_v.x
            racer.position_y = cur_v.y
            self._active_edge.pop(racer.id, None)
        self._human_refuel_requested[racer.id] = True
        ok = self._try_refuel(racer)
        if ok:
            self._invalidate_racer(racer)
        else:
            self._human_refuel_requested.pop(racer.id, None)
        return ok

    def is_racer_refuelling(self, racer_id: int) -> bool:
        """True while a racer is stopped at a fuel station for the 2.0s pit wait."""
        return self._pit_wait_remaining.get(racer_id, 0.0) > 0.0

    def request_human_detour_to_fuel(self, racer_id: int) -> dict:
        """Reroute human racer through the nearest reachable active fuel station."""
        racer = self._racer_by_id(racer_id)

        if not racer.is_human:
            return {"ok": False, "reason": "not_human", "station_id": None, "detour_cost": None}

        if racer.fuel >= C.MAX_FUEL:
            return {"ok": False, "reason": "tank_full", "station_id": None, "detour_cost": None}

        if racer.id in self._at_station_for:
            return {
                "ok": False,
                "reason": "already_at_station",
                "station_id": self._at_station_for[racer.id],
                "detour_cost": 0.0,
            }
        if racer.id not in self._active_edge:
            cur_v = self.graph.vertices.get(racer.current_vertex)
            if cur_v is not None and cur_v.type == VertexType.FUEL_STATION and cur_v.active:
                return {
                    "ok": False,
                    "reason": "already_at_station",
                    "station_id": cur_v.id,
                    "detour_cost": 0.0,
                }

        origin = (
            self._active_edge[racer.id][1]
            if racer.id in self._active_edge
            else racer.current_vertex
        )
        preset = self._route_preset_for(racer)
        best_station: Optional[int] = None
        best_cost = float("inf")

        for v in self.graph.vertices.values():
            if v.type != VertexType.FUEL_STATION or not v.active:
                continue
            if v.id == racer.current_vertex and racer.id not in self._active_edge:
                continue
            if v.id == origin:
                res_cost = 0.0
                if res_cost < best_cost:
                    best_cost = res_cost
                    best_station = v.id
                continue
            res = dijkstra(self.graph, origin, v.id, preset=preset)
            if res.cost < float("inf") and len(res.path) >= 2 and res.cost < best_cost:
                best_cost = res.cost
                best_station = v.id

        if best_station is None:
            return {
                "ok": False,
                "reason": "no_reachable_station",
                "station_id": None,
                "detour_cost": None,
            }

        racer.detour_target_station = best_station
        self._station_dismissed.pop(racer.id, None)
        self._invalidate_racer(racer)
        self._log(f"{racer.name}: detour set -> fuel station {best_station}")
        return {
            "ok": True,
            "reason": "detour_set",
            "station_id": best_station,
            "detour_cost": best_cost,
        }

    def cancel_human_detour(self, racer_id: int) -> bool:
        """Cancel active human fuel detour and revert to normal route."""
        racer = self._racer_by_id(racer_id)
        if not racer.is_human or getattr(racer, "detour_target_station", None) is None:
            return False
        racer.detour_target_station = None
        self._invalidate_racer(racer)
        self._log(f"{racer.name}: detour cancelled")
        return True

    def set_human_prefer_shortcut(self, racer_id: int, prefer: bool) -> bool:
        """Toggle human shortcut preference and invalidate route cache immediately."""
        racer = self._racer_by_id(racer_id)
        if not racer.is_human:
            return False
        racer.prefer_shortcut = bool(prefer)
        self._human_last_prefer_shortcut[racer.id] = racer.prefer_shortcut
        self._invalidate_racer(racer)
        label = "PREFERRED" if racer.prefer_shortcut else "BALANCED"
        self._log(f"{racer.name}: Shortcuts {label}")
        return True

    # ------------------------------------------------------------------
    # Finalization + helpers
    # ------------------------------------------------------------------
    def _finalize(self) -> None:
        # Rank remaining unfinished racers descending by progress:
        # most laps first, then most checkpoints, lower elapsed time, lower racer.id
        pending = [r for r in self.racers
                   if not r.finished and not r.dnf]
        pending.sort(key=lambda r: (-r.lap, -r.next_checkpoint, r.total_time, r.id))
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
