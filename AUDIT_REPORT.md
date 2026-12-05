# Smart Racing Championship — Full Audit Report

## 0. Executive Summary

- **Overall Status:** ~65% functionally complete. Foundational architecture, data structures, and sorting/graph traversal baselines are solid, but critical algorithmic flaws, missing spec-mandated gameplay integrations, and broken edge-case behaviors undermine the project.
- **Defect Counts:**
  - **BLOCKER:** 4
  - **MAJOR:** 4
  - **MINOR:** 4
- **Top 5 Things That Must Be Fixed Before Submission:**
  1. **Championship Comparator (`src/game/scoring.py:29-48`):** The comparator omits `total_points` entirely and sorts by `wins` first. A racer with 25 points and 1 win defeats a racer with 90 points and 0 wins, directly violating Spec §4.6.
  2. **Refuel DP Reconstruction & Type Handling (`src/algorithms/refuel_dp.py:92-158`):** The DP crashes with `TypeError` when float capacity/costs are provided (`C.MAX_FUEL = 100.0`), and forward pass overwrites `choice[j][f]`, causing backward path reconstruction to fail and return `[0] * m` (zero purchases), resulting in immediate fuel exhaustion.
  3. **Track Explorer Screen Disconnected (`run.py:250-258`):** `_open_track_explorer` is never called. Selecting a circuit in `TrackSelect` launches `_open_racing` directly, completely bypassing Track Explorer, route inspection, and manual comparison.
  4. **Lack of Algorithm Gameplay Integration (Spec §1 Design Principle):** Knapsack DP, Refuel DP, Greedy Heuristic, Prim's MST, and Backtracking Track Generator have **zero** integration into real-time gameplay (`src/game/`). Furthermore, Knapsack DP, Refuel DP, Greedy, MST, and Backtracking are absent from the Algorithm Lab (`src/ui/algorithm_lab.py`). A* is implemented but never used by any racer in the race engine.
  5. **Top-k Heapify Inversion (`src/algorithms/topk.py:52-66`):** `top_k_by_heapify` inverts the min-heap by reusing the `_Rev` wrapper, extracting the **bottom-k worst** racers instead of the top-k racers.
- **One-Line Honest Verdict:**
  *The project is a polished architectural shell that passes 50 unit tests and generates all experiment CSVs, but masks critical algorithmic bugs (points ignored in standings, refuel DP returning zero fuel, top-k heapify returning bottom racers) and fails the core spec mandate that all 12 algorithms must have active functional roles in gameplay.*

---

## 1. Repo Inventory (Phase 1)

The entire repository was walked (excluding `.git/`, `__pycache__/`, `.venv/`). Below is the complete inventory of 78 files:

| Path | Size (bytes) | Non-blank LOC | Status | One-line Evidence |
|---|---|---|---|---|
| `../MEMBER3_PLAN.md` | 20,131 | 228 | COMPLETE | Text document, 228 lines of text/documentation |
| `.gitignore` | 110 | 12 | COMPLETE | Static asset/file (110 bytes) |
| `ASSETS.md` | 5,271 | 91 | COMPLETE | 91 lines of text/documentation |
| `Context.md` | 5,857 | 97 | COMPLETE | 97 lines of text/documentation |
| `EXECUTION.md` | 7,616 | 176 | COMPLETE | 176 lines of text/documentation |
| `README.md` | 12,996 | 303 | COMPLETE | 303 lines of text/documentation |
| `STATUS.md` | 925 | 19 | COMPLETE | 19 lines of text/documentation |
| `TEAM.md` | 0 | 0 | EMPTY | 0 bytes or empty file |
| `assets/tracks/circuit_1.json` | 7,811 | 67 | COMPLETE | Valid JSON object (8 keys, V=19, E=30) |
| `assets/tracks/circuit_2.json` | 7,484 | 65 | COMPLETE | Valid JSON object (8 keys, V=19, E=28) |
| `assets/tracks/circuit_3.json` | 8,030 | 69 | COMPLETE | Valid JSON object (8 keys, V=21, E=30) |
| `experiments/challenge1_track_generation.py` | 5,497 | 125 | COMPLETE | 2 functions, 0 classes, valid AST |
| `experiments/challenge2_multi_objective.py` | 9,159 | 211 | COMPLETE | 6 functions, 0 classes, valid AST |
| `experiments/challenge3_live_topk.py` | 5,108 | 122 | COMPLETE | 3 functions, 0 classes, valid AST |
| `experiments/common.py` | 6,614 | 178 | COMPLETE | 6 functions, 1 classes, valid AST |
| `experiments/exp1_bfs_dfs.py` | 3,291 | 88 | COMPLETE | 4 functions, 0 classes, valid AST |
| `experiments/exp2_dijkstra_astar.py` | 4,057 | 102 | COMPLETE | 4 functions, 0 classes, valid AST |
| `experiments/exp3_dp_greedy.py` | 5,046 | 127 | COMPLETE | 7 functions, 0 classes, valid AST |
| `experiments/exp4_events_mst.py` | 4,388 | 116 | COMPLETE | 4 functions, 0 classes, valid AST |
| `experiments/exp5_sorting.py` | 4,451 | 118 | COMPLETE | 4 functions, 0 classes, valid AST |
| `experiments/results/challenge1/challenge1_report.txt` | 1,948 | 35 | COMPLETE | 35 lines of text/documentation |
| `experiments/results/challenge1/invalid_candidate.json` | 10,214 | 526 | COMPLETE | Valid JSON object (8 keys) |
| `experiments/results/challenge2/challenge2_report.txt` | 3,283 | 61 | COMPLETE | 61 lines of text/documentation |
| `experiments/results/challenge2_presets.csv` | 1,139 | 29 | COMPLETE | Generated CSV (1139 bytes) |
| `experiments/results/challenge3/challenge3_report.txt` | 2,403 | 39 | COMPLETE | 39 lines of text/documentation |
| `experiments/results/challenge3_live_topk.csv` | 393 | 10 | COMPLETE | Generated CSV (393 bytes) |
| `experiments/results/exp1_bfs_dfs.csv` | 552 | 7 | COMPLETE | Generated CSV (552 bytes) |
| `experiments/results/exp2_dijkstra_astar.csv` | 566 | 7 | COMPLETE | Generated CSV (566 bytes) |
| `experiments/results/exp3_dp_greedy.csv` | 902 | 16 | COMPLETE | Generated CSV (902 bytes) |
| `experiments/results/exp4_events_mst.csv` | 336 | 7 | COMPLETE | Generated CSV (336 bytes) |
| `experiments/results/exp5_sorting.csv` | 1,209 | 27 | COMPLETE | Generated CSV (1209 bytes) |
| `requirements.txt` | 13 | 1 | COMPLETE | 1 lines of text/documentation (`pygame>=2.5.0`) |
| `run.py` | 10,531 | 240 | COMPLETE | 15 functions, 2 classes, valid AST |
| `src/__init__.py` | 0 | 0 | EMPTY | 0 bytes, standard empty package marker |
| `src/algorithms/__init__.py` | 0 | 0 | EMPTY | 0 bytes, standard empty package marker |
| `src/algorithms/astar.py` | 5,489 | 135 | COMPLETE | 5 functions, 2 classes, valid AST |
| `src/algorithms/backtracking_gen.py` | 8,757 | 206 | COMPLETE | 11 functions, 1 classes, valid AST |
| `src/algorithms/bfs.py` | 3,044 | 75 | COMPLETE | 2 functions, 1 classes, valid AST |
| `src/algorithms/dfs.py` | 4,698 | 111 | COMPLETE | 4 functions, 1 classes, valid AST |
| `src/algorithms/dijkstra.py` | 5,449 | 136 | COMPLETE | 3 functions, 2 classes, valid AST |
| `src/algorithms/event_heap.py` | 4,291 | 97 | COMPLETE | 10 methods, 1 class, valid AST |
| `src/algorithms/heap_sort.py` | 1,739 | 44 | COMPLETE | 2 functions, 0 classes, valid AST |
| `src/algorithms/knapsack_dp.py` | 3,753 | 92 | COMPLETE | 2 functions, 2 classes, valid AST |
| `src/algorithms/knapsack_greedy.py` | 1,770 | 44 | COMPLETE | 1 functions, 0 classes, valid AST |
| `src/algorithms/merge_sort.py` | 2,217 | 62 | COMPLETE | 3 functions, 0 classes, valid AST |
| `src/algorithms/mst.py` | 2,746 | 66 | COMPLETE | 1 functions, 1 classes, valid AST |
| `src/algorithms/quick_sort.py` | 2,059 | 57 | COMPLETE | 3 functions, 0 classes, valid AST |
| `src/algorithms/refuel_dp.py` | 5,207 | 129 | COMPLETE | 1 functions, 1 classes, valid AST |
| `src/algorithms/topk.py` | 2,752 | 68 | COMPLETE | 2 functions, 1 classes, valid AST |
| `src/core/__init__.py` | 0 | 0 | EMPTY | 0 bytes, standard empty package marker |
| `src/core/event.py` | 3,363 | 74 | COMPLETE | 4 functions, 4 classes, valid AST |
| `src/core/graph.py` | 5,074 | 118 | COMPLETE | 16 functions, 5 classes, valid AST |
| `src/core/racer.py` | 2,905 | 78 | COMPLETE | 2 functions, 3 classes, valid AST |
| `src/core/track_loader.py` | 5,433 | 137 | COMPLETE | 6 functions, 0 classes, valid AST |
| `src/game/__init__.py` | 0 | 0 | EMPTY | 0 bytes, standard empty package marker |
| `src/game/ai_opponents.py` | 4,123 | 92 | COMPLETE | 9 functions, 0 classes, valid AST |
| `src/game/event_scheduler.py` | 11,114 | 238 | COMPLETE | 15 functions, 2 classes, valid AST |
| `src/game/race_engine.py` | 13,759 | 297 | COMPLETE | 16 functions, 3 classes, valid AST |
| `src/game/route_cost.py` | 4,360 | 89 | COMPLETE | 10 functions, 0 classes, valid AST |
| `src/game/scoring.py` | 2,782 | 56 | COMPLETE | 4 functions, 0 classes, valid AST |
| `src/ui/__init__.py` | 0 | 0 | EMPTY | 0 bytes, standard empty package marker |
| `src/ui/algorithm_lab.py` | 8,527 | 195 | COMPLETE | 9 functions, 1 classes, valid AST |
| `src/ui/dashboard.py` | 4,977 | 118 | COMPLETE | 8 functions, 1 classes, valid AST |
| `src/ui/main_menu.py` | 3,051 | 63 | COMPLETE | 3 functions, 1 classes, valid AST |
| `src/ui/racing_screen.py` | 7,348 | 169 | COMPLETE | 10 functions, 1 classes, valid AST |
| `src/ui/track_explorer.py` | 8,216 | 171 | COMPLETE | 10 functions, 1 classes, valid AST |
| `src/utils/__init__.py` | 0 | 0 | EMPTY | 0 bytes, standard empty package marker |
| `src/utils/constants.py` | 3,289 | 82 | COMPLETE | 1 functions, 0 classes, valid AST |
| `src/utils/drawing.py` | 7,673 | 171 | COMPLETE | 10 functions, 0 classes, valid AST |
| `src/utils/validators.py` | 7,292 | 179 | COMPLETE | 8 functions, 1 classes, valid AST |
| `tests/__init__.py` | 0 | 0 | EMPTY | 0 bytes, standard empty package marker |
| `tests/test_bfs_dfs.py` | 4,769 | 115 | COMPLETE | 10 functions, 0 classes, valid AST |
| `tests/test_dijkstra_astar.py` | 4,797 | 116 | COMPLETE | 12 functions, 0 classes, valid AST |
| `tests/test_dp_greedy.py` | 5,119 | 138 | COMPLETE | 12 functions, 0 classes, valid AST |
| `tests/test_graph.py` | 4,169 | 99 | COMPLETE | 9 functions, 0 classes, valid AST |
| `tests/test_sorting.py` | 5,182 | 127 | COMPLETE | 13 functions, 0 classes, valid AST |
| `tools/check_circuits.py` | 1,179 | 28 | COMPLETE | 1 functions, 0 classes, valid AST |
| `tools/generate_circuits.py` | 2,788 | 64 | COMPLETE | 2 functions, 0 classes, valid AST |

### Grep Sweep Outputs

1. `grep -rn "TODO\|FIXME\|XXX\|HACK" src/ tests/ experiments/ tools/`:
   - **Count: 0**
2. `grep -rn "NotImplementedError" src/`:
   - **Count: 0**
3. `grep -rn "^\s*pass\s*$" src/ tests/ experiments/ tools/`:
   - **Count: 2**
     - `src/game/event_scheduler.py:210: pass` (Handles `EdgeStatus.RESTRICTED` in `_apply_shortcut_toggle`)
     - `experiments/exp4_events_mst.py:90: pass` (Stub iteration in warm-up loop)
4. `grep -rn "return None$" src/algorithms/`:
   - **Count: 2**
     - `src/algorithms/event_heap.py:83: return None` (When popping from empty heap)
     - `src/algorithms/event_heap.py:113: return None` (When peeking empty heap)
5. `grep -rn "return \[\]$\|return {}$" src/algorithms/`:
   - **Count: 2**
     - `src/algorithms/topk.py:31: return []` (When k <= 0 or items empty)
     - `src/algorithms/topk.py:59: return []` (When k <= 0 or items empty)
6. Orphan functions in `src/algorithms/` (functions defined in `src/algorithms/` that are never imported outside their own module):
   - `dijkstra.next_waypoint_for_racer` in `src/algorithms/dijkstra.py` (Never imported or called anywhere in repo)
   - `knapsack_dp.detour_cost_scalar` in `src/algorithms/knapsack_dp.py` (Never imported or called anywhere in repo)
   - `topk.top_k_by_heapify` in `src/algorithms/topk.py` (Imported only in `experiments/challenge3_live_topk.py` for timing; never called in gameplay or tests)

### State of the Repo
The repository structure is clean and well-organized with 0 syntax errors across all 78 files. Stubs flagged in earlier planning docs (`MEMBER3_PLAN.md`) have all been implemented, and all 50 unit tests compile and run cleanly. However, beneath this polished exterior, several algorithms are detached orphans: Knapsack DP, Refuel DP, Greedy, Prim's MST, and Backtracking exist solely in isolation or in offline scripts/experiments, completely absent from the interactive game loop. In addition, critical logic bugs compromise championship standings, refuel planning, dead-end detection, and top-k heapify retrieval.

---

## 2. The 12 Mandatory Algorithms (Spec §6)

### 1. BFS — `src/algorithms/bfs.py`
- **Spec §6 required use:** Reachability and minimum-edge-count path.
- **Implemented?** COMPLETE
- **Public function(s) exposed:**
  - `bfs(graph: Graph, start: int, target: int | None = None, trace: bool = False) -> BFSResult`
  - `bfs_reachable(graph: Graph, start: int) -> set[int]`
- **Correctness argument in code:** Queue-based level-order traversal guarantees shortest path in unweighted graphs (minimum edge count).
- **Complexity documented:** `O(V + E)` time, `O(V)` auxiliary space.
- **Called from gameplay?** NO. Never called during racing (`src/game/race_engine.py`). Only called in `src/ui/track_explorer.py:70`, which itself is bypassed in `run.py`.
- **Called from Algorithm Lab?** YES (`src/ui/algorithm_lab.py:71`).
- **Uses same function both places?** YES (`src.algorithms.bfs.bfs`).
- **Unit tests covering it?** `tests/test_bfs_dfs.py:test_bfs_minimum_edge_count`, `test_bfs_source_equals_target`, `test_bfs_unreachable`, `test_bfs_disconnected_components`, `test_bfs_visited_and_examined_counters`.
- **Experiment covering it?** `experiments/exp1_bfs_dfs.py` (Part A & B).
- **Bugs / gaps found:** None in algorithm code. Target reachability, disconnected graphs, and minimum edge counts behave as specified.
- **Severity:** MINOR (Game integration is missing during live race).

### 2. DFS — `src/algorithms/dfs.py`
- **Spec §6 required use:** Traversal, cycles, components and bounded alternative-path search.
- **Implemented?** PARTIAL
- **Public function(s) exposed:**
  - `dfs(graph: Graph, start: int, trace: bool = False) -> DFSResult`
  - `all_components(graph: Graph) -> list[list[int]]`
  - `find_dead_ends(graph: Graph, finish_id: int) -> list[int]`
- **Correctness argument in code:** Preorder discovery + recursion stack identifies back-edges to detect cycles. Reverse BFS from finish identifies dead ends.
- **Complexity documented:** `O(V + E)` time, `O(V)` auxiliary space.
- **Called from gameplay?** NO. Never called during racing.
- **Called from Algorithm Lab?** YES (`src/ui/algorithm_lab.py:78`).
- **Uses same function both places?** YES (`src.algorithms.dfs.dfs`).
- **Unit tests covering it?** `tests/test_bfs_dfs.py:test_dfs_cycle_detection`, `test_dfs_no_cycle_on_tree`, `test_dfs_components`, `test_find_dead_ends_returns_list`.
- **Experiment covering it?** `experiments/exp1_bfs_dfs.py` (Part C).
- **Bugs / gaps found:**
  1. `find_dead_ends()` (`dfs.py:94-132`) builds reverse adjacency treating undirected edges (`directed: false`) as reversible. Consequently, on all three real circuits (`circuit_1.json`, `circuit_2.json`, `circuit_3.json`), `find_dead_ends()` detects **0 dead ends** even though each circuit has a tagged dead end vertex (v18, v18, v20). This violates Spec §5.1.
  2. Bounded alternative-path search is **not implemented** in `dfs.py`. The docstring admits: *"we do NOT enumerate simple paths here. Alternative-route enumeration lives in dijkstra (via cost comparison), not in DFS."*
- **Severity:** MAJOR

### 3. Dijkstra — `src/algorithms/dijkstra.py`
- **Spec §6 required use:** Optimal path with non-negative scalar costs.
- **Implemented?** COMPLETE
- **Public function(s) exposed:**
  - `dijkstra(graph: Graph, start: int, target: int, preset: str = "balanced", trace: bool = False) -> DijkstraResult`
  - `dijkstra_multi_leg(graph: Graph, start: int, waypoints: list[int], preset: str = "balanced") -> MultiLegResult`
  - `next_waypoint_for_racer(graph: Graph, next_checkpoint_index: int, finish_vertex: int) -> tuple[Optional[int], int]`
- **Correctness argument in code:** Non-negative edge costs ensure subpath optimality; min-heap extraction guarantees permanent labels upon settlement.
- **Complexity documented:** `O((V + E) log V)` with binary heap.
- **Called from gameplay?** YES (`src/game/race_engine.py:254` via `dijkstra_multi_leg`).
- **Called from Algorithm Lab?** YES (`src/ui/algorithm_lab.py:84`).
- **Uses same function both places?** YES.
- **Unit tests covering it?** `tests/test_dijkstra_astar.py:test_dijkstra_optimal_path`, `test_dijkstra_prefers_shortcut`, `test_dijkstra_source_equals_target`, `test_dijkstra_unreachable`, `test_dijkstra_excludes_blocked`, `test_multi_leg_preserves_checkpoint_order`.
- **Experiment covering it?** `experiments/exp2_dijkstra_astar.py`, `experiments/challenge2_multi_objective.py`.
- **Bugs / gaps found:** `next_waypoint_for_racer` is an orphan function (never called outside `dijkstra.py`). `RaceEngine` re-implements waypoint sequencing inline (`race_engine.py:265-270`).
- **Severity:** MINOR

### 4. A* — `src/algorithms/astar.py`
- **Spec §6 required use:** Heuristic-guided optimal path.
- **Implemented?** COMPLETE
- **Public function(s) exposed:**
  - `astar(graph: Graph, start: int, target: int, preset: str = "balanced", trace: bool = False) -> AStarResult`
  - `astar_multi_leg(graph: Graph, start: int, waypoints: list[int], preset: str = "balanced") -> MultiLegAStarResult`
  - `make_heuristic(graph: Graph, target: int, preset: str) -> Callable[[int], float]`
- **Correctness argument in code:** Heuristic $h(u) = rac{w_d}{REF\_DISTANCE} \cdot 	ext{euclidean}(u, goal)$ is proven admissible and consistent because edge distance $\ge$ Euclidean distance and all other cost components are non-negative. Consistency guarantees closed vertices do not require reopening.
- **Complexity documented:** Worst case comparable to Dijkstra; practical performance depends on heuristic.
- **Called from gameplay?** NO. A* is never used by racers in `src/game/race_engine.py` or `src/game/ai_opponents.py`. It is only called in `src/ui/track_explorer.py:74`.
- **Called from Algorithm Lab?** YES (`src/ui/algorithm_lab.py:92`).
- **Uses same function both places?** YES.
- **Unit tests covering it?** `tests/test_dijkstra_astar.py:test_astar_matches_dijkstra_cost`, `test_astar_heuristic_admissible`, `test_astar_source_equals_target`, `test_astar_unreachable`, `test_multi_leg_astar_matches`.
- **Experiment covering it?** `experiments/exp2_dijkstra_astar.py`.
- **Bugs / gaps found:** None in algorithm logic (matches Dijkstra optimal cost exactly on all test graphs). However, it violates Spec §1 by having no functional role in the live racing game.
- **Severity:** MAJOR (Due to missing gameplay integration).

### 5A. Dynamic Programming (0/1 Knapsack) — `src/algorithms/knapsack_dp.py`
- **Spec §6 required use:** 0/1 Knapsack pickup selection (Act 3, §5.3 Problem A).
- **Implemented?** COMPLETE (Algorithm only)
- **Public function(s) exposed:**
  - `knapsack_dp(items: list[PickupItem], budget: int, keep_table: bool = False) -> KnapsackResult`
  - `detour_cost_scalar(fuel_detour, time_detour, difficulty_penalty, w_fuel, w_time, w_diff) -> int`
- **Correctness argument in code:** Recurrence $dp[i][b] = \max(dp[i-1][b], dp[i-1][b-c_i] + v_i)$ with base case $dp[0][b] = 0$. Backward tracing reconstructs exact item set.
- **Complexity documented:** $O(m \cdot B)$ time, $O(m \cdot B)$ space with reconstruction. Pseudo-polynomial in budget $B$.
- **Called from gameplay?** NO. Not imported or called anywhere in `src/game/` or `src/ui/`.
- **Called from Algorithm Lab?** NO. Completely absent from `ALGO_LIST` and `src/ui/algorithm_lab.py`.
- **Uses same function both places?** NO (Called in neither).
- **Unit tests covering it?** `tests/test_dp_greedy.py:test_dp_matches_exhaustive_small`, `test_dp_reconstruction_cost_within_budget`, `test_dp_empty_budget`.
- **Experiment covering it?** `experiments/exp3_dp_greedy.py`.
- **Bugs / gaps found:** Fully detached from the application. `detour_cost_scalar` is an orphan function.
- **Severity:** BLOCKER (Spec §1 violation: zero functional role in gameplay; absent from Lab).

### 5B. Dynamic Programming (Refuel DP) — `src/algorithms/refuel_dp.py`
- **Spec §6 required use:** Refuelling plan (Act 3, §5.3 Problem B).
- **Implemented?** BROKEN / PARTIAL
- **Public function(s) exposed:**
  - `refuel_dp(stations_fuel_to_next, capacity, start_fuel, station_available, max_buy, stop_time) -> RefuelPlan`
- **Correctness argument in code:** DP state $dp[j][f]$ represents minimum additional stop time at station $j$ with fuel $f$.
- **Complexity documented:** $O(m \cdot C \cdot MAX\_BUY)$ time, $O(m \cdot C)$ space.
- **Called from gameplay?** NO. `race_engine.py:305` has an uncalled stub `_try_pickup_service` returning `False`.
- **Called from Algorithm Lab?** NO. Completely absent from Algorithm Lab.
- **Uses same function both places?** NO.
- **Unit tests covering it?** `tests/test_dp_greedy.py:test_refuel_dp_feasible_simple`, `test_refuel_dp_requires_purchase`, `test_refuel_dp_infeasible`.
- **Experiment covering it?** NONE. Exp 3 covers Knapsack DP vs Greedy; Exp 4 covers Events + MST. Refuel DP has **no experiment script**.
- **Bugs / gaps found:**
  1. **Crash on float parameters (`refuel_dp.py:92, 103`):** Constants define `MAX_FUEL = 100.0`. If float `capacity` or `max_buy` is passed, line 92 crashes with `TypeError: can't multiply sequence by non-int of type 'float'`, and line 104 crashes with `TypeError: 'float' object cannot be interpreted as an integer`.
  2. **Critical Reconstruction Bug (`refuel_dp.py:111, 146-157`):** During forward DP, `choice[j][f] = a` is overwritten whenever multiple purchases $a$ improve different successor fuel states. In the backward pass, `f_prev + a - d_j != f` fails, triggering line 155 (`if not found: purchases[j] = 0`). As proven in test execution, starting with 20 fuel for two legs of 30 fuel returns `feasible=True, min_time=2.0, purchases=[0, 0]`, causing the vehicle to run dry.
  3. **Superficial Unit Test:** `test_refuel_dp_requires_purchase` asserted only `plan.feasible` and `plan.min_time > 0.0`. It never asserted `plan.purchases`, masking this critical failure.
- **Severity:** BLOCKER

### 6. Greedy Heuristic — `src/algorithms/knapsack_greedy.py`
- **Spec §6 required use:** Benefit-to-cost pickup selection heuristic.
- **Implemented?** COMPLETE (Algorithm only)
- **Public function(s) exposed:**
  - `knapsack_greedy(items: list[PickupItem], budget: int) -> KnapsackResult`
- **Correctness argument in code:** Takes zero-cost positive items first, sorts remaining by $v_i / c_i$ descending, tie-breaks by ascending `item_id`, and takes items greedily. Explicitly documented as non-optimal.
- **Complexity documented:** $O(m \log m)$ time, $O(m)$ space.
- **Called from gameplay?** NO.
- **Called from Algorithm Lab?** NO.
- **Uses same function both places?** NO.
- **Unit tests covering it?** `tests/test_dp_greedy.py:test_greedy_feasible`, `test_greedy_suboptimal_on_spec_ABC`, `test_greedy_suboptimal_team_2`, `test_greedy_zero_cost_handled`, `test_greedy_deterministic_tie_break`.
- **Experiment covering it?** `experiments/exp3_dp_greedy.py`.
- **Bugs / gaps found:** Algorithm implementation is correct and properly handles ties and zero-cost items, but is completely detached from the game and Algorithm Lab.
- **Severity:** MAJOR

### 7. Backtracking — `src/algorithms/backtracking_gen.py`
- **Spec §6 required use:** Constraint-based track generation/placement.
- **Implemented?** COMPLETE (Offline tool only)
- **Public function(s) exposed:**
  - `generate_track(cfg: GenConfig) -> dict`
- **Correctness argument in code:** Pipeline: place vertices $	o$ MST backbone $	o$ extra candidate edges $	o$ backtracking placement of checkpoints, fuel, nitro, and obstacles under spacing pruning rules $	o$ validation $	o$ retry up to 40 attempts.
- **Complexity documented:** Exponential worst-case; pruning bounds practical search.
- **Called from gameplay?** NO. Not called in game or Algorithm Lab.
- **Called from tools / experiments?** `tools/generate_circuits.py:30`, `experiments/challenge1_track_generation.py:26`.
- **Uses same function both places?** N/A (Only used offline).
- **Unit tests covering it?** NONE in `tests/`. Covered in `challenge1_track_generation.py`.
- **Experiment covering it?** `experiments/challenge1_track_generation.py`, `experiments/exp4_events_mst.py`.
- **Bugs / gaps found:** Generator has a low validation yield on default parameters (documented in `STATUS.md`). Generates tracks with undirected dead ends that fail `find_dead_ends()`.
- **Severity:** MAJOR

### 8. Prim's MST — `src/algorithms/mst.py`
- **Spec §6 required use:** Undirected MST backbone; implement one (Prim or Kruskal).
- **Implemented?** COMPLETE
- **Public function(s) exposed:**
  - `prim_mst(graph: Graph, weight_fn=None) -> MSTResult`
- **Correctness argument in code:** Prim's algorithm with min-heap over cut edges grows a minimum spanning tree. If graph is disconnected, returns a minimum spanning forest and sets `is_spanning_tree = False`.
- **Complexity documented:** $O(E \log V)$ with binary heap.
- **Called from gameplay?** NO.
- **Called from Algorithm Lab?** NO.
- **Uses same function both places?** N/A.
- **Unit tests covering it?** NONE in `tests/`!
- **Experiment covering it?** `experiments/exp4_events_mst.py`.
- **Bugs / gaps found:** Completely omitted from `tests/` directory (only tested inside `experiments/exp4_events_mst.py`). Absent from gameplay and Algorithm Lab.
- **Severity:** MAJOR

### 9. Event Heap / Priority Queue — `src/algorithms/event_heap.py`
- **Spec §6 required use:** Race-event scheduling and top-k retrieval.
- **Implemented?** COMPLETE
- **Public function(s) exposed:**
  - `class EventHeap` with methods `push`, `cancel`, `pop`, `peek`, `peek_time`, `is_empty`, `stats`.
- **Correctness argument in code:** Min-heap keyed by `(trigger_time, priority, insertion_sequence, event_id)` ensures lower trigger times fire first, priority numbers break ties, and insertion sequence guarantees deterministic firing. Lazy deletion marks `cancelled=True` and discards upon top encounter.
- **Complexity documented:** $O(\log n)$ push, $O(\log n)$ amortized pop, $O(1)$ amortized peek.
- **Called from gameplay?** YES (`src/game/event_scheduler.py:79`).
- **Called from Algorithm Lab?** YES (`src/ui/algorithm_lab.py:113` via `_simulate_event_heap()`).
- **Uses same function both places?** YES.
- **Unit tests covering it?** NONE in `tests/`! (Covered only in `experiments/exp4_events_mst.py`).
- **Experiment covering it?** `experiments/exp4_events_mst.py`.
- **Bugs / gaps found:** Implementation is robust and strictly conforms to Spec §4.5, but has zero direct unit tests in `tests/`.
- **Severity:** MINOR

### 10. Merge Sort — `src/algorithms/merge_sort.py`
- **Spec §6 required use:** Primary championship ranking.
- **Implemented?** COMPLETE
- **Public function(s) exposed:**
  - `merge_sort(items: list, comparator: Callable[[object, object], int], trace: bool = False) -> tuple[list, list]`
- **Correctness argument in code:** Divide-and-conquer with stable two-way merge using `<=` on comparator output.
- **Complexity documented:** $O(n \log n)$ all cases, $O(n)$ extra space, stable.
- **Called from gameplay?** YES (`src/ui/dashboard.py:49`).
- **Called from Algorithm Lab?** YES (`src/ui/algorithm_lab.py:102`).
- **Uses same function both places?** YES.
- **Unit tests covering it?** `tests/test_sorting.py:test_all_sorts_agree_on_simple_list`, `test_empty_input`, `test_single_element`, `test_duplicate_heavy`, `test_tie_breaker_racer_id`, `test_wins_dominate`, `test_sum_positions_breaks_tie`, `test_fastest_lap_breaks_tie`.
- **Experiment covering it?** `experiments/exp5_sorting.py`, `experiments/challenge3_live_topk.py`.
- **Bugs / gaps found:** Algorithm implementation is correct; however, the passed `championship_comparator` contains a critical bug (omits points).
- **Severity:** NONE (Algorithm itself is sound).

### 11. Quick Sort — `src/algorithms/quick_sort.py`
- **Spec §6 required use:** Alternative ranking and comparison.
- **Implemented?** COMPLETE
- **Public function(s) exposed:**
  - `quick_sort(items: list, comparator: Callable[[object, object], int], trace: bool = False) -> tuple[list, list]`
- **Correctness argument in code:** Deterministic middle pivot with Dutch National Flag 3-way partition avoids $O(n^2)$ degradation on duplicate-heavy inputs.
- **Complexity documented:** $O(n \log n)$ average, $O(n^2)$ worst case.
- **Called from gameplay?** YES (`src/ui/dashboard.py:49`).
- **Called from Algorithm Lab?** YES (`src/ui/algorithm_lab.py:103`).
- **Uses same function both places?** YES.
- **Unit tests covering it?** `tests/test_sorting.py` (same test suite as Merge Sort).
- **Experiment covering it?** `experiments/exp5_sorting.py`.
- **Bugs / gaps found:** Correct implementation.
- **Severity:** NONE.

### 12. Heap Sort — `src/algorithms/heap_sort.py`
- **Spec §6 required use:** Third ranking implementation.
- **Implemented?** COMPLETE
- **Public function(s) exposed:**
  - `heap_sort(items: list, comparator: Callable[[object, object], int], trace: bool = False) -> tuple[list, list]`
- **Correctness argument in code:** Floyd's $O(n)$ build-heap followed by $n-1$ extractions with sift-down max-heapify in place.
- **Complexity documented:** $O(n \log n)$ all cases, in-place, NOT stable.
- **Called from gameplay?** YES (`src/ui/dashboard.py:49`).
- **Called from Algorithm Lab?** YES (`src/ui/algorithm_lab.py:104`).
- **Uses same function both places?** YES.
- **Unit tests covering it?** `tests/test_sorting.py` (same test suite as Merge Sort).
- **Experiment covering it?** `experiments/exp5_sorting.py`.
- **Bugs / gaps found:** Correct implementation.
- **Severity:** NONE.

### Supporting: Top-k Retrieval — `src/algorithms/topk.py`
- **Spec §6 required use:** Live top-k analytics (Act 5, §5.5).
- **Implemented?** BROKEN (`top_k_by_heapify`) / COMPLETE (`top_k`)
- **Public function(s) exposed:**
  - `top_k(items: list, k: int, comparator: Callable[[object, object], int]) -> list`
  - `top_k_by_heapify(items: list, k: int, comparator: Callable[[object, object], int]) -> list`
- **Called from gameplay?** YES (`src/ui/dashboard.py:54`).
- **Called from Algorithm Lab?** NO.
- **Bugs / gaps found:**
  - `top_k_by_heapify` (`src/algorithms/topk.py:52-66`) wraps all items in `_Rev`. `_Rev` reverses comparisons for a max-heap (worst item on top). Popping $k$ times from this heap extracts the **$k$ worst items** instead of the best items. As verified: `top_k` returned `[3, 1]`, while `top_k_by_heapify` returned `[4, 2]`.
- **Severity:** MAJOR

---

## 3. Spec Traceability Matrix (Spec §1-§9)

| Spec § | Requirement | Where Implemented | Where Invoked in Gameplay | Evidence Command Output | Status |
|---|---|---|---|---|---|
| **§1** | Playable circuits $\ge 3$ | `assets/tracks/circuit_[1-3].json` | `run.py:105` | `Circuit 1: V=19, Circuit 2: V=19, Circuit 3: V=21` | **MET** |
| **§1** | Checkpoints $\ge 10$ per circuit | `assets/tracks/circuit_[1-3].json` | `src/game/race_engine.py:67` | `CPs=10 for all 3 circuits` | **MET** |
| **§1** | Shortcuts $\ge 2$ per circuit | `assets/tracks/circuit_[1-3].json` | `src/game/race_engine.py:32` | `Shortcuts=2 for all 3 circuits` | **MET** |
| **§1** | 1 human + $\ge 3$ AI opponents | `src/game/ai_opponents.py:103-117` | `src/ui/racing_screen.py:48-50` | `Racers: You, Apex, Blaze, Cinder` | **MET** |
| **§1** | 5 GUI screens | `src/ui/*.py` | `run.py:117` | `5 screen classes present` | **PARTIAL** (Explorer bypassed) |
| **§1** | 12 mandatory algorithms | `src/algorithms/*.py` | Various | `14 files exist in src/algorithms/` | **PARTIAL** (Integration gaps) |
| **§1** | Algorithm functional role in game | `src/game/race_engine.py` | `src/game/` | Dijkstra, EventHeap, Sorts called; DP, Greedy, MST, Backtracking, A* NOT called | **FAIL** |
| **§1** | Lab calls same code as game | `src/ui/algorithm_lab.py` | Gameplay | BFS, DFS, Dijkstra, A*, Sorts, Heap shared; DP, Greedy, MST, Backtracking absent in Lab | **PARTIAL** |
| **§2.1** | Main Menu (5 features) | `src/ui/main_menu.py` | `run.py:124` | Championship, Quick Race, Lab, Quit present; Instructions & Settings MISSING | **PARTIAL** |
| **§2.1** | Track Explorer | `src/ui/track_explorer.py` | `run.py:143` (Dead code) | File exists, displays graph/routes, but never loaded in UI flow | **PARTIAL** |
| **§2.1** | Racing Screen | `src/ui/racing_screen.py` | `run.py:156` | Cars, HUD, event log, leaderboard rendered | **MET** |
| **§2.1** | Algorithm Lab | `src/ui/algorithm_lab.py` | `run.py:177` | Step-through, trace list, counters for 8 algorithms | **PARTIAL** (Omitted 5 algorithms) |
| **§2.1** | Championship Dashboard | `src/ui/dashboard.py` | `run.py:171` | Standings table, sort toggle, top-k view | **MET** |
| **§3.1** | Adjacency list representation | `src/core/graph.py:67-146` | Engine & UI | Adjacency dict: `_neighbors_out`, `_neighbors_in` | **MET** |
| **§3.1** | Vertex fields | `src/core/graph.py:37` | Core | `id, x, y, type, checkpoint_order, active` present | **MET** |
| **§3.1** | Edge fields | `src/core/graph.py:47` | Core | `id, from_vertex, to_vertex, distance, base_time, fuel_cost, difficulty, status, is_shortcut, directed` | **MET** |
| **§3.1** | Dynamic edge blocking | `src/core/graph.py:112` | `event_scheduler.py:206` | Status toggled without rebuilding graph | **MET** |
| **§3.3** | Cost formula & normalization | `src/game/route_cost.py:67-82` | Dijkstra / A* | $w_d D + w_t T + w_f F + w_r R + w_o O$ normalized | **MET** |
| **§3.3** | Preset divergence demonstration | `experiments/challenge2_multi_objective.py` | `challenge2_presets.csv` | Divergence confirmed on Circuit 1 (e.g. 0->5, 0->6, 0->11) | **MET** |
| **§4.2** | Lap progression & ordered CPs | `src/game/race_engine.py:228-245` | `race_engine.py:236` | Lap only increments after all checkpoints visited in order | **MET** |
| **§4.2** | Shortcut only when open | `src/core/graph.py:59` | Dijkstra / Engine | Passable check excludes `BLOCKED` status | **MET** |
| **§4.2** | DNF on fuel exhaustion | `src/game/race_engine.py:202-212` | Engine tick | Marks `racer.dnf = True` when fuel cannot cover edge | **MET** |
| **§4.3** | Fuel formula & limits | `src/utils/constants.py:43` | `race_engine.py:179` | `MAX_FUEL=100.0`, multiplier $= 1.0 + 0.1 	imes (diff - 1)$, max buy $40$ | **MET** |
| **§4.3** | Nitro mechanics | `src/utils/constants.py:53` | `race_engine.py:186-193` | Max 3 charges, 1.5x speed for 4s, 2x fuel penalty | **MET** |
| **§4.4** | Deterministic AI opponents | `src/game/ai_opponents.py:32` | `race_engine.py:86` | Determinism verified (`Identical: True`), but strategies simplified | **PARTIAL** |
| **§4.5** | Event heap tie-break & lazy cancel | `src/algorithms/event_heap.py:45-83` | `event_scheduler.py:79` | Key `(trigger_time, priority, seq, id)`, lazy deletion verified | **MET** |
| **§4.5** | Overlapping effects resolution | `src/game/event_scheduler.py:22-30` | `event_scheduler.py:180` | Strictest active wins: `max(difficulty_delta)`, `min(speed_mult)` | **MET** |
| **§4.6** | Championship points table | `src/utils/constants.py:90` | `scoring.py:55` | 25, 18, 15, 12, 10, 8, 6, 4, 2, 1 | **MET** |
| **§4.6** | Championship tie-break order | `src/game/scoring.py:29-48` | Dashboard & scoring | **OMITS POINTS ENTIRELY**; sorts by wins first | **FAIL** |
| **§5.1** | DFS cycle & dead-end analysis | `src/algorithms/dfs.py:78-132` | Track Explorer | Dead-end returns 0 on all 3 real circuits | **FAIL** |
| **§5.1** | Alternative route limit | `src/algorithms/dfs.py` | UI | No path enumeration panel; limit MISSING | **MISSING** |
| **§5.2** | Checkpoint-aware Dijkstra & A* | `src/algorithms/dijkstra.py:137` | `race_engine.py:254` | Preserves checkpoint sequence via multi-leg routing | **MET** |
| **§5.2** | A* heuristic admissibility | `src/algorithms/astar.py:4` | Track Explorer | Proven admissible and consistent; documented | **MET** |
| **§5.3** | 0/1 Knapsack recurrence & greedy | `src/algorithms/knapsack_dp.py`, `knapsack_greedy.py` | Tests & Exp 3 | ABC counterexample and 2 team cases verified | **MET** |
| **§5.3** | Refuel DP implementation | `src/algorithms/refuel_dp.py` | Nowhere | Reconstruction bug returns 0; crashes on float | **FAIL** |
| **§5.4** | Backtracking track pipeline | `src/algorithms/backtracking_gen.py` | `generate_circuits.py` | Full pipeline with pruning and retry limit | **MET** |
| **§5.4** | Prim MST backbone | `src/algorithms/mst.py` | `backtracking_gen.py` | Binary heap Prim; returns forest if disconnected | **MET** |
| **§5.5** | 3 sorts + top-k with same comparator | `src/algorithms/*_sort.py`, `topk.py` | Dashboard | Same comparator passed; top_k_by_heapify inverted | **PARTIAL** |
| **§7** | Five experimental studies | `experiments/exp[1-5]*.py` | CLI | All 5 run, repeat $\ge 5$ runs, log CSVs | **MET** |
| **§8** | Challenge 1 (Rejected track) | `experiments/challenge1_track_generation.py` | Output files | Logs `invalid_candidate.json` with rejection reason | **MET** |
| **§8** | Challenge 2 (Multi-objective) | `experiments/challenge2_multi_objective.py` | Output files | Compares 4 presets, weight sweep, logs report + CSV | **MET** |
| **§8** | Challenge 3 (Live top-k vs full) | `experiments/challenge3_live_topk.py` | Output files | Benchmarks size-k heap vs full sort, logs report + CSV | **MET** |

---

## 4. Integration Audit (Spec §1 Design Principle)

Spec §1 states: *"every mandatory algorithm must have a functional role in the actual game. The Algorithm Lab must call the same algorithm implementation used by gameplay; a detached duplicate demonstration does not satisfy integration."*

| Algorithm | Gameplay Call Site | Lab Call Site | Same Function? | Verdict | Notes |
|---|---|---|---|---|---|
| **1. BFS** | `src/ui/track_explorer.py:70` | `src/ui/algorithm_lab.py:71` | YES (`bfs`) | **MAJOR** | No functional role in racing engine; only in explorer. |
| **2. DFS** | `src/ui/track_explorer.py:71` | `src/ui/algorithm_lab.py:78` | YES (`dfs`) | **MAJOR** | No functional role in racing engine; only in explorer. |
| **3. Dijkstra** | `src/game/race_engine.py:254` | `src/ui/algorithm_lab.py:84` | YES (`dijkstra`) | **MET** | Computes paths for racers and re-routes around closures. |
| **4. A\*** | None in `src/game/` | `src/ui/algorithm_lab.py:92` | YES (`astar`) | **MAJOR** | Racers never use A*; only present in explorer and lab. |
| **5A. Knapsack DP** | **None** | **None** | NO | **BLOCKER** | Absent from gameplay AND absent from Algorithm Lab. |
| **5B. Refuel DP** | **None** | **None** | NO | **BLOCKER** | Absent from gameplay AND absent from Algorithm Lab. |
| **6. Greedy** | **None** | **None** | NO | **MAJOR** | Absent from gameplay AND absent from Algorithm Lab. |
| **7. Backtracking** | **None** (Only offline tool) | **None** | NO | **MAJOR** | Absent from gameplay AND absent from Algorithm Lab. |
| **8. Prim MST** | **None** (Only offline tool) | **None** | NO | **MAJOR** | Absent from gameplay AND absent from Algorithm Lab. |
| **9. Event Heap** | `src/game/event_scheduler.py:79` | `src/ui/algorithm_lab.py:113` | YES (`EventHeap`)| **MET** | Powers event scheduling during live races. |
| **10. Merge Sort** | `src/ui/dashboard.py:49` | `src/ui/algorithm_lab.py:102` | YES (`merge_sort`) | **MET** | Primary ranking algorithm for championship standings. |
| **11. Quick Sort** | `src/ui/dashboard.py:49` | `src/ui/algorithm_lab.py:103` | YES (`quick_sort`) | **MET** | Alternative ranking algorithm on dashboard. |
| **12. Heap Sort** | `src/ui/dashboard.py:49` | `src/ui/algorithm_lab.py:104` | YES (`heap_sort`) | **MET** | Third ranking algorithm on dashboard. |
| **Top-k** | `src/ui/dashboard.py:54` | **None** | NO | **PARTIAL** | Displays top-k on dashboard; absent from Lab. |

---

## 5. GUI / Screens Audit (Spec §2)

| Screen | File | Lines | Present? | Required Controls Present? | Missing Features / Defects |
|---|---|---|---|---|---|
| **1. Main Menu** | `src/ui/main_menu.py` | 75 | YES | Mouse click, ESC | **Missing Instructions and Settings screens/panels** (Spec §2.1). Buttons only exist for Championship, Quick Race, Algorithm Lab, Quit. |
| **2. Track Explorer** | `src/ui/track_explorer.py` | 203 | YES (Code only) | Click start, Shift-click target, TAB preset, SPACE recompute | **DISCONNECTED FROM APP NAVIGATION.** In `run.py`, selecting a track launches `_open_racing`, completely bypassing `_open_track_explorer`. |
| **3. Racing Screen** | `src/ui/racing_screen.py` | 196 | YES | N (Nitro), `[` / `]` (Sim speed), P (Pause), R (Restart), ESC | **Human car auto-steers along Dijkstra path**; player has no route steering decisions. Refuelling cannot be manually requested. |
| **4. Algorithm Lab** | `src/ui/algorithm_lab.py` | 226 | YES | TAB (cycle algo), SPACE (step forward), BACKSPACE (step back), ESC | **Omitted 5 mandatory algorithms:** Knapsack DP, Refuel DP, Greedy, MST, and Backtracking are missing from `ALGO_LIST`. |
| **5. Dashboard** | `src/ui/dashboard.py` | 140 | YES | TAB (cycle sort), `+` / `-` (adjust k), ESC | Displays standings sorted by **wins instead of points** due to comparator bug. Quick race skips dashboard entirely. |

### Navigation Flow Check (Spec §2.2)
- **Spec §2.2 Flow:** Main $	o$ Select Circuit $	o$ Track Explorer (inspect graph, compare routes, review resource plan) $	o$ Racing $	o$ Standings $	o$ Repeat $	o$ Dashboard.
- **Actual Code Flow:** Main Menu $	o$ Track Select $	o$ **JUMPS DIRECTLY TO RACING** $	o$ Finish Race $	o$ Track Select (Championship) or Main Menu (Quick Race). Step 3 (Track Explorer) is skipped entirely.

---

## 6. Runtime Check Results (Phase 6)

| # | Command | Status | Output / Findings |
|---|---|---|---|
| **1** | `python --version` | **PASS** | `Python 3.10.11` |
| **2** | `pip list` (pygame check) | **PASS** | `pygame 2.6.1` installed |
| **3** | `cat requirements.txt` | **PASS** | `pygame>=2.5.0` |
| **4** | `python run.py` (5-second launch) | **PASS** | Process ran for 5s cleanly without error; window created and terminated cleanly. |
| **5** | `python tools/check_circuits.py` | **PASS** | `circuit_1.json: OK V=19 E=30 CPs=10 shortcuts=2`<br>`circuit_2.json: OK V=19 E=28 CPs=10 shortcuts=2`<br>`circuit_3.json: OK V=21 E=30 CPs=10 shortcuts=2` |
| **6** | Track loading inline test | **PASS** | All 3 circuits parsed without exceptions: `circuit_1: V=19 E=30`, `circuit_2: V=19 E=28`, `circuit_3: V=21 E=30` |
| **7** | `python -m pytest tests/ -v` | **PASS** | 50 collected, **50 passed in 0.54s** |
| **8** | Standalone test files | **PASS** | All 5 test files pass standalone |
| **9** | Algorithm import sanity (14 modules) | **PASS** | Clean imports across all 14 algorithm modules |
| **10** | `python experiments/exp1_bfs_dfs.py` | **PASS** | Generated `exp1_bfs_dfs.csv` (7 rows) |
| **11** | `python experiments/exp2_dijkstra_astar.py` | **PASS** | Generated `exp2_dijkstra_astar.csv` (7 rows) |
| **12** | `python experiments/exp3_dp_greedy.py` | **PASS** | Generated `exp3_dp_greedy.csv` (16 rows) |
| **13** | `python experiments/exp4_events_mst.py` | **PASS** | Generated `exp4_events_mst.csv` (7 rows) |
| **14** | `python experiments/exp5_sorting.py` | **PASS** | Generated `exp5_sorting.csv` (27 rows) |
| **15** | `python experiments/challenge1_track_generation.py` | **PASS** | Wrote `invalid_candidate.json` and `challenge1_report.txt` |
| **16** | `python experiments/challenge2_multi_objective.py` | **PASS** | Generated `challenge2_presets.csv` and `challenge2_report.txt` |
| **17** | `python experiments/challenge3_live_topk.py` | **PASS** | Generated `challenge3_live_topk.csv` and `challenge3_report.txt` |
| **18** | `ls -la experiments/results/` | **PASS** | All 11 expected CSV and report files confirmed present on disk |
| **19** | Determinism check (`det_check.py`) | **PASS** | Two independent simulations yielded identical racer states (`Identical: True`) |

---

## 7. Static Quality Findings (Phase 7)

- **a. Hardcoded values bypassing `constants.py`:**
  - 5 minor instances found (e.g. `src/ui/dashboard.py:40: self.top_k_value = 3`, UI coordinate offsets `x0, y0 = 100, 130`). No game-rule mechanics bypassed `constants.py`.
- **b. Duplicated algorithm logic outside `src/algorithms/`:**
  - **Count: 0.** (No inline implementations of Dijkstra, BFS, DFS, Sorts, or Knapsack in UI/game layers).
- **c. Bare excepts (`except:`):**
  - **Count: 0.**
- **d. Silent exception swallowing:**
  - **Count: 0.**
- **e. Import-time heavy work:**
  - **Count: 0.** (All generator and loading routines are encapsulated in functions).
- **f. `print()` inside `src/algorithms/`:**
  - **Count: 0.** (Algorithms are pure and IO-free).
- **g. `input()` or `event.wait` inside `src/algorithms/`:**
  - **Count: 0.**
- **h. `pygame` imports inside `src/algorithms/`:**
  - **Count: 0.** (Algorithms are strictly decoupled from pygame and GUI).

---

## 8. Spec §9.1 Test Coverage Analysis

| Category | Spec §9.1 Scenario | Covered in `tests/`? | Test Name / Location | Findings / Gap |
|---|---|---|---|---|
| **Graph** | Single vertex | **NO** | MISSING | Smallest test graph has 2 vertices |
| | Disconnected | **YES** | `test_bfs_dfs.py:test_bfs_disconnected_components` | Verified |
| | Cyclic | **YES** | `test_bfs_dfs.py:test_dfs_cycle_detection` | Verified |
| | Branching | **YES** | `test_bfs_dfs.py:test_bfs_minimum_edge_count` | Verified |
| | Dead-end | **PARTIAL** | `test_bfs_dfs.py:test_find_dead_ends_returns_list` | Passes on synthetic directed edge; **fails on all 3 real circuits** |
| | Directed / Undirected | **YES** | `test_graph.py:test_directed_edge_appears_only_one_way`, `test_undirected_adjacency_is_symmetric` | Verified |
| **Routing** | Source = Target | **YES** | `test_dijkstra_astar.py:test_dijkstra_source_equals_target` | Verified |
| | Unreachable | **YES** | `test_dijkstra_astar.py:test_dijkstra_unreachable` | Verified |
| | Blocked edge | **YES** | `test_dijkstra_astar.py:test_dijkstra_excludes_blocked` | Verified |
| | Equal-cost paths | **NO** | MISSING | No test asserts tie-breaking on equal cost paths |
| | Zero-weight edges | **NO** | MISSING | No test exercises edge weight = 0 |
| | Mid-race graph change | **NO** | MISSING | Tested in experiments, not in unit tests |
| **Resources**| Insufficient fuel | **YES** | `test_dp_greedy.py:test_refuel_dp_infeasible` | Verified |
| | Full tank | **YES** | `test_dp_greedy.py:test_refuel_dp_feasible_simple` | Verified |
| | Unavailable station | **NO** | MISSING | No test sets `station_available=[False]` |
| | Capacity limit | **YES** | `test_dp_greedy.py:test_dp_reconstruction_cost_within_budget` | Verified |
| | Zero-cost pickup | **YES** | `test_dp_greedy.py:test_greedy_zero_cost_handled` | Verified |
| | Infeasible plan | **YES** | `test_dp_greedy.py:test_refuel_dp_infeasible` | Verified |
| **Events** | Simultaneous events | **NO** | MISSING in `tests/` | Only in `exp4` |
| | Deterministic ties | **NO** | MISSING in `tests/` | Only in `exp4` |
| | Cancellation | **NO** | MISSING in `tests/` | Only in `exp4` |
| | Expiration | **NO** | MISSING in `tests/` | Only in `exp4` |
| | Missing target | **NO** | MISSING in `tests/` | No test handles missing event target |
| | Overlapping effects | **NO** | MISSING in `tests/` | Only in `exp4` |
| **Sorting** | Empty / Singleton | **YES** | `test_sorting.py:test_empty_input`, `test_single_element` | Verified |
| | Random / Duplicate | **YES** | `test_sorting.py:test_all_sorts_agree_on_simple_list`, `test_duplicate_heavy` | Verified |
| | Sorted / Reverse | **NO** | MISSING in `tests/` | Only tested in `exp5` |
| | Same comparator | **YES** | `test_sorting.py:test_all_sorts_agree_on_simple_list` | Verified |
| **Integration**| Full race simulation | **NO** | MISSING in `tests/` | No unit test executes `RaceEngine.tick()` |
| | Multiple laps | **NO** | MISSING in `tests/` | No unit test verifies multi-lap finish |
| | Ordered checkpoints | **YES** | `test_dijkstra_astar.py:test_multi_leg_preserves_checkpoint_order` | Verified |
| | DNF / Road closure | **NO** | MISSING in `tests/` | No test asserts DNF trigger in race engine |
| | Championship standings | **NO** | MISSING in `tests/` | No test runs race $	o$ scoring $	o$ standings |

### §4.6 Tie-Break Order Verification
Spec §4.6 states: *"When championship points tie, compare: (1) higher race wins; (2) lower sum of finishing positions; (3) lower best fastest-lap time; (4) lower racer ID."*

Source in `src/game/scoring.py:29-48`:
```python
def championship_comparator(a: ChampionshipEntry, b: ChampionshipEntry) -> int:
    # 1. more wins
    if a.wins != b.wins:
        return -1 if a.wins > b.wins else 1
    # 2. lower sum of finishing positions
    if a.sum_of_finish_positions != b.sum_of_finish_positions:
        return -1 if a.sum_of_finish_positions < b.sum_of_finish_positions else 1
    # 3. lower best fastest-lap
    if a.best_fastest_lap != b.best_fastest_lap:
        return -1 if a.best_fastest_lap < b.best_fastest_lap else 1
    # 4. lower racer id
    if a.racer_id != b.racer_id:
        return -1 if a.racer_id < b.racer_id else 1
    return 0
```
**EVIDENCE:** `a.total_points` is **never compared**. `test_sorting.py:92` even codifies this error:
```python
def test_wins_dominate():
    # entries with more wins rank higher regardless of other fields
    entries = [_entry(0, 100, 3, 5, 30.0), _entry(1, 90, 1, 3, 25.0)]
```
This is a critical flaw: points earned across the championship are ignored.

---

## 9. Documentation Findings (Phase 9)

- **`TEAM.md`:** Exactly 0 bytes (EMPTY). Student names, registration numbers, and section are missing.
- **`README.md` Claims vs Reality:**
  - Setup instructions (`pip install -r requirements.txt`, `python run.py`, `pytest tests/ -v`) are accurate and functional.
  - Controls list includes Track Explorer controls (`Click vertex`, `Shift+Click`, `TAB`, `SPACE`), but Track Explorer is completely unreachable in `run.py`.
- **Procedural Graphics:** All graphics are drawn procedurally using Pygame primitive functions (`pygame.draw.circle`, `.line`, `.rect`). No external sprite or asset packs were used. This aligns with the project specification's emphasis that this is an algorithms project, not a graphics project.
- **`constants.py`:** Rule values and normalization references (`REF_DISTANCE=200.0`, `REF_TIME=5.0`, `REF_FUEL=15.0`) are well-documented.

---

## 10. Claim vs Reality (Phase 10)

| Claim from Docs | Document & Line | Verdict | Evidence |
|---|---|---|---|
| *"Every algorithm is wired into real gameplay, not demonstrated separately"* | `README.md:4` | **FALSE** | Knapsack DP, Refuel DP, Greedy, MST, Backtracking, and A* are never called during racing. |
| *"Integration guarantee: every algorithm is called from gameplay ... AND from Algorithm Lab"* | `README.md:71` | **FALSE** | Knapsack DP, Refuel DP, Greedy, MST, and Backtracking are absent from both gameplay and Lab. |
| *"All 50 unit tests pass"* | `STATUS.md:6`, `README.md:50` | **VERIFIED** | `pytest tests/ -v` passed 50/50 tests. However, several tests assert trivial or incorrect conditions. |
| *"All 3 circuits validate"* | `STATUS.md:10`, `README.md:42` | **VERIFIED** | `tools/check_circuits.py` passed all 3 hand-authored circuits. |
| *"5 experiments produce CSVs"* | `STATUS.md:7` | **VERIFIED** | `exp1` through `exp5` all generate valid CSVs in `experiments/results/`. |
| *"12 algorithms implemented"* | `README.md:54` | **PARTIAL** | 14 algorithm files exist, but `refuel_dp.py` reconstruction is broken, and `top_k_by_heapify` is inverted. |
| *"3 advanced challenges completed"* | `README.md:49` | **VERIFIED** | Challenge 1, 2, and 3 scripts execute and produce output reports and CSVs. |
| *"Top-k speedups 7–11x over full sort"* | `STATUS.md:9` | **PARTIAL** | Speedup ranges from 3.34x (n=1000, k=5) to 13.23x (n=5000, k=10) on benchmark machine. |
| *"find_dead_ends narrower than spec"* | `STATUS.md:22` | **VERIFIED** | Acknowledged in STATUS.md; returns 0 dead ends on all 3 circuits. |

---

## 11. Out-of-Scope Notes (Phase 11)

The following components were inspected at a high level for integration safety but were not deep-audited for algorithmic complexity:
- **`src/utils/drawing.py`:** Procedural pygame rendering helpers for nodes, edges, cars, HUD, and UI overlays. Verified functional.
- **Procedural Rendering Policy:** All graphics are drawn procedurally using Pygame primitive functions (`pygame.draw.circle`, `.line`, `.rect`). No external sprite or asset packs were used.
- **Internal Member Management Docs:** `MEMBER3_PLAN.md`, `STATUS.md`, `Context.md`, and `EXECUTION.md`.

---

## 12. Prioritized TODO (Before Submission)

### BLOCKERS
1. **Championship Standings Ignore Points (`src/game/scoring.py:29-48`):**
   - *Spec §4.6 / §5.5:* Standings must rank primarily by `total_points` descending. Tie-breaking rules (wins, sum positions, lap time, racer ID) only apply when `total_points` are equal.
   - *Fix:* Insert `if a.total_points != b.total_points: return -1 if a.total_points > b.total_points else 1` at the beginning of `championship_comparator`.
2. **Refuel DP Reconstruction & Float Crash (`src/algorithms/refuel_dp.py:92-158`):**
   - *Spec §4.3 / §5.3:* Enforce integer discretization on float inputs (`capacity = int(round(capacity))`, etc.). Replace `choice[j][f] = a` with `parent[j + 1][nf] = (f, a)` so backward tracing reconstructs exact fuel purchase amounts.
3. **Track Explorer Disconnected in Navigation (`run.py:250-258`):**
   - *Spec §2.1 / §2.2:* When selecting a track, route to `_open_track_explorer(idx)` with a "Start Race" button that advances to `_open_racing(idx)`.
4. **Mandatory Algorithms Omitted from Algorithm Lab (`src/ui/algorithm_lab.py:34`):**
   - *Spec §1 Design Principle / §2.1:* Add interactive step-through visualizations for Knapsack DP, Refuel DP, Greedy Heuristic, and Prim's MST to `ALGO_LIST`.

### MAJORS
1. **Top-k Heapify Inverted (`src/algorithms/topk.py:52-66`):**
   - *Spec §5.5 / Challenge 3:* `top_k_by_heapify` wraps items in `_Rev`, causing it to extract the worst items. Create a standard min-heap wrapper (`_Fwd`) so popping extracts the top-k racers.
2. **Dead-End Detection Returns 0 on All Tracks (`src/algorithms/dfs.py:94-132`):**
   - *Spec §4.1 / §5.1:* Dead ends are non-mandatory vertices with degree 1. In `find_dead_ends()`, do not allow bidirectional traversal across single connected edges when searching reverse paths.
3. **AI Strategy Differentiation & Routing (`src/game/ai_opponents.py:32`, `src/game/race_engine.py:254`):**
   - *Spec §4.4:* `RaceEngine._ensure_route()` currently forces `preset=self.preset` on all racers. It must call `preset_for(racer)` so Opponent 2 uses `speed` and Opponent 3 uses distance-based routing.
4. **Global Elapsed Time Jump on Refuel (`src/game/race_engine.py:298`):**
   - *Spec §4.3:* Line 298 executes `self.elapsed += C.FUEL_STATION_STOP_TIME`. This teleports the global race clock forward for all racers when one car refuels. Stop penalty should delay the individual racer's progress timer, not global time.

### MINORS
1. **`TEAM.md` is Empty (`TEAM.md:1`):** Fill in student registration numbers, names, and section.
2. **Missing Main Menu Panels (`src/ui/main_menu.py:21-30`):** Add "Instructions" and "Settings" modal or sub-screens per Spec §2.1.
3. **Quick Race Skips Dashboard (`run.py:199-201`):** Show post-race standings before returning to Main Menu.
4. **Missing Unit Tests (`tests/`):** Add unit tests for Prim MST, EventHeap, and full race simulation.

---

## 13. Things I Could Not Verify (and Why)

1. **Interactive Pygame Visual Rendering / Polish:** Verification of graphics smoothness, font scaling, and HUD layout was performed via headless code analysis and 5-second headless process launch, not through visual human playtesting.
2. **Backtracking Yield on Random Seeds:** While `challenge1_track_generation.py` executed successfully with seed 0, general seed convergence was not stress-tested beyond the documented 40 attempts.

---

## 14. Appendix — Raw Command Logs

```text
=== 1. python --version ===
Python 3.10.11

=== 2. pip list ===
Package            Version
------------------ -------
colorama           0.4.6
exceptiongroup     1.3.2
iniconfig          2.3.1
packaging          26.3
pip                23.0.1
pluggy             1.7.0
pygments           2.21.0
pygame             2.6.1
pytest             9.2.0
setuptools         65.5.0
tomli              2.5.0
typing_extensions  4.16.0

=== 3. type requirements.txt ===
pygame>=2.5.0

=== 4. python run.py (5s test) ===
Process running after 5 seconds. Game launched OK.
Exit Code: 0 (Terminated cleanly)

=== 5. python tools/check_circuits.py ===
circuit_1.json: OK  V=19  E=30  checkpoints=10  shortcuts=2
circuit_2.json: OK  V=19  E=28  checkpoints=10  shortcuts=2
circuit_3.json: OK  V=21  E=30  checkpoints=10  shortcuts=2

=== 7. python -m pytest tests/ -v ===
collected 50 items
tests/test_bfs_dfs.py::test_bfs_minimum_edge_count PASSED                [  2%]
tests/test_bfs_dfs.py::test_bfs_source_equals_target PASSED              [  4%]
tests/test_bfs_dfs.py::test_bfs_unreachable PASSED                       [  6%]
tests/test_bfs_dfs.py::test_bfs_disconnected_components PASSED           [  8%]
tests/test_bfs_dfs.py::test_bfs_visited_and_examined_counters PASSED     [ 10%]
tests/test_bfs_dfs.py::test_dfs_cycle_detection PASSED                   [ 12%]
tests/test_bfs_dfs.py::test_dfs_no_cycle_on_tree PASSED                  [ 14%]
tests/test_bfs_dfs.py::test_dfs_components PASSED                        [ 16%]
tests/test_bfs_dfs.py::test_find_dead_ends_returns_list PASSED           [ 18%]
tests/test_dijkstra_astar.py::test_dijkstra_optimal_path PASSED          [ 20%]
tests/test_dijkstra_astar.py::test_dijkstra_prefers_shortcut PASSED      [ 22%]
tests/test_dijkstra_astar.py::test_dijkstra_source_equals_target PASSED  [ 24%]
tests/test_dijkstra_astar.py::test_dijkstra_unreachable PASSED           [ 26%]
tests/test_dijkstra_astar.py::test_dijkstra_excludes_blocked PASSED      [ 28%]
tests/test_dijkstra_astar.py::test_astar_matches_dijkstra_cost PASSED    [ 30%]
tests/test_dijkstra_astar.py::test_astar_heuristic_admissible PASSED     [ 32%]
tests/test_dijkstra_astar.py::test_astar_source_equals_target PASSED     [ 34%]
tests/test_dijkstra_astar.py::test_astar_unreachable PASSED              [ 36%]
tests/test_dijkstra_astar.py::test_multi_leg_preserves_checkpoint_order PASSED [ 38%]
tests/test_dijkstra_astar.py::test_multi_leg_astar_matches PASSED        [ 40%]
tests/test_dp_greedy.py::test_dp_matches_exhaustive_small PASSED         [ 42%]
tests/test_dp_greedy.py::test_dp_reconstruction_cost_within_budget PASSED [ 44%]
tests/test_dp_greedy.py::test_dp_empty_budget PASSED                     [ 46%]
tests/test_dp_greedy.py::test_greedy_feasible PASSED                      [ 48%]
tests/test_dp_greedy.py::test_greedy_suboptimal_on_spec_ABC PASSED       [ 50%]
tests/test_dp_greedy.py::test_greedy_suboptimal_team_2 PASSED             [ 52%]
tests/test_dp_greedy.py::test_greedy_zero_cost_handled PASSED             [ 54%]
tests/test_dp_greedy.py::test_greedy_deterministic_tie_break PASSED       [ 56%]
tests/test_dp_greedy.py::test_refuel_dp_feasible_simple PASSED            [ 58%]
tests/test_dp_greedy.py::test_refuel_dp_requires_purchase PASSED          [ 60%]
tests/test_dp_greedy.py::test_refuel_dp_infeasible PASSED                 [ 62%]
tests/test_graph.py::test_add_and_get PASSED                             [ 64%]
tests/test_graph.py::test_undirected_adjacency_is_symmetric PASSED        [ 66%]
tests/test_graph.py::test_directed_edge_appears_only_one_way PASSED       [ 68%]
tests/test_graph.py::test_blocked_edge_excluded_from_neighbors PASSED     [ 70%]
tests/test_graph.py::test_unblock_restores_neighbors PASSED               [ 72%]
tests/test_graph.py::test_vertex_active_toggle PASSED                     [ 74%]
tests/test_graph.py::test_mandatory_checkpoints_ordered PASSED            [ 76%]
tests/test_graph.py::test_unknown_vertex_raises_on_add_edge PASSED        [ 78%]
tests/test_sorting.py::test_all_sorts_agree_on_simple_list PASSED         [ 80%]
tests/test_sorting.py::test_empty_input PASSED                            [ 82%]
tests/test_sorting.py::test_single_element PASSED                         [ 84%]
tests/test_sorting.py::test_duplicate_heavy PASSED                        [ 86%]
tests/test_sorting.py::test_tie_breaker_racer_id PASSED                   [ 88%]
tests/test_sorting.py::test_wins_dominate PASSED                          [ 90%]
tests/test_sorting.py::test_sum_positions_breaks_tie PASSED               [ 92%]
tests/test_sorting.py::test_fastest_lap_breaks_tie PASSED                [ 94%]
tests/test_sorting.py::test_topk_matches_full_sort_prefix PASSED          [ 96%]
tests/test_sorting.py::test_topk_handles_k_greater_than_n PASSED          [ 98%]
tests/test_sorting.py::test_topk_zero_k PASSED                            [100%]
============================== 50 passed in 0.54s ==============================

=== 9. Algorithm Import Sanity ===
OK   src.algorithms.bfs
OK   src.algorithms.dfs
OK   src.algorithms.dijkstra
OK   src.algorithms.astar
OK   src.algorithms.knapsack_dp
OK   src.algorithms.refuel_dp
OK   src.algorithms.knapsack_greedy
OK   src.algorithms.mst
OK   src.algorithms.backtracking_gen
OK   src.algorithms.event_heap
OK   src.algorithms.topk
OK   src.algorithms.merge_sort
OK   src.algorithms.quick_sort
OK   src.algorithms.heap_sort

=== 19. Determinism Simulation ===
Run 1 results: [(1, 2, 84.2, 0, 0, 2, 7.4), (2, 2, 84.2, 0, 0, 2, 7.4), (3, 2, 84.2, 0, 0, 2, 7.4)]
Run 2 results: [(1, 2, 84.2, 0, 0, 2, 7.4), (2, 2, 84.2, 0, 0, 2, 7.4), (3, 2, 84.2, 0, 0, 2, 7.4)]
Identical: True
```
