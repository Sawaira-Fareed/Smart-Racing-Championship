# Smart Racing Championship — Final Requirement Audit (`AUDIT.md`)

**Project:** Smart Racing Championship (Design & Analysis of Algorithms — Section `SE-C`)  
**Group Members:**
- **Sawaira Fareed** (`24I-3043`) — Core model, BFS/DFS/Dijkstra/A*, sorting, scoring, dashboard (34%)
- **Ermish Tabassum** (`24I-3180`) — Event heap, event scheduler, race engine, AI opponents, racing screen, algorithm lab (33%)
- **Hanzala Ahsan** (`24I-3150`) — DP (Knapsack + Refuel), Greedy, MST, backtracking generator, validators, circuits 1–3 (33%)

**Audit Date:** 2026-12-04  
**Test Suite Verification:** `pytest tests/ -v` -> **137 passed in 18 test files** (0 failures).

---

## Requirement Compliance Table (vs. `PDF Project.pdf`)

| # | Requirement (from PDF §X) | Where in repo | Status | Evidence / Defect |
|---|---|---|---|---|
| 1 | 3 playable circuits (PDF §1, §4.1) | `assets/tracks/circuit_{1,2,3}.json` | PASS | `tools/check_circuits.py`: `circuit_1` (V=19, E=29), `circuit_2` (V=19, E=28), `circuit_3` (V=21, E=30) |
| 2 | 10 checkpoints per circuit (PDF §1, §4.1) | `assets/tracks/circuit_{1,2,3}.json` | PASS | `tools/check_circuits.py` reports `checkpoints=10` for all 3 circuits |
| 3 | 2 shortcuts per circuit (PDF §1, §4.1) | `assets/tracks/circuit_{1,2,3}.json` | PASS | `tools/check_circuits.py` reports `shortcuts=2` for all 3 circuits |
| 4 | 1 human + 3 AI racers (PDF §1, §4.4) | `src/game/ai_opponents.py` | PASS | `create_human_racer(0)` ("You") + `create_ai_racers()` ("Apex", "Blaze", "Cinder") |
| 5 | 5 GUI screens (PDF §1, §2.1) | `src/ui/`, `run.py` | PASS | `MainMenu` (with Instructions modal), `TrackExplorer` (with Plan Resources modal), `RacingScreen`, `AlgorithmLab`, `Dashboard`, plus `CircuitSelect` selector; all reachable from `run.py` |
| 6 | 12 mandatory algorithms (PDF §1, §6) | `src/algorithms/` | PASS | 14 modules covering all 12 families: `bfs.py`, `dfs.py`, `dijkstra.py`, `astar.py`, `knapsack_dp.py`, `refuel_dp.py`, `knapsack_greedy.py`, `backtracking_gen.py`, `mst.py`, `event_heap.py`, `merge_sort.py`, `quick_sort.py`, `heap_sort.py`, `topk.py` |
| 7 | Algorithm Lab uses SAME function (PDF §1, §2.1) | `src/ui/algorithm_lab.py:26-41, 554` | PASS | `Select-String` confirms direct imports from `src.algorithms.*` (`bfs`, `dfs`, `dijkstra`, `astar`, `EventHeap`, `knapsack_dp`, `refuel_dp`, `knapsack_greedy`, `prim_mst`, `generate_track_with_report`, `merge_sort`, `quick_sort`, `heap_sort`, `top_k`, `top_k_by_heapify`); zero duplicate implementations |
| 8 | 5 experiments (PDF §7) | `experiments/exp1..5*.py` | PASS | All 5 scripts execute and write CSVs to `experiments/results/exp1_bfs_dfs.csv` .. `exp5_sorting.csv` (plus `exp4_heap_timing.csv`) |
| 9 | 3 advanced challenges (PDF §8) | `experiments/challenge1..3*.py` | PASS | All 3 scripts execute and write `experiments/results/challenge{1,2,3}/challenge*_report.txt` + `challenge2_presets.csv`, `challenge3_live_topk.csv` |
| 10 | Dijkstra optimality, A* admissibility (PDF §5.2) | `src/algorithms/{dijkstra,astar}.py`, `src/game/route_cost.py:117-132` | PASS | Admissibility & consistency proven in docstrings (`h(u) = (w_d / REF_DISTANCE) * euclidean(u, goal)`); `exp2_dijkstra_astar.csv` shows 9/9 `cost_match=True` |
| 11 | Checkpoint-order routing (PDF §4.2, §5.2) | `src/game/race_engine.py:568-572`, `src/algorithms/dijkstra.py:129-165` | PASS | `_waypoints_for` returns remaining checkpoints in order + finish; `dijkstra_multi_leg` plans leg-by-leg; verified in `test_dijkstra_astar.py` & `test_race_engine.py` |
| 12 | Blocked edges excluded from route (PDF §3.1, §4.2) | `src/core/graph.py:105-111` | PASS | `Graph.neighbors()` filters via `edge.is_passable()` (`status != EdgeStatus.BLOCKED`); verified in `test_graph.py`, `test_dijkstra_astar.py`, `test_race_engine.py` |
| 13 | Overlapping temporary effects (PDF §4.5) | `src/game/event_scheduler.py:352-376` | PASS | `_recompute_edge()` tracks `active_effects` independently, takes `max(difficulty_delta)` clamped `[1,5]` and `min(speed_multiplier)`; verified in `test_event_scheduler.py` & `exp4` |
| 14 | Lazy deletion of cancelled events (PDF §4.5) | `src/algorithms/event_heap.py:54-83` | PASS | `cancel()` sets `ev.cancelled = True` in O(1); `pop()` / `_peek_entry()` discard cancelled entries; verified in `test_event_heap.py` & `exp4` (`lazy_cancel_1000_events`) |
| 15 | Score points table §4.6 (PDF §4.6) | `src/utils/constants.py:58-61`, `src/game/scoring.py:60-61` | PASS | `POINTS_TABLE = {1: 25, 2: 18, 3: 15, 4: 12, 5: 10, 6: 8, 7: 6, 8: 4, 9: 2, 10: 1}` |
| 16 | Tie-break: `total_points` -> wins -> sum pos -> best lap -> racer id (PDF §4.6) | `src/game/scoring.py:31-54` | PASS | `championship_comparator` enforces exact order; verified by `test_sorting.py`. *Minor UI label note:* `src/ui/dashboard.py:255` footer text omits "Points ↓ ->" in the caption, though sorting uses `championship_comparator` correctly |
| 17 | All 3 sorts agree (PDF §5.5) | `src/ui/dashboard.py:39-43`, `tests/test_sorting.py` | PASS | `merge_sort`, `quick_sort`, `heap_sort` agree across all shapes (`exp5_sorting.csv` 26/26 `matches_ref=True`; 137/137 tests pass) |
| 18 | Top-k = prefix of full sort (PDF §5.5) | `src/algorithms/topk.py`, `tests/test_topk.py`, `tests/test_sorting.py` | PASS | Both `top_k` and `top_k_by_heapify` match full sort prefix (`challenge3_live_topk.csv` 9/9 `correctness=True`) |
| 19 | Cost normalization documented (PDF §3.3) | `src/utils/constants.py:67-69`, `src/game/route_cost.py:26-46` | PASS | `REF_DISTANCE=200.0`, `REF_TIME=5.0`, `REF_FUEL=15.0`; normalized in `[0,1]` before weighted sum |
| 20 | Presets non-negative, sum to 1.0 (PDF §3.3) | `src/utils/constants.py:72-77` | PASS | `balanced`, `speed`, `economy`, `safety` verified all weights `>= 0` and sum to `1.0` |
| 21 | Fuel/nitro constants frozen (PDF §4.3) | `src/utils/constants.py:43-53` | PASS | `MAX_FUEL=100.0`, `MAX_NITRO=3`, `FUEL_STATION_MAX_PURCHASE=40.0`, `FUEL_STATION_STOP_TIME=2.0`, `NITRO_SPEED_MULTIPLIER=1.5`, `NITRO_FUEL_PENALTY=2.0`, `NITRO_DURATION=4.0` |
| 22 | Deterministic AI (no randomness) (PDF §4.4) | `src/game/ai_opponents.py` | PASS | `Select-String -Pattern "random"` = 0 hits; verified deterministic in `test_ai_opponents.py` |
| 23 | Track validator enforces rules (PDF §5.4) | `src/utils/validators.py` | PASS | Enforces connectivity, ordered checkpoint reachability, directed reachability, >=2 alt routes, fuel plan, dead end, cycle, >=2 shortcuts; 5 tests in `test_validators.py` |
| 24 | Test suite (137 tests across 18 files) (PDF §9.1) | `tests/test_*.py` | PASS | `pytest tests/ -v` passes 137/137 tests across 18 test files |
| 25 | No external sprite/asset packs used (PDF §1, §9.2) | `src/utils/drawing.py` | PASS | `ASSETS.md` removed (commit `f450780`); procedural `pygame.draw` primitives used exclusively; documentation cleaned |
| 26 | No external assets required (PDF §1) | `README.md`, `EXECUTION.md`, `src/utils/drawing.py` | PASS | Runs cleanly with zero external sprite/audio files (`python run.py`) |

---

## Minor Observations Documented for Transparency
1. **Dashboard Footer Text (`src/ui/dashboard.py:255`):** Displays `"Comparator (Section 4.6): Wins ↓ → Sum Finish Pos ↑ → Best Fastest Lap ↑ → Racer ID ↑"` without listing `"Points ↓"` at the start of the text label, even though the underlying `championship_comparator` in `src/game/scoring.py:35-36` strictly ranks by `total_points` descending first.
2. **Dead-End Definition (`src/algorithms/dfs.py:104-162`):** `find_dead_ends()` flags trapped directed sinks and degree-1 cul-de-sac leaves (which require reversing along the single incident road).
3. **`exp5_sorting.py` `perf_topk_*` Input Array (`experiments/exp5_sorting.py:98-109`):** `perf_topk_k10_n10000` and `perf_topk_k100_n10000` invoke `top_k(big, k)` where `big` has 1,000 items, whereas `experiments/challenge3_live_topk.py` explicitly benchmarks `top_k` and `top_k_by_heapify` across full arrays of size `n = 1000, 5000, 20000`.
