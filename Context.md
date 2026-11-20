# Complete Project Requirements — What's Implemented vs. What's Left

**No code changes below.** Just an honest inventory.

---

## Quick Answer to Your UI Question

Yes — the Track Explorer is deliberately a **graph visualizer**, not a racing screen. That's exactly what the spec demands: "Display graph, reachable checkpoints, alternative paths, route costs and route comparison." The racing screen (with cars moving, fuel, nitro, etc.) is a **separate screen** and is **not built yet**. You're at roughly **25–30%** of the project.

---

## 1. Project Requirements from the PDF (Full Inventory)

### 1.1 Quantitative Minimums (Section 1 table)

| Dimension | Requirement | Status |
|---|---|---|
| Playable circuits | 3 | **1 of 3** (only circuit_1.json) |
| Mandatory checkpoints per circuit | 10 | ✅ circuit 1 has 10 |
| Shortcuts per circuit | 2 | ✅ circuit 1 has 2 |
| Racers | 1 human + ≥3 AI | ❌ Not implemented |
| GUI screens | 5 | **2 of 5** (Main Menu ✅, Track Explorer ✅; Racing, Algorithm Lab, Dashboard = placeholders) |
| Mandatory algorithm families | 12 | **4 of 12** implemented, but only **2 actually wired into gameplay** |
| Experimental studies | 5 | **0 of 5** |
| Advanced challenges | 3 | **0 of 3** |
| Deliverables | Game, source, viz, report, experiments, demo, viva | **None finalized** |

---

### 1.2 The 12 Mandatory Algorithms (Section 6) — Detailed Status

| # | Algorithm | Implemented? | Wired into gameplay? | Notes |
|---|---|---|---|---|
| 1 | **BFS** | ✅ code done | ⚠️ only in Track Explorer | Used for reachability display, not in race logic |
| 2 | **DFS** | ✅ code done | ⚠️ only in Track Explorer | Cycle detection + dead-end listing only |
| 3 | **Dijkstra** | ✅ code done | ⚠️ only in Track Explorer | Not yet used by AI opponents or player routing |
| 4 | **A*** | ✅ code done | ⚠️ only in Track Explorer | Admissible heuristic proven, not yet used in racing |
| 5 | **Dynamic Programming** (Knapsack + Refuelling) | ❌ empty files | ❌ | `knapsack_dp.py`, `refuel_dp.py` are empty |
| 6 | **Greedy** (pickup selection) | ❌ empty file | ❌ | `knapsack_greedy.py` empty |
| 7 | **Backtracking** (track generation) | ❌ empty file | ❌ | `backtracking_gen.py` empty |
| 8 | **Prim or Kruskal** (MST) | ❌ empty file | ❌ | `mst.py` empty |
| 9 | **Heap / Priority Queue** (event scheduling + top-k) | ❌ empty files | ❌ | `event_heap.py`, `topk.py` empty |
| 10 | **Merge Sort** | ❌ empty file | ❌ | `merge_sort.py` empty |
| 11 | **Quick Sort** | ❌ empty file | ❌ | `quick_sort.py` empty |
| 12 | **Heap Sort** | ❌ empty file | ❌ | `heap_sort.py` empty |

**Score: 4/12 implemented, but 0/12 fully integrated into racing gameplay.** The spec explicitly says: *"every mandatory algorithm must have a functional role in the actual game. The Algorithm Lab must call the same algorithm implementation used by gameplay; a detached duplicate demonstration does not satisfy integration."* So Dijkstra/A* being only in Track Explorer is **not yet enough** — they must drive the AI cars and the player route.

---

### 1.3 The 5 GUI Screens (Section 2.1) — Detailed Status

| # | Screen | Required Functionality | Status |
|---|---|---|---|
| 1 | **Main Menu** | Start Championship / Quick Race / Algorithm Lab; instructions/settings | ✅ Done (basic) |
| 2 | **Track Explorer / Route Planner** | Graph, reachable checkpoints, alternative paths, route costs, route comparison; BFS, DFS, Dijkstra, A* | ✅ Done (basic) — but "alternative paths" and "route comparison side-by-side" are minimal; no preset-comparison table yet |
| 3 | **Racing Screen** | Cars, roads, checkpoints, fuel, nitro, race time, dynamic events | ❌ Placeholder only |
| 4 | **Algorithm Lab / Visualization** | Step through algorithms on current track, counters, **same code as gameplay** | ❌ Placeholder only |
| 5 | **Championship Dashboard** | Race results, standings, statistics, top-k view; Merge/Quick/Heap Sort, priority queue | ❌ Placeholder only |

**Score: 2/5 screens functional.**

---

### 1.4 Game Rules and Mechanics (Section 4) — Status

| Feature | Requirement | Status |
|---|---|---|
| 3 circuits | Different topologies | ❌ 1 of 3 |
| 10 checkpoints per circuit | Ordered | ✅ circuit 1 |
| Intersections, alternative paths, ≥1 cycle, ≥1 dead end per circuit | | ✅ circuit 1 |
| ≥2 shortcuts per circuit | | ✅ circuit 1 |
| Several difficulty levels | 1–5 | ✅ circuit 1 |
| Fuel stations + nitro pickups | Service vertices | ✅ circuit 1 (vertices 14–17) |
| Obstacles + road closures | Dynamic | ⚠️ data exists in JSON, **not processed at runtime** |
| Multiple laps, mandatory checkpoint progression | | ❌ no race engine |
| Fuel consumption rules (100 max, difficulty multiplier, 40/stop, fixed stop time) | | ⚠️ constants defined, not enforced |
| Nitro rules (3 max, 1.5× speed 4s, 2× fuel while active) | | ⚠️ constants defined, not enforced |
| Deterministic AI opponents (3 strategies: fixed main, shortcut-prefer, shortest-distance) | | ❌ not implemented |
| Event priority queue (min-heap by triggerTime, priority, insertionSequence) | | ❌ not implemented |
| Lazy deletion for event cancellation | | ❌ not implemented |
| Overlapping temporary effects (independent storage, own expiry) | | ❌ not implemented |
| Championship scoring (25/18/15/12/10/8/6/4/2/1) | | ⚠️ constants defined, not applied |
| Tie-breaking: wins → sum of positions → best fastest lap → racer ID | | ❌ not implemented |
| Finish order by time, ties by racer ID | | ❌ no race engine |
| Time limit handling with documented ranking of unfinished racers | | ❌ not decided |
| DNF handling (fuel starvation, unreachable) | | ❌ not implemented |
| Documented recovery policy (waiting/rerouting/DNF) | | ❌ not documented |

---

### 1.5 Data Model (Section 3) — Status

| Component | Requirement | Status |
|---|---|---|
| Vertex (id, x, y, type, checkpoint_order, active) | | ✅ done |
| Edge (id, from, to, distance, baseTime, fuelCost, difficulty, status, isShortcut, directed) | | ✅ done |
| Adjacency list (O(V+E) memory) | | ✅ done |
| Dynamic updates without rebuild (block/unblock edge, activate/deactivate vertex) | | ✅ supported in Graph |
| Racer record | | ✅ defined |
| RaceResult record | | ✅ defined |
| ChampionshipEntry record | | ✅ defined |
| Event record | | ✅ defined |
| Route cost formula: `cost(e) = w_d·D + w_t·T + w_f·F + w_r·R + w_o·O` with normalized terms | | ✅ done |
| 4 presets (Balanced, Speed, Economy, Safety) | | ✅ done |
| **Demonstrate at least one circuit where different presets select different routes** | | ❌ not demonstrated / not documented |
| Same cost displayed to player = optimized by algorithm | | ✅ (Track Explorer uses the same `edge_cost`) |

---

### 1.6 The Five Acts (Section 5) — Status

| Act | Requirement | Status |
|---|---|---|
| **Act 1** — BFS/DFS: reachability, min-edge path, cycles, components, dead ends, unreachable-safe | | ✅ algorithms done; testing minimal |
| **Act 2** — Dijkstra/A*: optimal path, admissible heuristic, checkpoint-aware routing (leg-by-leg), recalculation on block | | ⚠️ algorithms done; **checkpoint-aware multi-leg not called from anywhere**; no dynamic recalculation wired |
| **Act 2** — A* must return same cost as Dijkstra; counters for Experiment 2 | | ⚠️ code supports counters; **no test verifying equal cost yet** |
| **Act 3** — DP: 0/1 Knapsack with reconstruction, O(mB) time | | ❌ empty file |
| **Act 3** — DP: Refuelling DP `dp[j][f]`, O(mC²) | | ❌ empty file |
| **Act 3** — Greedy: ratio sort, zero-cost handling, deterministic ties, compared to DP | | ❌ empty file |
| **Act 3** — Demonstrate DP matches exhaustive search on small cases | | ❌ not done |
| **Act 3** — Provide ≥2 team-created greedy-suboptimal examples | | ❌ not done |
| **Act 3** — Recommendations feasible in gameplay | | ❌ no gameplay yet |
| **Act 4** — Backtracking: constraint-based placement, pruning rules, documented | | ❌ empty file |
| **Act 4** — Prim OR Kruskal: undirected MST backbone | | ❌ empty file |
| **Act 4** — Min-heap priority queue for events | | ❌ empty file |
| **Act 4** — Generation pipeline: place vertices, MST, add cycles/shortcuts, backtracking placement, validate, retry | | ❌ not done |
| **Act 4** — Track validator (checkpoint reachability, lap feasibility, ≥2 alternative start-finish routes, feasible fuel plan, directed reachability if one-ways) | | ❌ `validators.py` empty |
| **Act 5** — Merge Sort (primary ranking) | | ❌ empty file |
| **Act 5** — Quick Sort (alternative) | | ❌ empty file |
| **Act 5** — Heap Sort (third) | | ❌ empty file |
| **Act 5** — Top-k retrieval (size-k heap or heapify + k extracts) | | ❌ empty file |
| **Act 5** — Same total comparator used by all 3 sorts + top-k | | ❌ comparator not written yet |
| **Act 5** — Complete rankings must match exactly across all methods | | ❌ no tests |

---

### 1.7 The 5 Required Experimental Studies (Section 7) — Status

| # | Experiment | Required Measurements | Status |
|---|---|---|---|
| 1 | **BFS vs DFS** | Runtime, visited vertices, examined edges across sparse/dense graphs; verify BFS min-edge, DFS cycle/component correctness | ❌ no data, no script, no raw output |
| 2 | **Dijkstra vs A*** | Expanded vertices, relaxed edges, heap ops, final path cost, runtime; do **not** require A* to always expand fewer | ❌ no data, no script |
| 3 | **DP vs Greedy** | Optimality gap, runtime; DP verified against exhaustive search on small cases; ≥2 team-made greedy-suboptimal examples | ❌ no data, no script |
| 4 | **Event heap / MST / Backtracking** | Determinism with simultaneous + cancelled events; road closure triggers recalc without restart; pruning explanation and worst-case analysis | ❌ no data, no script |
| 5 | **Merge vs Quick vs Heap Sort + Top-k** | Runtime on random/sorted/reverse/duplicate/single inputs; all 3 agree; top-k equals first k of full sort; include a racer-ID tie-breaker case | ❌ no data, no script |

**Also required by Section 7 (none of this is done):**
- ≥5 repeated runs after warm-up per input
- Mean, median, stddev reporting
- Same machine / build mode / compiler settings / input instances
- Exclude rendering, file I/O, artificial delays from timing
- Report whether measurements include data-structure initialization
- Publish raw measurements for reproducibility

**Score: 0/5 experiments.**

---

### 1.8 Advanced Challenges (Section 8) — Status

The PDF section 8 is **cut off at page 12** in the copy you uploaded. You need to open the original PDF and read **Section 8** to know the 3 advanced challenges. They're listed in the project instructions as "3 (extension/bonus)". **I cannot give you the exact content without seeing Section 8.** Please open the PDF pages 13+ and paste Section 8, or check the Google Classroom post.

**Status: unknown / not started.**

---

### 1.9 Deliverables (Section 1 instructions) — Status

| Deliverable | Status |
|---|---|
| Functional executable application | ❌ only 2 screens work, no race |
| Source code | ✅ skeleton present |
| Required assets | ⚠️ Kenney kit downloaded but unused; all drawing is procedural shapes |
| Setup/run instructions (README) | ❌ `README.md` is empty |
| Technical report | ❌ `report/` folder empty |
| Experimental results (raw data + plots) | ❌ empty |
| Algorithm visualization (same code as gameplay) | ❌ Algorithm Lab is a placeholder |
| Demo + viva attendance | ❌ TBD |
| **ZIP naming: `24I-XXXX_24I-YYYY_24I-ZZZZ_Section.zip`** | ❌ not prepared |
| No code copied from other groups | ✅ (all original so far) |
| Third-party libraries acknowledged | ⚠️ pygame only; acknowledge in report |

---

### 1.10 Testing Requirements (embedded throughout spec) — Status

| Test | Where required | Status |
|---|---|---|
| BFS returns minimum edge count | Act 1 | ❌ |
| DFS detects cycle and dead end | Act 1 | ❌ |
| Unreachable destinations don't crash or loop | Act 1 | ❌ |
| Dijkstra optimal for all tested non-negative graphs | Act 2 | ❌ |
| A* returns same optimal cost as Dijkstra | Act 2 | ❌ |
| Blocked edges excluded, recalculation uses updated graph | Act 2 | ❌ |
| Source = target, unreachable, blocked, equal-cost, zero-weight, long routes, immediate recalculation | Act 2 | ❌ |
| DP matches exhaustive search on small cases | Act 3 | ❌ |
| ≥2 team-created greedy-suboptimal examples | Act 3 | ❌ |
| Generated tracks pass validator; invalid rejected | Act 4 | ❌ |
| Events processed deterministically (simultaneous, cancelled) | Act 4 | ❌ |
| Road closure triggers recalculation without restart | Act 4 | ❌ |
| All 3 sorting methods agree | Act 5 | ❌ |
| Top-k equals first k of full sort | Act 5 | ❌ |
| Case requiring final racer-ID tie-breaker | Act 5 | ❌ |
| Random/sorted/reverse/duplicate-heavy/single-element inputs | Act 5 | ❌ |
| Zero-cost items, zero-cost zero-benefit items in Greedy | Act 3 | ❌ |

**Score: 0 explicit tests written** (the app runs, but no `tests/test_*.py` has actual assertions).

---

## 2. Summary Scoreboard

| Category | Required | Done | % |
|---|---|---|---|
| Playable circuits | 3 | 1 | 33% |
| GUI screens functional | 5 | 2 | 40% |
| Algorithms implemented | 12 | 4 | 33% |
| Algorithms integrated into **gameplay** (not just Track Explorer) | 12 | 0 | 0% |
| Game mechanics (fuel, nitro, laps, AI, events, scoring) | all | almost none | ~10% |
| Experimental studies | 5 | 0 | 0% |
| Advanced challenges | 3 | 0 | 0% |
| Tests | ~20 mandatory | 0 | 0% |
| Deliverables (report, README, ZIP, data) | all | README + report empty | 0% |

**Overall: roughly 25–30% complete.** The foundation (graph, cost model, 4 algorithms, 2 screens) is solid and correct — but the hard parts (race engine, DP, MST, backtracking, 3 sorts, event heap, AI, experiments, report) are all still empty files.

---

## 3. What's Left — In Build Order

Here is the full remaining work, in the order you should tackle it. I'll list every file that must be filled.

### Phase A — Racing Engine Core (needed before anything else works end-to-end)

| Order | File | What goes in it |
|---|---|---|
| 1 | `src/algorithms/event_heap.py` | Min-heap keyed by `(trigger_time, priority, insertion_sequence)`; lazy deletion; counters |
| 2 | `src/game/event_scheduler.py` | Push due events, apply effects to edges/vertices, schedule expiry, recompute effective state from active effects list |
| 3 | `src/game/ai_opponents.py` | 3 deterministic strategies (fixed main, shortcut-prefer, shortest-distance) + refuel policy + blocked-road recovery |
| 4 | `src/game/race_engine.py` | Tick-based loop: move racers along edges, consume fuel/nitro, enforce checkpoint order, lap counting, finish/DNF, time limit, event processing |
| 5 | `src/ui/racing_screen.py` | Render cars, edges, checkpoints, HUD; keyboard controls for human; feed human input to engine |
| 6 | `assets/tracks/circuit_1.json` update | Ensure events are actually processable by the scheduler (some fields may need tweaking) |

### Phase B — Resource Planning (DP + Greedy)

| Order | File | What goes in it |
|---|---|---|
| 7 | `src/algorithms/knapsack_dp.py` | 0/1 Knapsack DP table + reconstruction, O(mB) |
| 8 | `src/algorithms/knapsack_greedy.py` | Ratio sort, zero-cost handling, deterministic tie-break |
| 9 | `src/algorithms/refuel_dp.py` | `dp[j][f]` state, transitions, reconstruction, O(mC²) |
| 10 | Wire into racing screen | Show recommended pickups / refuel stops; highlight on graph |

### Phase C — Track Generation (Backtracking + MST + Validator)

| Order | File | What goes in it |
|---|---|---|
| 11 | `src/algorithms/mst.py` | Prim or Kruskal (pick one) on undirected candidate graph |
| 12 | `src/algorithms/backtracking_gen.py` | Place checkpoints/services/obstacles with pruning; document pruning rules |
| 13 | `src/utils/validators.py` | Verify: connected, ordered checkpoint reachability, lap/return feasibility, ≥2 alternative start→finish routes, feasible fuel plan, directed reachability if one-ways |
| 14 | `assets/tracks/circuit_2.json` + `circuit_3.json` | Either hand-craft (faster) or generate and validate with the pipeline above |
| 15 | UI hook (optional) | Button in Main Menu: "Generate Circuit" → runs pipeline + validator |

### Phase D — Championship Ranking (3 Sorts + Top-k)

| Order | File | What goes in it |
|---|---|---|
| 16 | `src/game/scoring.py` | Award points from `POINTS_TABLE`, build `ChampionshipEntry` list, **define the single total comparator** used everywhere |
| 17 | `src/algorithms/merge_sort.py` | Stable merge sort using the comparator |
| 18 | `src/algorithms/quick_sort.py` | 3-way partition quick sort using the comparator |
| 19 | `src/algorithms/heap_sort.py` | In-place heap sort using the comparator |
| 20 | `src/algorithms/topk.py` | Size-k min-heap, O(n log k); must produce identical top-k as full sort |
| 21 | `src/ui/dashboard.py` | Show standings + top-k view + toggle sort method; verify all 3 give same result on screen |

### Phase E — Algorithm Lab (Section 2.1 screen 4)

| Order | File | What goes in it |
|---|---|---|
| 22 | `src/ui/algorithm_lab.py` | Dropdown to pick algorithm (BFS/DFS/Dijkstra/A*/DP/Greedy/Sort/Top-k); step-through with prev/next/play; show counters from the **same functions used in gameplay**; no duplication |

### Phase F — Experiments + Tests + Report + Deliverables

| Order | File | What goes in it |
|---|---|---|
| 23 | `experiments/exp1_bfs_dfs.py` | Generate sparse/dense random graphs, time BFS/DFS, save CSV to `experiments/results/exp1.csv` |
| 24 | `experiments/exp2_dijkstra_astar.py` | Same graph, record expanded/relaxed/heap_ops/cost/time; verify A* cost == Dijkstra cost; CSV |
| 25 | `experiments/exp3_dp_greedy.py` | Exhaustive vs DP vs Greedy on small knapsack cases; ≥2 greedy-suboptimal examples; CSV |
| 26 | `experiments/exp4_events_mst.py` | Determinism test (same seed → same event order), MST correctness, backtracking exploration counts; CSV |
| 27 | `experiments/exp5_sorting.py` | Random/sorted/reverse/duplicate/single inputs; 3 sorts agree; top-k vs full sort; CSV |
| 28 | `tests/test_graph.py` | Vertex/Edge creation, block/unblock, neighbours respect status |
| 29 | `tests/test_bfs_dfs.py` | BFS min-edge on known graphs, DFS cycle/dead-end, disconnected, single-vertex, unreachable-safe |
| 30 | `tests/test_dijkstra_astar.py` | Optimal cost parity, source==target, unreachable, blocked, zero-weight, equal-cost ties, long routes |
| 31 | `tests/test_dp_greedy.py` | DP matches exhaustive, greedy suboptimal examples (≥2), zero-cost handling |
| 32 | `tests/test_sorting.py` | 3 sorts agree, top-k == first k, all input patterns, racer-ID tie-breaker case |
| 33 | `README.md` | Setup, run instructions, controls, screens, algorithm → code mapping table |
| 34 | `report/technical_report.pdf` | Data model, complexity table, normalization rationale, all 5 experiments with plots + raw data references, pruning rules, event determinism argument, comparator spec, DNF/recovery policy, statement about A* admissibility/consistency, preset-route-difference demonstration |
| 35 | `experiments/results/*.csv` + plots | Raw measurements |
| 36 | ZIP package | Rename to `24I-XXXX_24I-YYYY_24I-ZZZZ_Section.zip`; include source, assets, report, experiments, README |

### Phase G — Advanced Challenges (Section 8)

You need to **read Section 8 of the original PDF** first. I don't have its content. Common types of "advanced challenges" in this kind of project are things like:
- Multi-constraint DP (fuel AND time as separate knapsack axes)
- Dynamic MST under edge weight changes
- Anytime / real-time route repair with bounded recomputation
- Multiple simultaneous active constraints in the event system
- Constraint-satisfaction track generation with backtracking and specific pruning

**Once you paste Section 8, I'll give you exact file lists for those 3 challenges.**

---

## 4. Time Estimate for Remaining Work (3-person team)

| Phase | Files | Realistic time |
|---|---|---|
| A — Racing engine + event heap + AI + racing screen | 6 | 2 weeks |
| B — DP + Greedy + refuelling | 4 | 1 week |
| C — MST + Backtracking + Validator + 2 circuits | 5 | 1.5 weeks |
| D — 3 Sorts + Top-k + scoring + dashboard | 6 | 1 week |
| E — Algorithm Lab | 1 | 1 week |
| F — Experiments + tests + report + README + ZIP | 14 | 2 weeks |
| G — Advanced challenges (3) | unknown | 1–2 weeks (depends on Section 8) |
| **Total** | **~37 remaining tasks** | **~9–11 weeks** |

If you're on a tight deadline, the **critical path is Phase A + D + F**. Phases B, C, E are still mandatory for full marks but can be done in parallel by different team members after Phase A works.

---

## 5. What to Do Next

**Reply with one of these:**

1. **"Section 8"** — paste the content of Section 8 from your PDF (pages 13+) so I can incorporate the advanced challenges into the plan.
2. **"Continue Phase A"** — I'll proceed with File 17 (`src/algorithms/event_heap.py`) and we build the racing engine.
3. **"Fix UI first"** — if you want a nicer Track Explorer before moving on, tell me what specifically (e.g. "make the graph draw inside a smaller area so the side panel doesn't cover it", "add a preset-comparison table").
## Section 8 
8. Three Advanced Challenges
These are extension/bonus tasks unless the instructor explicitly makes them compulsory.
Challenge 1 — Automatic track generation
Generate a new circuit using an MST backbone, extra edges and constraint-based placement. Show at
least one invalid candidate rejected by the validator and explain why.
Challenge 2 — Multi-objective route planning
Compare routes under balanced, speed, economy and safety presets. Explain the limitation of combining
objectives into one weighted scalar cost and show how changing weights changes the chosen route.
SMART RACING CHAMPIONSHIP | DESIGN AND ANALYSIS OF ALGORITHMS
Challenge 3 — Efficient live championship analytics
Implement live top-k retrieval using a heap, compare it with full sorting and display the top racers. Explain
the effect of k relative to n.