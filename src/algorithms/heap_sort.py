"""
Heap Sort — third ranking implementation (Act 5, Section 5.5).

Complexity: O(n log n) all cases, in-place, NOT stable.

Implements the sift-down (max-heapify) variant:
    1. build max-heap (Floyd's O(n) build)
    2. repeatedly swap root with end and sift down

Signature matches merge_sort / quick_sort:
    heap_sort(items, comparator, trace=False) -> (sorted_items, trace)
"""
from __future__ import annotations

from typing import Callable


def heap_sort(items: list,
              comparator: Callable[[object, object], int],
              trace: bool | list | None = False) -> tuple[list, list]:
    arr = list(items)
    record = isinstance(trace, list) or bool(trace)
    trace_list: list = trace if isinstance(trace, list) else []
    if record:
        trace_list.append(("initial", list(arr)))
    n = len(arr)

    # Build max-heap
    for i in range(n // 2 - 1, -1, -1):
        _sift_down(arr, i, n, comparator, trace_list, record)

    # Extract max repeatedly
    for end in range(n - 1, 0, -1):
        arr[0], arr[end] = arr[end], arr[0]
        if record:
            trace_list.append(("swap", 0, end, (0, end), list(arr)))
        _sift_down(arr, 0, end, comparator, trace_list, record)

    if record:
        trace_list.append(("final", list(arr)))
    return arr, trace_list


def _sift_down(arr: list, root: int, size: int,
               cmp: Callable[[object, object], int],
               trace_list: list, trace: bool) -> None:
    while True:
        left = 2 * root + 1
        right = 2 * root + 2
        largest = root
        if left < size and cmp(arr[left], arr[largest]) > 0:
            largest = left
        if right < size and cmp(arr[right], arr[largest]) > 0:
            largest = right
        if largest == root:
            return
        arr[root], arr[largest] = arr[largest], arr[root]
        if trace:
            trace_list.append(("swap", root, largest, (0, max(0, size - 1)), list(arr)))
        root = largest