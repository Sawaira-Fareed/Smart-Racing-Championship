"""
Min-heap priority queue for race events (Section 4.5).

Key: (trigger_time, priority, insertion_sequence)
  - Lower trigger_time fires first.
  - Lower priority number fires first when trigger times tie.
  - Lower insertion_sequence breaks remaining ties (deterministic).

Lazy deletion:
  Cancelling an event marks event.cancelled = True and leaves it in the
  heap. When it reaches the top, pop() discards it and continues. This
  trades O(n) memory for O(1) cancellation; documented in the report.

Complexity:
  push    O(log n)
  pop     O(log n) amortized (plus O(c) skipped cancelled entries)
  peek    O(1) amortized (plus O(c) skipped cancelled entries)
"""
from __future__ import annotations

import heapq
from typing import Optional

from src.core.event import Event


class EventHeap:
    def __init__(self) -> None:
        # Heap entries: (trigger_time, priority, insertion_sequence, event_id)
        # We store the event_id, not the Event itself, so that mutating
        # event.cancelled doesn't corrupt the heap ordering.
        self._heap: list[tuple[float, int, int, int]] = []
        self._events: dict[int, Event] = {}
        self._sequence: int = 0
        self._discarded_cancelled: int = 0   # counter for the report

    # ----------------------------------------------------------------
    # Insertion
    # ----------------------------------------------------------------
    def push(self, event: Event) -> None:
        """Insert an event. Overwrites any prior event with the same id."""
        event.insertion_sequence = self._sequence
        self._sequence += 1
        self._events[event.event_id] = event
        heapq.heappush(
            self._heap,
            (event.trigger_time, event.priority,
             event.insertion_sequence, event.event_id),
        )

    # ----------------------------------------------------------------
    # Lazy cancellation
    # ----------------------------------------------------------------
    def cancel(self, event_id: int) -> bool:
        """Mark an event cancelled without removing it from the heap."""
        ev = self._events.get(event_id)
        if ev is None:
            return False
        ev.cancelled = True
        return True

    # ----------------------------------------------------------------
    # Access
    # ----------------------------------------------------------------
    def is_empty(self) -> bool:
        return self._peek_entry() is None

    def peek(self) -> Optional[Event]:
        entry = self._peek_entry()
        return None if entry is None else self._events[entry[3]]

    def pop(self) -> Optional[Event]:
        """Pop the next non-cancelled event, discarding cancelled ones."""
        while self._heap:
            entry = heapq.heappop(self._heap)
            ev = self._events.pop(entry[3], None)
            if ev is None:
                continue
            if ev.cancelled:
                self._discarded_cancelled += 1
                continue
            return ev
        return None

    def peek_time(self) -> Optional[float]:
        entry = self._peek_entry()
        return None if entry is None else entry[0]

    def __len__(self) -> int:
        return sum(1 for e in self._events.values() if not e.cancelled)

    # ----------------------------------------------------------------
    # Diagnostics for the report / Algorithm Lab
    # ----------------------------------------------------------------
    def stats(self) -> dict:
        return {
            "live_events": len(self),
            "heap_size": len(self._heap),
            "cancelled_skipped": self._discarded_cancelled,
            "sequence_next": self._sequence,
        }

    # ----------------------------------------------------------------
    def _peek_entry(self) -> Optional[tuple[float, int, int, int]]:
        while self._heap:
            entry = self._heap[0]
            ev = self._events.get(entry[3])
            if ev is not None and not ev.cancelled:
                return entry
            heapq.heappop(self._heap)
            if ev is not None and ev.cancelled:
                self._discarded_cancelled += 1
        return None