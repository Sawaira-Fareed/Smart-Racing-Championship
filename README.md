
# Smart Racing Championship

A 2D top-down racing game built in Python + Pygame that demonstrates 12 mandatory algorithms from the Design & Analysis of Algorithms course. Every algorithm is wired into real gameplay, not demonstrated separately.

Course: Design and Analysis of Algorithms
Deadline: 05 December 2026, 11:59 PM
Group size: 3 members
Repo: https://github.com/Sawaira-Fareed/Smart-Racing-Championship

---

## The Story

A racing championship where the track is a living graph.

- Cars are vertices.
- Roads are edges.
- Some roads are short but dangerous; some are long but safe; some are shortcuts that open and close mid-race.
- Checkpoints must be visited in order.
- Fuel is finite. Nitro is precious.
- A road that was open at the start of the lap can close by the time you arrive at it.

Three AI opponents race with the same rules and same data, but each one follows a fixed, deterministic strategy:

| Opponent | Strategy |
|----------|----------|
| Apex | Follows the fixed main route |
| Blaze | Prefers shortcuts whenever open |
| Cinder | Picks the shortest-distance route |

The full experience:

Main Menu -> Championship / Quick Race -> Track Select -> Racing -> (repeat for 3 circuits) -> Championship Dashboard -> Champion

---

## What's Included

| Item | Count | Status |
|------|-------|--------|
| Playable circuits | 3 | yes |
| Mandatory checkpoints per circuit | 10 | yes |
| Shortcuts per circuit | 2 | yes |
| Racers (human + AI) | 1 + 3 | yes |
| GUI screens | 5 | yes |
| Mandatory algorithms | 12 | yes |
| Experimental studies | 5 | yes |
| Advanced challenges | 3 | yes |
| Unit tests | 137 (18 files) | yes (all passing) |

---

## The 12 Mandatory Algorithms

| # | Algorithm | Where Used | File |
|---|-----------|-----------|------|
| 1 | BFS | Reachability, min-edge path | src/algorithms/bfs.py |
| 2 | DFS | Traversal, cycles, components, dead ends | src/algorithms/dfs.py |
| 3 | Dijkstra | Optimal route by weighted cost | src/algorithms/dijkstra.py |
| 4 | A* | Heuristic-guided optimal route | src/algorithms/astar.py |
| 5 | DP (0/1 Knapsack + Refuel) | Pickup selection, fuel planning | src/algorithms/knapsack_dp.py, refuel_dp.py |
| 6 | Greedy | Pickup heuristic (compared vs DP) | src/algorithms/knapsack_greedy.py |
| 7 | Backtracking | Track generation | src/algorithms/backtracking_gen.py |
| 8 | Prim MST | Track generation backbone | src/algorithms/mst.py |
| 9 | Heap / Priority Queue | Event scheduling, top-k | src/algorithms/event_heap.py, topk.py |
| 10 | Merge Sort | Primary championship ranking | src/algorithms/merge_sort.py |
| 11 | Quick Sort | Alternative ranking | src/algorithms/quick_sort.py |
| 12 | Heap Sort | Third ranking | src/algorithms/heap_sort.py |

Integration guarantee: every algorithm is called from gameplay (Route Planner, Racing Engine, Dashboard) AND from the Algorithm Lab, using the same function with trace=True vs trace=False. No duplication.

---

## Setup

Requirements:
- Python 3.10+ (tested on 3.13.15)
- Pygame 2.5+ (tested on 2.6.1)

Install:

pip install -r requirements.txt

If requirements.txt is empty or missing pygame:

pip install pygame

Run (from the project root):

python run.py

No asset files required. Graphics are drawn procedurally with pygame.draw.

---

## Controls

Main Menu
  Mouse      Select mode
  ESC        Quit

Track Select
  UP / DOWN  Choose circuit
  ENTER      Start
  ESC        Back to Main Menu

Track Explorer
  Click vertex        Set start
  Shift + Click       Set target
  TAB                 Cycle preset (Balanced / Speed / Economy / Safety)
  SPACE               Recompute all algorithms
  ESC                 Back to Main Menu

Racing
  SPACE       Fire nitro (human)
  R           Refuel / skip station pause
  S           Toggle shortcut route preference
  F           Detour to nearest active fuel station
  [ / ]       Decrease / increase sim speed (0.5x .. 8x)
  P           Pause
  ESC         Abandon, back to Main Menu

Algorithm Lab
  TAB         Next algorithm
  SPACE       Step forward
  BACKSPACE   Step back
  ESC         Back to Main Menu

Dashboard
  TAB         Cycle sort method (Merge / Quick / Heap)
  + / -       Adjust top-k
  ESC         Back to Main Menu

---

## Project Layout

smart-racing-championship/
  run.py                       Entry point
  requirements.txt
  README.md, Context.md, EXECUTION.md, AUDIT.md, TEAM.md
  assets/
    tracks/
      circuit_1.json           Hand-authored, 10 CPs, 2 shortcuts
      circuit_2.json           Hand-authored
      circuit_3.json           Hand-authored
  src/
    core/
      graph.py                 Vertex, Edge, Graph (adjacency list)
      racer.py                 Racer, RaceResult, ChampionshipEntry
      event.py                 Event, EventType, ActiveEffect
      track_loader.py          JSON -> Graph
    algorithms/
      bfs.py, dfs.py
      dijkstra.py, astar.py
      knapsack_dp.py, refuel_dp.py, knapsack_greedy.py
      mst.py, backtracking_gen.py
      event_heap.py, topk.py
      merge_sort.py, quick_sort.py, heap_sort.py
    game/
      route_cost.py            Weighted cost + normalization
      event_scheduler.py       Applies events to graph
      race_engine.py           Tick loop, fuel/nitro/lap/DNF
      ai_opponents.py          3 deterministic AI
      scoring.py               Points + shared comparator
    ui/
      main_menu.py
      track_explorer.py
      racing_screen.py
      algorithm_lab.py
      dashboard.py
    utils/
      constants.py             All game rules, frozen before testing
      drawing.py               Pygame primitives
      validators.py            Track validation
  experiments/
    common.py                  Timing / CSV / generators
    exp1_bfs_dfs.py
    exp2_dijkstra_astar.py
    exp3_dp_greedy.py
    exp4_events_mst.py
    exp5_sorting.py
    challenge1_track_generation.py
    challenge2_multi_objective.py
    challenge3_live_topk.py
    results/                   5 experiment CSVs + 3 challenge reports
  tests/
    test_*.py (18 test files, 137 total tests)
  tools/
    generate_circuits.py       Backtracking + MST generator (optional)
    check_circuits.py          Validates all circuit JSONs

---

## Running the Experiments

Each script writes a CSV to experiments/results/.

python experiments\exp1_bfs_dfs.py
python experiments\exp2_dijkstra_astar.py
python experiments\exp3_dp_greedy.py
python experiments\exp4_events_mst.py
python experiments\exp5_sorting.py

Methodology (matches spec Section 7):
- Warm-up runs before timing
- 5 timed runs per configuration
- Mean, median, stddev reported
- Runtime excludes rendering, I/O
- Correctness checked separately from timing

Known documented note: in exp4 and Challenge 1, the backtracking generator with pruning achieves 10/10 (exp4) and 60/60 (Challenge 1) valid circuits; hand-authored circuits 1-3 are shipped for deterministic championship gameplay.

---

## Running the Tests

python tests\test_graph.py
python tests\test_bfs_dfs.py
python tests\test_dijkstra_astar.py
python tests\test_dp_greedy.py
python tests\test_sorting.py

Or, if pytest is installed:

pytest tests\ -v

Expected: all 137 tests across 18 test files pass.

---

## Validating Circuits

python tools\check_circuits.py

Expected:

circuit_1.json: OK  V=19  E=29  checkpoints=10  shortcuts=2
circuit_2.json: OK  V=19  E=28  checkpoints=10  shortcuts=2
circuit_3.json: OK  V=21  E=30  checkpoints=10  shortcuts=2

Checks: connectivity, ordered checkpoint reachability, alternative
routes, at least one feasible fuel plan, at least one cycle, at least
one dead end, at least 2 shortcuts per circuit.

---

## Advanced Challenges (Section 8)

### Challenge 1 — Automatic track generation

Implemented in src/algorithms/backtracking_gen.py + mst.py + validators.py.
Pipeline: random vertex placement -> Prim MST backbone -> extra edges ->
backtracking placement of checkpoints/services/obstacles -> validation.
Rejected candidates are documented in experiments/results/challenge1/.

Generator pipeline produces 60/60 (100%) valid circuits on seeds 100-159
while rejecting deliberately corrupted candidates (e.g., stripped shortcuts
and disconnected checkpoints) with concrete reasons. Hand-authored circuits
1-3 are shipped for deterministic championship gameplay.

### Challenge 2 — Multi-objective route planning

Demonstrated in experiments/challenge2_multi_objective.py:
- Found 4 divergent vertex pairs on circuit 1 where presets select
  different routes (e.g. 0->6: Balanced/Economy/Safety pick
  0->10->9->13->7->6, Speed picks 0->1->2->12->17->6).
- Weight sweeps on a synthetic graph show three independent route
  switches: raising w_t switches to the fast-but-thirsty route,
  raising w_f switches to the efficient-but-slow route, raising w_r
  switches to the easy-but-long route.
- Report discusses three limitations of scalarization:
  incommensurability, loss of Pareto frontier, encoded prior knowledge.

### Challenge 3 — Efficient live championship analytics

Demonstrated in experiments/challenge3_live_topk.py:
- Size-k heap top-k is 7-11x faster than full sort + slice for k=5..50
  and n up to 20,000.
- top_k result equals first k entries of full sort under the same
  comparator for all tested (n, k) pairs.
- Report explains how k relative to n affects cost:
  k << n -> large speedup; k == n -> no speedup; intermediate k still
  wins because log k < log n.

---

## Frozen Constants

All game-rule constants live in src/utils/constants.py and were frozen
before experiments (per spec):

| Parameter | Value |
|-----------|-------|
| Max fuel | 100 |
| Max nitro | 3 charges |
| Fuel station max purchase | 40 per stop |
| Nitro effect | 1.5x speed for 4 s, 2x fuel |
| Reference distance | 200 |
| Reference time | 5.0 s |
| Reference fuel | 15 units |
| Laps per race | 2 |
| Race time limit | 600 s |

Cost presets (Balanced / Speed / Economy / Safety) are in the same file
and are non-negative, each summing to 1.0.

---

## Team Split

Sawaira Fareed (24I-3043) — Core, routing, sorting (34%)
  Owns: core/*, bfs.py, dfs.py, dijkstra.py, astar.py, merge_sort.py,
        quick_sort.py, heap_sort.py, topk.py, scoring.py, dashboard.py

Ermish Tabassum (24I-3180) — Racing engine, events, AI (33%)
  Owns: event_heap.py, event_scheduler.py, race_engine.py, ai_opponents.py,
        racing_screen.py, algorithm_lab.py

Hanzala Ahsan (24I-3150) — DP, Greedy, MST, tracks (33%)
  Owns: knapsack_dp.py, refuel_dp.py, knapsack_greedy.py, mst.py,
        backtracking_gen.py, validators.py, circuits 1-3

Every member has read the full codebase and is prepared to answer viva
questions on any algorithm.

---

## Submission Checklist

- [ ] ZIP named 24I-3043_24I-3180_24I-3150_SE-C.zip
- [ ] Includes game, source code, assets, README
- [ ] Includes technical report PDF
- [ ] Includes experiments + CSVs
- [ ] python run.py works on a clean machine
- [ ] All 5 experiments produce CSVs
- [ ] All 137 tests pass (18 files)
- [ ] All 3 circuits validate
- [ ] No code copied from other groups
- [ ] Third-party credits (Pygame under LGPL, pytest for unit testing)

---

## Viva Preparation Pointers

Be ready to answer:

Modeling:
- Why adjacency list over matrix? (O(V+E) vs O(V^2) for sparse graphs)
- Show normalization: reference values, weights, rationale
- Show a circuit where Speed vs Economy presets pick different routes
  (see challenge2 output — 4 divergent pairs on circuit 1)

Algorithms:
- Why is Dijkstra optimal only for non-negative costs?
- Is your A* heuristic admissible? Prove it, or explain h=0 fallback
- Show your DP recurrence; reconstruct a solution
- Give a greedy-suboptimal example (spec_ABC, team_2)
- How does your event heap break ties? Show simultaneous events
- Why lazy deletion for cancellation? Memory trade-off?
- Show your total comparator and prove 3 sorts agree

Experiments:
- Why 5+ runs after warm-up?
- Show your raw CSV data
- Why did A* expand more (or fewer) vertices than Dijkstra in test X?
- Verify DP against exhaustive on this small case

Integration:
- Open Algorithm Lab and Racing Screen; prove they call the same function
- Block an edge mid-race; show route recalculation without restart
- Show a racer with insufficient fuel hitting the DNF rule

---

## License & Credits

- Framework: Pygame (LGPL)
- Graphics: All graphics are drawn procedurally using Pygame primitive functions (`pygame.draw.circle`, `.line`, `.rect`). No external sprite or asset packs were used.
- All code written by the three group members
- No code copied from other groups

---

## Contact

Group members (Section `SE-C`):
- `24I-3043` — Sawaira Fareed — core, routing, sorting
- `24I-3180` — Ermish Tabassum — engine, events, AI
- `24I-3150` — Hanzala Ahsan — DP, greedy, MST, tracks
