"""
Event record for the dynamic-event system (Section 4.5).

The priority queue in event_heap.py stores Event objects keyed by
(trigger_time, priority, insertion_sequence).  Lower priority number
fires first when trigger times tie.

Temporary effects (oil spill, speed restriction, etc.) are stored
independently on each edge so that expiring one effect does NOT erase
another effect that is still active.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------
# Event types + default priorities (Section 4.5 table)
# ---------------------------------------------------------------
class EventType(Enum):
    ROAD_BLOCKAGE       = "road_blockage"       # priority 1
    SHORTCUT_TOGGLE     = "shortcut_toggle"     # priority 2
    OIL_SPILL           = "oil_spill"           # priority 3
    SPEED_RESTRICTION   = "speed_restriction"   # priority 4
    FUEL_STATION_TOGGLE = "fuel_station_toggle" # priority 5
    NITRO_BOOSTER       = "nitro_booster"       # priority 6


DEFAULT_PRIORITY = {
    EventType.ROAD_BLOCKAGE:       1,
    EventType.SHORTCUT_TOGGLE:     2,
    EventType.OIL_SPILL:           3,
    EventType.SPEED_RESTRICTION:   4,
    EventType.FUEL_STATION_TOGGLE: 5,
    EventType.NITRO_BOOSTER:       6,
}


# ---------------------------------------------------------------
# Effect descriptor for a single active temporary effect on an edge.
# Each edge keeps a list of these so overlapping effects survive
# independent expiries. The effective state is recomputed from the
# list on demand (see event_scheduler.compute_effective_edge_state).
# ---------------------------------------------------------------
@dataclass
class ActiveEffect:
    event_id: int
    effect_type: EventType
    expires_at: float               # absolute elapsed_time when it expires
    difficulty_delta: float = 0.0   # additive penalty (e.g. oil spill +2)
    speed_multiplier: float = 1.0   # multiplier on speed (< 1.0 = slower)


# ---------------------------------------------------------------
# Event
# ---------------------------------------------------------------
@dataclass
class Event:
    event_id: int
    type: EventType
    trigger_time: float              # absolute race clock
    target_id: int                   # edge_id or vertex_id depending on type
    duration: float = 0.0            # 0 = permanent until reversed

    # filled by the scheduler at insertion time
    priority: int = 0
    insertion_sequence: int = 0
    cancelled: bool = False          # lazy deletion flag

    # effect payload
    difficulty_delta: float = 0.0
    speed_multiplier: float = 1.0
    payload: Optional[dict] = None   # type-specific extras (e.g. new status)

    def __post_init__(self):
        if self.priority == 0:
            self.priority = DEFAULT_PRIORITY[self.type]

    def __repr__(self) -> str:
        return (f"Event(id={self.event_id}, {self.type.value}, "
                f"t={self.trigger_time:.2f}, prio={self.priority}, "
                f"target={self.target_id}, cancelled={self.cancelled})")