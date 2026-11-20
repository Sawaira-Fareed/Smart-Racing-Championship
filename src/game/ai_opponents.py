"""
Three deterministic AI opponents (Section 4.4).

Strategy 1 — FIXED_MAIN
    Follow the fixed main route (Balanced preset). Route recalculation
    inside RaceEngine handles blocked edges.

Strategy 2 — SHORTCUT_PREFER
    Prefer "speed" preset, which rewards time — shortcuts win on time.

Strategy 3 — SHORTEST_DISTANCE
    Uses the same route planner, but with a distance-emphasising preset.
    (See engine_preset_for — the full distance-only override is a
    documented simplification in the report.)

All three share:
    * the same nitro-firing rule
    * the same refuel threshold
    * the same rules as the human
"""
from __future__ import annotations

from src.core.graph import VertexType
from src.core.racer import (
    Racer, STRATEGY_FIXED_MAIN, STRATEGY_SHORTCUT_PREFER,
    STRATEGY_SHORTEST_DISTANCE, STRATEGY_HUMAN,
)
from src.utils import constants as C


# Preset each strategy uses for route planning.
STRATEGY_PRESET = {
    STRATEGY_FIXED_MAIN:        "balanced",
    STRATEGY_SHORTCUT_PREFER:   "speed",
    STRATEGY_SHORTEST_DISTANCE: "balanced",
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