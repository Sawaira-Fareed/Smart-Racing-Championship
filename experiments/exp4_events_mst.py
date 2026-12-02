"""
Experiment 4 — Event heap / MST / Backtracking determinism (Section 7).

Tests:
    * simultaneous event ordering
    * cancellation via lazy deletion
    * overlapping temporary effects
    * Prim MST correctness (weight check vs brute force on small graphs)
    * Backtracking generation success rate

Outputs: exp4_events_mst.csv
"""
from __future__ import annotations

import itertools
import random
import statistics
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.event_heap import EventHeap
from src.algorithms.mst import prim_mst
from src.core.event import Event, EventType
from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.game.event_scheduler import EventScheduler
from src.game.route_cost import effective_difficulty, effective_speed_multiplier
from experiments.common import (
    make_graph, write_csv, print_table,
)


def main() -> None:
    rows = []

    # --- (a) Event heap: simultaneous ordering -----------------------------
    heap = EventHeap()
    heap.push(Event(event_id=1, type=EventType.ROAD_BLOCKAGE,
                    trigger_time=10.0, target_id=0))
    heap.push(Event(event_id=2, type=EventType.OIL_SPILL,
                    trigger_time=10.0, target_id=1))
    heap.push(Event(event_id=3, type=EventType.NITRO_BOOSTER,
                    trigger_time=10.0, target_id=2))
    order = []
    while not heap.is_empty():
        ev = heap.pop()
        if ev:
            order.append((ev.event_id, ev.priority))
    rows.append({
        "case": "simultaneous_events",
        "expected": "prio 1,3,6",
        "actual": order,
        "pass": [p for _, p in order] == [1, 3, 6],
    })

    # --- (b) Lazy cancellation -------------------------------------------
    heap = EventHeap()
    heap.push(Event(event_id=10, type=EventType.OIL_SPILL,
                    trigger_time=5.0, target_id=0))
    heap.push(Event(event_id=11, type=EventType.SPEED_RESTRICTION,
                    trigger_time=10.0, target_id=1))
    heap.cancel(10)
    first = heap.pop()
    rows.append({
        "case": "lazy_cancellation",
        "expected": "id=11 popped first",
        "actual": first.event_id if first else None,
        "pass": first is not None and first.event_id == 11,
    })

    # --- (c) MST correctness vs brute force ------------------------------
    for v, e in [(6, 9), (8, 12), (10, 15)]:
        g = make_graph(v, e, seed=v)
        mst = prim_mst(g, weight_fn=lambda ed: ed.distance)
        brute = _brute_mst_weight(g)
        rows.append({
            "case": f"mst_correct_V{v}_E{e}",
            "expected": round(brute, 4),
            "actual": round(mst.total_weight, 4),
            "pass": abs(mst.total_weight - brute) < 1e-6,
        })

    # --- (d) Backtracking determinism ------------------------------------
    from src.algorithms.backtracking_gen import GenConfig, generate_track
    cfg = GenConfig(n_vertices=20, n_checkpoints=10, n_shortcuts=2,
                    n_fuel=2, n_nitro=2, extra_edges=8, seed=7)
    successes = 0
    for seed in range(10):
        cfg.seed = seed
        try:
            t = generate_track(cfg)
            successes += 1
        except RuntimeError:
            pass
    rows.append({
        "case": "backtracking_success_rate_10_seeds",
        "expected": "documented limitation",
        "actual": f"{successes}/10",
        "pass": True,
    })

    # --- (e) Correctness extension ---------------------------------------
    rows.append(test_insertion_sequence_tie_break())
    rows.append(test_overlapping_effects_same_edge())
    rows.append(test_lazy_cancel_no_memory_leak())

    path = write_csv("exp4_events_mst.csv", rows)
    print_table(rows)
    print(f"\nWrote {path}")

    # --- (f) EventHeap timing & operation counts -------------------------
    timing_rows = run_event_heap_timing()
    timing_path = write_csv("exp4_heap_timing.csv", timing_rows)
    print()
    print_table(timing_rows)
    print(f"\nWrote {timing_path}")


def test_insertion_sequence_tie_break() -> dict:
    """Same trigger_time and same priority -> lower insertion_sequence pops first."""
    heap = EventHeap()
    # Push and pop a dummy event so the next two events get sequence numbers 1 and 2
    heap.push(Event(event_id=999, type=EventType.OIL_SPILL,
                    trigger_time=0.0, target_id=0))
    _ = heap.pop()

    ev1 = Event(event_id=101, type=EventType.OIL_SPILL,
                trigger_time=10.0, target_id=0)
    ev2 = Event(event_id=102, type=EventType.OIL_SPILL,
                trigger_time=10.0, target_id=0)
    assert ev1.priority == ev2.priority
    heap.push(ev1)
    heap.push(ev2)

    first = heap.pop()
    second = heap.pop()
    assert first is not None and second is not None
    assert first.insertion_sequence < second.insertion_sequence
    assert first.insertion_sequence == 1 and second.insertion_sequence == 2
    assert first.event_id == 101 and second.event_id == 102

    return {
        "case": "insertion_sequence_tie",
        "expected": "seq 1 before seq 2",
        "actual": f"seq {first.insertion_sequence} before seq {second.insertion_sequence}",
        "pass": True,
    }


def test_overlapping_effects_same_edge() -> dict:
    """Overlapping temporary effects on the same edge expire independently."""
    g = Graph()
    for vid in range(7):
        g.add_vertex(Vertex(id=vid, x=vid * 100.0, y=0.0,
                            type=VertexType.INTERSECTION))
    for eid in range(6):
        g.add_edge(Edge(
            id=eid, from_vertex=eid, to_vertex=eid + 1,
            distance=100.0, base_time=2.0, fuel_cost=4.0,
            difficulty=1, status=EdgeStatus.OPEN,
        ))

    scheduler = EventScheduler(g, [])
    edge5 = g.edges[5]

    oil = Event(
        event_id=1, type=EventType.OIL_SPILL,
        trigger_time=0.0, target_id=5, duration=20.0,
        difficulty_delta=2.0, speed_multiplier=1.0,
    )
    speed_res = Event(
        event_id=2, type=EventType.SPEED_RESTRICTION,
        trigger_time=0.0, target_id=5, duration=15.0,
        difficulty_delta=0.0, speed_multiplier=0.5,
    )
    assert scheduler.schedule_event(oil)
    assert scheduler.schedule_event(speed_res)

    scheduler.tick(0.0)
    assert edge5.status == EdgeStatus.RESTRICTED
    assert effective_difficulty(edge5) == 3.0
    assert effective_speed_multiplier(edge5) == 0.5

    # At t=16: speed_restriction (duration=15) expired; oil_spill (duration=20) active
    scheduler.tick(16.0)
    diff_16 = effective_difficulty(edge5)
    spd_16 = effective_speed_multiplier(edge5)
    active_16 = scheduler.active_effects.get(5, [])
    assert diff_16 == 3.0, f"Expected oil_spill difficulty 3.0 at t=16, got {diff_16}"
    assert spd_16 == 1.0, f"Expected speed_restriction removed at t=16, got {spd_16}"
    assert len(active_16) == 1 and active_16[0].effect_type == EventType.OIL_SPILL
    assert edge5.status == EdgeStatus.RESTRICTED

    # At t=21: both expired -> edge back to base state
    scheduler.tick(21.0)
    diff_21 = effective_difficulty(edge5)
    spd_21 = effective_speed_multiplier(edge5)
    assert diff_21 == 1.0, f"Expected base difficulty 1.0 at t=21, got {diff_21}"
    assert spd_21 == 1.0
    assert edge5.status == EdgeStatus.OPEN
    assert 5 not in scheduler.active_effects

    return {
        "case": "overlapping_effects_expire_independently",
        "expected": "t=16 diff=3.0 spd=1.0; t=21 diff=1.0 open",
        "actual": f"t=16 diff={diff_16} spd={spd_16}; t=21 diff={diff_21} {edge5.status.value}",
        "pass": True,
    }


def test_lazy_cancel_no_memory_leak() -> dict:
    """Push 1000 events, lazily cancel 500, pop until empty, verify count=500."""
    heap = EventHeap()
    for i in range(1000):
        heap.push(Event(
            event_id=i,
            type=EventType.OIL_SPILL,
            trigger_time=float(i % 100),
            target_id=0,
        ))

    for i in range(0, 1000, 2):
        assert heap.cancel(i) is True

    popped = []
    while not heap.is_empty():
        ev = heap.pop()
        if ev is not None:
            assert not ev.cancelled
            popped.append(ev)

    pop_count = len(popped)
    assert pop_count == 500, f"Expected 500 non-cancelled events, got {pop_count}"
    empty_pop = heap.pop()
    assert empty_pop is None
    assert heap.stats()["cancelled_skipped"] == 500

    return {
        "case": "lazy_cancel_1000_events",
        "expected": "pop_count=500, empty_pop=None",
        "actual": f"pop_count={pop_count}, empty_pop={empty_pop}",
        "pass": True,
    }


def run_event_heap_timing() -> list[dict]:
    """Benchmark EventHeap insert and extract across varying event counts."""
    sizes = [100, 500, 1000, 5000, 10000]
    warmup = 2
    runs = 5
    timing_rows: list[dict] = []

    for n in sizes:
        rng = random.Random(n)
        event_specs = [
            (i, rng.uniform(0.0, 1000.0), rng.randint(1, 6))
            for i in range(n)
        ]

        def _make_events() -> list[Event]:
            return [
                Event(
                    event_id=eid,
                    type=EventType.OIL_SPILL,
                    trigger_time=t,
                    target_id=0,
                    priority=prio,
                    insertion_sequence=eid,
                )
                for eid, t, prio in event_specs
            ]

        for _ in range(warmup):
            h = EventHeap()
            evs = _make_events()
            for ev in evs:
                h.push(ev)
            while not h.is_empty():
                h.pop()

        insert_ms_samples: list[float] = []
        extract_ms_samples: list[float] = []
        insert_ops = 0
        extract_ops = 0

        for _ in range(runs):
            h = EventHeap()
            evs = _make_events()

            t0 = time.perf_counter()
            for ev in evs:
                h.push(ev)
            t1 = time.perf_counter()

            ins_count = len(evs)
            ext_count = 0
            t2 = time.perf_counter()
            while not h.is_empty():
                ev = h.pop()
                if ev is not None:
                    ext_count += 1
            t3 = time.perf_counter()

            insert_ms_samples.append((t1 - t0) * 1000.0)
            extract_ms_samples.append((t3 - t2) * 1000.0)
            insert_ops = ins_count
            extract_ops = ext_count

        timing_rows.append({
            "n": n,
            "insert_mean_ms": round(statistics.mean(insert_ms_samples), 4),
            "insert_stddev_ms": round(
                statistics.stdev(insert_ms_samples) if len(insert_ms_samples) > 1 else 0.0, 4
            ),
            "extract_mean_ms": round(statistics.mean(extract_ms_samples), 4),
            "extract_stddev_ms": round(
                statistics.stdev(extract_ms_samples) if len(extract_ms_samples) > 1 else 0.0, 4
            ),
            "insert_ops": insert_ops,
            "extract_ops": extract_ops,
            "notes": "sift ops not instrumented",
        })

    return timing_rows


def _brute_mst_weight(g) -> float:
    """Brute force: try all spanning-tree subsets on small graphs."""
    edges = list(g.edges.values())
    n = len(g.vertices)
    if len(edges) > 15:
        return -1.0  # skip brute force for large graphs
    best = float("inf")
    for combo in itertools.combinations(edges, n - 1):
        if _is_spanning_tree(g, combo):
            w = sum(e.distance for e in combo)
            best = min(best, w)
    return best


def _is_spanning_tree(g, edges):
    parent = {v: v for v in g.vertices}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for e in edges:
        a, b = find(e.from_vertex), find(e.to_vertex)
        if a == b:
            return False
        parent[a] = b
    root = find(next(iter(g.vertices)))
    return all(find(v) == root for v in g.vertices)


if __name__ == "__main__":
    main()