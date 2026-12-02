"""
Shared helpers for all 5 experiments:
    - warm-up + N timed runs (mean, median, stddev)
    - CSV writer
    - deterministic input generators
    - simple ASCII table printer for quick inspection

All timing uses time.perf_counter(); rendering and I/O excluded from
timed regions. See Section 7 of the project spec.
"""
from __future__ import annotations

import csv
import os
import statistics
import time
from dataclasses import dataclass, field
from typing import Callable

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


# ---------------------------------------------------------------------
# Timing harness
# ---------------------------------------------------------------------
@dataclass
class TimingResult:
    name: str
    n_runs: int
    mean_s: float
    median_s: float
    stddev_s: float
    min_s: float
    max_s: float
    extra: dict = field(default_factory=dict)


def time_runs(name: str, fn: Callable[[], object],
              warmup: int = 2, runs: int = 5) -> TimingResult:
    """Run fn() warmup + runs times, return timing statistics.

    fn should return a dict of counters we can merge into `extra`.
    """
    # warm-up (results discarded)
    last_result = None
    for _ in range(warmup):
        last_result = fn()

    samples: list[float] = []
    for _ in range(runs):
        t0 = time.perf_counter()
        last_result = fn()
        samples.append(time.perf_counter() - t0)

    extra = last_result if isinstance(last_result, dict) else {}
    return TimingResult(
        name=name,
        n_runs=runs,
        mean_s=statistics.mean(samples),
        median_s=statistics.median(samples),
        stddev_s=statistics.stdev(samples) if len(samples) > 1 else 0.0,
        min_s=min(samples),
        max_s=max(samples),
        extra=extra,
    )


# ---------------------------------------------------------------------
# CSV output
# ---------------------------------------------------------------------
def write_csv(filename: str, rows: list[dict]) -> str:
    """Write list-of-dicts to experiments/results/<filename>."""
    path = os.path.join(RESULTS_DIR, filename)
    if not rows:
        open(path, "w").close()
        return path
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def print_table(rows: list[dict], max_cols: int = 8) -> None:
    if not rows:
        return
    cols = list(rows[0].keys())[:max_cols]
    widths = {c: max(len(c), max(len(f"{r[c]}") for r in rows))
              for c in cols}
    sep = "  "
    header = sep.join(c.ljust(widths[c]) for c in cols)
    print(header)
    print("-" * len(header))
    for r in rows:
        print(sep.join(f"{r[c]}".ljust(widths[c]) for c in cols))


# ---------------------------------------------------------------------
# Input generators
# ---------------------------------------------------------------------
def make_graph(v: int, e: int, seed: int = 0, extra_edges_offset: bool = False):
    """Generate a connected undirected Graph with V vertices, E edges.

    Starts with a random spanning tree (V-1 edges) then adds random edges
    until E edges exist. Distances assigned deterministically from seed and
    always satisfy edge.distance >= euclidean(u, v) for A* admissibility.
    Vertex coordinates in [0, 1000]x[0, 700].
    """
    import math
    import random
    from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType

    rng = random.Random(seed)
    if v < 2:
        raise ValueError("v >= 2")
    if e < v - 1:
        raise ValueError("e >= v - 1 (need connectivity)")
    max_e = v * (v - 1) // 2
    if e > max_e:
        raise ValueError(f"e <= {max_e} for undirected simple graph")

    g = Graph()
    for i in range(v):
        g.add_vertex(Vertex(
            id=i, x=rng.uniform(0, 1000), y=rng.uniform(0, 700),
            type=VertexType.INTERSECTION,
        ))

    # spanning tree
    existing: set[tuple[int, int]] = set()
    eid = 0
    for i in range(1, v):
        parent = rng.randint(0, i - 1)
        _add_edge(g, eid, parent, i, rng)
        existing.add((parent, i))
        existing.add((i, parent))
        eid += 1

    # extras
    attempts = 0
    while len(g.edges) < e and attempts < 100 * e:
        attempts += 1
        a = rng.randint(0, v - 1)
        b = rng.randint(0, v - 1)
        if a == b or (a, b) in existing:
            continue
        _add_edge(g, eid, a, b, rng)
        existing.add((a, b))
        existing.add((b, a))
        eid += 1

    for edge in g.edges.values():
        v1 = g.vertices[edge.from_vertex]
        v2 = g.vertices[edge.to_vertex]
        euclid = math.hypot(v1.x - v2.x, v1.y - v2.y)
        if edge.distance < euclid:
            print(
                f"[WARNING] make_graph: edge {edge.id} distance "
                f"{edge.distance} < euclidean {euclid}"
            )
        assert edge.distance >= euclid, (
            f"Edge {edge.id} violates distance >= euclidean: "
            f"{edge.distance} < {euclid}"
        )

    return g


def _add_edge(g, eid, a, b, rng):
    import math
    from src.core.graph import Edge, EdgeStatus
    va, vb = g.vertices[a], g.vertices[b]
    euclid = math.hypot(va.x - vb.x, va.y - vb.y)
    edge_distance = max(euclid, rng.uniform(50, 300))
    g.add_edge(Edge(
        id=eid, from_vertex=a, to_vertex=b,
        distance=edge_distance,
        base_time=rng.uniform(1.0, 5.0),
        fuel_cost=rng.uniform(2, 15),
        difficulty=rng.randint(1, 5),
        status=EdgeStatus.OPEN,
        is_shortcut=False,
        directed=False,
    ))


def make_entries(n: int, shape: str = "random", seed: int = 0):
    """Generate ChampionshipEntry list with a specific statistical shape."""
    import random
    from src.game.scoring import ChampionshipEntry

    rng = random.Random(seed)
    entries = []
    for i in range(n):
        e = ChampionshipEntry(racer_id=i)
        if shape == "random":
            e.total_points = rng.randint(0, 200)
            e.wins = rng.randint(0, 5)
            e.sum_of_finish_positions = rng.randint(3, 60)
            e.best_fastest_lap = rng.uniform(20.0, 90.0)
        elif shape == "sorted":
            e.total_points = i
            e.wins = i // 10
            e.sum_of_finish_positions = 100 - i
            e.best_fastest_lap = 20.0 + i * 0.1
        elif shape == "reverse":
            e.total_points = n - i
            e.wins = (n - i) // 10
            e.sum_of_finish_positions = i
            e.best_fastest_lap = 20.0 + (n - i) * 0.1
        elif shape == "duplicates":
            e.total_points = 100
            e.wins = 2
            e.sum_of_finish_positions = 20
            e.best_fastest_lap = 40.0
        elif shape == "single":
            if n != 1:
                raise ValueError("shape=single requires n=1")
        else:
            raise ValueError(f"unknown shape {shape}")
        entries.append(e)
    return entries