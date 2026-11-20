"""
Quick Sort — alternative ranking (Act 5, Section 5.5).

Complexity: O(n log n) average, O(n^2) worst case.
Pivot: middle element (deterministic — no randomness, since the project
requires deterministic AI and experiments).

Partition: three-way (Dutch national flag) so duplicate-heavy inputs
don't degrade to O(n^2) on equal elements. This matters for the
duplicate-heavy input test in Experiment 5.

Signature matches merge_sort:
    quick_sort(items, comparator, trace=False) -> (sorted_items, trace)
"""
from __future__ import annotations

from typing import Callable


def quick_sort(items: list,
               comparator: Callable[[object, object], int],
               trace: bool = False) -> tuple[list, list]:
    arr = list(items)
    trace_list: list = []
    _quick_sort(arr, 0, len(arr) - 1, comparator, trace_list, trace)
    return arr, trace_list


def _quick_sort(arr: list, lo: int, hi: int,
                cmp: Callable[[object, object], int],
                trace_list: list, trace: bool) -> None:
    if lo >= hi:
        return
    lt, gt = _partition_three_way(arr, lo, hi, cmp, trace_list, trace)
    if trace:
        trace_list.append(("partition", lo, hi, lt, gt))
    _quick_sort(arr, lo, lt - 1, cmp, trace_list, trace)
    _quick_sort(arr, gt + 1, hi, cmp, trace_list, trace)


def _partition_three_way(arr: list, lo: int, hi: int,
                         cmp: Callable[[object, object], int],
                         trace_list: list, trace: bool) -> tuple[int, int]:
    """Dutch national flag partition around pivot = arr[mid].

    Returns (lt, gt) such that:
        arr[lo..lt-1] < pivot
        arr[lt..gt]   == pivot
        arr[gt+1..hi] > pivot
    """
    mid = (lo + hi) // 2
    pivot = arr[mid]
    lt, i, gt = lo, lo, hi
    while i <= gt:
        c = cmp(arr[i], pivot)
        if c < 0:
            arr[lt], arr[i] = arr[i], arr[lt]
            if trace:
                trace_list.append(("swap", lt, i))
            lt += 1; i += 1
        elif c > 0:
            arr[i], arr[gt] = arr[gt], arr[i]
            if trace:
                trace_list.append(("swap", i, gt))
            gt -= 1
        else:
            i += 1
    return lt, gt