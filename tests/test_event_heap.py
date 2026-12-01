"""
Unit tests for EventHeap min-heap priority queue (Section 4.5).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.event_heap import EventHeap
from src.core.event import Event, EventType


# ---------------------------------------------------------------------
def test_order_by_trigger_priority_sequence():
    h = EventHeap()
    e_late = Event(event_id=1, type=EventType.ROAD_BLOCKAGE, trigger_time=10.0, target_id=0)
    e_early_low_prio = Event(event_id=2, type=EventType.NITRO_BOOSTER, trigger_time=5.0, target_id=0)
    e_early_high_prio = Event(event_id=3, type=EventType.ROAD_BLOCKAGE, trigger_time=5.0, target_id=0)

    h.push(e_late)
    h.push(e_early_low_prio)
    h.push(e_early_high_prio)

    # Lower trigger_time first, then lower priority number (ROAD_BLOCKAGE=1 before NITRO_BOOSTER=6)
    popped = [h.pop().event_id for _ in range(3)]
    assert popped == [3, 2, 1]


# ---------------------------------------------------------------------
def test_lazy_cancellation_ignored_at_top():
    h = EventHeap()
    h.push(Event(event_id=1, type=EventType.OIL_SPILL, trigger_time=2.0, target_id=0))
    h.push(Event(event_id=2, type=EventType.OIL_SPILL, trigger_time=4.0, target_id=0))

    assert h.cancel(1) is True
    assert h.peek_time() == 4.0
    top = h.pop()
    assert top is not None and top.event_id == 2
    assert h.is_empty()
    assert h.stats()["cancelled_skipped"] >= 1


# ---------------------------------------------------------------------
def test_simultaneous_events_use_insertion_sequence():
    h = EventHeap()
    # Same trigger_time and same EventType (same priority)
    for eid in [10, 20, 30]:
        h.push(Event(event_id=eid, type=EventType.OIL_SPILL, trigger_time=7.5, target_id=0))

    order = [h.pop().event_id for _ in range(3)]
    assert order == [10, 20, 30]


# ---------------------------------------------------------------------
def test_peek_does_not_remove():
    h = EventHeap()
    h.push(Event(event_id=5, type=EventType.SPEED_RESTRICTION, trigger_time=3.0, target_id=1))

    assert h.peek().event_id == 5
    assert h.peek_time() == 3.0
    assert len(h) == 1
    assert h.pop().event_id == 5
    assert h.is_empty()


# ---------------------------------------------------------------------
def test_empty_heap_pop_returns_none_or_raises_documented():
    h = EventHeap()
    assert h.is_empty() is True
    assert h.peek() is None
    assert h.peek_time() is None
    assert h.pop() is None
