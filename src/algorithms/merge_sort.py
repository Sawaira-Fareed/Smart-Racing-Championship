"""
Merge Sort — primary ranking (Act 5, Section 5.5).

Complexity: O(n log n) all cases, O(n) extra space, stable.

Uses the SAME comparator (championship_comparator) as Quick Sort, Heap Sort
and top-k. A trace of merges is available for the Algorithm Lab.

Signature
---------
    merge_sort(items, comparator, trace=False)
        -> (sorted_items, trace_list)

The trace list records events like:
    ("split", lo, hi)
    ("merge", lo, mid, hi)
    ("place", index, item_repr)
so the Algorithm Lab can step through.
"""
from __future__ import annotations

from typing import Callable


def merge_sort(items: list,
                comparator: Callable[[object, object], int],
                trace: bool | list | None = False) -> tuple[list, list]:
    arr = list(items)
    record = isinstance(trace, list) or bool(trace)
    trace_list: list = trace if isinstance(trace, list) else []
    if record:
        trace_list.append(("initial", list(arr)))
    _merge_sort(arr, 0, len(arr) - 1, comparator, trace_list, record)
    if record:
        trace_list.append(("final", list(arr)))
    return arr, trace_list


def _merge_sort(arr: list, lo: int, hi: int,
                cmp: Callable[[object, object], int],
                trace_list: list, trace: bool) -> None:
    if lo >= hi:
        return
    mid = (lo + hi) // 2
    if trace:
        trace_list.append(("split", lo, hi, list(arr)))
    _merge_sort(arr, lo, mid, cmp, trace_list, trace)
    _merge_sort(arr, mid + 1, hi, cmp, trace_list, trace)
    _merge(arr, lo, mid, hi, cmp, trace_list, trace)


def _merge(arr: list, lo: int, mid: int, hi: int,
           cmp: Callable[[object, object], int],
           trace_list: list, trace: bool) -> None:
    left = arr[lo:mid + 1]
    right = arr[mid + 1:hi + 1]
    i = j = 0
    k = lo
    while i < len(left) and j < len(right):
        if cmp(left[i], right[j]) <= 0:      # <= keeps stability
            arr[k] = left[i]; i += 1
        else:
            arr[k] = right[j]; j += 1
        if trace:
            trace_list.append(("place", k, (lo, hi), list(arr)))
        k += 1
    while i < len(left):
        arr[k] = left[i]; i += 1; k += 1
        if trace:
            trace_list.append(("place", k - 1, (lo, hi), list(arr)))
    while j < len(right):
        arr[k] = right[j]; j += 1; k += 1
        if trace:
            trace_list.append(("place", k - 1, (lo, hi), list(arr)))
    if trace:
        trace_list.append(("merge", lo, mid, hi, list(arr)))