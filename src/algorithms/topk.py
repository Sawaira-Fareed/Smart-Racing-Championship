"""
Top-k retrieval (Act 5, Section 5.5).

Two strategies exposed:
    top_k(items, k, comparator)            -> size-k min-heap, O(n log k), O(k) space
    top_k_by_heapify(items, k, comparator) -> heapify O(n) + k extract-min O(k log n)

Both return the SAME k items in the SAME order as the first k entries
of a full sort under the same comparator.

Return value is a list of length min(k, len(items)).
"""
from __future__ import annotations

import heapq
from functools import cmp_to_key
from typing import Callable


def top_k(items: list, k: int,
          comparator: Callable[[object, object], int],
          trace: list | None = None) -> list:
    """Size-k max-heap over rank: keeps the k best items seen so far.

    Complexity: O(n log k), O(k) space.
    """
    if k <= 0 or not items:
        if trace is not None:
            trace.append(("final", []))
        return []
    k = min(k, len(items))

    # Keep the k best items in a bounded heap where the worst of the k
    # survivors stays at the top (_Rev flips comparison for Python's min-heap).
    heap: list = []
    for item in items:
        wrapped = _Rev(item, comparator)
        if len(heap) < k:
            heapq.heappush(heap, wrapped)
            action = "insert"
        elif comparator(item, heap[0].item) < 0:
            # item ranks ahead of the current worst -> replace
            heapq.heapreplace(heap, wrapped)
            action = "insert"
        else:
            action = "skip"
        if trace is not None:
            trace.append((action, item, [w.item for w in heap]))

    survivors = [w.item for w in heap]
    survivors.sort(key=cmp_to_key(comparator))
    if trace is not None:
        trace.append(("final", list(survivors)))
    return survivors


def top_k_by_heapify(items: list, k: int,
                     comparator: Callable[[object, object], int],
                     trace: list | None = None) -> list:
    """Alternative: heapify all n items in O(n), then extract best k in O(k log n).

    Uses _BestFirst so Python's min-heap keeps the #1 ranked entry at index 0.
    Complexity: O(n + k log n), O(n) space.
    """
    if k <= 0 or not items:
        if trace is not None:
            trace.append(("final", []))
        return []
    k = min(k, len(items))
    wrapped = [_BestFirst(item, comparator) for item in items]
    heapq.heapify(wrapped)            # O(n)
    if trace is not None:
        trace.append(("heapify", None, [w.item for w in wrapped]))
    out = []
    for _ in range(k):
        popped = heapq.heappop(wrapped).item   # O(log n) each
        out.append(popped)
        if trace is not None:
            trace.append(("extract", popped, [w.item for w in wrapped], list(out)))
    if trace is not None:
        trace.append(("final", list(out)))
    return out


# ----------------------------------------------------------------------
# Wrappers so we can use heapq with an int comparator
# ----------------------------------------------------------------------
class _BestFirst:
    """Direct comparator wrapper: best item floats to index 0 of heapq."""
    __slots__ = ("item", "cmp")

    def __init__(self, item, comparator):
        self.item = item
        self.cmp = comparator

    def __lt__(self, other: "_BestFirst") -> bool:
        return self.cmp(self.item, other.item) < 0

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, _BestFirst):
            return NotImplemented
        return self.cmp(self.item, other.item) == 0


class _Rev:
    """Reverse comparator wrapper: worst item floats to index 0 of heapq."""
    __slots__ = ("item", "cmp")

    def __init__(self, item, comparator):
        self.item = item
        self.cmp = comparator

    def __lt__(self, other: "_Rev") -> bool:
        return self.cmp(self.item, other.item) > 0

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, _Rev):
            return NotImplemented
        return self.cmp(self.item, other.item) == 0
