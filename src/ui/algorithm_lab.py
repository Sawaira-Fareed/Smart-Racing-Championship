"""
Screen 4 — Algorithm Lab (Section 2.1).

Interactive step-through visualization for all 14 course algorithms, using the
EXACT implementations that gameplay and tests call:
    Traversal:     BFS, DFS
    Pathfinding:   Dijkstra, A*
    Dynamic:       Event Heap
    Resources:     0/1 Knapsack DP, Refuel DP, Greedy Heuristic
    Graph:         Prim's MST, Backtracking Track Generator
    Sorting:       Merge Sort, Quick Sort, Heap Sort, Top-k Retrieval

Design System: Soft Neomorphic Lilac (Theme System) with responsive playback controls,
interactive algorithm selector, fit-to-canvas rendering, and real-time statistics.
"""
from __future__ import annotations

import math
import random
import time
from typing import Callable, Any

import pygame

# --- Real Algorithm Imports from src.algorithms (NEVER Reimplemented) ---
from src.algorithms.astar import astar
from src.algorithms.bfs import bfs
from src.algorithms.dfs import dfs
from src.algorithms.dijkstra import dijkstra
from src.algorithms.event_heap import EventHeap
from src.algorithms.heap_sort import heap_sort
from src.algorithms.merge_sort import merge_sort
from src.algorithms.quick_sort import quick_sort
from src.algorithms.knapsack_dp import knapsack_dp, PickupItem, detour_cost_scalar
from src.algorithms.refuel_dp import refuel_dp, RefuelPlan
from src.algorithms.knapsack_greedy import knapsack_greedy
from src.algorithms.mst import prim_mst, MSTResult
from src.algorithms.backtracking_gen import (
    generate_track, generate_track_with_report, GenConfig, LAST_GEN_REPORT,
)
from src.algorithms.topk import top_k, top_k_by_heapify

from src.core.event import Event, EventType
from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.core.track_loader import build_graph_from_dict
from src.game.scoring import ChampionshipEntry, championship_comparator
from src.ui import theme as T
from src.utils import constants as C
from src.utils import drawing as D
from src.utils.validators import validate_graph


# ---------------------------------------------------------------------
# Algorithm Registry with Category Groupings
# ---------------------------------------------------------------------
ALGO_LIST: list[tuple[str, str, str]] = [
    # (name, builder_key, category)
    ("BFS",          "build_bfs_trace",          "TRAVERSAL"),
    ("DFS",          "build_dfs_trace",          "TRAVERSAL"),
    ("Dijkstra",     "build_dijkstra_trace",     "PATHFINDING"),
    ("A*",           "build_astar_trace",        "PATHFINDING"),
    ("Event Heap",   "build_event_heap_trace",   "DYNAMIC"),
    ("Knapsack DP",  "build_knapsack_trace",     "RESOURCES"),
    ("Refuel DP",    "build_refuel_trace",       "RESOURCES"),
    ("Greedy",       "build_greedy_trace",       "RESOURCES"),
    ("Prim MST",     "build_mst_trace",          "GRAPH"),
    ("Backtracking", "build_backtracking_trace", "GRAPH"),
    ("Merge Sort",   "build_merge_trace",        "SORTING"),
    ("Quick Sort",   "build_quick_trace",        "SORTING"),
    ("Heap Sort",    "build_heap_trace",         "SORTING"),
    ("Top-k",        "build_topk_trace",         "SORTING"),
]

CATEGORY_ORDER = ["TRAVERSAL", "PATHFINDING", "DYNAMIC", "RESOURCES", "GRAPH", "SORTING"]


class AlgorithmLab:
    def __init__(self, screen: pygame.Surface, graph: Graph, config: dict,
                 on_action: Callable[[str], None] | None = None) -> None:
        self.screen = screen
        self.graph = graph
        self.config = config
        self.on_action = on_action

        # Fonts
        self.fonts = T.get_fonts()
        self.font_xs = pygame.font.SysFont("segoe ui", 12)
        self.font_s = pygame.font.SysFont("segoe ui", 14)
        self.font_s_bold = pygame.font.SysFont("segoe ui", 14, bold=True)
        self.font_m = pygame.font.SysFont("segoe ui", 17, bold=True)
        self.font_l = pygame.font.SysFont("segoe ui", 22, bold=True)
        self.font_code = pygame.font.SysFont("consolas", 14)
        self.font_diag = pygame.font.SysFont("consolas", 16)

        # State
        self.algo_idx: int = 0
        self.step: int = 0
        self.trace: list[Any] = []
        self.info: dict[str, Any] = {}
        self.entries: list[ChampionshipEntry] = []
        self.topk_box_rects: list[pygame.Rect] = []

        # Playback
        self.playing: bool = False
        self.play_timer: float = 0.0
        self.speed_options: list[float] = [0.5, 1.0, 2.0]
        self.speed_idx: int = 1  # 1.0x default

        # UI & Sidebar
        self.sidebar_scroll_y: float = 0.0
        self.hover_states: dict[str, float] = {}

        # Screen areas: Top ~65% canvas, Bottom ~20% diagnostic panel, Bottom ~15% controls
        self.top_bar_rect = pygame.Rect(0, 0, C.SCREEN_WIDTH, 72)
        self.sidebar_rect = pygame.Rect(20, 82, 280, 702)
        self.canvas_card_rect = pygame.Rect(316, 82, 944, 456)
        self.canvas_inner_rect = self.canvas_card_rect.inflate(-16, -16)
        self.stats_rect = pygame.Rect(316, 548, 944, 134)
        self.controls_rect = pygame.Rect(316, 692, 944, 92)

        # Build initial trace
        self._build_trace()

    # ------------------------------------------------------------------
    @property
    def algo_name(self) -> str:
        item = ALGO_LIST[self.algo_idx]
        return item[0] if isinstance(item, (tuple, list)) else str(item)

    # ------------------------------------------------------------------
    def _build_trace(self) -> None:
        """Dispatch to real algorithm builders and reset playback state."""
        self.step = 0
        self.playing = False
        self.play_timer = 0.0
        self.trace = []
        self.info = {}

        name = self.algo_name
        g = self.graph
        start = self.config.get("start_vertex", 0)
        cps = self.config.get("mandatory_checkpoints", [])
        target = cps[-1] if cps else start

        t0 = time.perf_counter()

        if name == "BFS":
            trace: list = []
            r = bfs(g, start, target, trace=trace)
            self.trace = trace
            self.info = {
                "algorithm": "Breadth-First Search (Unweighted Shortest Path)",
                "visited": r.visited_count,
                "examined_edges": r.examined_edges,
                "path_edges": r.edge_count,
                "path": r.path,
                "complexity": "O(V + E) time, O(V) queue space",
                "extra": f"Path length: {len(r.path)} nodes",
            }

        elif name == "DFS":
            r = dfs(g, start, trace=True)
            self.trace = [(v, i) for i, v in enumerate(r.trace)]
            self.info = {
                "algorithm": "Depth-First Search (Cycle & Component Detection)",
                "visited": len(r.order),
                "cycles": "Yes" if r.has_cycle else "No",
                "back_edges": len(r.back_edges),
                "complexity": "O(V + E) time, O(V) recursion stack",
                "extra": f"Cycles detected: {r.has_cycle} ({len(r.back_edges)} back edges)",
            }

        elif name == "Dijkstra":
            trace = []
            r = dijkstra(g, start, target, preset="balanced", trace=trace)
            self.trace = trace
            self.info = {
                "algorithm": "Dijkstra's Algorithm (Min-Heap Shortest Path)",
                "cost": f"{r.cost:.2f} s",
                "expanded": r.expanded_vertices,
                "relaxed": r.relaxed_edges,
                "heap_ops": r.heap_operations,
                "path": r.path,
                "complexity": "O(E log V) with binary heap",
                "extra": f"Optimal route cost: {r.cost:.2f}s",
            }

        elif name == "A*":
            trace = []
            r = astar(g, start, target, preset="balanced", trace=trace)
            self.trace = trace
            self.info = {
                "algorithm": "A* Search (Admissible Euclidean Distance Heuristic)",
                "cost": f"{r.cost:.2f} s",
                "expanded": r.expanded_vertices,
                "relaxed": r.relaxed_edges,
                "heap_ops": r.heap_operations,
                "path": r.path,
                "complexity": "O(E log V) worst-case, guided exploration",
                "extra": f"Route cost: {r.cost:.2f}s | Path: {len(r.path)} nodes",
            }

        elif name in ("Event Heap", "EventHeap"):
            self.trace = _simulate_event_heap()
            self.info = {
                "algorithm": "Event Priority Queue (Binary Min-Heap)",
                "events_scheduled": 5,
                "heap_ops": 10,
                "strategy": "Min-heap ordered by (trigger_time, priority, event_id)",
                "complexity": "O(log N) push/pop, O(1) peek",
                "extra": "Deterministic tie-breaking on simultaneous hazards",
            }

        elif name == "Knapsack DP":
            self._build_knapsack_trace()

        elif name == "Refuel DP":
            self._build_refuel_trace()

        elif name == "Greedy":
            self._build_greedy_trace()

        elif name == "Prim MST":
            self._build_mst_trace()

        elif name == "Backtracking":
            self._build_backtracking_trace()

        elif name in ("Merge Sort", "Quick Sort", "Heap Sort", "Merge", "Quick", "Heap"):
            self._build_sort_trace(name)

        elif name == "Top-k":
            self._build_topk_trace()

        dt_ms = (time.perf_counter() - t0) * 1000.0
        self.info["execution_time"] = f"{dt_ms:.2f} ms"

        if not self.trace:
            self.trace = [("ready", 0)]

    # ------------------------------------------------------------------
    # Spec §6 New Algorithm Trace Builders
    # ------------------------------------------------------------------
    def _build_knapsack_trace(self) -> None:
        """0/1 Knapsack DP (Spec §5.3, Problem A)."""
        # Small deterministic candidate item set
        items = [
            PickupItem(item_id=0, cost=6, value=30),  # A
            PickupItem(item_id=1, cost=5, value=24),  # B
            PickupItem(item_id=2, cost=5, value=24),  # C
            PickupItem(item_id=3, cost=5, value=20),  # D
            PickupItem(item_id=4, cost=5, value=15),  # E
        ]
        budget = 10
        # Call the real implementation with keep_table=True
        res = knapsack_dp(items, budget=budget, keep_table=True)

        frames = []
        dp = res.dp_table
        m = len(items)

        # Initial frame
        frames.append({
            "stage": "init",
            "active_cell": (0, 0),
            "source_cells": [],
            "current_item": None,
            "selected": [],
            "items": items,
            "budget": budget,
            "dp": [[0] * (budget + 1) for _ in range(m + 1)],
            "note": "Initialize DP table dp[i][b] = 0 for base capacity 0..B",
        })

        # Stepping frames for computing the table
        running_dp = [[0] * (budget + 1) for _ in range(m + 1)]
        for i in range(1, m + 1):
            it = items[i - 1]
            for b in range(budget + 1):
                running_dp[i][b] = dp[i][b]
                sources = [(i - 1, b)]
                if it.cost <= b:
                    sources.append((i - 1, b - it.cost))
                frames.append({
                    "stage": "compute",
                    "active_cell": (i, b),
                    "source_cells": sources,
                    "current_item": it,
                    "selected": [],
                    "items": items,
                    "budget": budget,
                    "dp": [row[:] for row in running_dp],
                    "note": f"Item {chr(65 + it.item_id)} (c={it.cost}, v={it.value}) @ cap {b} -> val={dp[i][b]}",
                })

        # Reconstruction frames
        rec_selected = []
        b = budget
        for i in range(m, 0, -1):
            it = items[i - 1]
            chosen = (dp[i][b] != dp[i - 1][b])
            if chosen:
                rec_selected.append(it)
                b -= it.cost
            frames.append({
                "stage": "reconstruct",
                "active_cell": (i, b),
                "source_cells": [(i - 1, b)],
                "current_item": it,
                "selected": [it.item_id for it in rec_selected],
                "items": items,
                "budget": budget,
                "dp": dp,
                "note": f"Backtrack i={i}: Item {chr(65 + it.item_id)} {'SELECTED' if chosen else 'SKIPPED'}",
            })

        # Final frame
        frames.append({
            "stage": "final",
            "active_cell": (m, budget),
            "source_cells": [],
            "current_item": None,
            "selected": [it.item_id for it in res.selected],
            "items": items,
            "budget": budget,
            "dp": dp,
            "note": f"Optimal Solution: Selected {[chr(65+it.item_id) for it in res.selected]} | Value: {res.total_value} | Cost: {res.total_cost}/{budget}",
        })

        self.trace = frames
        self.info = {
            "algorithm": "0/1 Knapsack Dynamic Programming (Pickup Selection)",
            "budget": budget,
            "total_value": res.total_value,
            "total_cost": f"{res.total_cost}/{budget}",
            "dp_state_count": f"{len(items)} × {budget} = {len(items) * budget}",
            "selected": ", ".join(chr(65 + it.item_id) for it in res.selected),
            "complexity": "O(m · B) time, O(m · B) space with reconstruction",
            "extra": f"Optimal Value: {res.total_value} (Items: {[chr(65+it.item_id) for it in res.selected]})",
        }

    def _build_refuel_trace(self) -> None:
        """Refuel DP (Spec §5.3, Problem B)."""
        stations_fuel_to_next = [18, 22, 20, 15]
        capacity = 40
        start_fuel = 25
        stop_time = 2.0

        # Call the real implementation with integer inputs
        plan = refuel_dp(stations_fuel_to_next, capacity=capacity,
                         start_fuel=start_fuel, stop_time=stop_time)

        frames = []
        n_st = len(stations_fuel_to_next)

        # Timeline frames
        frames.append({
            "stage": "init",
            "active_station": 0,
            "plan": plan,
            "stations": stations_fuel_to_next,
            "capacity": capacity,
            "start_fuel": start_fuel,
            "current_fuel": start_fuel,
            "note": f"Start at Station 0 with {start_fuel}L fuel. Tank capacity {capacity}L.",
        })

        cur_fuel = start_fuel
        for j in range(n_st):
            d_j = stations_fuel_to_next[j]
            buy = plan.purchases[j] if j < len(plan.purchases) else 0
            cur_fuel = min(capacity, cur_fuel + buy)
            frames.append({
                "stage": "station",
                "active_station": j,
                "plan": plan,
                "stations": stations_fuel_to_next,
                "capacity": capacity,
                "start_fuel": start_fuel,
                "current_fuel": cur_fuel,
                "note": f"Station {j}: Purchased {buy}L | Depart with {cur_fuel}L -> Next requires {d_j}L",
            })
            cur_fuel = max(0, cur_fuel - d_j)

        frames.append({
            "stage": "destination",
            "active_station": n_st,
            "plan": plan,
            "stations": stations_fuel_to_next,
            "capacity": capacity,
            "start_fuel": start_fuel,
            "current_fuel": cur_fuel,
            "note": f"Destination reached safely! Total pit stop delay: {plan.min_time:.1f}s",
        })

        self.trace = frames
        self.info = {
            "algorithm": "Refuelling Dynamic Programming (Fixed Ordered Route)",
            "total_stop_time": f"{plan.min_time:.1f} s",
            "purchases": str(plan.purchases),
            "capacity": f"{capacity} L",
            "start_fuel": f"{start_fuel} L",
            "complexity": "O(m · C · MAX_BUY) time, O(m · C) space",
            "extra": f"Feasible: {plan.feasible} | Stop Time: {plan.min_time:.1f}s | Purchases: {plan.purchases}",
        }

    def _build_greedy_trace(self) -> None:
        """Greedy Pickup Heuristic vs DP Optimal (Spec §5.3)."""
        # Exact same item set as Knapsack DP for apple-to-apple comparison
        items = [
            PickupItem(item_id=0, cost=6, value=30),  # A: ratio 5.0
            PickupItem(item_id=1, cost=5, value=24),  # B: ratio 4.8
            PickupItem(item_id=2, cost=5, value=24),  # C: ratio 4.8
            PickupItem(item_id=3, cost=5, value=20),  # D: ratio 4.0
            PickupItem(item_id=4, cost=5, value=15),  # E: ratio 3.0
        ]
        budget = 10

        # Call real implementations
        greedy_res = knapsack_greedy(items, budget=budget)
        dp_res = knapsack_dp(items, budget=budget)

        # Sorted by ratio
        sorted_items = sorted(items, key=lambda it: (-(it.value / it.cost), it.item_id))

        frames = []
        rem_b = budget
        cur_v = 0
        taken_ids: list[int] = []

        frames.append({
            "stage": "init",
            "candidate_idx": -1,
            "items": sorted_items,
            "taken": [],
            "rem_budget": budget,
            "total_value": 0,
            "note": "Items sorted by Value/Cost ratio descending: A (5.0), B (4.8), C (4.8), D (4.0), E (3.0)",
        })

        for idx, it in enumerate(sorted_items):
            fits = (it.cost <= rem_b)
            if fits:
                taken_ids.append(it.item_id)
                rem_b -= it.cost
                cur_v += it.value
            frames.append({
                "stage": "examine",
                "candidate_idx": idx,
                "items": sorted_items,
                "taken": list(taken_ids),
                "rem_budget": rem_b,
                "total_value": cur_v,
                "fits": fits,
                "note": f"Examine {chr(65+it.item_id)} (c={it.cost}, v={it.value}, r={it.value/it.cost:.1f}): "
                        f"{'TAKEN (fits in knapsack)' if fits else 'REJECTED (exceeds budget)'}",
            })

        frames.append({
            "stage": "final",
            "candidate_idx": len(sorted_items),
            "items": sorted_items,
            "taken": list(taken_ids),
            "rem_budget": rem_b,
            "total_value": cur_v,
            "fits": False,
            "note": f"Result: Greedy={greedy_res.total_value} vs DP Optimal={dp_res.total_value} | Suboptimality Gap: {dp_res.total_value - greedy_res.total_value}",
        })

        self.trace = frames
        self.info = {
            "algorithm": "Greedy Pickup Heuristic (Ratio v/c Ordering)",
            "selected": ", ".join(chr(65 + it.item_id) for it in greedy_res.selected),
            "greedy_val": greedy_res.total_value,
            "dp_optimal": dp_res.total_value,
            "optimality_gap": dp_res.total_value - greedy_res.total_value,
            "comparison": f"Greedy: {greedy_res.total_value} | DP Optimal: {dp_res.total_value} | Gap: {dp_res.total_value - greedy_res.total_value}",
            "complexity": "O(m log m) sorting + O(m) greedy pass",
            "extra": f"Selected: {[chr(65+it.item_id) for it in greedy_res.selected]} | vs Optimal: {dp_res.total_value}",
        }

    def _build_mst_trace(self) -> None:
        """Prim's Minimum Spanning Tree (Spec §5.4)."""
        g = self.graph
        # Call the real implementation
        res = prim_mst(g)

        # Build step frames by adding MST edges one by one
        frames = []
        edges_used = res.edges
        running_edges: set[int] = set()
        running_vertices: set[int] = set()
        running_weight = 0.0

        start_v = next(iter(g.vertices.keys()), 0)
        running_vertices.add(start_v)

        frames.append({
            "stage": "init",
            "edges": set(),
            "vertices": set(running_vertices),
            "frontier": set(nb for nb, _ in g.neighbors_all(start_v)),
            "weight": 0.0,
            "note": f"Initialize Prim's MST starting from root vertex {start_v}.",
        })

        for eid in edges_used:
            if eid not in g.edges:
                continue
            e = g.edges[eid]
            running_edges.add(eid)
            running_vertices.add(e.from_vertex)
            running_vertices.add(e.to_vertex)
            running_weight += e.distance

            frontier = set()
            for v in running_vertices:
                for nb, _ in g.neighbors_all(v):
                    if nb not in running_vertices:
                        frontier.add(nb)

            frames.append({
                "stage": "grow",
                "edges": set(running_edges),
                "vertices": set(running_vertices),
                "frontier": frontier,
                "weight": running_weight,
                "current_edge": eid,
                "note": f"Added edge ({e.from_vertex} ↔ {e.to_vertex}) | len={e.distance:.1f} | MST weight={running_weight:.1f}",
            })

        frames.append({
            "stage": "final",
            "edges": set(running_edges),
            "vertices": set(running_vertices),
            "frontier": set(),
            "weight": res.total_weight,
            "note": f"MST Complete! Total weight: {res.total_weight:.1f} across {len(running_edges)} tree edges.",
        })

        self.trace = frames
        self.info = {
            "algorithm": "Prim's Minimum Spanning Tree (Binary Heap)",
            "mst_weight": f"{res.total_weight:.1f}",
            "tree_edges": len(res.edges),
            "vertices_in_tree": f"{len(running_vertices)}/{len(g.vertices)}",
            "is_spanning_tree": "Yes (Single Component)" if res.is_spanning_tree else "Forest",
            "complexity": "O(E log V) with binary heap",
            "extra": f"MST Weight: {res.total_weight:.1f} | Vertices in tree: {len(running_vertices)}/{len(g.vertices)}",
        }

    def _build_backtracking_trace(self) -> None:
        """Backtracking Track Generator Pipeline (Spec §5.4) using real generator & report."""
        from src.algorithms import backtracking_gen as bg

        cfg = GenConfig(
            n_vertices=20, n_checkpoints=10, n_shortcuts=2,
            n_fuel=2, n_nitro=2, extra_edges=8, spacing_cp=160.0, seed=0,
        )
        try:
            track_dict, gen_report = generate_track_with_report(cfg)
        except Exception as exc:
            err_report = getattr(bg, "LAST_GEN_REPORT", None)
            rej_list = list(getattr(err_report, "rejected", [])) if err_report else []
            attempts = getattr(err_report, "attempts", 0) if err_report else 0
            self.trace = [{
                "stage_num": 6,
                "error": True,
                "error_msg": str(exc),
                "title": "Track Generation Failed",
                "vertices": [],
                "edges": [],
                "rejected_pts": [],
                "rejected_records": rej_list,
                "note": f"ERROR: {exc}",
            }]
            self.info = {
                "algorithm": "Backtracking Track Generator (MST + Pruned Search)",
                "attempts": f"{attempts} attempt(s)",
                "valid": "no (FAILED)",
                "error": str(exc),
                "pruned": len(rej_list),
                "complexity": "Exponential worst-case backtracking, O(E log V) MST",
                "warning": f"Generation failed: {exc}",
                "extra": f"ERROR after {attempts} attempts: {exc}",
            }
            return

        g_gen, _ = build_graph_from_dict(track_dict)
        mst_res = prim_mst(g_gen)
        mst_eid_set = set(mst_res.edges)
        val_report = validate_graph(g_gen)

        all_verts = list(g_gen.vertices.values())
        all_edges = list(g_gen.edges.values())
        mst_edges = [e for e in all_edges if e.id in mst_eid_set]

        # Real rejections straight from gen_report.rejected (NO fabricated offsets)
        real_rejected_records: list[dict] = list(getattr(gen_report, "rejected", []))
        real_rejected_pts: list[tuple[float, float]] = []
        pruned_notes: list[str] = []
        for rec in real_rejected_records:
            stage = rec.get("stage", "unknown")
            reason = rec.get("reason", "rejected")
            data = rec.get("data") or {}
            if "x" in data and "y" in data:
                real_rejected_pts.append((float(data["x"]), float(data["y"])))
            elif "edge_id" in data and data["edge_id"] in g_gen.edges:
                ed = g_gen.edges[data["edge_id"]]
                va, vb = g_gen.vertices[ed.from_vertex], g_gen.vertices[ed.to_vertex]
                real_rejected_pts.append(((va.x + vb.x) * 0.5, (va.y + vb.y) * 0.5))
            pruned_notes.append(f"{stage}:{reason}")

        plain_verts = [Vertex(v.id, v.x, v.y, VertexType.INTERSECTION) for v in all_verts]
        cp_verts = [
            Vertex(
                v.id, v.x, v.y,
                v.type if v.type == VertexType.CHECKPOINT else VertexType.INTERSECTION,
                checkpoint_order=v.checkpoint_order if v.type == VertexType.CHECKPOINT else None,
            )
            for v in all_verts
        ]

        frames = [
            {
                "stage_num": 1,
                "title": "Stage 1: Vertices Placed",
                "vertices": plain_verts,
                "edges": [],
                "rejected_pts": [],
                "rejected_records": [],
                "note": f"Placed {len(all_verts)} vertices with spatial separation (seed={cfg.seed}).",
            },
            {
                "stage_num": 2,
                "title": "Stage 2: Prim MST Backbone",
                "vertices": plain_verts,
                "edges": mst_edges,
                "rejected_pts": [],
                "rejected_records": [],
                "note": f"Prim's MST built connected backbone ({len(mst_edges)} edges, weight={mst_res.total_weight:.0f}).",
            },
            {
                "stage_num": 3,
                "title": "Stage 3: Extra Edges & Shortcuts",
                "vertices": plain_verts,
                "edges": all_edges,
                "rejected_pts": [],
                "rejected_records": [],
                "note": f"Added cycles, {sum(1 for e in all_edges if e.is_shortcut)} shortcuts, and {sum(1 for e in all_edges if e.directed)} directed edge(s).",
            },
            {
                "stage_num": 4,
                "title": "Stage 4: Checkpoints (Backtracking)",
                "vertices": cp_verts,
                "edges": all_edges,
                "rejected_pts": real_rejected_pts[:8],
                "rejected_records": [r for r in real_rejected_records if r.get("stage") == "checkpoints"],
                "note": (f"Placed {cfg.n_checkpoints} ordered CPs; real rejections: "
                         + (", ".join(pruned_notes[:3]) if pruned_notes else "0 conflicts")),
            },
            {
                "stage_num": 5,
                "title": "Stage 5: Services & Protected Obstacles",
                "vertices": all_verts,
                "edges": all_edges,
                "rejected_pts": real_rejected_pts[8:14],
                "rejected_records": [r for r in real_rejected_records if r.get("stage") in ("fuel_stations", "obstacles")],
                "note": f"Placed {cfg.n_fuel} fuel stations, {cfg.n_nitro} nitros, dead-end, and bridge-protected obstacles.",
            },
            {
                "stage_num": 6,
                "title": "Stage 6: Validation Check",
                "vertices": all_verts,
                "edges": all_edges,
                "rejected_pts": [],
                "rejected_records": [r for r in real_rejected_records if r.get("stage") in ("validation", "placement")],
                "valid": val_report.passed,
                "note": f"validate_graph(): {'PASSED' if val_report.passed else 'REJECTED'} in {gen_report.attempts} attempt(s).",
            },
        ]

        self.trace = frames
        self.info = {
            "algorithm": "Backtracking Track Generator (MST + Pruned Search)",
            "attempts": f"{gen_report.attempts} attempt(s)",
            "valid": "yes (PASS)" if val_report.passed else "no",
            "vertices": len(all_verts),
            "checkpoints": cfg.n_checkpoints,
            "pruned": len(real_rejected_records),
            "stages": "6 / 6 Pipeline Stages",
            "complexity": "Exponential worst-case backtracking, O(E log V) MST",
            "extra": f"Attempts: {gen_report.attempts} | Valid: {'yes' if val_report.passed else 'no'} | Rejections: {len(real_rejected_records)}",
        }

    def _build_sort_trace(self, sort_name: str) -> None:
        """Merge, Quick, or Heap Sort calling the real public sort with trace=[]."""
        self.entries = _fake_entries(16)
        key_fn = {
            "Merge": merge_sort, "Merge Sort": merge_sort,
            "Quick": quick_sort, "Quick Sort": quick_sort,
            "Heap": heap_sort, "Heap Sort": heap_sort,
        }[sort_name]

        entries_copy = list(self.entries)
        self.trace = []
        sorted_entries, _ = key_fn(
            entries_copy, comparator=championship_comparator, trace=self.trace
        )

        self.info = {
            "algorithm": f"{sort_name} (Championship Standings)",
            "n": len(sorted_entries),
            "comparisons": max(0, len(self.trace) - 2),
            "stable": "Yes" if "Merge" in sort_name else "No",
            "complexity": "O(N log N) deterministic",
            "extra": f"Sorted {len(sorted_entries)} racers across {len(self.trace)} real trace steps",
        }

    def _build_topk_trace(self) -> None:
        """Top-k Retrieval calling real top_k(..., trace=[]) and top_k_by_heapify(..., trace=[])."""
        entries = _fake_entries(20)
        k = 5

        full_sorted, _ = merge_sort(entries, comparator=championship_comparator)
        topk_trace: list = []
        topk_res = top_k(entries, k=k, comparator=championship_comparator, trace=topk_trace)

        heapify_trace: list = []
        heapify_res = top_k_by_heapify(entries, k=k, comparator=championship_comparator, trace=heapify_trace)

        # Pair real traces side-by-side step by step
        total_steps = max(len(topk_trace), len(heapify_trace))
        frames = []
        for idx in range(total_steps):
            tk_step = topk_trace[min(idx, len(topk_trace) - 1)]
            hf_step = heapify_trace[min(idx, len(heapify_trace) - 1)]
            frames.append({
                "step": idx,
                "k": k,
                "topk_step": tk_step,
                "heapify_step": hf_step,
                "full_sorted": full_sorted,
                "topk_res": topk_res,
                "heapify_res": heapify_res,
            })

        matches_topk = [e.racer_id for e in topk_res] == [e.racer_id for e in full_sorted[:k]]
        matches_heapify = [e.racer_id for e in heapify_res] == [e.racer_id for e in full_sorted[:k]]

        self.trace = frames
        self.info = {
            "algorithm": "Top-k Retrieval (Size-k Heap vs Heapify Extract-Min)",
            "k": k,
            "n": len(entries),
            "match": f"{'Yes (5/5)' if (matches_topk and matches_heapify) else 'No'}",
            "complexity": "top_k: O(n log k) | heapify: O(n + k log n)",
            "extra": f"k={k} | n={len(entries)} | top_k & heapify both match: {'Yes (5/5)' if (matches_topk and matches_heapify) else 'No'}",
        }

    # ------------------------------------------------------------------
    # Update & Event Handling
    # ------------------------------------------------------------------
    def update(self, dt_ms: int) -> None:
        """Handle playback timing."""
        if self.playing and self.trace:
            self.play_timer += dt_ms * 0.001 * self.speed_options[self.speed_idx]
            step_interval = 0.25
            if self.play_timer >= step_interval:
                self.play_timer = 0.0
                if self.step < len(self.trace) - 1:
                    self.step += 1
                else:
                    self.playing = False

    def handle_event(self, event: pygame.event.Event) -> str | None:
        # Keyboard shortcuts
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.on_action:
                    self.on_action("back")
                return "back"
            if event.key == pygame.K_TAB:
                self.algo_idx = (self.algo_idx + 1) % len(ALGO_LIST)
                self._build_trace()
                return "handled"
            if event.key == pygame.K_SPACE:
                self.step = min(self.step + 1, max(0, len(self.trace) - 1))
                return "handled"
            if event.key == pygame.K_BACKSPACE:
                self.step = max(0, self.step - 1)
                return "handled"

        # Mouse clicks
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos

            # Top bar Back button
            if pygame.Rect(20, 16, 110, 40).collidepoint(pos):
                if self.on_action:
                    self.on_action("back")
                return "back"

            # Sidebar algorithm selection
            if self.sidebar_rect.collidepoint(pos):
                clicked_idx = self._hit_test_sidebar(pos)
                if clicked_idx is not None and clicked_idx != self.algo_idx:
                    self.algo_idx = clicked_idx
                    self._build_trace()
                return "handled"

            # Controls panel buttons
            ctrl_action = self._hit_test_controls(pos)
            if ctrl_action:
                self._handle_control_action(ctrl_action)
                return "handled"

        # Mouse wheel scroll on sidebar
        if event.type == pygame.MOUSEWHEEL:
            m_pos = pygame.mouse.get_pos()
            if self.sidebar_rect.collidepoint(m_pos):
                self.sidebar_scroll_y = max(0.0, min(140.0, self.sidebar_scroll_y - event.y * 18))
                return "handled"

        return None

    def _hit_test_sidebar(self, pos: tuple[int, int]) -> int | None:
        """Return index in ALGO_LIST if an algorithm item is clicked."""
        y_cursor = self.sidebar_rect.y + 16 - int(self.sidebar_scroll_y)
        for cat in CATEGORY_ORDER:
            y_cursor += 24  # header height
            for idx, item in enumerate(ALGO_LIST):
                if item[2] == cat:
                    btn_rect = pygame.Rect(self.sidebar_rect.x + 12, y_cursor, self.sidebar_rect.w - 24, 30)
                    if btn_rect.collidepoint(pos):
                        return idx
                    y_cursor += 34
            y_cursor += 6
        return None

    def _hit_test_controls(self, pos: tuple[int, int]) -> str | None:
        """Hit test playback controls pills."""
        y = self.controls_rect.y + 16
        # [PLAY / PAUSE]
        if pygame.Rect(self.controls_rect.x + 20, y, 90, 40).collidepoint(pos):
            return "toggle_play"
        # [STEP BCK]
        if pygame.Rect(self.controls_rect.x + 120, y, 85, 40).collidepoint(pos):
            return "step_back"
        # [STEP FWD]
        if pygame.Rect(self.controls_rect.x + 215, y, 85, 40).collidepoint(pos):
            return "step_fwd"
        # [RESET]
        if pygame.Rect(self.controls_rect.x + 310, y, 85, 40).collidepoint(pos):
            return "reset"

        # Speed pills
        sx = self.controls_rect.right - 210
        for i, lbl in enumerate(["0.5×", "1×", "2×"]):
            r = pygame.Rect(sx + i * 62, y + 4, 56, 32)
            if r.collidepoint(pos):
                return f"speed:{i}"

        return None

    def _handle_control_action(self, action: str) -> None:
        if action == "toggle_play":
            self.playing = not self.playing
        elif action == "step_back":
            self.playing = False
            self.step = max(0, self.step - 1)
        elif action == "step_fwd":
            self.playing = False
            self.step = min(len(self.trace) - 1, self.step + 1)
        elif action == "reset":
            self.playing = False
            self.step = 0
        elif action.startswith("speed:"):
            self.speed_idx = int(action.split(":")[1])

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def draw(self) -> None:
        # Base background fill
        self.screen.fill(T.BG_BASE)

        # 1. Top Bar
        self._draw_top_bar()

        # 2. Left Sidebar (Algorithm Categories & Selector)
        self._draw_sidebar()

        # 3. Right: Visualization Canvas Card
        self._draw_canvas()

        # 4. Right: Playback Controls Panel
        self._draw_controls()

        # 5. Right: Statistics & Diagnostics Panel
        self._draw_stats()

    # ------------------------------------------------------------------
    # Top Bar
    # ------------------------------------------------------------------
    def _draw_top_bar(self) -> None:
        # Back button pill
        back_rect = pygame.Rect(20, 16, 110, 40)
        D.draw_neu_raised(self.screen, back_rect, radius=12,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=3, shadow_blur=8)
        D.draw_neu_text(self.screen, "← BACK", self.font_m, T.TEXT_DARK, back_rect.center)

        # Center Title
        title_surf = self.font_l.render("ALGORITHM LAB", True, T.TEXT_DARK)
        self.screen.blit(title_surf, title_surf.get_rect(center=(C.SCREEN_WIDTH // 2, 36)))

        # Right indicator & Badge
        c_name = self.config.get("name", "Circuit 1")
        if len(c_name) > 16:
            c_name = c_name[:14] + ".."
        c_surf = self.font_s_bold.render(c_name, True, T.TEXT_MUTED)
        self.screen.blit(c_surf, (C.SCREEN_WIDTH - 250, 26))

        # 14 ALGOS badge
        badge_rect = pygame.Rect(C.SCREEN_WIDTH - 130, 20, 110, 32)
        D.draw_neu_pressed(self.screen, badge_rect, radius=8,
                           base_color=T.ACCENT_SOFT,
                           shadow_color=T.BG_SHADOW_DARK,
                           highlight_color=T.BG_LIGHT_HIGH,
                           inset=2)
        D.draw_neu_text(self.screen, f"{len(ALGO_LIST)} ALGOS", self.font_s_bold, T.ACCENT_DEEP, badge_rect.center)

    # ------------------------------------------------------------------
    # Left Sidebar
    # ------------------------------------------------------------------
    def _draw_sidebar(self) -> None:
        D.draw_neu_raised(self.screen, self.sidebar_rect, radius=16,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=4, shadow_blur=10)

        clip_rect = self.sidebar_rect.inflate(-8, -16)
        old_clip = self.screen.get_clip()
        self.screen.set_clip(clip_rect)

        m_pos = pygame.mouse.get_pos()
        y_cursor = self.sidebar_rect.y + 16 - int(self.sidebar_scroll_y)

        for cat in CATEGORY_ORDER:
            # Category Header
            cat_surf = self.font_xs.render(cat, True, T.TEXT_MUTED)
            self.screen.blit(cat_surf, (self.sidebar_rect.x + 16, y_cursor + 2))
            D.draw_neu_divider(self.screen, self.sidebar_rect.x + 16 + cat_surf.get_width() + 8,
                               self.sidebar_rect.right - 16, y_cursor + 8)
            y_cursor += 24

            # Items in this category
            for idx, item in enumerate(ALGO_LIST):
                if item[2] != cat:
                    continue

                name = item[0]
                is_sel = (idx == self.algo_idx)
                btn_rect = pygame.Rect(self.sidebar_rect.x + 12, y_cursor, self.sidebar_rect.w - 24, 30)

                is_hover = btn_rect.collidepoint(m_pos) and self.sidebar_rect.collidepoint(m_pos)

                if is_sel:
                    D.draw_neu_pressed(self.screen, btn_rect, radius=8,
                                       base_color=T.ACCENT_SOFT,
                                       shadow_color=T.BG_SHADOW_DARK,
                                       highlight_color=T.BG_LIGHT_HIGH,
                                       inset=2)
                    t_col = T.ACCENT_DEEP
                elif is_hover:
                    pygame.draw.rect(self.screen, T.ACCENT_SOFT, btn_rect, border_radius=8)
                    t_col = T.ACCENT_DEEP
                else:
                    t_col = T.TEXT_DARK

                f_use = self.font_s_bold if is_sel else self.font_s
                t_surf = f_use.render(name, True, t_col)
                self.screen.blit(t_surf, (btn_rect.x + 12, btn_rect.y + 6))

                y_cursor += 34
            y_cursor += 6

        self.screen.set_clip(old_clip)

    # ------------------------------------------------------------------
    # Visualization Canvas
    # ------------------------------------------------------------------
    def _draw_canvas(self) -> None:
        D.draw_neu_raised(self.screen, self.canvas_card_rect, radius=16,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=4, shadow_blur=10)

        # Inset well
        pygame.draw.rect(self.screen, (244, 240, 252), self.canvas_inner_rect, border_radius=12)
        pygame.draw.rect(self.screen, (215, 205, 230), self.canvas_inner_rect, width=1, border_radius=12)

        # Header bar of canvas
        algo_title = self.info.get("algorithm", self.algo_name)
        header_surf = self.font_m.render(algo_title, True, T.TEXT_DARK)
        self.screen.blit(header_surf, (self.canvas_inner_rect.x + 16, self.canvas_inner_rect.y + 12))

        # Algorithm-specific rendering inside the well
        name = self.algo_name
        clip_rect = self.canvas_inner_rect.inflate(-8, -40)
        clip_rect.y += 24
        old_clip = self.screen.get_clip()
        self.screen.set_clip(clip_rect)

        if name in ("BFS", "DFS", "Dijkstra", "A*"):
            self._draw_graph_traversal()
        elif name == "Knapsack DP":
            self._draw_knapsack_canvas()
        elif name == "Refuel DP":
            self._draw_refuel_canvas()
        elif name == "Greedy":
            self._draw_greedy_canvas()
        elif name == "Prim MST":
            self._draw_mst_canvas()
        elif name == "Backtracking":
            self._draw_backtracking_canvas()
        elif name in ("Merge Sort", "Quick Sort", "Heap Sort", "Merge", "Quick", "Heap"):
            self._draw_sort_canvas()
        elif name == "Top-k":
            self._draw_topk_canvas()
        elif name in ("Event Heap", "EventHeap"):
            self._draw_event_heap_canvas()

        self.screen.set_clip(old_clip)

    # ------------------------------------------------------------------
    # Canvas Visualizers
    # ------------------------------------------------------------------
    def _draw_graph_traversal(self, trace_index: int | None = None) -> None:
        """Render step-by-step BFS, DFS, Dijkstra, or A* animation from self.trace."""
        g = self.graph
        view_rect = self.canvas_inner_rect.inflate(-44, -64)
        view_rect.y += 14

        # Transform vertex coordinates to fit canvas
        xs = [v.x for v in g.vertices.values()]
        ys = [v.y for v in g.vertices.values()]
        min_x, max_x = min(xs, default=0), max(xs, default=1)
        min_y, max_y = min(ys, default=0), max(ys, default=1)
        scale_x = view_rect.w / max(1.0, max_x - min_x)
        scale_y = view_rect.h / max(1.0, max_y - min_y)
        scale = min(scale_x, scale_y) * 0.88

        ox = view_rect.centerx - (min_x + max_x) * 0.5 * scale
        oy = view_rect.centery - (min_y + max_y) * 0.5 * scale

        def to_scr(vx: float, vy: float) -> tuple[int, int]:
            return int(ox + vx * scale), int(oy + vy * scale)

        idx = self.step if trace_index is None else trace_index
        idx = max(0, min(idx, max(0, len(self.trace) - 1)))

        # Reconstruct algorithm state up to `idx`
        popped: set[int] = set()
        frontier: set[int] = set()
        dists: dict[int, float] = {}
        g_scores: dict[int, float] = {}
        h_scores: dict[int, float] = {}
        f_scores: dict[int, float] = {}
        current_vid: int | None = None
        relax_edge: tuple[int, int] | None = None
        final_path: list[int] = []

        is_astar = (self.algo_name == "A*")
        is_dfs = (self.algo_name == "DFS")

        if is_dfs:
            for s in self.trace[:idx + 1]:
                vid = s[0] if isinstance(s, (tuple, list)) else s
                popped.add(vid)
                current_vid = vid
        else:
            for s in self.trace[:idx + 1]:
                if not isinstance(s, tuple) or not s:
                    continue
                kind = s[0]
                if kind == "init":
                    dists = dict(s[1])
                    popped = set(s[2])
                    frontier = set(dists.keys()) - popped
                    relax_edge = None
                elif kind == "pop":
                    if is_astar and len(s) >= 6:
                        _, vid, g_v, h_v, f_v, closed_snap = s[:6]
                        popped = set(closed_snap)
                        dists[vid] = g_v
                        g_scores[vid] = g_v
                        h_scores[vid] = h_v
                        f_scores[vid] = f_v
                        frontier.discard(vid)
                        current_vid = vid
                    elif self.algo_name == "BFS" and len(s) >= 5:
                        _, vid, d_v, _vis_snap, front_snap = s[:5]
                        popped.add(vid)
                        dists[vid] = d_v
                        frontier = set(front_snap)
                        current_vid = vid
                    elif len(s) >= 4:
                        _, vid, d_v, exp_snap = s[:4]
                        popped = set(exp_snap)
                        dists[vid] = d_v
                        frontier.discard(vid)
                        current_vid = vid
                    relax_edge = None
                elif kind == "relax":
                    u, v, new_d = s[1], s[2], s[3]
                    relax_edge = (u, v)
                    dists[v] = new_d
                    frontier.add(v)
                    if is_astar and len(s) >= 5:
                        g_scores[v] = new_d
                        f_scores[v] = s[4]
                elif kind == "done":
                    final_path = list(s[1])
                    current_vid = None
                    relax_edge = None

        # Draw base edges
        for edge in g.edges.values():
            a = g.vertices[edge.from_vertex]
            b = g.vertices[edge.to_vertex]
            pa = to_scr(a.x, a.y)
            pb = to_scr(b.x, b.y)
            col = (200, 190, 220)
            w = 2
            if edge.is_shortcut:
                col = T.ACCENT_SOFT
                w = 3
            pygame.draw.line(self.screen, col, pa, pb, w)

        # Highlight edge currently being relaxed in cyan
        if relax_edge is not None:
            u, v = relax_edge
            if u in g.vertices and v in g.vertices:
                va, vb = g.vertices[u], g.vertices[v]
                pygame.draw.line(
                    self.screen, (40, 200, 225),
                    to_scr(va.x, va.y), to_scr(vb.x, vb.y), 5,
                )

        # Highlight final path in gold on "done"
        if final_path and len(final_path) > 1:
            for i in range(len(final_path) - 1):
                va = g.vertices[final_path[i]]
                vb = g.vertices[final_path[i + 1]]
                pygame.draw.line(
                    self.screen, (240, 195, 35),
                    to_scr(va.x, va.y), to_scr(vb.x, vb.y), 5,
                )

        final_set = set(final_path)
        # Draw vertices colored by state:
        # unvisited=gray, in_frontier=amber, popped=green, current=blue, done path=gold
        for v in g.vertices.values():
            px, py = to_scr(v.x, v.y)
            is_cur = (v.id == current_vid)
            is_final = (v.id in final_set)
            is_popped = (v.id in popped)
            is_front = (v.id in frontier)

            if is_cur:
                fill_col = (50, 110, 225)     # blue: current vertex
                ring_col = (240, 200, 40)
                r = 13
            elif is_final:
                fill_col = (240, 195, 35)     # gold: final path
                ring_col = (160, 115, 10)
                r = 12
            elif is_popped:
                fill_col = (65, 185, 110)     # green: popped/visited
                ring_col = None
                r = 10
            elif is_front:
                fill_col = (245, 175, 45)     # amber: in frontier
                ring_col = None
                r = 10
            else:
                fill_col = (175, 175, 190)    # gray: unvisited
                ring_col = None
                r = 8

            if ring_col is not None:
                pygame.draw.circle(self.screen, ring_col, (px, py), r + 3, 2)
            pygame.draw.circle(self.screen, fill_col, (px, py), r)

            lbl_col = (255, 255, 255) if (is_cur or is_popped) else T.TEXT_DARK
            lbl = self.font_xs.render(str(v.id), True, lbl_col)
            self.screen.blit(lbl, lbl.get_rect(center=(px, py)))

            # Distance / f = g + h label below vertex (for BFS, Dijkstra, A*)
            if not is_dfs:
                if v.id in dists and dists[v.id] < float("inf"):
                    d_val = dists[v.id]
                    if self.algo_name == "BFS":
                        d_txt = f"d={int(d_val)}"
                    elif is_astar and v.id in f_scores:
                        if v.id in h_scores:
                            d_txt = f"f={f_scores[v.id]:.1f}({g_scores[v.id]:.1f}+{h_scores[v.id]:.1f})"
                        else:
                            d_txt = f"f={f_scores[v.id]:.2f}"
                    else:
                        d_txt = f"d={d_val:.2f}"
                    d_col = T.ACCENT_DEEP if (is_cur or is_front) else T.TEXT_DARK
                else:
                    d_txt = "∞"
                    d_col = T.TEXT_MUTED
                dsurf = self.font_xs.render(d_txt, True, d_col)
                self.screen.blit(dsurf, dsurf.get_rect(center=(px, py + r + 9)))

    def _draw_knapsack_canvas(self) -> None:
        """Visualizer for 0/1 Knapsack DP."""
        if not self.trace or self.step >= len(self.trace):
            return
        frame = self.trace[self.step]

        items: list[PickupItem] = frame.get("items", [])
        dp: list[list[int]] = frame.get("dp", [])
        act_cell = frame.get("active_cell")
        src_cells = frame.get("source_cells", [])
        sel_ids = frame.get("selected", [])

        # Left: Item Table (rect: w=320)
        table_rect = pygame.Rect(self.canvas_inner_rect.x + 16, self.canvas_inner_rect.y + 44, 310, 270)
        headers = ["Item", "Cost", "Value", "Ratio", "State"]
        rows = []
        for it in items:
            name = chr(65 + it.item_id)
            state = "TAKEN" if it.item_id in sel_ids else "Skipped"
            rows.append([name, str(it.cost), str(it.value), f"{it.value/it.cost:.1f}", state])

        sel_row = None
        cur_it = frame.get("current_item")
        if cur_it:
            sel_row = cur_it.item_id

        D.draw_neomorphic_table(self.screen, table_rect, headers, rows,
                                col_widths=[40, 50, 50, 60, 90],
                                selected_row=sel_row,
                                font=self.font_s, font_bold=self.font_s_bold)

        # Right: 2D DP Table
        grid_rect = pygame.Rect(self.canvas_inner_rect.x + 344, self.canvas_inner_rect.y + 44, 560, 270)
        row_labels = [f"i={r}" for r in range(len(dp))]
        col_labels = [str(c) for c in range(len(dp[0]))] if dp else []

        D.draw_dp_matrix(self.screen, grid_rect, dp,
                         active_cell=act_cell, source_cells=src_cells,
                         col_labels=col_labels, row_labels=row_labels,
                         font=self.font_xs)

        # Explanatory note
        note_str = frame.get("note", "")
        note_surf = self.font_s_bold.render(note_str, True, T.ACCENT_DEEP)
        self.screen.blit(note_surf, (self.canvas_inner_rect.x + 20, self.canvas_inner_rect.bottom - 32))

    def _draw_refuel_canvas(self) -> None:
        """Visualizer for Refuel DP with station timeline."""
        if not self.trace or self.step >= len(self.trace):
            return
        frame = self.trace[self.step]
        stations = frame.get("stations", [])
        plan: RefuelPlan = frame.get("plan")
        act_st = frame.get("active_station", 0)

        # Build timeline nodes
        timeline_nodes = []
        for i in range(len(stations)):
            d_j = stations[i]
            buy = plan.purchases[i] if i < len(plan.purchases) else 0
            timeline_nodes.append({
                "title": f"Station {i}",
                "sub": f"dist: {d_j}L",
                "val": f"+{buy}L buy" if buy > 0 else "0L buy",
            })
        timeline_nodes.append({
            "title": "Destination",
            "sub": "Goal",
            "val": "Finished",
        })

        t_rect = pygame.Rect(self.canvas_inner_rect.x + 20, self.canvas_inner_rect.y + 70,
                             self.canvas_inner_rect.w - 40, 120)
        D.draw_timeline_nodes(self.screen, t_rect, timeline_nodes, active_idx=act_st,
                              font=self.font_s, font_bold=self.font_s_bold)

        # Fuel gauge below
        gauge_rect = pygame.Rect(self.canvas_inner_rect.centerx - 200, self.canvas_inner_rect.y + 220, 400, 26)
        cur_f = frame.get("current_fuel", 25)
        cap = frame.get("capacity", 40)
        D.draw_fuel_bar(self.screen, gauge_rect, cur_f, cap, font=self.font_s)

        note_str = frame.get("note", "")
        note_surf = self.font_s_bold.render(note_str, True, T.ACCENT_DEEP)
        self.screen.blit(note_surf, (self.canvas_inner_rect.x + 20, self.canvas_inner_rect.bottom - 32))

    def _draw_greedy_canvas(self) -> None:
        """Visualizer for Greedy Pickup Heuristic."""
        if not self.trace or self.step >= len(self.trace):
            return
        frame = self.trace[self.step]
        items: list[PickupItem] = frame.get("items", [])
        taken_ids = frame.get("taken", [])
        cand_idx = frame.get("candidate_idx", -1)

        # Left: Sorted Items Table
        table_rect = pygame.Rect(self.canvas_inner_rect.x + 20, self.canvas_inner_rect.y + 44, 420, 260)
        headers = ["Item", "Cost", "Value", "Ratio (v/c)", "Decision"]
        rows = []
        for i, it in enumerate(items):
            dec = "TAKEN" if it.item_id in taken_ids else ("REJECTED" if i < cand_idx else "Pending")
            rows.append([chr(65 + it.item_id), str(it.cost), str(it.value), f"{it.value/it.cost:.2f}", dec])

        D.draw_neomorphic_table(self.screen, table_rect, headers, rows,
                                col_widths=[50, 60, 60, 100, 130],
                                selected_row=cand_idx if 0 <= cand_idx < len(items) else None,
                                font=self.font_s, font_bold=self.font_s_bold)

        # Right: Side-by-side Comparison Card
        comp_rect = pygame.Rect(self.canvas_inner_rect.x + 460, self.canvas_inner_rect.y + 44, 440, 260)
        pygame.draw.rect(self.screen, (244, 240, 252), comp_rect, border_radius=12)
        pygame.draw.rect(self.screen, (200, 190, 220), comp_rect, width=1, border_radius=12)

        # Comparison metrics
        c_title = self.font_m.render("Greedy vs DP Optimal Suboptimality", True, T.TEXT_DARK)
        self.screen.blit(c_title, (comp_rect.x + 16, comp_rect.y + 16))

        gr_val = frame.get("total_value", 0)
        rem_b = frame.get("rem_budget", 10)

        lines = [
            f"• Current Greedy Value: {gr_val}",
            f"• Remaining Detour Budget: {rem_b} / 10",
            f"• DP Optimal Value: 48 (Items B, C)",
            f"• Optimality Gap: {48 - gr_val} points",
            "• Outcome: Greedy chooses A first (ratio 5.0), leaving",
            "  insufficient budget for B & C, yielding suboptimal 30.",
        ]
        y_c = comp_rect.y + 54
        for ln in lines:
            col = T.ACCENT_DEEP if "Gap" in ln else T.TEXT_DARK
            f_u = self.font_s_bold if "Gap" in ln else self.font_s
            s_ln = f_u.render(ln, True, col)
            self.screen.blit(s_ln, (comp_rect.x + 16, y_c))
            y_c += 28

        note_str = frame.get("note", "")
        note_surf = self.font_s_bold.render(note_str, True, T.ACCENT_DEEP)
        self.screen.blit(note_surf, (self.canvas_inner_rect.x + 20, self.canvas_inner_rect.bottom - 32))

    def _draw_mst_canvas(self) -> None:
        """Visualizer for Prim's MST."""
        if not self.trace or self.step >= len(self.trace):
            return
        frame = self.trace[self.step]
        tree_edges: set[int] = frame.get("edges", set())
        tree_vertices: set[int] = frame.get("vertices", set())
        frontier: set[int] = frame.get("frontier", set())

        g = self.graph
        view_rect = self.canvas_inner_rect.inflate(-40, -50)
        view_rect.y += 20

        xs = [v.x for v in g.vertices.values()]
        ys = [v.y for v in g.vertices.values()]
        min_x, max_x = min(xs, default=0), max(xs, default=1)
        min_y, max_y = min(ys, default=0), max(ys, default=1)
        scale_x = view_rect.w / max(1.0, max_x - min_x)
        scale_y = view_rect.h / max(1.0, max_y - min_y)
        scale = min(scale_x, scale_y) * 0.9

        ox = view_rect.centerx - (min_x + max_x) * 0.5 * scale
        oy = view_rect.centery - (min_y + max_y) * 0.5 * scale

        def to_scr(vx: float, vy: float) -> tuple[int, int]:
            return int(ox + vx * scale), int(oy + vy * scale)

        # Edges
        for eid, edge in g.edges.items():
            pa = to_scr(g.vertices[edge.from_vertex].x, g.vertices[edge.from_vertex].y)
            pb = to_scr(g.vertices[edge.to_vertex].x, g.vertices[edge.to_vertex].y)
            if eid in tree_edges:
                # Tree edge
                pygame.draw.line(self.screen, T.ACCENT_DEEP, pa, pb, 4)
            else:
                # Gray candidate edge
                pygame.draw.line(self.screen, (215, 205, 230), pa, pb, 2)

        # Vertices
        for v in g.vertices.values():
            px, py = to_scr(v.x, v.y)
            in_tree = v.id in tree_vertices
            is_front = v.id in frontier

            r = 12 if in_tree else 9
            if in_tree:
                pygame.draw.circle(self.screen, T.ACCENT, (px, py), r)
            elif is_front:
                # Soft pulsing frontier glow
                pygame.draw.circle(self.screen, (240, 200, 40), (px, py), r + 4, 2)
                pygame.draw.circle(self.screen, (220, 210, 240), (px, py), r)
            else:
                pygame.draw.circle(self.screen, (200, 190, 220), (px, py), r)

            lbl = self.font_xs.render(str(v.id), True, (255, 255, 255) if in_tree else T.TEXT_DARK)
            self.screen.blit(lbl, lbl.get_rect(center=(px, py)))

        note_str = frame.get("note", "")
        note_surf = self.font_s_bold.render(note_str, True, T.ACCENT_DEEP)
        self.screen.blit(note_surf, (self.canvas_inner_rect.x + 20, self.canvas_inner_rect.bottom - 32))

    def _draw_backtracking_canvas(self) -> None:
        """Visualizer for Backtracking Track Generator (displays real track or real errors)."""
        if not self.trace or self.step >= len(self.trace):
            return
        frame = self.trace[self.step]
        st_num = frame.get("stage_num", 1)
        is_err = bool(frame.get("error"))
        vertices: list[Vertex] = frame.get("vertices", [])
        edges: list[Edge] = frame.get("edges", [])
        rej_pts = frame.get("rejected_pts", [])
        rej_recs: list[dict] = frame.get("rejected_records", [])

        # Pipeline progress pills across top
        stages = ["1: Vertices", "2: MST Backbone", "3: Extra Edges", "4: Checkpoints", "5: Services", "6: Validate"]
        px = self.canvas_inner_rect.x + 16
        for i, st_name in enumerate(stages):
            is_act = (i + 1 == st_num)
            is_done = (i + 1 < st_num)
            p_rect = pygame.Rect(px, self.canvas_inner_rect.y + 44, 140, 28)
            if is_err and is_act:
                pygame.draw.rect(self.screen, (255, 225, 225), p_rect, border_radius=6)
                pygame.draw.rect(self.screen, T.DANGER, p_rect, width=1, border_radius=6)
                t_col = T.DANGER
            elif is_act:
                D.draw_neu_pressed(self.screen, p_rect, radius=6,
                                   base_color=T.ACCENT_SOFT,
                                   shadow_color=T.BG_SHADOW_DARK,
                                   highlight_color=T.BG_LIGHT_HIGH,
                                   inset=2)
                t_col = T.ACCENT_DEEP
            elif is_done:
                pygame.draw.rect(self.screen, (220, 235, 220), p_rect, border_radius=6)
                pygame.draw.rect(self.screen, T.SUCCESS, p_rect, width=1, border_radius=6)
                t_col = (40, 120, 60)
            else:
                pygame.draw.rect(self.screen, (244, 240, 252), p_rect, border_radius=6)
                pygame.draw.rect(self.screen, (215, 205, 230), p_rect, width=1, border_radius=6)
                t_col = T.TEXT_MUTED

            D.draw_neu_text(self.screen, st_name, self.font_xs, t_col, p_rect.center)
            px += 148

        # Graph Preview
        view_rect = pygame.Rect(self.canvas_inner_rect.x + 20, self.canvas_inner_rect.y + 80,
                                self.canvas_inner_rect.w - 40, 220)
        pygame.draw.rect(self.screen, (248, 246, 254), view_rect, border_radius=8)
        pygame.draw.rect(self.screen, T.DANGER if is_err else (220, 210, 238), view_rect, width=1, border_radius=8)

        if is_err:
            err_title = self.font_s_bold.render("Backtracking Generation Failed", True, T.DANGER)
            err_msg = self.font_s.render(str(frame.get("error_msg", "Unknown error")), True, T.DANGER)
            self.screen.blit(err_title, err_title.get_rect(center=(view_rect.centerx, view_rect.y + 42)))
            self.screen.blit(err_msg, err_msg.get_rect(center=(view_rect.centerx, view_rect.y + 72)))
            y_rej = view_rect.y + 105
            for rec in rej_recs[:4]:
                r_line = f"[{rec.get('stage', '?')}] {rec.get('reason', '')}"
                r_surf = self.font_xs.render(r_line[:90], True, T.TEXT_DARK)
                self.screen.blit(r_surf, (view_rect.x + 24, y_rej))
                y_rej += 22
        elif vertices:
            xs = [v.x for v in vertices]
            ys = [v.y for v in vertices]
            min_x, max_x = min(xs, default=0), max(xs, default=1)
            min_y, max_y = min(ys, default=0), max(ys, default=1)
            scale_x = view_rect.w / max(1.0, max_x - min_x)
            scale_y = view_rect.h / max(1.0, max_y - min_y)
            scale = min(scale_x, scale_y) * 0.85

            ox = view_rect.centerx - (min_x + max_x) * 0.5 * scale
            oy = view_rect.centery - (min_y + max_y) * 0.5 * scale

            def to_scr(vx: float, vy: float) -> tuple[int, int]:
                return int(ox + vx * scale), int(oy + vy * scale)

            v_map = {v.id: v for v in vertices}
            for e in edges:
                if e.from_vertex in v_map and e.to_vertex in v_map:
                    va = v_map[e.from_vertex]
                    vb = v_map[e.to_vertex]
                    pygame.draw.line(self.screen, (160, 140, 190), to_scr(va.x, va.y), to_scr(vb.x, vb.y), 2)

            for v in vertices:
                pt = to_scr(v.x, v.y)
                col = (180, 170, 205)
                if v.type == VertexType.CHECKPOINT:
                    col = (240, 200, 40)
                elif v.type == VertexType.START:
                    col = (65, 175, 110)
                elif v.type == VertexType.FUEL_STATION:
                    col = (60, 180, 220)
                elif v.type == VertexType.NITRO_PICKUP:
                    col = T.ACCENT
                pygame.draw.circle(self.screen, col, pt, 8)

            # Real rejected candidate coordinates from LAST_GEN_REPORT
            for rx, ry in rej_pts:
                rpt = to_scr(rx, ry)
                pygame.draw.line(self.screen, T.DANGER, (rpt[0] - 6, rpt[1] - 6), (rpt[0] + 6, rpt[1] + 6), 2)
                pygame.draw.line(self.screen, T.DANGER, (rpt[0] - 6, rpt[1] + 6), (rpt[0] + 6, rpt[1] - 6), 2)

        note_str = frame.get("note", "")
        note_col = T.DANGER if is_err else T.ACCENT_DEEP
        note_surf = self.font_s_bold.render(note_str, True, note_col)
        self.screen.blit(note_surf, (self.canvas_inner_rect.x + 20, self.canvas_inner_rect.bottom - 32))

    def _draw_sort_canvas(self, trace_index: int | None = None) -> None:
        """Visualizer for Merge, Quick, or Heap Sort rendering live snapshots strictly from self.trace."""
        idx = self.step if trace_index is None else trace_index
        if not self.trace or idx < 0 or idx >= len(self.trace):
            return
        frame = self.trace[idx]

        hi_set: set[int] = set()
        lo, hi = 0, 0
        arr: list[ChampionshipEntry] = []
        op_str = ""

        if isinstance(frame, tuple):
            kind = frame[0]
            if kind == "initial":
                _, arr = frame
                lo, hi = 0, max(0, len(arr) - 1)
                op_str = f"Initial array (n={len(arr)})"
            elif kind == "final":
                _, arr = frame
                lo, hi = 0, max(0, len(arr) - 1)
                hi_set = set(range(len(arr)))
                op_str = f"Sorted complete (n={len(arr)})"
            elif kind == "split":
                _, lo, hi, arr = frame
                op_str = f"split [{lo}..{hi}]"
            elif kind == "place":
                _, k_idx, (lo, hi), arr = frame
                hi_set = {k_idx}
                op_str = f"place idx {k_idx} in [{lo}..{hi}]"
            elif kind == "merge":
                _, lo, mid, hi, arr = frame
                hi_set = set(range(lo, hi + 1))
                op_str = f"merged [{lo}..{mid} | {mid+1}..{hi}]"
            elif kind == "partition":
                _, lo, hi, lt, gt, arr = frame
                hi_set = set(range(lt, gt + 1))
                op_str = f"partition [{lo}..{hi}] -> pivot [{lt}..{gt}]"
            elif kind == "swap":
                _, i, j, (lo, hi), arr = frame
                hi_set = {i, j}
                op_str = f"swap({i}, {j}) in [{lo}..{hi}]"
        elif isinstance(frame, dict):
            arr = frame.get("array", [])
            hi_set = frame.get("highlight", set())
            lo, hi = frame.get("range", (0, max(0, len(arr) - 1)))
            op_str = frame.get("op", "")

        if not arr:
            return

        n = len(arr)
        avail_w = self.canvas_inner_rect.w - 80
        bar_w = max(16, min(48, avail_w // n - 8))
        gap = 8
        total_w = n * (bar_w + gap) - gap
        start_x = self.canvas_inner_rect.centerx - total_w // 2
        base_y = self.canvas_inner_rect.bottom - 60

        max_pts = max((e.total_points for e in arr), default=100)
        max_pts = max(1, max_pts)
        max_h = 200

        for i, entry in enumerate(arr):
            h = max(12, int((entry.total_points / max_pts) * max_h))
            bx = start_x + i * (bar_w + gap)
            by = base_y - h

            bar_rect = pygame.Rect(bx, by, bar_w, h)
            if i in hi_set:
                fill_col = T.WARNING
                border_col = T.ACCENT_DEEP
            elif lo <= i <= hi:
                fill_col = T.ACCENT
                border_col = T.ACCENT_DEEP
            else:
                fill_col = T.ACCENT_SOFT
                border_col = T.TEXT_MUTED

            pygame.draw.rect(self.screen, fill_col, bar_rect, border_top_left_radius=4, border_top_right_radius=4)
            pygame.draw.rect(self.screen, border_col, bar_rect, width=1, border_top_left_radius=4, border_top_right_radius=4)

            v_txt = self.font_xs.render(str(entry.total_points), True, T.TEXT_DARK)
            self.screen.blit(v_txt, v_txt.get_rect(center=(bx + bar_w // 2, by - 10)))

            r_txt = self.font_xs.render(f"#{entry.racer_id}", True, T.ACCENT_DEEP if i in hi_set else T.TEXT_MUTED)
            self.screen.blit(r_txt, r_txt.get_rect(center=(bx + bar_w // 2, base_y + 12)))

        op_surf = self.font_s_bold.render(op_str, True, T.ACCENT_DEEP)
        self.screen.blit(op_surf, (self.canvas_inner_rect.x + 20, self.canvas_inner_rect.bottom - 32))

    def _draw_heap_array(self, panel_rect: pygame.Rect, heap_entries: list[ChampionshipEntry],
                         highlight_ids: set[int] | None = None,
                         highlight_color: tuple[int, int, int] = (70, 195, 115),
                         root_label: str = "root") -> None:
        """Draw heap entries as a horizontal wrapped array of 90x40 boxes (max 20 shown)."""
        highlight_ids = highlight_ids or set()
        depth_surf = self.font_xs.render(
            "Depth 0:[0]  Depth 1:[1-2]  Depth 2:[3-6]  Depth 3:[7-14]  D4:[15-19]",
            True, T.TEXT_MUTED,
        )
        self.screen.blit(depth_surf, (panel_rect.x + 12, panel_rect.y + 30))

        box_w, box_h = 90, 40
        gap_x, gap_y = 12, 8
        cols = max(1, (panel_rect.w - 24 + gap_x) // (box_w + gap_x))
        cols = min(cols, 8)
        total_w = cols * box_w + (cols - 1) * gap_x
        start_x = panel_rect.centerx - total_w // 2
        start_y = panel_rect.y + 52

        shown = heap_entries[:20]
        for idx, entry in enumerate(shown):
            r = idx // cols
            c = idx % cols
            bx = start_x + c * (box_w + gap_x)
            by = start_y + r * (box_h + gap_y)
            box_rect = pygame.Rect(bx, by, box_w, box_h)
            self.topk_box_rects.append(box_rect)

            is_hl = entry.racer_id in highlight_ids
            if is_hl:
                fill_col = highlight_color
                border_col = (30, 120, 65)
                txt_col = (255, 255, 255)
            elif idx == 0:
                fill_col = T.ACCENT_SOFT
                border_col = T.ACCENT_DEEP
                txt_col = T.ACCENT_DEEP
            else:
                fill_col = (252, 250, 255)
                border_col = (205, 195, 225)
                txt_col = T.TEXT_DARK

            pygame.draw.rect(self.screen, fill_col, box_rect, border_radius=8)
            pygame.draw.rect(self.screen, border_col, box_rect, width=2 if (is_hl or idx == 0) else 1, border_radius=8)

            tag = f"[{idx}:{root_label}]" if idx == 0 else f"[{idx}]"
            l1 = self.font_xs.render(f"{tag} R#{entry.racer_id}", True, txt_col)
            l2 = self.font_xs.render(f"{entry.total_points} pts", True, txt_col)
            self.screen.blit(l1, l1.get_rect(center=(box_rect.centerx, box_rect.y + 12)))
            self.screen.blit(l2, l2.get_rect(center=(box_rect.centerx, box_rect.y + 28)))

        if len(heap_entries) > 20:
            rows_used = (len(shown) + cols - 1) // cols
            more_y = start_y + rows_used * (box_h + gap_y) + 2
            more_surf = self.font_xs.render(f"… + {len(heap_entries) - 20} more", True, T.TEXT_MUTED)
            self.screen.blit(more_surf, (panel_rect.x + 14, more_y))

    def _draw_topk_canvas(self, trace_index: int | None = None) -> None:
        """Side-by-side Visualizer comparing real top_k and top_k_by_heapify traces."""
        idx = self.step if trace_index is None else trace_index
        if not self.trace or idx < 0 or idx >= len(self.trace):
            return
        self.topk_box_rects = []
        frame = self.trace[idx]
        tk_step = frame.get("topk_step", ("final", []))
        hf_step = frame.get("heapify_step", ("final", []))
        k = frame.get("k", 5)

        panel_h = max(300, self.canvas_inner_rect.h - 48)
        panel_w = (self.canvas_inner_rect.w - 36) // 2

        # Left Panel: Size-k Heap (top_k)
        left_rect = pygame.Rect(self.canvas_inner_rect.x + 12, self.canvas_inner_rect.y + 38, panel_w, panel_h)
        pygame.draw.rect(self.screen, (244, 240, 252), left_rect, border_radius=12)
        pygame.draw.rect(self.screen, (200, 190, 220), left_rect, width=1, border_radius=12)
        lt_surf = self.font_s_bold.render(f"1. Size-{k} Min-Heap (top_k)", True, T.ACCENT_DEEP)
        self.screen.blit(lt_surf, lt_surf.get_rect(center=(left_rect.centerx, left_rect.y + 16)))

        tk_kind = tk_step[0]
        tk_hl: set[int] = set()
        if tk_kind == "final":
            tk_heap = tk_step[1]
            tk_note = f"final top-{k}: {[f'#{e.racer_id}' for e in tk_heap]}"
        else:
            _, tk_cur, tk_heap = tk_step
            if tk_kind == "insert" and tk_cur is not None:
                tk_hl.add(tk_cur.racer_id)
            tk_note = f"{tk_kind} R#{tk_cur.racer_id} ({tk_cur.total_points} pts)"

        self._draw_heap_array(left_rect, tk_heap, highlight_ids=tk_hl,
                              highlight_color=(60, 180, 105), root_label="worst")
        tkn_surf = self.font_xs.render(tk_note[:58], True, T.TEXT_DARK)
        self.screen.blit(tkn_surf, (left_rect.x + 14, left_rect.bottom - 22))

        # Right Panel: Heapify + Extract-Min (top_k_by_heapify)
        right_rect = pygame.Rect(left_rect.right + 12, self.canvas_inner_rect.y + 38, panel_w, panel_h)
        pygame.draw.rect(self.screen, (244, 240, 252), right_rect, border_radius=12)
        pygame.draw.rect(self.screen, (200, 190, 220), right_rect, width=1, border_radius=12)
        rt_surf = self.font_s_bold.render("2. Heapify + Extract (top_k_by_heapify)", True, T.ACCENT_DEEP)
        self.screen.blit(rt_surf, rt_surf.get_rect(center=(right_rect.centerx, right_rect.y + 16)))

        hf_kind = hf_step[0]
        hf_extracted: list[ChampionshipEntry] = []
        hf_hl: set[int] = set()
        if hf_kind == "final":
            hf_heap = []
            hf_extracted = hf_step[1]
            hf_note = f"final top-{k}: {[f'#{e.racer_id}' for e in hf_extracted]}"
        elif hf_kind == "heapify":
            _, _, hf_heap = hf_step
            if hf_heap:
                hf_hl.add(hf_heap[0].racer_id)
            hf_note = f"heapified n={len(hf_heap)} (best R#{hf_heap[0].racer_id} at root)"
        else:
            _, hf_cur, hf_heap, hf_extracted = hf_step
            if hf_heap:
                hf_hl.add(hf_heap[0].racer_id)
            hf_note = f"extracted R#{hf_cur.racer_id} ({hf_cur.total_points} pts)"

        self._draw_heap_array(right_rect, hf_heap, highlight_ids=hf_hl,
                              highlight_color=(230, 175, 40), root_label="best")

        # Extracted chips along bottom of right panel (never overlaps heap boxes)
        ext_txt = "Extracted: " + (" ".join(f"#{e.racer_id}({e.total_points})" for e in hf_extracted[:k]) or "—")
        ext_surf = self.font_xs.render(ext_txt[:62], True, T.ACCENT_DEEP)
        self.screen.blit(ext_surf, (right_rect.x + 14, right_rect.bottom - 42))

        hfn_surf = self.font_xs.render(hf_note[:58], True, T.TEXT_DARK)
        self.screen.blit(hfn_surf, (right_rect.x + 14, right_rect.bottom - 22))

    def _draw_event_heap_canvas(self) -> None:
        """Visualizer for Event Heap Priority Queue."""
        # Draw queue timeline
        t_rect = pygame.Rect(self.canvas_inner_rect.x + 20, self.canvas_inner_rect.y + 50,
                             self.canvas_inner_rect.w - 40, 260)
        pygame.draw.rect(self.screen, (244, 240, 252), t_rect, border_radius=12)
        pygame.draw.rect(self.screen, (200, 190, 220), t_rect, width=1, border_radius=12)

        t_title = self.font_m.render("Simulated Deterministic Event Heap Schedule", True, T.TEXT_DARK)
        self.screen.blit(t_title, (t_rect.x + 16, t_rect.y + 16))

        y = t_rect.y + 52
        for i, item in enumerate(self.trace):
            is_cur = (i == self.step)
            r_box = pygame.Rect(t_rect.x + 16, y, t_rect.w - 32, 32)
            if is_cur:
                pygame.draw.rect(self.screen, T.ACCENT_SOFT, r_box, border_radius=6)
                pygame.draw.rect(self.screen, T.ACCENT_DEEP, r_box, width=1, border_radius=6)
            else:
                pygame.draw.rect(self.screen, (238, 234, 248), r_box, border_radius=6)

            txt = self.font_code.render(str(item), True, T.ACCENT_DEEP if is_cur else T.TEXT_DARK)
            self.screen.blit(txt, (r_box.x + 12, r_box.y + 6))
            y += 40

    # ------------------------------------------------------------------
    # Controls Panel
    # ------------------------------------------------------------------
    def _draw_controls(self) -> None:
        D.draw_neu_raised(self.screen, self.controls_rect, radius=14,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=4, shadow_blur=10)

        y = self.controls_rect.y + 16

        # Play / Pause Toggle
        play_rect = pygame.Rect(self.controls_rect.x + 20, y, 90, 40)
        play_label = "PAUSE" if self.playing else "PLAY"
        D.draw_neu_raised(self.screen, play_rect, radius=10,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=3, shadow_blur=6)
        D.draw_neu_text(self.screen, play_label, self.font_s_bold, T.ACCENT_DEEP, play_rect.center)

        # Step Back
        b_rect = pygame.Rect(self.controls_rect.x + 120, y, 85, 40)
        D.draw_neu_raised(self.screen, b_rect, radius=10,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=3, shadow_blur=6)
        D.draw_neu_text(self.screen, "STEP BCK", self.font_s_bold, T.TEXT_DARK, b_rect.center)

        # Step Fwd
        f_rect = pygame.Rect(self.controls_rect.x + 215, y, 85, 40)
        D.draw_neu_raised(self.screen, f_rect, radius=10,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=3, shadow_blur=6)
        D.draw_neu_text(self.screen, "STEP FWD", self.font_s_bold, T.TEXT_DARK, f_rect.center)

        # Reset
        r_rect = pygame.Rect(self.controls_rect.x + 310, y, 85, 40)
        D.draw_neu_raised(self.screen, r_rect, radius=10,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=3, shadow_blur=6)
        D.draw_neu_text(self.screen, "RESET", self.font_s_bold, T.TEXT_DARK, r_rect.center)

        # Step Badge
        step_str = f"Step {self.step + 1} / {max(1, len(self.trace))}"
        step_surf = self.font_s_bold.render(step_str, True, T.TEXT_MUTED)
        self.screen.blit(step_surf, (self.controls_rect.x + 420, y + 10))

        # Speed Selector
        sx = self.controls_rect.right - 210
        spd_lbl = self.font_xs.render("Speed:", True, T.TEXT_MUTED)
        self.screen.blit(spd_lbl, (sx - 48, y + 10))

        for i, lbl in enumerate(["0.5×", "1×", "2×"]):
            r = pygame.Rect(sx + i * 62, y + 4, 56, 32)
            is_active = (i == self.speed_idx)
            if is_active:
                D.draw_neu_pressed(self.screen, r, radius=8,
                                   base_color=T.ACCENT_SOFT,
                                   shadow_color=T.BG_SHADOW_DARK,
                                   highlight_color=T.BG_LIGHT_HIGH,
                                   inset=2)
                t_col = T.ACCENT_DEEP
            else:
                D.draw_neu_raised(self.screen, r, radius=8,
                                  base_color=T.BG_BASE,
                                  shadow_color=T.BG_SHADOW_DARK,
                                  highlight_color=T.BG_LIGHT_HIGH,
                                  shadow_offset=2, shadow_blur=4)
                t_col = T.TEXT_DARK
            D.draw_neu_text(self.screen, lbl, self.font_xs, t_col, r.center)

    # ------------------------------------------------------------------
    # Diagnostic Panel (fixed below animation canvas, zero overlap)
    # ------------------------------------------------------------------
    def _diagnostic_line(self) -> str:
        name = self.algo_name
        step_num = self.step + 1
        total_steps = max(1, len(self.trace))
        frame = self.trace[self.step] if (0 <= self.step < len(self.trace)) else None

        if name == "BFS":
            vis = self.info.get("visited", 0)
            ex = self.info.get("examined_edges", 0)
            frontier = len(frame[4]) if (isinstance(frame, tuple) and frame[0] == "pop" and len(frame) >= 5) else 0
            return f"Visited: {vis} | Examined: {ex} | Frontier: {frontier} | Step {step_num}/{total_steps}"
        if name == "DFS":
            vis = self.info.get("visited", 0)
            cyc = self.info.get("cycles", "No")
            be = self.info.get("back_edges", 0)
            return f"Visited: {vis} | Cycles: {cyc} | Back-edges: {be} | Step {step_num}/{total_steps}"
        if name == "Dijkstra":
            exp = self.info.get("expanded", 0)
            rel = self.info.get("relaxed", 0)
            hops = self.info.get("heap_ops", 0)
            return f"Expanded: {exp} | Relaxed: {rel} | Heap ops: {hops} | Step {step_num}/{total_steps}"
        if name == "A*":
            exp = self.info.get("expanded", 0)
            rel = self.info.get("relaxed", 0)
            f_min = (
                f"{frame[4]:.3f}"
                if (isinstance(frame, tuple) and frame[0] == "pop" and len(frame) >= 5)
                else (
                    f"{frame[4]:.3f}"
                    if (isinstance(frame, tuple) and frame[0] == "relax" and len(frame) >= 5)
                    else self.info.get("cost", "—")
                )
            )
            return f"Expanded: {exp} | Relaxed: {rel} | f-min: {f_min} | Step {step_num}/{total_steps}"
        if name == "Top-k":
            h_sz = 0
            if isinstance(frame, dict):
                tk_st = frame.get("topk_step", ("final", []))
                h_sz = len(tk_st[1]) if tk_st[0] == "final" else len(tk_st[2])
            r_sz = self.info.get("k", 5)
            return f"Heap size: {h_sz} | Result size: {r_sz} | Step {step_num}/{total_steps}"
        if name in ("Merge Sort", "Quick Sort", "Heap Sort", "Merge", "Quick", "Heap"):
            cmps = self.info.get("comparisons", max(0, total_steps - 2))
            swaps = sum(1 for f in self.trace if isinstance(f, tuple) and f[0] in ("swap", "place"))
            return f"Comparisons: {cmps} | Swaps: {swaps} | Step {step_num}/{total_steps}"

        extra = self.info.get("extra", self.info.get("algorithm", name))
        return f"{extra[:68]} | Step {step_num}/{total_steps}"

    def _draw_stats(self) -> None:
        D.draw_neu_raised(self.screen, self.stats_rect, radius=14,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=4, shadow_blur=10)

        x1 = self.stats_rect.x + 20
        diag_str = self._diagnostic_line()
        diag_surf = self.font_diag.render(diag_str, True, T.ACCENT_DEEP)
        self.screen.blit(diag_surf, (x1, self.stats_rect.y + 18))

        D.draw_neu_divider(
            self.screen, x1, self.stats_rect.right - 20, self.stats_rect.y + 48,
            shadow_color=T.BG_SHADOW_DARK, highlight_color=T.BG_LIGHT_HIGH
        )

        meta_str = (
            f"Complexity: {self.info.get('complexity', 'O(V + E)')}   |   "
            f"Exec time: {self.info.get('execution_time', '0.00 ms')}"
        )
        meta_surf = self.font_s.render(meta_str, True, T.TEXT_DARK)
        self.screen.blit(meta_surf, (x1, self.stats_rect.y + 58))

        warning_msg = self.info.get("warning", "")
        if warning_msg:
            w_surf = self.font_xs.render(warning_msg, True, (160, 80, 20))
            self.screen.blit(w_surf, (x1, self.stats_rect.y + 82))

        legend_str = "TAB: Cycle Algorithm  ·  SPACE: Step Forward  ·  BACKSPACE: Step Back  ·  ESC: Return to Menu"
        leg_surf = self.font_xs.render(legend_str, True, T.TEXT_MUTED)
        self.screen.blit(leg_surf, (x1, self.stats_rect.bottom - 24))


# ----------------------------------------------------------------------
# Internal Helpers
# ----------------------------------------------------------------------
def _fake_entries(n: int) -> list[ChampionshipEntry]:
    rng = random.Random(42)
    out = []
    for i in range(n):
        e = ChampionshipEntry(racer_id=i)
        e.wins = rng.randint(0, 5)
        e.sum_of_finish_positions = rng.randint(3, 25)
        e.best_fastest_lap = rng.uniform(25.0, 75.0)
        # Keep total_points aligned with comparator rank so bar heights visibly sort
        e.total_points = max(10, e.wins * 20 + (30 - e.sum_of_finish_positions))
        out.append(e)
    return out


def _make_entry(rid: int, pts: int, wins: int, sumpos: int, lap: float) -> ChampionshipEntry:
    e = ChampionshipEntry(racer_id=rid)
    e.total_points = pts
    e.wins = wins
    e.sum_of_finish_positions = sumpos
    e.best_fastest_lap = lap
    return e


def _simulate_event_heap() -> list[str]:
    """Simulate push and pop order using real EventHeap implementation."""
    heap = EventHeap()
    specs = [
        (1, EventType.ROAD_BLOCKAGE,       25.0, 1),
        (2, EventType.OIL_SPILL,           15.0, 3),
        (3, EventType.SPEED_RESTRICTION,   30.0, 4),
        (4, EventType.SHORTCUT_TOGGLE,     40.0, 2),
        (5, EventType.NITRO_BOOSTER,       10.0, 6),
    ]
    for eid, et, tt, tid in specs:
        heap.push(Event(event_id=eid, type=et, trigger_time=tt, target_id=tid))

    trace = []
    while not heap.is_empty():
        ev = heap.pop()
        if ev is None:
            break
        trace.append(f"pop t={ev.trigger_time:.1f} {ev.type.value} prio={ev.priority} id={ev.event_id}")
    return trace
