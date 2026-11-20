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
      - oil_spill          -> attach ActiveEffect (difficulty_delta, speed_mult)
      - speed_restriction  -> attach ActiveEffect (speed_mult)
      - fuel_station_toggle-> flip vertex.active
      - nitro_booster      -> flip vertex.active (pickup availability)
3. Temporary effects (duration > 0) schedule an expiry event at
   trigger_time + duration. On expiry the effect is removed from the edge's
   active list and the edge's effective attributes are recomputed.

Overlapping effects
-------------------
Each edge keeps a list of ActiveEffect records. The *effective* attribute
is recomputed from the whole list every time it changes:
    difficulty_delta = max(e.difficulty_delta for e in active_effects)   (0 default)
    speed_multiplier = min(e.speed_multiplier  for e in active_effects)  (1 default)
Using max/min (not sum/product) matches the spec's "strictest active
effect wins" rule and prevents double-counting when two events overlap.

Expiring one effect removes only that ActiveEffect; remaining effects are
re-evaluated and the edge keeps the strictest remaining value.

Permanent effects (duration == 0)
---------------------------------
Treated as "until reversed". If no reversal event exists in the track, the
effect persists for the rest of the race. Documented in the report.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from src.algorithms.event_heap import EventHeap
from src.core.event import (
    ActiveEffect, DEFAULT_PRIORITY, Event, EventType,
)
from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType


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

        # edge_id -> list of ActiveEffect currently attached
        self.active_effects: dict[int, list[ActiveEffect]] = {}

        # Remember the pre-event status for status-type events so we can
        # restore it on expiry. Key: event_id (of the *applying* event).
        self._status_snapshots: dict[int, tuple[int, EdgeStatus]] = {}

        # Same for vertex toggles.
        self._vertex_snapshots: dict[int, tuple[int, bool]] = {}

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
        if ev.type == EventType.ROAD_BLOCKAGE:
            self._apply_status_block(ev, EdgeStatus.BLOCKED)
        elif ev.type == EventType.SHORTCUT_TOGGLE:
            self._apply_shortcut_toggle(ev)
        elif ev.type in _EDGE_EFFECTS:
            self._apply_edge_effect(ev, elapsed)
        elif ev.type in _VERTEX_EFFECTS:
            self._apply_vertex_toggle(ev, elapsed)
        else:
            raise ValueError(f"Unhandled event type {ev.type}")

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
                payload={"restore_of": ev.event_id},
            )
            self.heap.push(expiry)
        else:
            self.stats.permanent_effects_applied += 1

    # --- specific handlers --------------------------------------------

    def _apply_status_block(self, ev: Event, new_status: EdgeStatus) -> None:
        edge = self.graph.edges[ev.target_id]
        self._status_snapshots[ev.event_id] = (edge.id, edge.status)
        edge.status = new_status

    def _apply_shortcut_toggle(self, ev: Event) -> None:
        edge = self.graph.edges[ev.target_id]
        self._status_snapshots[ev.event_id] = (edge.id, edge.status)
        # toggle: if open -> blocked, if blocked -> open
        if edge.status == EdgeStatus.OPEN:
            edge.status = EdgeStatus.BLOCKED
        elif edge.status == EdgeStatus.BLOCKED:
            edge.status = EdgeStatus.OPEN
        else:  # RESTRICTED stays as RESTRICTED but we record nothing to do
            pass

    def _apply_edge_effect(self, ev: Event, elapsed: float) -> None:
        edge = self.graph.edges[ev.target_id]
        expires_at = ev.trigger_time + ev.duration  # 0 duration means permanent
        effect = ActiveEffect(
            event_id=ev.event_id,
            effect_type=ev.type,
            expires_at=expires_at,
            difficulty_delta=ev.difficulty_delta,
            speed_multiplier=ev.speed_multiplier,
        )
        self.active_effects.setdefault(edge.id, []).append(effect)
        self._recompute_edge(edge)
        self.stats.effects_attached += 1

    def _apply_vertex_toggle(self, ev: Event, elapsed: float) -> None:
        v = self.graph.vertices[ev.target_id]
        self._vertex_snapshots[ev.event_id] = (v.id, v.active)
        # event "activates" a pickup / station. After duration it turns off.
        v.active = True

    # --- expiry -------------------------------------------------------

    def _handle_expiry(self, ev: Event) -> None:
        """Called from tick() when an expiry event fires.

        Restore the state that the original event changed.
        """
        restore_of = (ev.payload or {}).get("restore_of")
        if restore_of is None:
            return

        if ev.type in _STATUS_EFFECTS:
            snap = self._status_snapshots.pop(restore_of, None)
            if snap is not None:
                edge_id, old_status = snap
                self.graph.edges[edge_id].status = old_status

        elif ev.type in _EDGE_EFFECTS:
            effects = self.active_effects.get(ev.target_id, [])
            remaining = [e for e in effects if e.event_id != restore_of]
            if remaining:
                self.active_effects[ev.target_id] = remaining
            else:
                self.active_effects.pop(ev.target_id, None)
            edge = self.graph.edges[ev.target_id]
            self._recompute_edge(edge)
            self.stats.effects_expired += 1

        elif ev.type in _VERTEX_EFFECTS:
            snap = self._vertex_snapshots.pop(restore_of, None)
            if snap is not None:
                vid, was_active = snap
                self.graph.vertices[vid].active = was_active

    # --- recompute effective edge attributes -------------------------

    def _recompute_edge(self, edge: Edge) -> None:
        effects = self.active_effects.get(edge.id, [])
        if not effects:
            edge.difficulty_delta = 0.0
            edge.speed_multiplier = 1.0
            return
        edge.difficulty_delta = max(e.difficulty_delta for e in effects)
        edge.speed_multiplier = min(e.speed_multiplier for e in effects)


def _expiry_id(event_id: int) -> int:
    """Give expiry events a distinct id so they don't collide with real events."""
    return -(event_id + 1) if event_id >= 0 else event_id - 1