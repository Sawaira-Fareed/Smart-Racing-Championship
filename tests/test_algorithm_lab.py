"""
Unit and UI-integration tests for Algorithm Lab traces & real-algorithm integration.

Covers:
    1. test_sort_trace_produced_by_real_function
    2. test_sort_canvas_uses_trace_not_static
    3. test_backtracking_trace_contains_real_rejections
    4. test_backtracking_failure_shows_error_not_fake
    5. test_topk_trace_from_real_top_k
    6. test_top_k_and_heapify_produce_same_result_with_trace
"""
from __future__ import annotations

import inspect
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.algorithms.backtracking_gen import (
    GenConfig, generate_track, generate_track_with_report,
)
from src.algorithms.heap_sort import heap_sort
from src.algorithms.merge_sort import merge_sort
from src.algorithms.quick_sort import quick_sort
from src.algorithms.topk import top_k, top_k_by_heapify
from src.core.track_loader import load_track
from src.game.scoring import ChampionshipEntry, championship_comparator
from src.ui.algorithm_lab import ALGO_LIST, AlgorithmLab


def _sample_entries(n: int = 10) -> list[ChampionshipEntry]:
    data = [
        (0, 85, 3, 5, 32.4),
        (1, 95, 4, 3, 31.2),
        (2, 60, 1, 12, 35.1),
        (3, 75, 2, 7, 33.8),
        (4, 90, 3, 4, 31.9),
        (5, 40, 0, 18, 38.0),
        (6, 55, 1, 14, 36.2),
        (7, 70, 2, 9, 34.0),
        (8, 80, 2, 6, 33.0),
        (9, 50, 1, 15, 37.5),
    ]
    out = []
    for rid, pts, wins, sumpos, lap in data[:n]:
        e = ChampionshipEntry(racer_id=rid)
        e.total_points = pts
        e.wins = wins
        e.sum_of_finish_positions = sumpos
        e.best_fastest_lap = lap
        out.append(e)
    return out


# ---------------------------------------------------------------------
# 1. Real sort functions populate trace=[...] directly with initial..final
# ---------------------------------------------------------------------
@pytest.mark.parametrize("sort_fn", [merge_sort, quick_sort, heap_sort])
def test_sort_trace_produced_by_real_function(sort_fn):
    entries = _sample_entries(10)
    expected, _ = sort_fn(entries, championship_comparator)

    trace: list = []
    out, returned_trace = sort_fn(entries, championship_comparator, trace=trace)
    assert returned_trace is trace
    assert len(trace) >= 2
    assert trace[0][0] == "initial"
    assert trace[-1][0] == "final"
    assert [e.racer_id for e in trace[-1][1]] == [e.racer_id for e in expected]
    assert [e.racer_id for e in out] == [e.racer_id for e in expected]


# ---------------------------------------------------------------------
# 2. _draw_sort_canvas renders from self.trace, never static self.entries
# ---------------------------------------------------------------------
def test_sort_canvas_uses_trace_not_static():
    pygame.init()
    screen = pygame.display.set_mode((1280, 800))
    g, cfg = load_track("assets/tracks/circuit_1.json")
    lab = AlgorithmLab(screen, g, cfg)

    merge_idx = next(i for i, a in enumerate(ALGO_LIST) if a[0] == "Merge Sort")
    lab.algo_idx = merge_idx
    lab._build_trace()

    # Confirm source of _draw_sort_canvas never accesses self.entries
    src = inspect.getsource(lab._draw_sort_canvas)
    assert "self.entries" not in src

    # Instrument self.trace access during _draw_sort_canvas
    rendered_arrays: list[list[int]] = []
    orig_trace = lab.trace

    class _SpyList(list):
        def __getitem__(self, idx):
            item = super().__getitem__(idx)
            rendered_arrays.append([e.racer_id for e in item[-1]])
            return item

    lab.trace = _SpyList(orig_trace)
    lab.entries = []  # Clear static entries to prove canvas does NOT rely on self.entries
    lab.step = 0
    lab._draw_sort_canvas()
    lab.step = len(orig_trace) - 1
    lab._draw_sort_canvas()

    assert len(rendered_arrays) == 2
    assert rendered_arrays[0] != rendered_arrays[1]  # Step 0 unsorted vs final sorted


# ---------------------------------------------------------------------
# 3. Backtracking trace contains real rejections from generate_track_with_report
# ---------------------------------------------------------------------
def test_backtracking_trace_contains_real_rejections():
    # Verify no fabricated +10 coordinate offsets remain in algorithm_lab.py
    lab_src = inspect.getsource(sys.modules["src.ui.algorithm_lab"])
    assert "v.x+10" not in lab_src and "v.x + 10" not in lab_src
    assert "v.y+10" not in lab_src and "v.y + 10" not in lab_src

    pygame.init()
    screen = pygame.display.set_mode((1280, 800))
    g, cfg = load_track("assets/tracks/circuit_1.json")
    lab = AlgorithmLab(screen, g, cfg)

    bt_idx = next(i for i, a in enumerate(ALGO_LIST) if a[0] == "Backtracking")
    lab.algo_idx = bt_idx
    lab._build_trace()

    assert len(lab.trace) == 6
    assert lab.trace[-1]["valid"] is True

    # Verify direct parity with generate_track_with_report
    gen_cfg = GenConfig(n_vertices=20, n_checkpoints=10, n_shortcuts=2,
                        n_fuel=2, n_nitro=2, extra_edges=8, spacing_cp=160.0, seed=0)
    track_dict, report = generate_track_with_report(gen_cfg)
    assert len(lab.trace[-1]["vertices"]) == len(track_dict["vertices"])
    assert len(report.rejected) > 0
    for rec in report.rejected:
        assert isinstance(rec.get("reason"), str) and len(rec["reason"]) > 0
    # Assert Lab Stage 4 frame also includes those real rejections (not empty/fake)
    assert len(lab.trace[3]["rejected_records"]) > 0
    for rec in lab.trace[3]["rejected_records"]:
        assert isinstance(rec.get("reason"), str) and len(rec["reason"]) > 0


# ---------------------------------------------------------------------
# 4. Backtracking failure displays error frame visibly instead of silencing
# ---------------------------------------------------------------------
def test_backtracking_failure_shows_error_not_fake(monkeypatch):
    import src.ui.algorithm_lab as lab_mod

    pygame.init()
    screen = pygame.display.set_mode((1280, 800))
    g, cfg = load_track("assets/tracks/circuit_1.json")
    lab = AlgorithmLab(screen, g, cfg)

    def _boom(_cfg):
        raise RuntimeError("forced backtracking failure")

    monkeypatch.setattr(lab_mod, "generate_track_with_report", _boom)

    bt_idx = next(i for i, a in enumerate(ALGO_LIST) if a[0] == "Backtracking")
    lab.algo_idx = bt_idx
    lab._build_trace()

    assert len(lab.trace) >= 1
    assert lab.trace[0].get("error") is True
    assert "forced backtracking failure" in lab.trace[0].get("error_msg", "")
    assert "forced backtracking failure" in lab.info.get("error", "")
    lab.draw()  # Renders error cleanly without crashing


# ---------------------------------------------------------------------
# 5. top_k trace snapshots preserve size-k max-heap invariant & match result
# ---------------------------------------------------------------------
def test_topk_trace_from_real_top_k():
    entries = _sample_entries(10)
    k = 5
    expected = top_k(entries, k, championship_comparator)

    trace: list = []
    res = top_k(entries, k, championship_comparator, trace=trace)
    assert [e.racer_id for e in res] == [e.racer_id for e in expected]
    assert len(trace) == len(entries) + 1  # n scan snapshots + 1 final
    assert trace[-1][0] == "final"
    assert [e.racer_id for e in trace[-1][1]] == [e.racer_id for e in expected]

    # Every intermediate heap snapshot obeys worst-at-root max-heap invariant (_Rev)
    for kind, _item, heap_copy in trace[:-1]:
        assert kind in ("insert", "skip")
        n_h = len(heap_copy)
        for p in range(n_h):
            for ch in (2 * p + 1, 2 * p + 2):
                if ch < n_h:
                    assert championship_comparator(heap_copy[p], heap_copy[ch]) >= 0


# ---------------------------------------------------------------------
# 6. top_k and top_k_by_heapify traces agree on final top-k result & heap order
# ---------------------------------------------------------------------
def test_top_k_and_heapify_produce_same_result_with_trace():
    entries = _sample_entries(10)
    k = 5

    t_topk: list = []
    t_heapify: list = []
    res_topk = top_k(entries, k, championship_comparator, trace=t_topk)
    res_heapify = top_k_by_heapify(entries, k, championship_comparator, trace=t_heapify)

    assert len(t_topk) > 0 and len(t_heapify) > 0
    assert [e.racer_id for e in res_topk] == [e.racer_id for e in res_heapify]
    assert [e.racer_id for e in t_topk[-1][1]] == [e.racer_id for e in t_heapify[-1][1]]

    # Every heapify/extract snapshot preserves best-at-root min-heap invariant (_BestFirst)
    for step in t_heapify[:-1]:
        heap_copy = step[2]
        n_h = len(heap_copy)
        for p in range(n_h):
            for ch in (2 * p + 1, 2 * p + 2):
                if ch < n_h:
                    assert championship_comparator(heap_copy[p], heap_copy[ch]) <= 0
        if step[0] == "extract":
            extracted_prefix = step[3]
            assert [e.racer_id for e in extracted_prefix] == [
                e.racer_id for e in res_topk[:len(extracted_prefix)]
            ]


# ---------------------------------------------------------------------
# 7. Top-k canvas box rects stay strictly inside canvas bounds (20 entries)
# ---------------------------------------------------------------------
def test_topk_canvas_boxes_within_bounds():
    pygame.init()
    screen = pygame.display.set_mode((1280, 800))
    g, cfg = load_track("assets/tracks/circuit_1.json")
    lab = AlgorithmLab(screen, g, cfg)

    topk_idx = next(i for i, a in enumerate(ALGO_LIST) if a[0] == "Top-k")
    lab.algo_idx = topk_idx
    lab._build_trace()

    # Step through heapify frame (20 entries) and final frame
    for step_idx in range(len(lab.trace)):
        lab.step = step_idx
        lab._draw_topk_canvas()
        assert len(lab.topk_box_rects) > 0
        for rect in lab.topk_box_rects:
            assert lab.canvas_inner_rect.contains(rect), (
                f"Box {rect} outside canvas {lab.canvas_inner_rect} at step {step_idx}"
            )
    # Also verify diagnostic panel is strictly below animation canvas (no overlap)
    assert lab.stats_rect.top >= lab.canvas_card_rect.bottom


# ---------------------------------------------------------------------
# 8. BFS / Dijkstra / A* step-by-step traces and trace=None equivalence
# ---------------------------------------------------------------------
def _sample_graph_for_traces():
    g, _ = load_track("assets/tracks/circuit_1.json")
    return g


def test_bfs_trace_non_empty():
    from src.algorithms.bfs import bfs
    g = _sample_graph_for_traces()
    trace: list = []
    bfs(g, 0, 5, trace=trace)
    assert len(trace) > 2
    assert trace[0][0] == "init"
    assert any(step[0] == "pop" for step in trace)
    assert trace[-1][0] == "done"


def test_dijkstra_trace_non_empty():
    from src.algorithms.dijkstra import dijkstra
    g = _sample_graph_for_traces()
    trace: list = []
    dijkstra(g, 0, 5, trace=trace)
    assert len(trace) > 2
    assert trace[0][0] == "init"
    assert any(step[0] == "pop" for step in trace)
    assert trace[-1][0] == "done"


def test_astar_trace_includes_f_values():
    from src.algorithms.astar import astar
    g = _sample_graph_for_traces()
    trace: list = []
    astar(g, 0, 5, trace=trace)
    assert len(trace) > 2
    assert trace[0][0] == "init"
    assert any(step[0] == "pop" and len(step) >= 5 for step in trace)
    assert trace[-1][0] == "done"


def test_bfs_behavior_unchanged_when_trace_none():
    from src.algorithms.bfs import bfs
    g = _sample_graph_for_traces()
    r1 = bfs(g, 0, 5)
    r2 = bfs(g, 0, 5, trace=[])
    r3 = bfs(g, 0, 5, trace=None)
    assert r1 == r2 == r3


def test_dijkstra_behavior_unchanged_when_trace_none():
    from src.algorithms.dijkstra import dijkstra
    g = _sample_graph_for_traces()
    r1 = dijkstra(g, 0, 5)
    r2 = dijkstra(g, 0, 5, trace=[])
    r3 = dijkstra(g, 0, 5, trace=None)
    assert r1 == r2 == r3


def test_astar_behavior_unchanged_when_trace_none():
    from src.algorithms.astar import astar
    g = _sample_graph_for_traces()
    r1 = astar(g, 0, 5)
    r2 = astar(g, 0, 5, trace=[])
    r3 = astar(g, 0, 5, trace=None)
    assert r1 == r2 == r3


def test_lab_renders_bfs_dijkstra_astar_step_by_step():
    pygame.init()
    screen = pygame.display.set_mode((1280, 800))
    g, cfg = load_track("assets/tracks/circuit_1.json")
    lab = AlgorithmLab(screen, g, cfg)

    for algo in ("BFS", "Dijkstra", "A*"):
        lab.algo_idx = next(i for i, a in enumerate(ALGO_LIST) if a[0] == algo)
        lab._build_trace()
        assert len(lab.trace) > 2
        assert lab.trace[0][0] == "init"
        assert lab.trace[-1][0] == "done"
        for s_idx in (0, len(lab.trace) // 2, len(lab.trace) - 1):
            lab.step = s_idx
            lab.draw()
