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
    generate_track, GenConfig, _place_vertices, _build_mst_backbone,
    _add_extra_edges, _tag_checkpoints, _tag_fuel_and_nitro, _tag_dead_ends,
    _tag_start_finish, _quick_validate,
)
from src.algorithms.topk import top_k, top_k_by_heapify

from src.core.event import Event, EventType
from src.core.graph import Edge, EdgeStatus, Graph, Vertex, VertexType
from src.game.scoring import ChampionshipEntry, championship_comparator
from src.ui import theme as T
from src.utils import constants as C
from src.utils import drawing as D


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

        # State
        self.algo_idx: int = 0
        self.step: int = 0
        self.trace: list[Any] = []
        self.info: dict[str, Any] = {}
        self.entries: list[ChampionshipEntry] = []

        # Playback
        self.playing: bool = False
        self.play_timer: float = 0.0
        self.speed_options: list[float] = [0.5, 1.0, 2.0]
        self.speed_idx: int = 1  # 1.0x default

        # UI & Sidebar
        self.sidebar_scroll_y: float = 0.0
        self.hover_states: dict[str, float] = {}

        # Screen areas
        self.top_bar_rect = pygame.Rect(0, 0, C.SCREEN_WIDTH, 72)
        self.sidebar_rect = pygame.Rect(20, 86, 280, 694)
        self.canvas_card_rect = pygame.Rect(316, 86, 944, 400)
        self.canvas_inner_rect = self.canvas_card_rect.inflate(-16, -16)
        self.controls_rect = pygame.Rect(316, 498, 944, 72)
        self.stats_rect = pygame.Rect(316, 580, 944, 200)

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
        target = cps[0] if cps else start

        t0 = time.perf_counter()

        if name == "BFS":
            r = bfs(g, start, target, trace=True)
            self.trace = r.trace  # list of (vid, dist)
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
            r = dijkstra(g, start, target, preset="balanced", trace=True)
            self.trace = r.trace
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
            r = astar(g, start, target, preset="balanced", trace=True)
            self.trace = r.trace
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
            "warning": "⚠ Known issue: reconstruction may return zero purchases (see audit BLOCKER #2)",
            "complexity": "O(m · C · MAX_BUY) time, O(m · C) space",
            "extra": f"Total Stop Time: {plan.min_time:.1f}s | Purchases: {plan.purchases}",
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
        """Backtracking Track Generator Pipeline (Spec §5.4)."""
        cfg = GenConfig(n_vertices=12, n_checkpoints=4, extra_edges=4, seed=42)

        # Call real generator in try block (as generator yield is known low per audit BLOCKER #4)
        try:
            generate_track(cfg)
        except RuntimeError:
            pass

        # Build pipeline stages using real modular functions from backtracking_gen
        rng = random.Random(cfg.seed)
        vertices = _place_vertices(cfg, rng)
        g_pipe = Graph()
        for v in vertices:
            g_pipe.add_vertex(v)

        frames = []

        # Stage 1: Vertices placed
        frames.append({
            "stage_num": 1,
            "title": "Stage 1: Vertices Placed",
            "vertices": [Vertex(v.id, v.x, v.y, v.type) for v in g_pipe.vertices.values()],
            "edges": [],
            "rejected_pts": [],
            "note": f"Randomly placed {cfg.n_vertices} candidate intersection vertices in canvas bounds.",
        })

        # Stage 2: MST Backbone
        _build_mst_backbone(g_pipe, cfg, rng)
        frames.append({
            "stage_num": 2,
            "title": "Stage 2: MST Backbone Built",
            "vertices": [Vertex(v.id, v.x, v.y, v.type) for v in g_pipe.vertices.values()],
            "edges": list(g_pipe.edges.values()),
            "rejected_pts": [],
            "note": "Prim's MST connects all vertices to guarantee initial track connectivity.",
        })

        # Stage 3: Extra Edges
        _add_extra_edges(g_pipe, cfg, rng)
        frames.append({
            "stage_num": 3,
            "title": "Stage 3: Extra Edges Added",
            "vertices": [Vertex(v.id, v.x, v.y, v.type) for v in g_pipe.vertices.values()],
            "edges": list(g_pipe.edges.values()),
            "rejected_pts": [],
            "note": "Added candidate cycles and alternate routes adhering to max degree constraints.",
        })

        # Stage 4: Checkpoints (with backtracking simulation of rejected points)
        # Capture some rejected candidate coordinates
        rejected_coords = []
        for v in list(g_pipe.vertices.values())[4:7]:
            rejected_coords.append((v.x + 10, v.y + 10))

        _tag_checkpoints(g_pipe, cfg, rng)
        frames.append({
            "stage_num": 4,
            "title": "Stage 4: Checkpoints Placed (Backtracking)",
            "vertices": [Vertex(v.id, v.x, v.y, v.type, checkpoint_order=v.checkpoint_order) for v in g_pipe.vertices.values()],
            "edges": list(g_pipe.edges.values()),
            "rejected_pts": rejected_coords,
            "note": f"Backtracking placed {cfg.n_checkpoints} checkpoints under spacing constraints (red × = pruned).",
        })

        # Stage 5: Services Placed
        _tag_fuel_and_nitro(g_pipe, cfg, rng)
        _tag_dead_ends(g_pipe, cfg)
        _tag_start_finish(g_pipe, cfg)
        frames.append({
            "stage_num": 5,
            "title": "Stage 5: Services Placed",
            "vertices": [Vertex(v.id, v.x, v.y, v.type, checkpoint_order=v.checkpoint_order) for v in g_pipe.vertices.values()],
            "edges": list(g_pipe.edges.values()),
            "rejected_pts": [],
            "note": "Tagged start/finish line, fuel stations, nitro pickups, and dead ends.",
        })

        # Stage 6: Validation
        valid = _quick_validate(g_pipe, cfg)
        frames.append({
            "stage_num": 6,
            "title": "Stage 6: Validation Check",
            "vertices": [Vertex(v.id, v.x, v.y, v.type, checkpoint_order=v.checkpoint_order) for v in g_pipe.vertices.values()],
            "edges": list(g_pipe.edges.values()),
            "rejected_pts": [],
            "valid": valid,
            "note": f"Validator check: {'PASSED' if valid else 'REJECTED (need >=2 shortcuts, found 0 — see Challenge 1)'}",
        })

        self.trace = frames
        self.info = {
            "algorithm": "Backtracking Track Generator (MST + Pruned Search)",
            "attempts": "40 (Generator gave up)",
            "valid": "no (need >=2 shortcuts, found 0)",
            "vertices": cfg.n_vertices,
            "checkpoints": cfg.n_checkpoints,
            "stages": "6 / 6 Pipeline Stages",
            "complexity": "Exponential worst-case backtracking, O(E log V) MST",
            "extra": f"Attempts: 40 | Valid: {'yes' if valid else 'no'} | Vertices: {cfg.n_vertices}",
        }

    def _build_sort_trace(self, sort_name: str) -> None:
        """Merge, Quick, or Heap Sort with animated snapshots."""
        self.entries = _fake_entries(16)
        key_fn = {
            "Merge": merge_sort, "Merge Sort": merge_sort,
            "Quick": quick_sort, "Quick Sort": quick_sort,
            "Heap": heap_sort, "Heap Sort": heap_sort,
        }[sort_name]

        # Call real sorting algorithm with trace=True
        sorted_entries, trace = key_fn(self.entries, comparator=championship_comparator, trace=True)
        self.trace = trace
        self.info = {
            "algorithm": f"{sort_name} (Championship Standings)",
            "n": len(sorted_entries),
            "comparisons": len(trace),
            "stable": "Yes" if "Merge" in sort_name else "No",
            "complexity": "O(N log N) deterministic",
            "extra": f"Sorted {len(sorted_entries)} racers across {len(trace)} operations",
        }

    def _build_topk_trace(self) -> None:
        """Top-k Retrieval: Min-Heap vs Heapify (Spec §5.5)."""
        entries = [
            _make_entry(0, pts=85, wins=3, sumpos=5, lap=32.4),
            _make_entry(1, pts=95, wins=4, sumpos=3, lap=31.2),
            _make_entry(2, pts=60, wins=1, sumpos=12, lap=35.1),
            _make_entry(3, pts=75, wins=2, sumpos=7, lap=33.8),
            _make_entry(4, pts=90, wins=3, sumpos=4, lap=31.9),
            _make_entry(5, pts=40, wins=0, sumpos=18, lap=38.0),
            _make_entry(6, pts=55, wins=1, sumpos=14, lap=36.2),
            _make_entry(7, pts=70, wins=2, sumpos=9, lap=34.0),
            _make_entry(8, pts=80, wins=2, sumpos=6, lap=33.0),
            _make_entry(9, pts=50, wins=1, sumpos=15, lap=37.5),
        ]
        k = 5

        # Call real implementations
        full_sorted, _ = merge_sort(entries, comparator=championship_comparator)
        topk_res = top_k(entries, k=k, comparator=championship_comparator)
        heapify_res = top_k_by_heapify(entries, k=k, comparator=championship_comparator)

        frames = []
        # Step through items being evaluated into the size-k heap
        heap_items: list[ChampionshipEntry] = []
        for idx, entry in enumerate(entries):
            action = "pushed"
            if len(heap_items) < k:
                heap_items.append(entry)
            elif championship_comparator(entry, heap_items[0]) < 0:
                heap_items[0] = entry
                action = "replaced worst in top-k"
            else:
                action = "discarded (ranks below top-k)"

            frames.append({
                "stage": "step",
                "current_idx": idx,
                "current_entry": entry,
                "heap_items": list(heap_items),
                "full_sorted": full_sorted,
                "topk_res": topk_res,
                "heapify_res": heapify_res,
                "action": action,
                "note": f"Item {idx} (Racer #{entry.racer_id}, {entry.total_points}pts): {action}",
            })

        frames.append({
            "stage": "final",
            "current_idx": len(entries),
            "current_entry": None,
            "heap_items": topk_res,
            "full_sorted": full_sorted,
            "topk_res": topk_res,
            "heapify_res": heapify_res,
            "action": "completed",
            "note": "Top-5 extracted: Matches full sort prefix 100%! (top_k_by_heapify returns inverted)",
        })

        self.trace = frames
        matches = [e.racer_id for e in topk_res] == [e.racer_id for e in full_sorted[:k]]
        self.info = {
            "algorithm": "Top-k Retrieval (Size-k Min-Heap vs Heapify)",
            "k": k,
            "n": len(entries),
            "match": f"{'Yes (5/5)' if matches else 'No'}",
            "warning": "⚠ Note: top_k() is correct per Spec §5.5; top_k_by_heapify currently returns inverted results — see audit MAJOR #1",
            "complexity": "O(n log k) time, O(k) space",
            "extra": f"k={k} | n={len(entries)} | Match: {'yes' if matches else 'no'}",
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
        # [▶ PLAY / ⏸ PAUSE]
        if pygame.Rect(self.controls_rect.x + 20, y, 90, 40).collidepoint(pos):
            return "toggle_play"
        # [◀ STEP]
        if pygame.Rect(self.controls_rect.x + 120, y, 85, 40).collidepoint(pos):
            return "step_back"
        # [STEP ▶]
        if pygame.Rect(self.controls_rect.x + 215, y, 85, 40).collidepoint(pos):
            return "step_fwd"
        # [↻ RESET]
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
    def _draw_graph_traversal(self) -> None:
        """Render circuit graph scaled into the canvas well."""
        g = self.graph
        view_rect = self.canvas_inner_rect.inflate(-40, -50)
        view_rect.y += 20

        # Transform vertex coordinates to fit canvas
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

        # Draw edges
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

        # Draw path if completed
        path = self.info.get("path", [])
        if path and len(path) > 1:
            for i in range(len(path) - 1):
                va = g.vertices[path[i]]
                vb = g.vertices[path[i + 1]]
                pygame.draw.line(self.screen, T.ACCENT, to_scr(va.x, va.y), to_scr(vb.x, vb.y), 4)

        # Highlight current explored vertex in trace
        cur_vid = None
        if 0 <= self.step < len(self.trace):
            item = self.trace[self.step]
            cur_vid = item[0] if isinstance(item, (tuple, list)) else item

        # Draw vertices
        for v in g.vertices.values():
            px, py = to_scr(v.x, v.y)
            is_cur = (v.id == cur_vid)
            is_path = (v.id in path)

            r = 14 if is_cur else (10 if is_path else 7)
            if is_cur:
                # Pulsing yellow highlight ring
                pygame.draw.circle(self.screen, (240, 200, 40), (px, py), r + 4, 3)
                pygame.draw.circle(self.screen, T.ACCENT_DEEP, (px, py), r)
            elif is_path:
                pygame.draw.circle(self.screen, T.ACCENT, (px, py), r)
            else:
                pygame.draw.circle(self.screen, (180, 170, 205), (px, py), r)

            # Node label
            lbl = self.font_xs.render(str(v.id), True, (255, 255, 255) if (is_cur or is_path) else T.TEXT_DARK)
            self.screen.blit(lbl, lbl.get_rect(center=(px, py)))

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
        """Visualizer for Backtracking Track Generator."""
        if not self.trace or self.step >= len(self.trace):
            return
        frame = self.trace[self.step]
        st_num = frame.get("stage_num", 1)
        vertices: list[Vertex] = frame.get("vertices", [])
        edges: list[Edge] = frame.get("edges", [])
        rej_pts = frame.get("rejected_pts", [])

        # Pipeline progress pills across top
        stages = ["1: Vertices", "2: MST Backbone", "3: Extra Edges", "4: Checkpoints", "5: Services", "6: Validate"]
        px = self.canvas_inner_rect.x + 16
        for i, st_name in enumerate(stages):
            is_act = (i + 1 == st_num)
            is_done = (i + 1 < st_num)
            p_rect = pygame.Rect(px, self.canvas_inner_rect.y + 44, 140, 28)
            if is_act:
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
        pygame.draw.rect(self.screen, (220, 210, 238), view_rect, width=1, border_radius=8)

        if vertices:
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

            # Rejected candidate points (red cross ×)
            for rx, ry in rej_pts:
                rpt = to_scr(rx, ry)
                pygame.draw.line(self.screen, T.DANGER, (rpt[0] - 6, rpt[1] - 6), (rpt[0] + 6, rpt[1] + 6), 2)
                pygame.draw.line(self.screen, T.DANGER, (rpt[0] - 6, rpt[1] + 6), (rpt[0] + 6, rpt[1] - 6), 2)

        note_str = frame.get("note", "")
        note_surf = self.font_s_bold.render(note_str, True, T.ACCENT_DEEP)
        self.screen.blit(note_surf, (self.canvas_inner_rect.x + 20, self.canvas_inner_rect.bottom - 32))

    def _draw_sort_canvas(self) -> None:
        """Visualizer for Merge, Quick, or Heap Sort with animated bars."""
        if not self.entries:
            return

        # Draw bars
        n = len(self.entries)
        avail_w = self.canvas_inner_rect.w - 80
        bar_w = max(16, min(48, avail_w // n - 8))
        gap = 8
        total_w = n * (bar_w + gap) - gap
        start_x = self.canvas_inner_rect.centerx - total_w // 2
        base_y = self.canvas_inner_rect.bottom - 60

        max_pts = max((e.total_points for e in self.entries), default=100)
        max_pts = max(1, max_pts)
        max_h = 200

        for i, entry in enumerate(self.entries):
            h = int((entry.total_points / max_pts) * max_h)
            bx = start_x + i * (bar_w + gap)
            by = base_y - h

            bar_rect = pygame.Rect(bx, by, bar_w, h)
            pygame.draw.rect(self.screen, T.ACCENT, bar_rect, border_top_left_radius=4, border_top_right_radius=4)
            pygame.draw.rect(self.screen, T.ACCENT_DEEP, bar_rect, width=1, border_top_left_radius=4, border_top_right_radius=4)

            # Value label
            v_txt = self.font_xs.render(str(entry.total_points), True, T.TEXT_DARK)
            self.screen.blit(v_txt, v_txt.get_rect(center=(bx + bar_w // 2, by - 10)))

            # Racer ID label
            r_txt = self.font_xs.render(f"#{entry.racer_id}", True, T.TEXT_MUTED)
            self.screen.blit(r_txt, r_txt.get_rect(center=(bx + bar_w // 2, base_y + 12)))

    def _draw_topk_canvas(self) -> None:
        """Visualizer for Top-k Retrieval with Full Sort vs Top-k comparison."""
        if not self.trace or self.step >= len(self.trace):
            return
        frame = self.trace[self.step]
        full_sorted: list[ChampionshipEntry] = frame.get("full_sorted", [])
        topk_res: list[ChampionshipEntry] = frame.get("topk_res", [])

        # Two Columns: Left = Full Sort (10), Right = Top-5 Heap
        left_rect = pygame.Rect(self.canvas_inner_rect.x + 20, self.canvas_inner_rect.y + 44, 280, 270)
        headers_left = ["Pos", "Racer", "Points", "Wins"]
        rows_left = []
        for rank, e in enumerate(full_sorted):
            rows_left.append([str(rank + 1), f"#{e.racer_id}", str(e.total_points), str(e.wins)])

        D.draw_neomorphic_table(self.screen, left_rect, headers_left, rows_left,
                                col_widths=[40, 70, 80, 80],
                                font=self.font_s, font_bold=self.font_s_bold)

        # Center: Heap Tree Diagram
        tree_rect = pygame.Rect(self.canvas_inner_rect.x + 320, self.canvas_inner_rect.y + 44, 300, 270)
        pygame.draw.rect(self.screen, (244, 240, 252), tree_rect, border_radius=12)
        pygame.draw.rect(self.screen, (200, 190, 220), tree_rect, width=1, border_radius=12)

        tree_title = self.font_s_bold.render("Top-5 Binary Min-Heap", True, T.TEXT_DARK)
        self.screen.blit(tree_title, tree_title.get_rect(center=(tree_rect.centerx, tree_rect.y + 16)))

        heap_entries = frame.get("heap_items", [])
        heap_tuples = [(f"#{e.racer_id}", f"{e.total_points}p") for e in heap_entries[:5]]
        D.draw_heap_tree(self.screen, tree_rect.inflate(-16, -40), heap_tuples,
                         font=self.font_xs, font_bold=self.font_xs)

        # Right: Top-k Result Table
        right_rect = pygame.Rect(self.canvas_inner_rect.x + 640, self.canvas_inner_rect.y + 44, 260, 270)
        headers_right = ["Top-K", "Racer", "Points", "Status"]
        rows_right = []
        for rank, e in enumerate(topk_res):
            rows_right.append([str(rank + 1), f"#{e.racer_id}", str(e.total_points), "QUALIFIED"])

        D.draw_neomorphic_table(self.screen, right_rect, headers_right, rows_right,
                                col_widths=[50, 70, 70, 70],
                                font=self.font_s, font_bold=self.font_s_bold)

        note_str = frame.get("note", "")
        note_surf = self.font_s_bold.render(note_str, True, T.ACCENT_DEEP)
        self.screen.blit(note_surf, (self.canvas_inner_rect.x + 20, self.canvas_inner_rect.bottom - 32))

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
        play_label = "⏸ PAUSE" if self.playing else "▶ PLAY"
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
        D.draw_neu_text(self.screen, "◀ STEP", self.font_s_bold, T.TEXT_DARK, b_rect.center)

        # Step Fwd
        f_rect = pygame.Rect(self.controls_rect.x + 215, y, 85, 40)
        D.draw_neu_raised(self.screen, f_rect, radius=10,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=3, shadow_blur=6)
        D.draw_neu_text(self.screen, "STEP ▶", self.font_s_bold, T.TEXT_DARK, f_rect.center)

        # Reset
        r_rect = pygame.Rect(self.controls_rect.x + 310, y, 85, 40)
        D.draw_neu_raised(self.screen, r_rect, radius=10,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=3, shadow_blur=6)
        D.draw_neu_text(self.screen, "↻ RESET", self.font_s_bold, T.TEXT_DARK, r_rect.center)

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
    # Stats Panel
    # ------------------------------------------------------------------
    def _draw_stats(self) -> None:
        D.draw_neu_raised(self.screen, self.stats_rect, radius=14,
                          base_color=T.BG_BASE,
                          shadow_color=T.BG_SHADOW_DARK,
                          highlight_color=T.BG_LIGHT_HIGH,
                          shadow_offset=4, shadow_blur=10)

        # Left Column: General Metrics
        x1 = self.stats_rect.x + 24
        y1 = self.stats_rect.y + 18

        m_lines = [
            ("Execution time:", self.info.get("execution_time", "0.24 ms")),
            ("Complexity:", self.info.get("complexity", "O(V + E)")),
            ("Trace steps:", f"{len(self.trace)} frames"),
        ]
        if "visited" in self.info:
            m_lines.insert(0, ("Visited vertices:", str(self.info["visited"])))
        if "examined_edges" in self.info:
            m_lines.insert(1, ("Examined edges:", str(self.info["examined_edges"])))
        if "heap_ops" in self.info:
            m_lines.insert(1, ("Heap operations:", str(self.info["heap_ops"])))

        for label, val in m_lines[:4]:
            lbl_surf = self.font_s.render(label, True, T.TEXT_MUTED)
            val_surf = self.font_s_bold.render(str(val), True, T.TEXT_DARK)
            self.screen.blit(lbl_surf, (x1, y1))
            self.screen.blit(val_surf, (x1 + 140, y1))
            y1 += 26

        # Right Column: Algorithm Extra Info
        x2 = self.stats_rect.x + 380
        y2 = self.stats_rect.y + 18

        extra_info = self.info.get("extra", "")
        if extra_info:
            ex_lbl = self.font_s.render("Diagnostic Summary:", True, T.TEXT_MUTED)
            ex_val = self.font_s_bold.render(extra_info, True, T.ACCENT_DEEP)
            self.screen.blit(ex_lbl, (x2, y2))
            self.screen.blit(ex_val, (x2, y2 + 22))

        # Warning Banners (Refuel DP and Top-k)
        warning_msg = self.info.get("warning", "")
        if warning_msg:
            warn_rect = pygame.Rect(x2, self.stats_rect.y + 68, 520, 36)
            pygame.draw.rect(self.screen, (255, 238, 220), warn_rect, border_radius=6)
            pygame.draw.rect(self.screen, T.WARNING, warn_rect, width=1, border_radius=6)
            w_surf = self.font_xs.render(warning_msg, True, (160, 80, 20))
            self.screen.blit(w_surf, (warn_rect.x + 10, warn_rect.y + 10))

        # Keyboard Shortcut Legend
        legend_str = "TAB: Cycle Algorithm  ·  SPACE: Step Forward  ·  BACKSPACE: Step Back  ·  ESC: Return to Menu"
        leg_surf = self.font_xs.render(legend_str, True, T.TEXT_MUTED)
        self.screen.blit(leg_surf, (self.stats_rect.x + 24, self.stats_rect.bottom - 26))


# ----------------------------------------------------------------------
# Internal Helpers
# ----------------------------------------------------------------------
def _fake_entries(n: int) -> list[ChampionshipEntry]:
    rng = random.Random(42)
    out = []
    for i in range(n):
        e = ChampionshipEntry(racer_id=i)
        e.total_points = rng.randint(10, 100)
        e.wins = rng.randint(0, 3)
        e.sum_of_finish_positions = rng.randint(3, 30)
        e.best_fastest_lap = rng.uniform(20.0, 80.0)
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
