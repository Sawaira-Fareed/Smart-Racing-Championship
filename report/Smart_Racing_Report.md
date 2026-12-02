# Smart Racing Championship
## Design and Analysis of Algorithms — [PLACEHOLDER: Section]

**Technical Report**

**Group Members:**

| Name | Registration Number | Contribution % |
|------|---------------------|----------------|
| [PLACEHOLDER: Member 1 Name] | 24I-XXXX | [PLACEHOLDER: e.g., 34%] |
| [PLACEHOLDER: Member 2 Name] | 24I-YYYY | [PLACEHOLDER: e.g., 33%] |
| [PLACEHOLDER: Member 3 Name] | 24I-ZZZZ | [PLACEHOLDER: e.g., 33%] |

**Submission Date:** [PLACEHOLDER: Submission Date, e.g., 05 December 2026]  
**Course Instructor:** [PLACEHOLDER: Instructor Name]  
**Repository:** https://github.com/Sawaira-Fareed/Smart-Racing-Championship

> **Document Notes for Finalization:** Search this document for `[PLACEHOLDER:`, `[SCREENSHOT:`, and `[CHART:` to insert group member credentials, captured GUI/terminal screenshots, and plotted figures before final submission.

\newpage

## Table of Contents

1. Title Page
2. Introduction and Problem Statement
3. System Architecture and Game Flow
   - 3.1 Architecture Overview
   - 3.2 Screen Navigation Flow
   - 3.3 Race Loop (Plan -> Race -> Review)
   - 3.4 Integration Map
4. Data Models, Assumptions, Cost Normalization, and Game Rules
   - 4.1 Graph Data Model
   - 4.2 Cost Normalization and Route Presets
   - 4.3 Game Rules, Fuel, Nitro, and Discretization
   - 4.4 Deterministic Computer Opponents
5. Algorithm Design
   - 5.1 Breadth-First Search (BFS)
   - 5.2 Depth-First Search (DFS)
   - 5.3 Dijkstra's Shortest-Path Algorithm
   - 5.4 A* Heuristic Search
   - 5.5 0/1 Knapsack Dynamic Programming
   - 5.6 Refuelling Dynamic Programming
   - 5.7 Greedy Pickup Heuristic
   - 5.8 Constraint-Based Backtracking Track Generator
   - 5.9 Prim's Minimum Spanning Tree
   - 5.10 Event Priority Queue (Binary Min-Heap)
   - 5.11 Merge Sort
   - 5.12 Quick Sort (Three-Way Dutch National Flag)
   - 5.13 Heap Sort
   - 5.14 Top-k Retrieval (Size-k Heap & Heapify-Extract)
6. Gameplay Integration
   - 6.1 Integration Principle
   - 6.2 Per-Algorithm Gameplay Integration Table
   - 6.3 Human vs. AI Decision Paths
   - 6.4 Dynamic Event Scheduling in a Live Race
7. Testing Strategy and Results
   - 7.1 Test Suite Overview
   - 7.2 Coverage of Specification Section 9.1 Cases
   - 7.3 Automated Test Execution Evidence
8. Experimental Studies
   - 8.1 Experiment 1 — BFS and DFS
   - 8.2 Experiment 2 — Dijkstra and A*
   - 8.3 Experiment 3 — Dynamic Programming and Greedy
   - 8.4 Experiment 4 — Event Priority Queue and MST/Backtracking
   - 8.5 Experiment 5 — Sorting and Top-k Retrieval
9. Limitations, Advanced Challenges Completed, and Future Work
   - 9.1 Advanced Challenges (Section 8 Bonus)
   - 9.2 Known Limitations
   - 9.3 Future Improvements
10. Conclusion, References, and Acknowledgements

\newpage

## 2. Introduction and Problem Statement

**Smart Racing Championship** is a 2D top-down algorithmic racing game implemented in Python and Pygame. Rather than modeling a track as static painted geometry, each circuit is represented as a dynamic weighted directed/undirected graph $G = (V, E)$, where intersections, mandatory checkpoints, start/finish points, fuel stations, nitro pickups, and dead ends form vertices $V$, and roads (including high-risk shortcuts and one-way segments) form edges $E$. During a race, scheduled road closures, shortcut toggles, oil spills, speed restrictions, and service-station availability updates mutate the graph in real time. Players plan routes prior to racing, manage finite fuel and nitro charges under strict checkpoint-order rules, and compete against three deterministic computer-controlled opponents across multi-lap races and multi-circuit championships.

The primary objective of this project is to design, analyze, implement, and empirically evaluate **12 mandatory algorithm families** (spanning 14 concrete modules) from the Design and Analysis of Algorithms curriculum inside a working interactive software system. A central design principle governs the entire architecture: **every mandatory algorithm must serve a real, functional role in gameplay, and the visualization environment (Algorithm Lab) must invoke the exact same algorithm implementations used by the game engine**. Detached or duplicated textbook demonstrations do not satisfy integration; instead, the game engine, route planner, dashboard, automated tests, experimental harness, and Algorithm Lab all share a single source of truth under `src/algorithms/`.

Integrating classical algorithms into live gameplay introduces several non-trivial modeling challenges. First, multi-attribute road costs (distance, travel time, fuel, difficulty, and obstacle penalties) must be normalized into non-negative scalar weights so Dijkstra and A* preserve optimality while remaining consistent with the costs displayed to the player. Second, A* requires an admissible and consistent Euclidean heuristic that relies on geometric distance bounds (`edge.distance >= euclidean(u, v)`). Third, temporary dynamic hazards must expire independently without corrupting overlapping effects, and routes must be recomputed in checkpoint order whenever a road state changes mid-race. The completed system ships with **3 validated playable circuits** (each containing 10 mandatory checkpoints, 2 shortcuts, cycles, a dead end, fuel stations, nitro pickups, and 5 pre-scheduled events), **1 human racer + 3 deterministic AI opponents**, **5 interactive GUI screens**, **137 automated unit/integration tests**, **5 experimental benchmark studies**, and **all 3 advanced bonus challenges**.

\newpage

## 3. System Architecture and Game Flow

### 3.1 Architecture Overview

The repository is cleanly layered into decoupled packages under the project root (`run.py`):

- **`src/core/` — Core Data Models & Track Loading:**
  - `graph.py`: `Vertex`, `Edge`, `VertexType`, `EdgeStatus`, and adjacency-list `Graph`.
  - `racer.py`: `Racer`, `RaceResult`, `ChampionshipEntry`, and deterministic strategy identifiers.
  - `event.py`: `Event`, `EventType`, `DEFAULT_PRIORITY`, and `ActiveEffect`.
  - `track_loader.py`: Parses and validates circuit JSON files into `Graph` instances.
- **`src/algorithms/` — 14 Algorithm Modules (12 Mandatory Families):**
  - Traversal & Pathfinding: `bfs.py`, `dfs.py`, `dijkstra.py`, `astar.py`.
  - Resource Planning: `knapsack_dp.py`, `refuel_dp.py`, `knapsack_greedy.py`.
  - Track Generation & Events: `mst.py`, `backtracking_gen.py`, `event_heap.py`.
  - Sorting & Live Analytics: `merge_sort.py`, `quick_sort.py`, `heap_sort.py`, `topk.py`.
- **`src/game/` — Gameplay Simulation & Rules:**
  - `route_cost.py`: Normalized multi-objective scalar cost (`edge_cost`, `path_cost`, `min_cost_per_distance`).
  - `event_scheduler.py`: Priority-queue event dispatcher with lazy cancellation and independent overlapping-effect tracking.
  - `race_engine.py`: Continuous tick simulation, lap/checkpoint progression, fuel/nitro mechanics, pit stops, human controls, and DNF handling.
  - `ai_opponents.py`: Three deterministic opponent planners (`fixed_main`, `shortcut_prefer`, `shortest_distance`).
  - `scoring.py`: F1-style points table and `championship_comparator`.
- **`src/ui/` — Pygame GUI Screens & Soft UI Theme:**
  - `main_menu.py`, `circuit_select.py`, `track_explorer.py`, `racing_screen.py`, `algorithm_lab.py`, `dashboard.py`, and `theme.py`.
- **`src/utils/` — Configuration, Rendering & Validation:**
  - `constants.py` (frozen game-rule parameters), `drawing.py` (procedural Pygame primitives), and `validators.py` (`validate_graph`).
- **`experiments/` & `tests/` & `tools/`:**
  - `experiments/`: `common.py`, 5 experiment scripts (`exp1`–`exp5`), 3 challenge scripts (`challenge1`–`challenge3`), and `results/` CSVs/reports.
  - `tests/`: 18 test modules containing 137 tests.
  - `tools/`: `check_circuits.py` and `generate_circuits.py`.

### 3.2 Screen Navigation Flow

[CHART: State machine diagram — Main Menu -> Circuit Select -> Track Explorer -> Racing Screen -> Championship Dashboard (and Main Menu -> Track Explorer / Algorithm Lab) — source: run.py]

1. **Screen 1 — Main Menu (`src/ui/main_menu.py`):** Provides mode selection (`Championship`, `Quick Race`, `Track Explorer`, `Algorithm Lab`, `Instructions & Rules` modal, and `Quit`).
2. **Circuit Select (`src/ui/circuit_select.py`):** Intermediate selector invoked when launching Championship or Quick Race modes to pick among `circuit_1.json`, `circuit_2.json`, and `circuit_3.json`.
3. **Screen 2 — Track Explorer / Route Planner (`src/ui/track_explorer.py`):** Displays the loaded circuit graph, allows interactive start (`Click`) and target (`Shift+Click`) selection, runs BFS, DFS (cycle/component/dead-end/bounded alternative paths), Dijkstra, and A* across 4 presets (`Balanced`, `Speed`, `Economy`, `Safety`), and includes the `"Plan Resources"` modal powered by `knapsack_dp`, `knapsack_greedy`, and `refuel_dp`.
4. **Screen 3 — Racing Screen (`src/ui/racing_screen.py`):** Renders the live race, cars, road statuses, fuel/nitro HUD, leaderboard, event ticker, pause/race-over modals, and handles human inputs (`SPACE` nitro, `R` refuel/skip pause, `S` shortcut toggle, `F` fuel detour, `[`/`]` sim speed).
5. **Screen 4 — Algorithm Lab (`src/ui/algorithm_lab.py`):** Interactive step-by-step visualizer for all 14 algorithms (`BFS`, `DFS`, `Dijkstra`, `A*`, `Event Heap`, `Knapsack DP`, `Refuel DP`, `Greedy`, `Prim MST`, `Backtracking`, `Merge Sort`, `Quick Sort`, `Heap Sort`, `Top-k`), with Play/Pause, Step Back/Forward, Reset, Speed controls, and a fixed bottom diagnostic panel.
6. **Screen 5 — Championship Dashboard (`src/ui/dashboard.py`):** Displays the championship standings table (cycled dynamically between Merge Sort, Quick Sort, and Heap Sort via `TAB`) alongside a live Top-k podium view (`top_k` with `+`/`-` adjustment for $k$).

[SCREENSHOT: Main Menu and Track Explorer screens — run `python run.py` in terminal, capture Main Menu first, then select Quick Race -> Circuit 1 to capture Track Explorer showing BFS/Dijkstra/A* paths and the Plan Resources modal]

[SCREENSHOT: Championship Dashboard screen — run `python run.py`, complete a 3-race Championship, and capture the Dashboard showing the sorted standings table and live Top-k podium]

### 3.3 Race Loop (Plan -> Race -> Review)

The game implements the three-phase algorithmic loop specified in Section 2.3:
- **Plan:** In `TrackExplorer`, players inspect graph connectivity and dead ends (BFS/DFS), compare minimum-hop vs. weighted optimal routes (Dijkstra/A*) across cost presets, and evaluate optional nitro detours and refuel stops via the `"Plan Resources"` modal (0/1 Knapsack DP, Greedy heuristic, and Refuel DP).
- **Race:** In `RaceEngine` (`tick(dt)`), `EventScheduler` pops all due events from `EventHeap` in `(trigger_time, priority, insertion_sequence)` order, mutates edge/vertex states in place, and invalidates cached routes so racers immediately recompute checkpoint-ordered paths around closures. Fuel consumption, nitro boosts, pit-stop pauses, and DNF rules execute identically for human and AI racers.
- **Review:** After all 3 championship circuits finish (`App._finalize_race()` in `run.py`), `apply_race_results()` aggregates points, wins, finish-position sums, and best fastest laps into `ChampionshipEntry` records, which `Dashboard` ranks using Merge/Quick/Heap Sort and `top_k` under the single shared `championship_comparator`.

### 3.4 Integration Map

| Algorithm Family | Gameplay / Engine Call Site | Algorithm Lab Call Site |
|---|---|---|
| **BFS** | `src/ui/track_explorer.py:TrackExplorer.run_all` (`bfs`), `src/utils/validators.py:_bfs_reach` | `src/ui/algorithm_lab.py:AlgorithmLab._build_trace` (`bfs(..., trace=trace)`) |
| **DFS** | `src/ui/track_explorer.py:TrackExplorer.run_all` (`dfs`, `find_dead_ends`, `all_components`, `find_alternative_paths`), `src/utils/validators.py:validate_graph` | `src/ui/algorithm_lab.py:AlgorithmLab._build_trace` (`dfs(..., trace=True)`) |
| **Dijkstra** | `src/game/race_engine.py:RaceEngine` (`dijkstra`, `dijkstra_multi_leg`), `src/game/ai_opponents.py` (`dijkstra`, `dijkstra_multi_leg`), `src/ui/track_explorer.py:TrackExplorer` | `src/ui/algorithm_lab.py:AlgorithmLab._build_trace` (`dijkstra(..., trace=trace)`) |
| **A\*** | `src/ui/track_explorer.py:TrackExplorer.run_all` (`astar`), `src/algorithms/astar.py:astar_multi_leg` | `src/ui/algorithm_lab.py:AlgorithmLab._build_trace` (`astar(..., trace=trace)`) |
| **0/1 Knapsack DP** | `src/ui/track_explorer.py:TrackExplorer.compute_resource_plan` (`knapsack_dp`) | `src/ui/algorithm_lab.py:AlgorithmLab._build_knapsack_trace` (`knapsack_dp(..., keep_table=True)`) |
| **Refuel DP** | `src/ui/track_explorer.py:TrackExplorer.compute_resource_plan` (`refuel_dp`) | `src/ui/algorithm_lab.py:AlgorithmLab._build_refuel_trace` (`refuel_dp`) |
| **Greedy Heuristic** | `src/ui/track_explorer.py:TrackExplorer.compute_resource_plan` (`knapsack_greedy`) | `src/ui/algorithm_lab.py:AlgorithmLab._build_greedy_trace` (`knapsack_greedy`) |
| **Backtracking** | `tools/generate_circuits.py`, `src/algorithms/backtracking_gen.py:generate_track` | `src/ui/algorithm_lab.py:AlgorithmLab._build_backtracking_trace` (`generate_track_with_report`) |
| **Prim's MST** | `src/algorithms/backtracking_gen.py:_build_mst_backbone` (`prim_mst`) | `src/ui/algorithm_lab.py:AlgorithmLab._build_mst_trace` (`prim_mst`) |
| **Event Min-Heap** | `src/game/event_scheduler.py:EventScheduler` (`EventHeap`) | `src/ui/algorithm_lab.py:_simulate_event_heap` (`EventHeap`) |
| **Merge Sort** | `src/ui/dashboard.py:Dashboard._sorted` (`merge_sort`) | `src/ui/algorithm_lab.py:AlgorithmLab._build_sort_trace` (`merge_sort(..., trace=...)`) |
| **Quick Sort** | `src/ui/dashboard.py:Dashboard._sorted` (`quick_sort`) | `src/ui/algorithm_lab.py:AlgorithmLab._build_sort_trace` (`quick_sort(..., trace=...)`) |
| **Heap Sort** | `src/ui/dashboard.py:Dashboard._sorted` (`heap_sort`) | `src/ui/algorithm_lab.py:AlgorithmLab._build_sort_trace` (`heap_sort(..., trace=...)`) |
| **Top-k Heap** | `src/ui/dashboard.py:Dashboard._topk` (`top_k`) | `src/ui/algorithm_lab.py:AlgorithmLab._build_topk_trace` (`top_k`, `top_k_by_heapify`) |

\newpage

## 4. Data Models, Assumptions, Cost Normalization, and Game Rules

### 4.1 Graph Data Model

Each circuit is stored as a graph $G = (V, E)$ in `src/core/graph.py` using **adjacency lists** (`self.adj: dict[int, list[tuple[int, int]]]`, mapping each vertex ID to a list of `(neighbor_id, edge_id)` pairs).
- **Memory & Traversal Efficiency:** Adjacency lists use $\Theta(V + E)$ memory and allow $\Theta(\deg(v))$ neighbor iteration. Racing road networks are sparse ($E \approx 1.4V\text{–}1.6V$, e.g. Circuit 1 has $V=19, E=29$). An adjacency matrix would require $\Theta(V^2)$ space and $\Theta(V)$ neighbor scans per vertex, wasting memory and slowing graph traversals as $V$ grows.
- **In-Place Dynamic Updates:** `Graph.set_edge_status(edge_id, status)` (`block_edge`, `unblock_edge`) and `Graph.set_vertex_active(vid, active)` mutate records in place in $O(1)$ time without rebuilding `adj`. `Graph.neighbors(vid)` filters out `EdgeStatus.BLOCKED` edges on demand.

**`Vertex` Fields (`src/core/graph.py`):**

| Field | Type | Meaning |
|---|---|---|
| `id` | `int` | Unique integer vertex identifier |
| `x`, `y` | `float` | 2D map coordinates (used for rendering and A* Euclidean heuristic) |
| `type` | `VertexType` | `start`, `finish`, `checkpoint`, `intersection`, `fuel_station`, `nitro_pickup`, `dead_end` |
| `checkpoint_order` | `Optional[int]` | 1-based required visit order for mandatory checkpoints (`None` otherwise) |
| `active` | `bool` | Availability flag for service vertices (`fuel_station`, `nitro_pickup`) |

**`Edge` Fields (`src/core/graph.py`):**

| Field | Type | Meaning |
|---|---|---|
| `id` | `int` | Unique edge identifier (referenced by dynamic events) |
| `from_vertex`, `to_vertex` | `int` | Endpoint vertex IDs |
| `distance` | `float` | Non-negative physical road length ($\ge \text{euclidean}(u, v)$) |
| `base_time` | `float` | Non-negative estimated travel time at normal speed |
| `fuel_cost` | `float` | Non-negative base fuel required to traverse the edge |
| `difficulty` | `int` | Integer road difficulty from `1` (easy) to `5` (hard) |
| `status` | `EdgeStatus` | `open`, `blocked`, or `restricted` |
| `is_shortcut` | `bool` | Whether the edge is a designated shortcut |
| `directed` | `bool` | `False` = bidirectional; `True` = one-way (`from_vertex -> to_vertex`) |

Additional core records in `src/core/racer.py` and `src/core/event.py`:
- **`Racer`**: `id`, `name`, `is_human`, `strategy_type`, `current_vertex`, `fuel`, `nitro_charges`, `lap`, `next_checkpoint`, `total_time`, `finished`, `dnf`, `prefer_shortcut`, `station_pause_remaining`.
- **`RaceResult`**: `race_id`, `racer_id`, `finish_position`, `finish_time`, `fastest_lap`, `bonus_points`, `points_awarded`.
- **`ChampionshipEntry`**: `racer_id`, `total_points`, `wins`, `sum_of_finish_positions`, `best_fastest_lap`.
- **`Event` & `ActiveEffect`**: `event_id`, `type`, `trigger_time`, `target_id`, `duration`, `priority`, `insertion_sequence`, `cancelled`, `difficulty_delta`, `speed_multiplier`, `payload`.

### 4.2 Cost Normalization and Route Presets

In `src/game/route_cost.py`, every edge $e$ receives a non-negative scalar cost computed by `edge_cost(edge, preset)`:

$$\text{cost}(e) = w_d \cdot \frac{\text{distance}(e)}{\text{REF\_DISTANCE}} + w_t \cdot \frac{\text{base\_time}(e) / \text{eff\_speed\_mult}(e)}{\text{REF\_TIME}} + w_f \cdot \frac{\text{fuel\_cost}(e)}{\text{REF\_FUEL}} + w_r \cdot \frac{\text{eff\_difficulty}(e) - 1}{4} + w_o \cdot O(e)$$

where $O(e) = 1.0$ if `edge.status == RESTRICTED` else $0.0$, `eff_difficulty(e) = clamp(e.difficulty + e.difficulty_delta, 1, 5)`, and `eff_speed_mult(e) = max(0.1, e.speed_multiplier)`.

**Documented Reference Values (`src/utils/constants.py`):**
- `REF_DISTANCE = 200.0` (typical road segment length)
- `REF_TIME = 5.0` seconds (typical segment traversal time)
- `REF_FUEL = 15.0` fuel units (typical segment fuel burn)

**Preset Weights (`src/utils/constants.py` and `src/game/route_cost.py`):**

| Preset | $w_d$ (Distance) | $w_t$ (Time) | $w_f$ (Fuel) | $w_r$ (Difficulty) | $w_o$ (Obstacle) | Emphasis |
|---|---|---|---|---|---|---|
| `balanced` | 0.2 | 0.2 | 0.2 | 0.2 | 0.2 | Equal balance across all 5 criteria |
| `speed` | 0.1 | 0.6 | 0.1 | 0.1 | 0.1 | Prioritizes minimum travel time |
| `economy` | 0.1 | 0.1 | 0.6 | 0.1 | 0.1 | Minimizes fuel expenditure |
| `safety` | 0.1 | 0.1 | 0.1 | 0.4 | 0.3 | Avoids high-difficulty and restricted edges |
| `shortest_distance` (AI 3) | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | Pure minimum-distance routing |

**Rationale & Non-Negativity:** Distance (hundreds of units), time (seconds), fuel (units), difficulty (1–5), and obstacle flags (0/1) are incommensurable quantities. Dividing each by its reference scale normalizes typical edges to $[0, 1]$ before applying convex weights ($\sum w_i = 1.0$, $w_i \ge 0$). Because all normalized inputs and weights are non-negative (and `edge_cost` returns `max(0.0, cost)`), every edge cost is guaranteed $\ge 0$, satisfying Dijkstra's non-negative edge weight requirement. The exact same `edge_cost()` function drives UI route cost readouts, `TrackExplorer`, `RaceEngine`, Dijkstra, and A*.

### 4.3 Game Rules, Fuel, Nitro, and Discretization

**Race Rules (Spec Section 4.2, enforced in `src/game/race_engine.py`):**
1. All racers start at `start_vertex` with full fuel (`MAX_FUEL = 100.0`) and `MAX_NITRO = 3` initial nitro charges.
2. Each race runs for `DEFAULT_LAPS = 2` laps. A lap counts only after all mandatory checkpoints have been visited in exact `checkpoint_order` and the racer crosses `finish_vertex`.
3. Skipping a mandatory checkpoint does not advance lap progress; the route planner routes strictly to `next_checkpoint` first before targeting subsequent checkpoints or the finish.
4. A shortcut (`is_shortcut=True`) may only be traversed while `edge.status != BLOCKED` and traversal respects `directed`.
5. Cars only move along valid passable graph edges (`self._active_edge`).
6. A racer lacking enough fuel for the next edge must route to an active fuel station; if no reachable fuel station exists (or the racer runs out of fuel mid-plan), it is marked **DNF** (Did Not Finish).
7. Finish order is determined by ascending `total_time`; exact simultaneous finish ties are broken by lower `racer.id`.
8. When `RACE_TIME_LIMIT = 600.0` seconds expires, unfinished racers are ranked by descending `lap`, descending `next_checkpoint`, ascending `total_time`, then ascending `racer.id`, and receive `0` points (`dnf`).

**Fuel & Nitro Parameters (`src/utils/constants.py`):**

| Parameter | Frozen Value | Rule |
|---|---|---|
| `MAX_FUEL` | `100.0` | Full tank at race start |
| Fuel per edge | `fuel_cost * (1.0 + 0.1 * (eff_difficulty - 1))` | Difficulty `1..5` scales burn from `1.0x` to `1.4x` |
| `FUEL_STATION_MAX_PURCHASE` | `40.0` | Maximum fuel bought per pit stop (capped at `MAX_FUEL`) |
| `FUEL_STATION_STOP_TIME` | `2.0` s | Fixed stop duration for any positive purchase (pauses only that racer) |
| `MAX_NITRO` | `3` | Maximum nitro charges (replenished at active `nitro_pickup` vertices) |
| `NITRO_SPEED_MULTIPLIER` / `NITRO_DURATION` | `1.5x` / `4.0` s | One charge grants `1.5x` speed for `4.0` seconds |
| `NITRO_FUEL_PENALTY` | `2.0x` | Doubles fuel consumption while nitro is active |

**DP Discretization (`src/algorithms/refuel_dp.py`, `src/algorithms/knapsack_dp.py`):**
Dynamic programming requires integer state indices. In `refuel_dp`, tank capacity (`C = 100`), per-stop cap (`max_buy = 40`), starting fuel, and inter-station fuel demands `d_j` are discretized into **integer fuel units of 1.0** (rounded conservatively upward via ceiling in `TrackExplorer` so plans never underestimate consumption). In `knapsack_dp`, `detour_cost_scalar()` and `TrackExplorer` convert fractional detour costs into integer budget units (e.g., `1 unit = 0.1` scaled route cost in `TrackExplorer`, `budget = min(100, int(fuel * 0.5))`).

### 4.4 Deterministic Computer Opponents

All three AI opponents are implemented in `src/game/ai_opponents.py` with zero randomness:

| Strategy Identifier | Racer Name | Route Selection | Blocked-Road Response | Refuel Threshold |
|---|---|---|---|---|
| `fixed_main` | Apex (Main Route) | Precomputes 1-lap `dijkstra_multi_leg(..., preset="balanced")` | `_follow_fixed_or_detour`: runs `dijkstra(..., preset="balanced")` to earliest reachable rejoin vertex on fixed route; waits if none | `< 25%` (`AI_REFUEL_THRESHOLD = 0.25`) at first eligible active station |
| `shortcut_prefer` | Blaze (Shortcut) | `_plan_shortcut_prefer`: takes open incident `is_shortcut=True` edge (lowest edge ID) + `dijkstra(..., preset="speed")` tail | Falls back to `dijkstra(..., preset="speed")` main leg if shortcut is blocked | `< 25%` at active fuel station |
| `shortest_distance` | Cinder (Shortest) | `dijkstra_multi_leg(..., preset="shortest_distance")` ($w_d = 1.0$, all other weights `0.0`) | Immediately recomputes shortest-distance route on event invalidation | `< 25%` -> routes to nearest reachable active station |

\newpage

## 5. Algorithm Design

### 5.1 Breadth-First Search (`src/algorithms/bfs.py:bfs`)

- **Purpose in Gameplay:** Computes vertex reachability and minimum-edge-count paths in `TrackExplorer` (`run_all`) and validates graph connectivity in `validators.py`.
- **Data Structures:** `collections.deque` FIFO queue, `set[int]` (`visited`), `dict[int, int]` (`depth`), and `dict[int, tuple[int|None, int|None]]` (`parent`).

```text
BFS(G, start, target):
  visited <- {start}; depth[start] <- 0; parent[start] <- (None, None)
  Q <- deque([start])
  while Q is not empty:
    u <- Q.popleft()
    if target is not None and u == target: break
    for (v, eid) in G.neighbors(u):          // excludes BLOCKED edges
      if v not in visited:
        visited.add(v)
        depth[v] <- depth[u] + 1
        parent[v] <- (u, eid)
        Q.append(v)
  reconstruct path from target via parent if target in visited
  return BFSResult(path, edge_count, visited_count, examined_edges)
```

- **Correctness Reasoning:** Because every passable edge has unit hop weight, the FIFO queue processes vertices in strictly non-decreasing order of hop distance from `start`. The first time `target` is discovered, `depth[target]` is guaranteed to equal the minimum number of edges.
- **Complexity:** **Time** $O(V + E)$ because each reachable vertex is enqueued/dequeued at most once and each incident adjacency entry is scanned at most once. **Space** $O(V)$ for `visited`, `depth`, `parent`, and `Q`.

### 5.2 Depth-First Search (`src/algorithms/dfs.py:dfs`, `all_components`, `find_dead_ends`, `find_alternative_paths`)

- **Purpose in Gameplay:** Traverses the circuit, detects cycles via back edges, computes connected components, identifies dead ends, and enumerates bounded alternative routes (`max_paths=5`, `max_depth=V`, `state_cap=5000`) in `TrackExplorer`.
- **Data Structures:** Recursion call stack, `path_stack: set[int]` (active recursion ancestors), `discovery`/`finish` timestamp dicts, and `deque` for reverse-graph dead-end reachability.

```text
DFS(G, start):
  timer <- 0; order <- []; back_edges <- []
  procedure VISIT(u, path_stack):
    discovery[u] <- timer; timer <- timer + 1
    order.append(u); path_stack.add(u)
    for (v, eid) in G.neighbors(u):
      if v not in discovery:
        parent[v] <- u
        VISIT(v, path_stack)
      else if v in path_stack and parent[u] != v:
        back_edges.append((u, v, eid))       // cycle detected
    path_stack.remove(u)
    finish[u] <- timer; timer <- timer + 1
  VISIT(start, empty_set)
```

- **Correctness Reasoning:** A back edge $(u, v)$ to an ancestor currently on `path_stack` (excluding the immediate undirected parent) exists if and only if a directed/passable cycle exists. For alternative paths, `find_alternative_paths` explicitly bounds simple-path enumeration by `max_depth <= V`, `candidate_cap = max(max_paths*4, 20)`, and `state_cap = 5000` to prevent exponential worst-case UI stalls.
- **Complexity:** Standard `dfs` and `all_components` run in **$O(V + E)$ time** and **$O(V)$ auxiliary space**. Bounded `find_alternative_paths` is capped at **$O(\text{state\_cap} \cdot \bar{d})$** work in the UI.

### 5.3 Dijkstra's Algorithm (`src/algorithms/dijkstra.py:dijkstra`, `dijkstra_multi_leg`)

- **Purpose in Gameplay:** Computes minimum scalar-cost paths for `TrackExplorer`, `RaceEngine` (including fuel detours), and all 3 AI opponents (preserving mandatory checkpoint order via `dijkstra_multi_leg`).
- **Data Structures:** Binary min-heap (`heapq`) storing `(cost, vertex_id)`, `distances: dict[int, float]`, `settled: set[int]`, and `parent` map.

```text
DIJKSTRA(G, start, target, preset):
  distances[v] <- inf for all v in V; distances[start] <- 0.0
  H <- min-heap([(0.0, start)]); settled <- empty_set
  while H is not empty:
    (d_u, u) <- heappop(H)
    if u in settled: continue
    settled.add(u)
    if u == target: break
    for (v, eid) in G.neighbors(u):
      if v in settled: continue
      nd <- d_u + edge_cost(G.edges[eid], preset)
      if nd < distances[v]:
        distances[v] <- nd; parent[v] <- (u, eid)
        heappush(H, (nd, v))
  return reconstructed path and distances[target]
```

- **Correctness Reasoning:** Since `edge_cost(e, preset) >= 0` for all presets, path costs never decrease when extending a path; hence the minimum-key unsettled vertex extracted from the heap already has its final optimal cost. `dijkstra_multi_leg` preserves Spec §5.2's checkpoint-order invariant by chaining independent shortest-path searches `start -> cp_1 -> ... -> cp_n -> finish`.
- **Complexity:** **Time** $O((V + E) \log V)$ with a binary heap (`heappush` / `heappop` at most $O(E)$ times). **Space** $O(V + E)$ for heap entries (with lazy duplicate keys) and parent/distance maps.

### 5.4 A* Heuristic Search (`src/algorithms/astar.py:astar`, `make_heuristic`)

- **Purpose in Gameplay:** Provides heuristic-guided optimal pathfinding alongside Dijkstra in `TrackExplorer` and `AlgorithmLab`.
- **Heuristic:** $h(u) = \text{min\_cost\_per\_distance}(\text{preset}) \cdot \text{euclidean}(u, \text{goal})$, where $\text{min\_cost\_per\_distance}(\text{preset}) = w_d / \text{REF\_DISTANCE}$.
- **Admissibility & Consistency:** Because `edge.distance >= euclidean(u, v)` is enforced on all circuits and synthetic graphs, and time/fuel/difficulty/obstacle terms are non-negative, $w_d \cdot (\text{euclidean}(u, \text{goal}) / \text{REF\_DISTANCE})$ never overestimates the true remaining optimal cost ($h$ is **admissible**). Furthermore, by the Euclidean triangle inequality, $\text{euclidean}(u, \text{goal}) \le \text{euclidean}(u, v) + \text{euclidean}(v, \text{goal}) \le \text{distance}(u, v) + \text{euclidean}(v, \text{goal})$, so $h(u) \le \text{cost}(u, v) + h(v)$ ($h$ is **consistent**). Because $h$ is consistent, **reopening closed vertices is unnecessary** in graph-search A*.
- **Data Structures:** Binary min-heap (`heapq`) keyed by $f(u) = g(u) + h(u)$, `g_score` dict, `closed` set, and `parent` map.

```text
ASTAR(G, start, target, preset):
  h(u) <- (w_d / REF_DISTANCE) * hypot(u.x - target.x, u.y - target.y)
  g_score[v] <- inf; g_score[start] <- 0.0
  H <- min-heap([(h(start), start)]); closed <- empty_set
  while H is not empty:
    (f_u, u) <- heappop(H)
    if u in closed: continue
    closed.add(u)
    if u == target: break
    for (v, eid) in G.neighbors(u):
      if v in closed: continue
      tg <- g_score[u] + edge_cost(G.edges[eid], preset)
      if tg < g_score[v]:
        g_score[v] <- tg; parent[v] <- (u, eid)
        heappush(H, (tg + h(v), v))
  return path and g_score[target]
```

- **Complexity:** **Time** $O((V + E) \log V)$ worst-case (comparable to Dijkstra; typically expands fewer vertices when the heuristic guides toward `target`). **Space** $O(V + E)$ worst-case.

### 5.5 0/1 Knapsack Dynamic Programming (`src/algorithms/knapsack_dp.py:knapsack_dp`)

- **Purpose in Gameplay:** Optimally selects optional nitro pickup detours within a scaled detour budget in `TrackExplorer` ("Plan Resources").
- **Recurrence & Base Cases:**
  $$\text{dp}[i][b] = \begin{cases} 0 & \text{if } i = 0 \\ \text{dp}[i-1][b] & \text{if } c_i > b \\ \max(\text{dp}[i-1][b],\; \text{dp}[i-1][b - c_i] + v_i) & \text{otherwise} \end{cases}$$
- **Data Structures:** 2D table `dp[0..m][0..B]` of integers and `selected` reconstruction list.

```text
KNAPSACK_DP(items[1..m], B):
  dp <- (m+1) x (B+1) array initialized to 0
  for i = 1..m:
    (c, v) <- (items[i].cost, items[i].value)
    for b = 0..B:
      dp[i][b] <- dp[i-1][b]
      if c <= b and dp[i-1][b-c] + v > dp[i][b]:
        dp[i][b] <- dp[i-1][b-c] + v
  // Reconstruct selected subset
  b <- B; selected <- []
  for i = m down to 1:
    if dp[i][b] != dp[i-1][b]:
      selected.append(items[i]); b <- b - items[i].cost
  return reverse(selected), dp[m][B]
```

- **Correctness Reasoning:** Optimal substructure holds because any optimal subset of the first $i$ items with capacity $b$ either excludes item $i$ (value $\text{dp}[i-1][b]$) or includes it once (value $\text{dp}[i-1][b-c_i] + v_i$).
- **Complexity:** **Time** $\Theta(m \cdot B)$ and **Space** $\Theta(m \cdot B)$ with full table reconstruction ($O(B)$ space if only optimal value is required). Pseudo-polynomial in $B$.

### 5.6 Refuelling Dynamic Programming (`src/algorithms/refuel_dp.py:refuel_dp`)

- **Purpose in Gameplay:** Plans the minimum-stop-time fuel purchase schedule across ordered fuel stations on a route in `TrackExplorer` ("Plan Resources").
- **State & Transitions:** `dp[j][f]` = minimum cumulative pit-stop time upon arriving at station $j$ with $f \in [0, C]$ integer fuel units. Base case: `dp[0][start_fuel] = 0.0`; all other states start at $\infty$ (unreachable states with $f > C$ or negative fuel `f + a - d_j < 0` are skipped).

```text
REFUEL_DP(d[0..m-1], C, start_fuel, available[0..m-1], max_buy=40, stop_time=2.0):
  dp <- (m+1) x (C+1) filled with +inf; parent <- {}
  dp[0][start_fuel] <- 0.0
  for j = 0..m-1:
    for f = 0..C where dp[j][f] < +inf:
      upper <- min(C - f, max_buy) if available[j] else 0
      for a = 0..upper:
        if f + a >= d[j]:
          nf <- f + a - d[j]
          cost <- dp[j][f] + (stop_time if a > 0 else 0.0)
          if nf <= C and cost < dp[j+1][nf]:
            dp[j+1][nf] <- cost; parent[(j+1, nf)] <- (f, a)
  best_f <- argmin_f dp[m][f]; trace parent backward for purchases[0..m-1]
```

- **Correctness Reasoning:** Transitioning `(j, f) -> (j+1, f + a - d_j)` preserves the Markov fuel invariant, and destination-keyed `parent[(j+1, nf)]` pointers prevent later transitions at stop $j$ from overwriting optimal predecessor links.
- **Complexity:** **Time** $O(m \cdot C \cdot \text{max\_buy})$ and **Space** $O(m \cdot C)$.

### 5.7 Greedy Pickup Heuristic (`src/algorithms/knapsack_greedy.py:knapsack_greedy`)

- **Purpose in Gameplay:** Provides a fast heuristic pickup baseline alongside `knapsack_dp` in `TrackExplorer` and demonstrates greedy suboptimality in `AlgorithmLab` and Experiment 3.
- **Data Structures:** Python `list` sorted by `(-(value / cost), item_id)` after filtering zero-cost items.

```text
KNAPSACK_GREEDY(items, B):
  selected <- []; rest <- []
  for item in items:
    if item.cost == 0 and item.value > 0: selected.append(item)
    else if item.cost > 0: rest.append(item)
  sort rest by (-item.value / item.cost, item.item_id)
  rem <- B
  for item in rest:
    if item.cost <= rem:
      selected.append(item); rem <- rem - item.cost
  return selected
```

- **Correctness & Limitations:** Always produces a **feasible** subset and handles zero-cost positive-value items safely without division by zero, but does **not** guarantee optimality for 0/1 Knapsack (e.g., on `spec_ABC` with `B=10`, Greedy gets `30` vs. DP's `48`).
- **Complexity:** **Time** $O(m \log m)$ for sorting plus $O(m)$ linear scan. **Space** $O(m)$.

### 5.8 Constraint-Based Backtracking Track Generator (`src/algorithms/backtracking_gen.py:generate_track`)

- **Purpose in Gameplay:** Generates valid circuits (`MST backbone -> extra edges & shortcuts -> directed orientation -> recursive backtracking element placement -> validate_graph`), exercised in `AlgorithmLab`, `tools/generate_circuits.py`, `exp4`, and Challenge 1.
- **Pruning Rules:**
  1. **Directed reachability pruning (`reach_map`)**: Prunes candidate checkpoint vertices unreachable from `prev_vid`, and checks loop closure back to `start_vertex`.
  2. **Checkpoint spacing (`spacing_cp`)**: Rejects checkpoints closer than `eff_cp_spacing` to already placed checkpoints.
  3. **Fuel-station spacing (`spacing_fuel`)**: Prevents clustering fuel stations closer than `eff_fuel_sp`.
  4. **Tarjan bridge protection (`_find_bridges`)**: Protects $O(V+E)$-detected bridge edges from being turned into one-way edges or restricted obstacles.
  5. **Obstacle spacing & vertex reservation**: Reserves remaining pool slots for fuel/nitro and avoids adjacent obstacles.

```text
BACKTRACK_CP(depth, prev_vid):
  if depth == n_checkpoints: return (start_v in reach_map[prev_vid])
  for cand in angularly_ordered_pool:
    if cand in used or insufficient_remaining_slots: continue
    if cand not in reach_map[prev_vid]: record "cp_unreachable"; continue
    if too_close_to_placed(cand, eff_cp_spacing): record "cp_spacing"; continue
    place(cand); used.add(cand)
    if BACKTRACK_CP(depth + 1, cand): return True
    used.remove(cand); unplace(cand)
  return False
```

- **Complexity:** **Time** exponential $O(V!)$ in the unconstrained worst case, mitigated in practice by pruning, angular centroid ordering, and a bounded step cap (`max_steps = 2500`, `MAX_ATTEMPTS = 40`), yielding **60/60 (100%)** valid circuits in Challenge 1. **Space** $O(V^2)$ for the precomputed reachability map and recursion stack.

### 5.9 Prim's Minimum Spanning Tree (`src/algorithms/mst.py:prim_mst`)

- **Purpose in Gameplay:** Constructs the connected undirected backbone of generated tracks inside `backtracking_gen.py` and visualizes MST growth in `AlgorithmLab`.
- **Data Structures:** Binary min-heap (`heapq`) storing `(weight, edge_id, to_vertex)`, `in_tree: set[int]`, and `remaining: set[int]`.

```text
PRIM_MST(G, weight_fn):
  in_tree <- empty_set; edges_used <- []
  while remaining vertices exist:
    start <- pop arbitrary remaining vertex; add start to in_tree
    push (weight_fn(e), eid, nb) for (nb, eid) in G.neighbors_all(start)
    while H is not empty:
      (w, eid, v) <- heappop(H)
      if v in in_tree: continue
      in_tree.add(v); edges_used.append(eid)
      for (nb, neid) in G.neighbors_all(v) where nb not in in_tree:
        heappush(H, (weight_fn(G.edges[neid]), neid, nb))
  return MSTResult(edges_used, total_weight, components)
```

- **Correctness Reasoning:** By the cut property of MSTs, the minimum-weight edge crossing the cut `(in_tree, V \ in_tree)` is always safe to include. Looping over `remaining` ensures disconnected graphs cleanly return a Minimum Spanning Forest.
- **Complexity:** **Time** $O(E \log V)$ with a binary heap. **Space** $O(V + E)$.

### 5.10 Event Priority Queue (`src/algorithms/event_heap.py:EventHeap`)

- **Purpose in Gameplay:** Schedules and fires dynamic race events and temporary effect expiries deterministically in `EventScheduler` during every tick of `RaceEngine`.
- **Data Structures:** Binary min-heap list `_heap` of 4-tuples `(trigger_time, priority, insertion_sequence, event_id)` and lookup table `_events: dict[int, Event]`.

```text
EVENT_HEAP:
  PUSH(event):
    event.insertion_sequence <- seq; seq <- seq + 1
    events[event.event_id] <- event
    heappush(H, (event.trigger_time, event.priority, event.insertion_sequence, event.event_id))
  CANCEL(event_id):
    if event_id in events: events[event_id].cancelled <- True   // O(1) lazy deletion
  POP():
    while H is not empty:
      (_, _, _, eid) <- heappop(H)
      ev <- events.pop(eid, None)
      if ev is not None and not ev.cancelled: return ev
    return None
```

- **Correctness Reasoning:** Python's tuple comparison orders events lexicographically by `(trigger_time, priority, insertion_sequence)`, making ties strictly deterministic. Storing `event_id` in the heap instead of the mutable `Event` object ensures setting `ev.cancelled = True` never corrupts heap invariants.
- **Complexity:** **Time** $O(\log n)$ for `push` and amortized $O(\log n)$ for `pop` (plus $O(c)$ to skip $c$ lazy-cancelled entries at top), $O(1)$ amortized `peek`, $O(1)$ `cancel`. **Space** $O(n + c)$ (retains cancelled records until popped).

### 5.11 Merge Sort (`src/algorithms/merge_sort.py:merge_sort`)

- **Purpose in Gameplay:** Primary stable ranking algorithm in `Dashboard` and `AlgorithmLab` using `championship_comparator`.

```text
MERGE_SORT(arr, lo, hi, cmp):
  if lo >= hi: return
  mid <- (lo + hi) // 2
  MERGE_SORT(arr, lo, mid, cmp)
  MERGE_SORT(arr, mid + 1, hi, cmp)
  MERGE(arr, lo, mid, hi, cmp)  // uses <= to preserve stability
```

- **Correctness & Complexity:** Divide-and-conquer recurrence $T(n) = 2T(n/2) + \Theta(n)$ solves to **Time** $\Theta(n \log n)$ in best, average, and worst cases; **Space** $\Theta(n)$ for temporary merge slices (`left`, `right`); **stable**.

### 5.12 Quick Sort (`src/algorithms/quick_sort.py:quick_sort`)

- **Purpose in Gameplay:** Alternative ranking algorithm selectable in `Dashboard` (`TAB`) and `AlgorithmLab`. Uses deterministic middle-element pivot and **3-way Dutch National Flag partitioning** (`< pivot`, `== pivot`, `> pivot`).

```text
QUICK_SORT(arr, lo, hi, cmp):
  if lo >= hi: return
  pivot <- arr[(lo + hi) // 2]
  lt <- lo; i <- lo; gt <- hi
  while i <= gt:
    c <- cmp(arr[i], pivot)
    if c < 0: swap(arr[lt], arr[i]); lt += 1; i += 1
    else if c > 0: swap(arr[i], arr[gt]); gt -= 1
    else: i += 1
  QUICK_SORT(arr, lo, lt - 1, cmp)
  QUICK_SORT(arr, gt + 1, hi, cmp)
```

- **Correctness & Complexity:** 3-way partitioning shrinks duplicate-heavy inputs directly to $O(n)$ linear time! **Time** $O(n \log n)$ average, $O(n^2)$ worst case; **Space** $O(\log n)$ recursion stack average ($O(n)$ worst); **not stable**.

### 5.13 Heap Sort (`src/algorithms/heap_sort.py:heap_sort`)

- **Purpose in Gameplay:** Third ranking algorithm selectable in `Dashboard` (`TAB`) and `AlgorithmLab`. Builds a max-heap via Floyd's bottom-up heapify, then repeatedly extracts the maximum to the tail.

```text
HEAP_SORT(arr, cmp):
  for i = n // 2 - 1 down to 0: SIFT_DOWN(arr, i, n, cmp)
  for end = n - 1 down to 1:
    swap(arr[0], arr[end])
    SIFT_DOWN(arr, 0, end, cmp)
```

- **Correctness & Complexity:** **Time** $O(n \log n)$ in all cases ($O(n)$ heap build + $(n-1)$ sift-downs of $O(\log n)$); **Space** $O(1)$ auxiliary (in-place on copy); **not stable**.

### 5.14 Top-k Retrieval (`src/algorithms/topk.py:top_k`, `top_k_by_heapify`)

- **Purpose in Gameplay:** Powers the live Top-k podium in `Dashboard` and side-by-side heap comparison in `AlgorithmLab`.
- **Two Strategies:**
  1. `top_k`: Maintains a bounded size-$k$ heap of the best $k$ items using `_Rev` (putting the worst survivor at index 0), replacing the root only when an incoming item ranks ahead (`comparator(item, heap[0].item) < 0`), then sorts the $k$ survivors. **Time** $O(n \log k)$, **Space** $O(k)$.
  2. `top_k_by_heapify`: Heapifies all $n$ items with `_BestFirst` (putting #1 rank at index 0) in $O(n)$, then pops $k$ times in $O(k \log n)$. **Time** $O(n + k \log n)$, **Space** $O(n)$. *(Regression-tested in `tests/test_topk.py::test_top_k_by_heapify_matches_top_k_REGRESSION` and `experiments/challenge3_live_topk.py` so the inverted-comparator bug cannot recur.)*

\newpage

## 6. Gameplay Integration

### 6.1 Integration Principle

Per Spec Section 2.1, *"The Algorithm Lab must call the same algorithm implementation used by gameplay; a detached duplicate demonstration does not satisfy integration."* Every algorithm lives once in `src/algorithms/*.py`. Gameplay (`RaceEngine`, `EventScheduler`, `TrackExplorer`, `Dashboard`, `ai_opponents.py`) calls these functions with `trace=False` (or `trace=None`), while `AlgorithmLab` (`src/ui/algorithm_lab.py`) calls the exact same functions with `trace=[]` / `trace=True` / `keep_table=True` to animate real execution frames.

### 6.2 Per-Algorithm Gameplay Integration Table

| Algorithm | When Invoked During Gameplay / Planning | Concrete Effect |
|---|---|---|
| **BFS** | Opening `TrackExplorer` or clicking vertices | Computes minimum-hop path (cyan overlay) & connectivity in `validate_graph` |
| **DFS** | Opening `TrackExplorer` or toggling preset | Detects cycles, connected components, dead ends, and up to 5 alternative paths |
| **Dijkstra** | Every route init, checkpoint advance, detour, or event fire in `RaceEngine` & `TrackExplorer` | Computes checkpoint-ordered optimal routes (`dijkstra_multi_leg`) and fuel detours |
| **A\*** | Opening `TrackExplorer` or switching presets | Displays heuristic-guided optimal route (blue overlay) & expanded/heap counters vs. Dijkstra |
| **Knapsack DP / Greedy** | Clicking `"Plan Resources"` in `TrackExplorer` | Evaluates reachable nitro pickup detours under fuel budget and compares DP vs. Greedy |
| **Refuel DP** | Clicking `"Plan Resources"` in `TrackExplorer` | Computes minimum-stop-time fuel purchase amounts along route stations |
| **Prim MST & Backtracking** | `AlgorithmLab` / `tools/generate_circuits.py` | Constructs MST backbone + constraint-checked circuit topologies |
| **Event Min-Heap** | Every `RaceEngine.tick(dt)` via `EventScheduler` | Pops due events deterministically by `(trigger_time, priority, insertion_sequence)` |
| **Merge / Quick / Heap Sort** | Opening `Dashboard` & pressing `TAB` | Sorts full championship standings identically via `championship_comparator` |
| **Top-k Heap** | Opening `Dashboard` & pressing `+`/`-` | Extracts top-$k$ podium leaders in $O(n \log k)$ |

### 6.3 Human vs. AI Decision Paths

- **Human Racer (`You`, `id=0`):** Starts with `MAX_FUEL=100`, `MAX_NITRO=3`, `Balanced` preset. In `RacingScreen`, the player can press `SPACE` to fire nitro (`1.5x` speed for `4s`, `2x` fuel burn), `S` to toggle shortcut preference (`Balanced` vs. `Speed`), `F` to trigger/cancel a Dijkstra detour to the nearest active fuel station, and `R` to manually refuel (or skip the `2.0s` decision pause window upon arriving at an active fuel station).
- **AI Racers (`Apex`, `Blaze`, `Cinder`, `id=1..3`):** Follow deterministic strategies (`fixed_main`, `shortcut_prefer`, `shortest_distance`), fire nitro deterministically when `fuel >= 40%` on shortcuts or final lap, and auto-refuel whenever `fuel < 25%` at an active fuel station.
- **Shared Invariants:** Both human and AI share identical `edge_cost`, fuel burn (`fuelCost * (1 + 0.1*(difficulty - 1))`), `2.0s` per-racer pit-stop pause (without halting the global race clock), checkpoint ordering, and DNF recovery rules.

### 6.4 Event Scheduling in a Live Race

`EventScheduler` (`src/game/event_scheduler.py`) supports all 6 spec event types:

| Event Type | Effect on Graph | Duration | Priority |
|---|---|---|---|
| `road_blockage` | Sets `edge.status = BLOCKED` (excluded from routing) | Until cleared (`0` = permanent) | `1` |
| `shortcut_toggle` | Toggles shortcut `OPEN` / `BLOCKED` | Until reversed | `2` |
| `oil_spill` | Attaches `ActiveEffect` (`difficulty_delta`, `RESTRICTED`) | ~`20s` (scheduled expiry) | `3` |
| `speed_restriction` | Attaches `ActiveEffect` (`speed_multiplier`, `RESTRICTED`) | ~`15s` (scheduled expiry) | `4` |
| `fuel_station_toggle` | Flips/sets `vertex.active` | ~`30s` | `5` |
| `nitro_booster` | Activates/respawns `nitro_pickup` vertex | Until collected / ~`25s` | `6` |

**Overlapping Effects & Expiry:** Each edge maintains `active_effects[edge_id]: list[ActiveEffect]` and `_active_blockers[edge_id]: set[int]`. Temporary events schedule a deterministic expiry event (`trigger_time + duration`, `payload={"restore_of": ev.event_id, "is_expiry": True}`). When one effect expires, `_handle_expiry()` removes **only** that `event_id` and recomputes effective edge state via `_recompute_edge()` (`difficulty = clamp(base + max(deltas), 1, 5)`, `speed_multiplier = min(multipliers)`), ensuring still-active overlapping hazards remain intact.

[SCREENSHOT: Live Racing Screen mid-race — capture `python run.py` during a race showing cars moving, HUD fuel/nitro, and active event ticker]

\newpage

## 7. Testing Strategy and Results

### 7.1 Test Suite Overview

The automated test suite comprises **137 tests across 18 test modules** under `tests/`, all passing (`137 passed in 1.73s` via `pytest tests/ -v`):

| Test File | Count | What It Covers |
|---|---|---|
| `tests/test_graph.py` | 8 | Vertex/edge addition, directed vs. undirected, edge blocking/unblocking, active toggles |
| `tests/test_bfs_dfs.py` | 9 | BFS minimum-edge-count, disconnected components, DFS cycle detection, dead ends |
| `tests/test_dijkstra_astar.py` | 11 | Optimal paths, blocked-edge exclusion, A* admissibility, multi-leg checkpoints |
| `tests/test_dp_greedy.py` | 11 | Knapsack DP vs. exhaustive, reconstruction, greedy suboptimality, zero-cost handling |
| `tests/test_refuel_dp.py` | 4 | Refuel DP purchase reconstruction, empty route, infeasible route, optimal time |
| `tests/test_sorting.py` | 13 | Merge/Quick/Heap agreement, `championship_comparator` (`total_points` first + tie-breaks), top-k |
| `tests/test_topk.py` | 5 | `top_k` vs. full sort prefix, **regression test for `top_k_by_heapify`** |
| `tests/test_event_heap.py` | 5 | `(trigger_time, priority, insertion_sequence)` ordering, lazy cancel, empty pop |
| `tests/test_event_scheduler.py` | 5 | Expiry restoration, independent overlapping effects, invalid target rejection |
| `tests/test_mst.py` | 3 | Prim's MST vs. brute force, disconnected forest, single-vertex graph |
| `tests/test_backtracking_gen.py` | 4 | 10 checkpoints + 2 shortcuts, validator pass, rejection logging, retry limit |
| `tests/test_validators.py` | 5 | Missing checkpoint, insufficient shortcuts, directed disconnect, fuel plan, circuits 1–3 |
| `tests/test_route_cost.py` | 4 | Non-negative costs, preset divergence, reference normalization, difficulty monotonicity |
| `tests/test_ai_opponents.py` | 5 | 3 deterministic AI strategies, `<25%` refuel threshold, determinism |
| `tests/test_human_controls.py` | 17 | Nitro charges, station pause window, manual `R` refuel, `S` shortcut toggle, `F` fuel detour |
| `tests/test_race_engine.py` | 8 | Full race finish, lap/checkpoint ordering, DNF, closure reroute, pit-stop isolation |
| `tests/test_track_explorer.py` | 4 | `"Plan Resources"` modal invoking `knapsack_dp`, `knapsack_greedy`, `refuel_dp` |
| `tests/test_algorithm_lab.py` | 16 | Real sort/backtracking/top-k/BFS/Dijkstra/A* traces, bounds checks, `trace=None` parity |

### 7.2 Coverage of Section 9.1 Cases

| Spec Section 9.1 Category | Covered By |
|---|---|
| Graph: single vertex, disconnected, cyclic, branching, dead-end, directed/undirected | `test_graph.py`, `test_bfs_dfs.py`, `test_mst.py`, `test_validators.py` |
| Routing: `source=target`, unreachable, blocked edge, equal-cost, zero-weight, live reroute | `test_dijkstra_astar.py`, `test_race_engine.py`, `experiments/exp2_dijkstra_astar.py` |
| Resources: insufficient fuel, full tank, unavailable station, capacity limit, zero-cost pickup | `test_dp_greedy.py`, `test_refuel_dp.py`, `test_human_controls.py`, `test_race_engine.py` |
| Events: simultaneous, deterministic ties, cancellation, expiration, missing targets, overlap | `test_event_heap.py`, `test_event_scheduler.py`, `experiments/exp4_events_mst.py` |
| Sorting: empty/singleton, random, sorted, reverse, duplicate-heavy, shared comparator | `test_sorting.py`, `test_topk.py`, `experiments/exp5_sorting.py` |
| Integration: full race, multiple laps, ordered checkpoints, DNF, road closure, standings | `test_race_engine.py`, `test_track_explorer.py`, `test_algorithm_lab.py` |

### 7.3 Automated Test Execution Evidence

[SCREENSHOT: Terminal output of `pytest tests/ -v` showing `137 passed` and `python tools/check_circuits.py` showing 3 `OK` circuits]

\newpage

## 8. Experimental Studies

### 8.1 Experiment 1 — BFS and DFS (`experiments/exp1_bfs_dfs.py`)

1. **Objective:** Measure runtime and traversal counters (`visited`, `examined_edges`, `back_edges`) for BFS and DFS across sparse and dense graphs; verify BFS minimum-edge-count and DFS cycle detection.
2. **Hardware/Software Environment:** Windows ([PLACEHOLDER: Windows version & RAM]), Python `3.10.11`, Intel(R) Core(TM) i5-4300U CPU @ 1.90GHz (2 cores / 4 logical processors).
3. **Input Generation Method:** `experiments/common.py:make_graph(V, E, seed)` constructs a connected random spanning tree of $V-1$ edges and adds random unique edges up to $E$ (with `edge.distance >= euclidean`).
4. **Dataset Sizes:** 6 graph sizes: `sparse_small` (50, 75), `sparse_medium` (200, 300), `sparse_large` (500, 750), `dense_small` (50, 200), `dense_medium` (200, 800), `dense_large` (500, 2000).
5. **Procedure:** 2 warm-up runs followed by 5 timed runs per graph using `time.perf_counter()`, excluding rendering, graph generation, and CSV I/O. Correctness checked separately on a known 5-vertex triangle+tail graph.
6. **Metrics:** Mean and standard deviation runtime (ms), BFS visited vertices, examined edges, path edge count; DFS visited count, cycle flag, and back-edge count.
7. **Results Table** (from `experiments/results/exp1_bfs_dfs.csv`):

| Graph | V | E | BFS mean ± std (ms) | BFS Visited | BFS Examined | BFS Hops | DFS mean ± std (ms) | DFS Cycle | DFS Back Edges |
|---|---|---|---|---|---|---|---|---|---|
| `sparse_small` | 50 | 75 | 0.063 ± 0.002 | 38 | 62 | 2 | 0.206 ± 0.078 | True | 26 |
| `sparse_medium` | 200 | 300 | 0.576 ± 0.277 | 180 | 431 | 4 | 1.119 ± 0.544 | True | 101 |
| `sparse_large` | 500 | 750 | 0.497 ± 0.061 | 263 | 432 | 4 | 3.943 ± 1.169 | True | 251 |
| `dense_small` | 50 | 200 | 0.383 ± 0.110 | 50 | 378 | 2 | 0.517 ± 0.251 | True | 151 |
| `dense_medium` | 200 | 800 | 2.218 ± 0.423 | 200 | 1519 | 3 | 2.406 ± 0.548 | True | 601 |
| `dense_large` | 500 | 2000 | 3.203 ± 0.270 | 500 | 3528 | 4 | 4.757 ± 0.297 | True | 1501 |

[CHART: Bar/line chart — BFS & DFS runtime vs (V + E) showing linear O(V + E) scaling — data in `experiments/results/exp1_bfs_dfs.csv`]

8. **Interpretation:** Runtime and examined-edge counts grow proportionally with $V + E$. On `dense_large` ($V=500, E=2000$, undirected so $2E = 4000$ adjacency entries), BFS examined 3528 directed adjacency entries before hitting target, and DFS consistently identified $E - (V - 1)$ cycle back edges (e.g., $2000 - 499 = 1501$ on `dense_large`). BFS early-exits upon popping `target`, explaining why `sparse_large` (263 visited, 0.497 ms) ran faster than `sparse_medium` when the randomly sampled target was nearer in hop count.
9. **Limitations & Conclusion:** Sub-millisecond measurements at $V \le 500$ experience OS timer jitter, and `exp1_bfs_dfs.py` uses `hash(name)` for graph seeds (making target hop distance vary per run). Overall, the data confirms theoretical $\Theta(V + E)$ traversal behavior.

---

### 8.2 Experiment 2 — Dijkstra and A* (`experiments/exp2_dijkstra_astar.py`)

1. **Objective:** Compare runtime, expanded vertices, relaxed edges, heap operations, and optimal path cost between Dijkstra and A* across multiple graph densities and edge-case topologies.
2. **Hardware/Software Environment:** Same environment as Section 8.1.
3. **Input Generation Method:** `make_graph(V, E, seed)` with deterministic MD5 seeds (`int(hashlib.md5(name.encode()).hexdigest()[:8], 16)`) and enforced `edge.distance >= euclidean(u, v)` so A*'s heuristic remains admissible and consistent. Plus 5 explicit special-case graphs (`source_eq_target`, `blocked_edges`, `unreachable_target`, `equal_cost_paths`, `zero_weight_edges`).
4. **Dataset Sizes:** 4 standard graphs (`sparse_small` 50/75, `sparse_medium` 200/300, `dense_small` 50/200, `dense_medium` 200/800) + 5 special cases.
5. **Procedure:** 2 warm-up + 5 timed runs for standard sizes; single deterministic checks for special cases. Verified `dij_cost == ast_cost` (`cost_match`) on every row.
6. **Metrics:** Mean ms, `expanded_vertices`, `relaxed_edges`, `heap_operations`, final `cost`, and `cost_match`.
7. **Results Table** (from `experiments/results/exp2_dijkstra_astar.csv`):

| Case | V | E | Dijkstra ms | A* ms | Dijkstra Exp | A* Exp | Dijkstra Heap Ops | A* Heap Ops | Cost (Dij / A*) | Match |
|---|---|---|---|---|---|---|---|---|---|---|
| `sparse_small` | 50 | 75 | 0.431 | 0.389 | 38 | 29 | 87 | 72 | 2.483809 / 2.483809 | True |
| `sparse_medium` | 200 | 300 | 2.304 | 2.436 | 194 | 177 | 429 | 407 | 4.86463 / 4.86463 | True |
| `dense_small` | 50 | 200 | 0.311 | 0.189 | 9 | 4 | 52 | 31 | 0.767658 / 0.767658 | True |
| `dense_medium` | 200 | 800 | 4.998 | 4.313 | 195 | 114 | 504 | 395 | 2.559433 / 2.559433 | True |
| `source_eq_target` | 30 | 50 | 0 | 0 | 1 | 1 | 2 | 2 | 0.0 / 0.0 | True |
| `blocked_edges` | 30 | 50 | 0 | 0 | 29 | 18 | 63 | 51 | 2.361272 / 2.361272 | True |
| `unreachable_target` | 6 | 6 | 0 | 0 | 3 | 3 | 6 | 6 | inf / inf | True |
| `equal_cost_paths` | 4 | 4 | 0 | 0 | 4 | 4 | 8 | 8 | 10.0 / 10.0 | True |
| `zero_weight_edges` | 4 | 5 | 0 | 0 | 4 | 4 | 9 | 9 | 0.6 / 0.6 | True |

[CHART: Grouped bar chart — Expanded vertices and heap operations for Dijkstra vs. A* — data in `experiments/results/exp2_dijkstra_astar.csv`]

8. **Interpretation:** A* matches Dijkstra's optimal cost across **all 9/9 cases** (`cost_match=True`), including `unreachable_target` (`inf`, no exception), `equal_cost_paths` (two distinct paths `0-1-3` and `0-2-3` both at `cost=10.0`), and `zero_weight_edges` (terminating cleanly on a zero-cost cycle `0-1-2-0`). In `dense_medium`, A* expanded **114 vs. 195** vertices (**41.5% reduction**) and reduced heap operations from **504 to 395**; in `dense_small`, A* expanded **4 vs. 9** vertices (**55.6% reduction**). Under the `balanced` preset, $w_d = 0.2$ makes the distance lower-bound heuristic modest, so on `sparse_medium` A* still trims expansions (`177` vs. `194`) while paying slight per-node `math.hypot` overhead.
9. **Limitations & Conclusion:** Synthetic graphs enforce `edge.distance >= euclidean` explicitly; if a synthetic generator violates that precondition, A* can become inadmissible. When admissibility holds, A* achieves identical optimality to Dijkstra with fewer expansions.

---

### 8.3 Experiment 3 — DP and Greedy (`experiments/exp3_dp_greedy.py`)

1. **Objective:** Verify 0/1 Knapsack DP matches exhaustive search on small instances, demonstrate at least two cases where Greedy is strictly suboptimal, and measure DP vs. Greedy runtime scaling.
2. **Hardware/Software Environment:** Same environment as Section 8.1.
3. **Input Generation Method:** Random `PickupItem(i, cost in [1,10], value in [1,40])` instances plus 3 fixed cases: `spec_ABC` (A(6,30), B(5,24), C(5,24), $B=10$), `team_1` (items (3,9), (4,11), (4,11), (1,2), $B=8$), and `team_2` (items (0,5), (6,24), (5,18), (5,18), $B=10$).
4. **Dataset Sizes:** Correctness $n \in \{4, 6, 8\}$ with $B=20$ (3 seeds each); fixed suboptimal tests ($n=3..4$); performance $n \in \{50, 100, 200\}$ with $B \in \{100, 500, 1000\}$.
5. **Procedure:** Exhaustive $2^n$ brute-force check on small instances; 2 warm-up + 5 timed runs for performance instances.
6. **Metrics:** DP value, Greedy value, exhaustive optimal value, optimality flags, runtime (ms), and optimality gap %.
7. **Results Table** (from `experiments/results/exp3_dp_greedy.csv`):

| Case | n | Budget | DP Value | Greedy Value | Exhaustive | DP Optimal | Greedy Optimal | DP ms | Greedy ms | Gap % |
|---|---|---|---|---|---|---|---|---|---|---|
| `correctness_n4_s0..s2` | 4 | 20 | 76 / 117 / 89 | 76 / 117 / 89 | 76 / 117 / 89 | True | True | 0 | 0 | 0.0% |
| `correctness_n6_s0..s2` | 6 | 20 | 76 / 149 / 166 | 76 / 149 / 166 | 76 / 149 / 166 | True | True | 0 | 0 | 0.0% |
| `correctness_n8_s0..s2` | 8 | 20 | 76 / 182 / 194 | 76 / 182 / 194 | 76 / 182 / 194 | True | True | 0 | 0 | 0.0% |
| `spec_ABC` | 3 | 10 | **48** | **30** | 48 | True | **False** | 0 | 0 | **37.5%** |
| `team_1` | 4 | 8 | 22 | 22 | 22 | True | True | 0 | 0 | 0.0% |
| `team_2` | 4 | 10 | **41** | **29** | 41 | True | **False** | 0 | 0 | **29.27%** |
| `perf_n50_B100` | 50 | 100 | 671 | 671 | N/A | N/A | N/A | 1.648 | 0.047 | 0.0% |
| `perf_n100_B500` | 100 | 500 | 2025 | 2025 | N/A | N/A | N/A | 21.241 | 0.099 | 0.0% |
| `perf_n200_B1000` | 200 | 1000 | **3871** | **3870** | N/A | N/A | N/A | 78.713 | 0.192 | 0.03% |

[CHART: Line chart — DP O(mB) vs Greedy O(m log m) runtime across (n, B) — data in `experiments/results/exp3_dp_greedy.csv`]

8. **Interpretation:** DP matched exhaustive search across **100%** of small test cases. Both `spec_ABC` (DP `48` vs. Greedy `30`, **37.5% gap**) and `team_2` (zero-cost item `+5` taken first, then ratio `4.0` item `(6,24)` blocks pair `(5,18)+(5,18)`, yielding `29` vs. DP `41`, **29.27% gap**) prove Greedy can be strictly suboptimal, while `perf_n200_B1000` also exhibits a small gap (`3871` vs. `3870`). Runtime clearly reflects pseudo-polynomial $\Theta(n B)$ scaling for DP (`1.65 -> 21.24 -> 78.71 ms`, roughly scaling with $n \cdot B$ from $5{,}000 \to 50{,}000 \to 200{,}000$ states) versus $\Theta(n \log n)$ for Greedy (`0.047 -> 0.099 -> 0.192 ms`).
9. **Limitations & Conclusion:** DP is pseudo-polynomial in integer budget $B$; if $B > 10^4$, greedy or coarser budget discretization is faster. For typical route planning ($B \le 100$), DP finishes in $< 2\text{ ms}$ with guaranteed optimality.

---

### 8.4 Experiment 4 — Event Priority Queue and MST/Backtracking (`experiments/exp4_events_mst.py`)

1. **Objective:** Verify `EventHeap` deterministic ordering (`trigger_time`, `priority`, `insertion_sequence`), lazy deletion at scale, independent expiration of overlapping temporary effects, Prim's MST correctness vs. brute force, backtracking yield, and heap scaling timing.
2. **Hardware/Software Environment:** Same environment as Section 8.1.
3. **Input Generation Method:** Random events with `trigger_time` $\in [0, 1000]$, `priority` $\in [1, 6]$, `insertion_sequence` $= 0..n-1$; small random connected graphs ($V \in \{6, 8, 10\}$) for brute-force MST; 10 seeded `GenConfig` runs for backtracking.
4. **Dataset Sizes:** Timing $n \in \{100, 500, 1000, 5000, 10000\}$; correctness suite of 9 cases (including `lazy_cancel_1000_events`).
5. **Procedure:** 2 warm-up + 5 timed insert/extract cycles per $n$; separate correctness assertions.
6. **Metrics:** Insert/extract mean $\pm$ stddev (ms), external operation counts (`insert_ops`, `extract_ops`), and boolean `pass` checks.
7. **Results Tables** (from `experiments/results/exp4_heap_timing.csv` and `experiments/results/exp4_events_mst.csv`):

**Heap Timing (`exp4_heap_timing.csv`):**

| $n$ | Insert mean ± std (ms) | Extract mean ± std (ms) | Insert Ops | Extract Ops | Notes |
|---|---|---|---|---|---|
| 100 | 0.0728 ± 0.0047 | 0.1293 ± 0.0099 | 100 | 100 | sift ops not instrumented |
| 500 | 0.5116 ± 0.2026 | 1.5310 ± 1.3072 | 500 | 500 | sift ops not instrumented |
| 1000 | 1.2821 ± 0.6291 | 2.1549 ± 0.7376 | 1000 | 1000 | sift ops not instrumented |
| 5000 | 6.8780 ± 0.5758 | 10.4773 ± 2.0767 | 5000 | 5000 | sift ops not instrumented |
| 10000 | 12.9755 ± 2.8746 | 25.7389 ± 2.0155 | 10000 | 10000 | sift ops not instrumented |

**Correctness (`exp4_events_mst.csv` — 9/9 PASS):**

| Case | Expected | Actual | Pass |
|---|---|---|---|
| `simultaneous_events` | `prio 1,3,6` | `[(1, 1), (2, 3), (3, 6)]` | True |
| `lazy_cancellation` | `id=11 popped first` | `11` | True |
| `mst_correct_V6_E9` | `1387.6664` | `1387.6664` | True |
| `mst_correct_V8_E12` | `2418.3437` | `2418.3437` | True |
| `mst_correct_V10_E15` | `3160.3266` | `3160.3266` | True |
| `backtracking_success_rate_10_seeds` | `documented limitation` | `10/10` | True |
| `insertion_sequence_tie` | `seq 1 before seq 2` | `seq 1 before seq 2` | True |
| `overlapping_effects_expire_independently` | `t=16 diff=3.0 spd=1.0; t=21 diff=1.0 open` | `t=16 diff=3.0 spd=1.0; t=21 diff=1.0 open` | True |
| `lazy_cancel_1000_events` | `pop_count=500, empty_pop=None` | `pop_count=500, empty_pop=None` | True |

[CHART: Line chart — EventHeap insert and extract time vs n (n = 100..10000) — data in `experiments/results/exp4_heap_timing.csv`]

8. **Interpretation:** All 9 correctness tests pass. Scaling $100 \times$ from $n=100$ to $n=10{,}000$ increases insert time from `0.0728 ms` to `12.9755 ms` (~$178\times$) and extract time from `0.1293 ms` to `25.7389 ms` (~$199\times$), consistent with $O(n \log n)$ growth ($\frac{10000 \log_2 10000}{100 \log_2 100} \approx 200\times$). Overlapping temporary hazards (`oil_spill` 20s + `speed_restriction` 15s on edge 5) expire independently at `t=16` and `t=21`, and lazy deletion skips 500 cancelled events out of 1000 cleanly.
9. **Limitations & Conclusion:** `EventHeap` wraps Python's C-level `heapq` without exposing internal sift comparison counters, so exact sift counts are not instrumented. Amortized $O(\log n)$ priority queue operations handle thousands of events in tens of milliseconds, far exceeding live race needs.

---

### 8.5 Experiment 5 — Sorting and Top-k (`experiments/exp5_sorting.py` & `challenge3_live_topk.py`)

1. **Objective:** Verify Merge Sort, Quick Sort, and Heap Sort produce identical rankings across `random`, `sorted`, `reverse`, and `duplicates` inputs under `championship_comparator`; verify `top_k` matches the full-sort prefix; compare full-sort vs. size-$k$ heap performance.
2. **Hardware/Software Environment:** Same environment as Section 8.1.
3. **Input Generation Method:** `make_entries(n, shape, seed)` generating `ChampionshipEntry` objects (`random`, `sorted`, `reverse`, `duplicates`, plus 3-entry `tie_breaker` tested up to racer ID).
4. **Dataset Sizes:** Correctness $n \in \{3, 500, 1000\}$; timing $n \in \{1000, 10000\}$; Challenge 3 top-$k$ $n \in \{1000, 5000, 20000\}$ with $k \in \{5, 10, 50\}$.
5. **Procedure:** 2 warm-up + 5 timed runs per method/size; correctness verified independently against `standings_sorted`.
6. **Metrics:** Mean $\pm$ stddev runtime (ms), `matches_ref` (boolean), and `correctness` (boolean).
7. **Results Tables** (from `experiments/results/exp5_sorting.csv` and `experiments/results/challenge3_live_topk.csv`):

**Exp 5 Sorting Agreement & Performance (`exp5_sorting.csv` — 26/26 `matches_ref=True`):**

| Case | $n$ | Method | Mean ± Std (ms) | $k$ | Matches Ref |
|---|---|---|---|---|---|
| `agree_{random,sorted,reverse,duplicates}_{merge,quick,heap}` (12 rows) | 500 | merge / quick / heap | 0 | 0 | **True** (all 12) |
| `tie_breaker` | 3 | reference | 0 | 0 | **True** |
| `topk_{5,10,50}` (3 rows) | 1000 | `topk_size_k` | 0 | 5 / 10 / 50 | **True** (all 3) |
| `perf_merge_n1000` | 1000 | merge | 8.789 ± 1.157 | 0 | True |
| `perf_quick_n1000` | 1000 | quick | 9.929 ± 1.373 | 0 | True |
| `perf_heap_n1000` | 1000 | heap | 15.045 ± 1.971 | 0 | True |
| `perf_topk_k10_n1000` / `k100` | 1000 | topk | 1.839 ± 0.714 / 2.990 ± 1.015 | 10 / 100 | True |
| `perf_merge_n10000` | 10000 | merge | 137.604 ± 4.188 | 0 | True |
| `perf_quick_n10000` | 10000 | quick | **134.585 ± 4.329** | 0 | True |
| `perf_heap_n10000` | 10000 | heap | 225.366 ± 40.314 | 0 | True |
| `perf_topk_k10_n10000` | 10000 | topk | **1.045 ± 0.196** | 10 | True |
| `perf_topk_k100_n10000` | 10000 | topk | **2.596 ± 0.776** | 100 | True |

**Challenge 3 Top-k Scaling (`challenge3_live_topk.csv` — 9/9 `correctness=True`):**

| $n$ | $k$ | `top_k` (ms) | `top_k_by_heapify` (ms) | Full Sort (ms) | Speedup (Full / `top_k`) | Correctness |
|---|---|---|---|---|---|---|
| 1000 | 5 | 0.969 | 1.288 | 8.895 | 9.18× | True |
| 1000 | 10 | 2.407 | 2.598 | 8.009 | 3.33× | True |
| 1000 | 50 | 4.013 | 4.377 | 7.511 | 1.87× | True |
| 5000 | 5 | 5.742 | 7.436 | 28.328 | 4.93× | True |
| 5000 | 10 | 15.592 | 6.601 | 37.925 | 2.43× | True |
| 5000 | 50 | 6.108 | 6.409 | 26.723 | 4.37× | True |
| 20000 | 5 | 17.257 | 34.534 | 212.635 | **12.32×** | True |
| 20000 | 10 | 18.328 | 33.995 | 160.297 | **8.75×** | True |
| 20000 | 50 | 20.749 | 34.254 | 156.165 | **7.53×** | True |

[CHART: Runtime comparison across Merge Sort, Quick Sort, Heap Sort, and Top-k — data in `experiments/results/exp5_sorting.csv` and `experiments/results/challenge3_live_topk.csv`]

8. **Interpretation:** All three sorts and both top-$k$ variants agree 100% under `championship_comparator` across every distribution and tie-breaker. At $n=10{,}000$, Quick Sort (`134.6 ms`) slightly edges Merge Sort (`137.6 ms`), while Heap Sort (`225.4 ms`) is slower in CPython due to Python-level comparator calls inside `_sift_down`. In Challenge 3, `top_k` achieves up to **12.32× speedup** at $n=20{,}000, k=5$ (`17.26 ms` vs. `212.64 ms`) because $\log_2 k \ll \log_2 n$.
9. **Limitations & Conclusion:** Note that in `exp5_sorting.py`, `perf_topk_*` benchmarks are run on the 1000-entry `big` array across both `n=1000` and `n=10000` rows, whereas `challenge3_live_topk.py` explicitly benchmarks `top_k` and `top_k_by_heapify` on full `n=1000..20000` arrays with per-run correctness assertions. Both confirm $\Theta(n \log k)$ dominance whenever $k \ll n$.

\newpage

## 9. Limitations, Advanced Challenges Completed, and Future Work

### 9.1 Advanced Challenges Completed (Section 8 Bonus)

All three Section 8 advanced challenges have been implemented and verified:
1. **Challenge 1 — Automatic Track Generation (`experiments/challenge1_track_generation.py`):**
   - Full pipeline: random vertex placement with spacing -> Prim MST backbone -> extra cycle & shortcut edges -> directed edge orientation preserving strong connectivity -> recursive backtracking placement of checkpoints/services/obstacles with pruning -> `validate_graph()`.
   - Part A deliberately strips shortcuts and disconnects checkpoint 5 from `circuit_1.json` and confirms `validate_graph()` rejects it with concrete errors (`graph disconnected`, `unreachable: 4 -> cp5`, `no fuel-plan route`, `need >=2 shortcuts, found 0`), saved to `experiments/results/challenge1/invalid_candidate.json`.
   - Part B generates **60/60 (100% yield)** valid circuits across seeds `100..159` (`experiments/results/challenge1/challenge1_report.txt`).
2. **Challenge 2 — Multi-Objective Route Planning (`experiments/challenge2_multi_objective.py`):**
   - Part A searches all pairs on Circuit 1 across `balanced`, `speed`, `economy`, and `safety`, finding **4 divergent vertex pairs** (`0->5`, `0->6`, `0->11`, `1->5`) where presets choose distinct paths (`experiments/results/challenge2_presets.csv`).
   - Part B sweeps `w_t`, `w_f`, and `w_r` from `0.05` to `0.90` on a competing 2-route synthetic graph and records three clean route-switching thresholds.
   - Part C documents three fundamental limitations of linear scalarization: **incommensurability** of physical units, **loss of the Pareto frontier**, and **encoded prior knowledge** in fixed preset vectors.
3. **Challenge 3 — Efficient Live Championship Analytics (`experiments/challenge3_live_topk.py`):**
   - Benchmarks size-$k$ heap (`top_k`), `top_k_by_heapify`, and full sort (`standings_sorted[:k]`) for $n \in \{1000, 5000, 20000\}$ and $k \in \{5, 10, 50\}$, reporting **1.87×–12.32×** speedups with **9/9** `correctness=True` assertions (`All correctness checks PASSED` in `experiments/results/challenge3/challenge3_report.txt`).

[SCREENSHOT: Algorithm Lab showing Top-k side-by-side horizontal heap arrays and fixed bottom diagnostic panel — capture from `python run.py` -> Algorithm Lab -> Top-k]

### 9.2 Known Limitations

- **A* Euclidean Admissibility Precondition:** A* requires `edge.distance >= euclidean(u, v)` on every edge; synthetic graph generators must enforce this invariant (fixed in `experiments/common.py:make_graph`).
- **Pseudo-Polynomial DP Scaling:** `knapsack_dp` ($O(m B)$) and `refuel_dp` ($O(m \cdot C \cdot \text{max\_buy})$) scale linearly with integer budget/capacity bounds and would require coarser discretization if budgets exceeded $10^4$.
- **Procedural Rendering:** All visuals use `pygame.draw` primitives rather than external sprite sheets (per spec emphasis on algorithms over graphics).
- **Deterministic Non-ML Opponents:** AI opponents follow fixed heuristic strategies (`fixed_main`, `shortcut_prefer`, `shortest_distance`) without adaptive learning, as required by the specification.
- **Timing Floor & Uninstrumented Sift Ops:** Sub-millisecond Python `perf_counter()` measurements reflect OS scheduling variance, and `EventHeap` wraps `heapq` without exposing internal sift comparison counts.
- [PLACEHOLDER: Add any additional observations discovered during final manual GUI playtest]

### 9.3 Future Improvements

- Multi-constraint resource planning separating fuel, time, and nitro into a 2D/3D constrained knapsack formulation instead of a scalarized detour budget.
- Interactive weight sliders in `TrackExplorer` allowing players to explore the Pareto frontier dynamically beyond the 4 presets.
- Championship save/load persistence and replay export for post-race analysis.

\newpage

## 10. Conclusion, References, and Acknowledgements

### 10.1 Conclusion

The **Smart Racing Championship** project successfully models a dynamic racing championship as a living weighted graph and integrates **all 12 mandatory algorithm families** (14 modules) into cohesive gameplay, interactive visualization, and empirical evaluation. Every algorithmic decision—from BFS/DFS circuit inspection, Dijkstra/A* multi-leg checkpoint routing, and Knapsack/Refuel DP resource planning in `TrackExplorer`, to `EventHeap` hazard scheduling and deterministic AI strategies in `RaceEngine`, to Merge/Quick/Heap Sort and `top_k` live podium ranking in `Dashboard`—executes against a single shared codebase (`src/algorithms/*.py`).

All critical specification requirements have been verified rigorously: `championship_comparator` ranks by `total_points` first followed by the exact Section 4.6 tie-breakers; A* maintains admissibility and matches Dijkstra across all 9 Experiment 2 cases; `EventHeap` and `EventScheduler` handle simultaneous events, insertion-sequence ties, lazy cancellation, and independent overlapping hazard expiration; and **137/137 automated tests** along with all **3 playable circuits**, **5 experimental studies**, and **3 advanced bonus challenges** pass cleanly.

### 10.2 References

- [1] Course Specification: *Smart Racing Championship — The Algorithmic Racing Challenge*, Design and Analysis of Algorithms, 2026.
- [2] T. H. Cormen, C. E. Leiserson, R. L. Rivest, and C. Stein, *Introduction to Algorithms*, 3rd ed., MIT Press, 2009.
- [3] Pygame Documentation: https://www.pygame.org/docs/
- [4] Python 3.10.11 Official Documentation (`heapq`, `collections.deque`, `functools.cmp_to_key`): https://docs.python.org/3.10/
- [5] [PLACEHOLDER: Acknowledge any optional external asset packs if added before submission, e.g., Kenney Racing Pack CC0]

### 10.3 Acknowledgements

[PLACEHOLDER: Acknowledge course instructor, teaching assistants, and permitted third-party libraries (Pygame under LGPL, pytest for unit testing).]
