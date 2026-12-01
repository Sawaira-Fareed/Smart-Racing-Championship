"""
Event scheduler for dynamic race events (Section 4.5).

Responsibilities
----------------
1. At race start, load all events from the track config and push them into
   an EventHeap.
2. On each tick, pop every event whose trigger_time <= elapsed and apply
   its effect to the Graph:
      - road_blockage      -> EdgeStatus.BLOCKED  (restore on expiry)
      - shortcut_toggle    -> flip shortcut open/blocked (restore on expiry)
      - oil_spill          -> attach ActiveEffect + EdgeStatus.RESTRICTED
      - speed_restriction  -> attach ActiveEffect + EdgeStatus.RESTRICTED
      - fuel_station_toggle-> flip/set vertex.active (restore on expiry)
      - nitro_booster      -> activate/respawn pickup (restore on expiry)
3. Temporary effects (duration > 0) schedule a deterministic expiry event at
   trigger_time + duration with payload={"restore_of": ev.event_id, "is_expiry": True}.
   When popped in tick(), _apply() dispatches expiry events to _handle_expiry(),
   removing ONLY that specific event_id and recomputing edge state from remaining
   active effects.

Overlapping effects
-------------------
Each edge keeps a list of ActiveEffect records and a set of active blocking
event IDs. The effective attributes are recomputed from all remaining active
effects whenever anything is applied or expires:
    status           = BLOCKED if blocking events active,
                       else RESTRICTED if active edge effects exist,
                       else initial edge status (OPEN)
    difficulty       = clamp(base_difficulty + max(difficulty_delta), 1, 5)
    speed_multiplier = min(e.speed_multiplier for e in active_effects) (default 1.0)
Using max/min (not sum/product) matches the spec's "strictest active
effect wins" rule and preserves remaining effects when one expires.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from src.algorithms.event_heap import EventHeap
from src.core.event import (
    ActiveEffect, Event, EventType,
)
from src.core.graph import Edge, EdgeStatus, Graph


# Types that mutate an Edge's status directly (blocked/open)
_STATUS_EFFECTS = {
    EventType.ROAD_BLOCKAGE,
    EventType.SHORTCUT_TOGGLE,
}

# Types that attach an ActiveEffect to an Edge
_EDGE_EFFECTS = {
    EventType.OIL_SPILL,
    EventType.SPEED_RESTRICTION,
}

# Types that toggle a Vertex's active flag
_VERTEX_EFFECTS = {
    EventType.FUEL_STATION_TOGGLE,
    EventType.NITRO_BOOSTER,
}


@dataclass
class SchedulerStats:
    events_fired: int = 0
    effects_attached: int = 0
    effects_expired: int = 0
    permanent_effects_applied: int = 0


class EventScheduler:
    def __init__(self, graph: Graph, track_events: list[dict]):
        self.graph = graph
        self.heap = EventHeap()
        self.stats = SchedulerStats()

        # Baseline statuses so recomputing after all events expire restores accurately
        self._initial_edge_status: dict[int, EdgeStatus] = {
            eid: e.status for eid, e in graph.edges.items()
        }

        # edge_id -> list of ActiveEffect currently attached
        self.active_effects: dict[int, list[ActiveEffect]] = {}

        # edge_id -> set of active blocking event_ids (road_blockage or closing toggle)
        self._active_blockers: dict[int, set[int]] = {}

        # edge_id -> set of active opening event_ids (shortcut_toggle opening a blocked edge)
        self._active_openers: dict[int, set[int]] = {}

        # Keep snapshot dicts for compatibility/vertex restoration
        self._status_snapshots: dict[int, tuple[int, EdgeStatus]] = {}
        self._vertex_snapshots: dict[int, tuple[int, bool]] = {}

        # Unique event ID generator for internal respawns / dynamic scheduling
        max_id = max((int(d.get("event_id", 0)) for d in track_events), default=0)
        self._next_dynamic_id: int = max(10000, max_id + 1000)

        # Load track events into the heap.
        for d in track_events:
            self._schedule_from_dict(d)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def tick(self, elapsed: float) -> list[Event]:
        """Fire all events due at or before `elapsed`. Returns fired events."""
        fired: list[Event] = []
        while True:
            t = self.heap.peek_time()
            if t is None or t > elapsed:
                break
            ev = self.heap.pop()
            if ev is None:
                break
            self._apply(ev, elapsed)
            self.stats.events_fired += 1
            fired.append(ev)
        return fired

    def schedule_event(self, event: Event) -> bool:
        """Validate and push a runtime Event into the priority queue."""
        if not self._is_target_valid(event):
            return False
        self.heap.push(event)
        return True

    def cancel_event(self, event_id: int) -> bool:
        """Cancel a pending event lazily in the heap."""
        return self.heap.cancel(event_id)

    def schedule_nitro_respawn(self, vertex_id: int, respawn_at: float) -> Optional[int]:
        """Schedule a deterministic respawn of a consumed nitro pickup."""
        if vertex_id not in self.graph.vertices:
            return None
        eid = self._next_dynamic_id
        self._next_dynamic_id += 1
        ev = Event(
            event_id=eid,
            type=EventType.NITRO_BOOSTER,
            trigger_time=respawn_at,
            target_id=vertex_id,
            duration=0.0,
            payload={"active": True, "respawn": True},
        )
        self.heap.push(ev)
        return eid

    def has_pending(self) -> bool:
        return not self.heap.is_empty()

    def next_event_time(self) -> Optional[float]:
        return self.heap.peek_time()

    def summary(self) -> dict:
        return {
            "events_fired": self.stats.events_fired,
            "effects_attached": self.stats.effects_attached,
            "effects_expired": self.stats.effects_expired,
            "permanent_effects_applied": self.stats.permanent_effects_applied,
            **self.heap.stats(),
        }

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------
    def _schedule_from_dict(self, d: dict) -> None:
        try:
            etype = EventType(d["type"])
        except (KeyError, ValueError):
            raise ValueError(f"Unknown event type in track: {d}")

        ev = Event(
            event_id=int(d["event_id"]),
            type=etype,
            trigger_time=float(d["trigger_time"]),
            target_id=int(d["target_id"]),
            duration=float(d.get("duration", 0.0)),
            difficulty_delta=float(d.get("difficulty_delta", 0.0)),
            speed_multiplier=float(d.get("speed_multiplier", 1.0)),
            payload=d.get("payload"),
        )
        self._validate_target(ev)
        self.heap.push(ev)

    def _is_target_valid(self, ev: Event) -> bool:
        if ev.type in _STATUS_EFFECTS or ev.type in _EDGE_EFFECTS:
            return ev.target_id in self.graph.edges
        if ev.type in _VERTEX_EFFECTS:
            return ev.target_id in self.graph.vertices
        return False

    def _validate_target(self, ev: Event) -> None:
        if ev.type in _STATUS_EFFECTS or ev.type in _EDGE_EFFECTS:
            if ev.target_id not in self.graph.edges:
                raise ValueError(
                    f"Event {ev.event_id} targets unknown edge {ev.target_id}")
        elif ev.type in _VERTEX_EFFECTS:
            if ev.target_id not in self.graph.vertices:
                raise ValueError(
                    f"Event {ev.event_id} targets unknown vertex {ev.target_id}")
        else:
            raise ValueError(f"Unhandled event type {ev.type}")

    # ------------------------------------------------------------------
    # Application
    # ------------------------------------------------------------------
    def _apply(self, ev: Event, elapsed: float) -> None:
        # Handle scheduled expiry events before treating as a new hazard
        payload = ev.payload or {}
        if payload.get("is_expiry") or payload.get("restore_of") is not None:
            self._handle_expiry(ev)
            return

        # Safely ignore events targeting missing edges/vertices or invalid transitions
        if not self._is_target_valid(ev):
            return

        if ev.type == EventType.ROAD_BLOCKAGE:
            self._apply_status_block(ev)
        elif ev.type == EventType.SHORTCUT_TOGGLE:
            self._apply_shortcut_toggle(ev)
        elif ev.type in _EDGE_EFFECTS:
            self._apply_edge_effect(ev, elapsed)
        elif ev.type in _VERTEX_EFFECTS:
            self._apply_vertex_toggle(ev, elapsed)
        else:
            return

        # Schedule expiry if temporary
        if ev.duration > 0:
            expiry = Event(
                event_id=_expiry_id(ev.event_id),
                type=ev.type,
                trigger_time=ev.trigger_time + ev.duration,
                target_id=ev.target_id,
                duration=0.0,
                difficulty_delta=ev.difficulty_delta,
                speed_multiplier=ev.speed_multiplier,
                payload={"restore_of": ev.event_id, "is_expiry": True},
            )
            self.heap.push(expiry)
        else:
            self.stats.permanent_effects_applied += 1

    # --- specific handlers --------------------------------------------

    def _apply_status_block(self, ev: Event) -> None:
        edge = self.graph.edges.get(ev.target_id)
        if edge is None:
            return
        self._status_snapshots[ev.event_id] = (edge.id, edge.status)
        self._active_blockers.setdefault(edge.id, set()).add(ev.event_id)
        self._recompute_edge(edge)

    def _apply_shortcut_toggle(self, ev: Event) -> None:
        edge = self.graph.edges.get(ev.target_id)
        if edge is None:
            return
        self._status_snapshots[ev.event_id] = (edge.id, edge.status)
        if edge.status == EdgeStatus.BLOCKED:
            self._active_openers.setdefault(edge.id, set()).add(ev.event_id)
        else:
            self._active_blockers.setdefault(edge.id, set()).add(ev.event_id)
        self._recompute_edge(edge)

    def _apply_edge_effect(self, ev: Event, elapsed: float) -> None:
        edge = self.graph.edges.get(ev.target_id)
        if edge is None:
            return
        expires_at = ev.trigger_time + ev.duration  # 0 duration means permanent
        effect = ActiveEffect(
            event_id=ev.event_id,
            effect_type=ev.type,
            expires_at=expires_at,
            difficulty_delta=max(0.0, float(ev.difficulty_delta)),
            speed_multiplier=max(0.1, min(1.0, float(ev.speed_multiplier))),
        )
        self.active_effects.setdefault(edge.id, []).append(effect)
        self._recompute_edge(edge)
        self.stats.effects_attached += 1

    def _apply_vertex_toggle(self, ev: Event, elapsed: float) -> None:
        v = self.graph.vertices.get(ev.target_id)
        if v is None:
            return
        self._vertex_snapshots[ev.event_id] = (v.id, v.active)
        payload = ev.payload or {}
        if "active" in payload:
            v.active = bool(payload["active"])
        elif ev.type == EventType.FUEL_STATION_TOGGLE:
            v.active = not v.active
        else:
            # nitro_booster makes pickup available
            v.active = True

    # --- expiry -------------------------------------------------------

    def _handle_expiry(self, ev: Event) -> None:
        """Called from _apply() when an expiry event fires.

        Removes ONLY the expiring event_id and recomputes the target's state
        from all remaining active effects.
        """
        restore_of = (ev.payload or {}).get("restore_of")
        if restore_of is None:
            return

        if ev.type in _STATUS_EFFECTS:
            self._status_snapshots.pop(restore_of, None)
            edge = self.graph.edges.get(ev.target_id)
            if edge is None:
                return
            blockers = self._active_blockers.get(edge.id)
            if blockers:
                blockers.discard(restore_of)
                if not blockers:
                    self._active_blockers.pop(edge.id, None)
            openers = self._active_openers.get(edge.id)
            if openers:
                openers.discard(restore_of)
                if not openers:
                    self._active_openers.pop(edge.id, None)
            self._recompute_edge(edge)
            self.stats.effects_expired += 1

        elif ev.type in _EDGE_EFFECTS:
            edge = self.graph.edges.get(ev.target_id)
            effects = self.active_effects.get(ev.target_id, [])
            remaining = [e for e in effects if e.event_id != restore_of]
            if remaining:
                self.active_effects[ev.target_id] = remaining
            else:
                self.active_effects.pop(ev.target_id, None)
            if edge is not None:
                self._recompute_edge(edge)
            self.stats.effects_expired += 1

        elif ev.type in _VERTEX_EFFECTS:
            snap = self._vertex_snapshots.pop(restore_of, None)
            if snap is not None:
                vid, was_active = snap
                if vid in self.graph.vertices:
                    self.graph.vertices[vid].active = was_active
                self.stats.effects_expired += 1

    # --- recompute effective edge attributes -------------------------

    def _recompute_edge(self, edge: Edge) -> None:
        effects = self.active_effects.get(edge.id, [])
        if not effects:
            edge.difficulty_delta = 0.0
            edge.speed_multiplier = 1.0
        else:
            raw_delta = max(e.difficulty_delta for e in effects)
            clamped_eff = min(5.0, max(1.0, edge.difficulty + raw_delta))
            edge.difficulty_delta = max(0.0, clamped_eff - edge.difficulty)
            edge.speed_multiplier = max(0.1, min(e.speed_multiplier for e in effects))

        blockers = self._active_blockers.get(edge.id)
        openers = self._active_openers.get(edge.id)
        initial = self._initial_edge_status.get(edge.id, EdgeStatus.OPEN)

        if blockers:
            edge.status = EdgeStatus.BLOCKED
        elif openers:
            edge.status = EdgeStatus.RESTRICTED if effects else EdgeStatus.OPEN
        elif effects:
            edge.status = EdgeStatus.RESTRICTED
        elif initial == EdgeStatus.BLOCKED:
            edge.status = EdgeStatus.BLOCKED
        else:
            edge.status = EdgeStatus.OPEN


def _expiry_id(event_id: int) -> int:
    """Give expiry events a distinct id so they don't collide with real events."""
    return -(event_id + 1) if event_id >= 0 else event_id - 1
