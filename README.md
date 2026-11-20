# 🏁 Smart Racing Championship

A 2D top-down racing game built in **Python + Pygame** that demonstrates **12 mandatory algorithms** from the Design & Analysis of Algorithms course. This is an **algorithms project**, not a graphics project — every algorithm is wired into real gameplay, not demonstrated separately.

> **Course:** Design & Analysis of Algorithms
> **Deadline:** 05 December 2026, 11:59 PM
> **Group size:** 3 members

---

## 📖 The Story

Imagine a racing championship where the track is not a fixed painted road — it's a **living graph**.

Cars are vertices. Roads are edges. Some roads are short but dangerous, some are long but safe, some are shortcuts that open and close like garage doors during a storm. Checkpoints must be visited in order. Fuel is finite. Nitro is precious. A road that was open at the start of the lap can close by the time you arrive at it.

The player doesn't just drive — they **plan**. Before a race, they open the **Track Explorer** to study the graph. They compare a short route through a high-difficulty shortcut against a longer, safer route. They decide whether to spend a nitro charge early or save it for the last lap. During the race, they react to whatever the **event heap** throws at them.

Three AI opponents race with the same rules and the same data — but each one follows a **fixed, deterministic strategy**:

- One always drives the main route.
- One takes every shortcut it can find.
- One picks the shortest-distance path every time a road changes.

Because everything is deterministic, the same track with the same events produces the exact same race, every time. That's the point: we can *measure* algorithms when nothing is random.

The full experience is:

**Main Menu → Track Explorer → Race → Championship Dashboard → Repeat → Champion**

Every step of that loop is powered by a specific algorithm from the syllabus.

---

## 🎯 What We're Building

| What | How many | Status |
|---|---|---|
| Playable circuits | 3 | **1 of 3** |
| Mandatory checkpoints per circuit | 10 | ✅ Circuit 1 done |
| Shortcuts per circuit | 2 | ✅ Circuit 1 done |
| Racers | 1 human + 3 AI | ❌ Pending |
| GUI screens | 5 | **2 of 5** |
| Mandatory algorithms | 12 | **4 of 12 implemented, 0 wired into racing** |
| Experimental studies | 5 | **0 of 5** |
| Advanced challenges | 3 | **0 of 3** (Section 8 of PDF TBD) |

---

## ✅ What's Done (Starter Pack)

The team currently has a **working, runnable** app:

- ✅ **Full folder structure** (40+ files)
- ✅ **Core data model**: `Graph`, `Vertex`, `Edge`, `Racer`, `RaceResult`, `ChampionshipEntry`, `Event`
- ✅ **Track loader** with validation (JSON → Graph)
- ✅ **Circuit 1** with 10 checkpoints, 2 shortcuts, a cycle, a dead end, 2 fuel stations, 2 nitro pickups, 5 pre-scheduled events
- ✅ **Route cost model** with 4 presets (Balanced / Speed / Economy / Safety) and documented normalization
- ✅ **4 algorithms implemented**: BFS, DFS, Dijkstra, A* (with admissible heuristic)
- ✅ **2 screens functional**:
  - **Main Menu**
  - **Track Explorer** (click vertex to set start, Shift+Click to set target, TAB cycles preset, SPACE recomputes) — shows BFS path in cyan, Dijkstra path in yellow, A* path in blue, plus full counters for all four algorithms
- ✅ **Launcher** (`run.py`) — runs cleanly with `python run.py`

**To try it:**

```bash
pip install -r requirements.txt
python run.py
```

---

## ❌ What's Left (The Real Work)

Everything below is still **empty or placeholder**:

### Phase A — Racing Engine (critical path)
- `event_heap.py` — min-heap for race events (triggerTime, priority, insertionSequence)
- `event_scheduler.py` — apply/expire events, handle overlapping effects
- `ai_opponents.py` — 3 deterministic strategies
- `race_engine.py` — tick loop, fuel/nitro/lap/checkpoint logic, finish/DNF
- `racing_screen.py` — live race UI

### Phase B — Resource Planning
- `knapsack_dp.py` — 0/1 Knapsack with reconstruction
- `refuel_dp.py` — refuelling DP `dp[j][f]`
- `knapsack_greedy.py` — benefit/cost heuristic (compared against DP)
- Wire recommendations into Racing Screen

### Phase C — Track Generation
- `mst.py` — Prim or Kruskal
- `backtracking_gen.py` — constraint-based placement with pruning
- `validators.py` — connected + checkpoint-reachable + feasible-fuel + alternative-routes validation
- `circuit_2.json`, `circuit_3.json`

### Phase D — Championship Ranking
- `scoring.py` — points table + **single total comparator** (wins → sum of positions → best fastest lap → racer ID)
- `merge_sort.py`, `quick_sort.py`, `heap_sort.py` — all three using the same comparator
- `topk.py` — size-k heap
- `dashboard.py` — standings, top-k, sort-method toggle

### Phase E — Algorithm Lab
- `algorithm_lab.py` — step through every algorithm with **the same code used in gameplay**

### Phase F — Experiments, Tests, Report
- 5 experiment scripts → 5 CSVs (`experiments/exp*.py`)
- 5 unit test files (`tests/test_*.py`)
- Technical report PDF
- Submission ZIP named `24I-XXXX_24I-YYYY_24I-ZZZZ_Section.zip`

### Phase G — Advanced Challenges
- 3 challenges from **Section 8 of the PDF** — content not yet read, task assignment pending

---

## 👥 Team Division

| # | Area | Owner | Depends on | Files owned | Status |
|---|---|---|---|---|---|
| 1 | Core data model, route cost, track loader | **Member A** | — | `src/core/*`, `src/game/route_cost.py` | ✅ Done |
| 2 | BFS, DFS, Dijkstra, A* | **Member A** | #1 | `src/algorithms/{bfs,dfs,dijkstra,astar}.py` | ✅ Done |
| 3 | Main Menu + Track Explorer | **Member A** | #2 | `src/ui/{main_menu,track_explorer}.py` | ✅ Done |
| 4 | Scoring + comparator | **Member A** | #1 | `src/game/scoring.py` | ❌ Not started |
| 5 | Merge Sort, Quick Sort, Heap Sort, Top-k | **Member A** | #4 | `src/algorithms/{merge_sort,quick_sort,heap_sort,topk}.py` | ❌ Not started |
| 6 | Championship Dashboard | **Member A** | #4, #5 | `src/ui/dashboard.py` | ❌ Not started |
| 7 | Event heap (priority queue) | **Member B** | #1 | `src/algorithms/event_heap.py` | ❌ Not started |
| 8 | Event scheduler (overlapping effects) | **Member B** | #7 | `src/game/event_scheduler.py` | ❌ Not started |
| 9 | Race engine (fuel, nitro, laps, DNF) | **Member B** | #1, #2, #7, #8 | `src/game/race_engine.py` | ❌ Not started |
| 10 | 3 deterministic AI opponents | **Member B** | #2, #9 | `src/game/ai_opponents.py` | ❌ Not started |
| 11 | Racing Screen (live race UI) | **Member B** | #9, #10 | `src/ui/racing_screen.py` | ❌ Not started |
| 12 | Algorithm Lab | **Member B** | #2, #7, #5 | `src/ui/algorithm_lab.py` | ❌ Not started |
| 13 | DP — Knapsack + Refuelling | **Member C** | #1 | `src/algorithms/{knapsack_dp,refuel_dp}.py` | ❌ Not started |
| 14 | Greedy pickup selection | **Member C** | #13 | `src/algorithms/knapsack_greedy.py` | ❌ Not started |
| 15 | MST (Prim or Kruskal) | **Member C** | #1 | `src/algorithms/mst.py` | ❌ Not started |
| 16 | Backtracking track generator | **Member C** | #15 | `src/algorithms/backtracking_gen.py` | ❌ Not started |
| 17 | Track validator | **Member C** | #16 | `src/utils/validators.py` | ❌ Not started |
| 18 | Circuits 2 and 3 | **Member C** | #16, #17 | `assets/tracks/circuit_{2,3}.json` | ❌ Not started |
| 19 | Experiments (5 scripts) | **All three** — split per own area | — | `experiments/exp*.py` | ❌ Not started |
| 20 | Unit tests | **All three** — split per own area | — | `tests/test_*.py` | ❌ Not started |
| 21 | Technical report | **All three** — split sections | — | `report/technical_report.pdf` | ❌ Not started |
| 22 | Advanced Challenges 1–3 | **TBD** | Section 8 of PDF | — | ❌ Not started |

### Workload summary

| Member | Tasks | Algorithms owned |
|---|---|---|
| **A** | 6 | BFS, DFS, Dijkstra, A*, Merge Sort, Quick Sort, Heap Sort, Top-k (8 algos) |
| **B** | 6 | Event heap + all game-logic integration (heaviest single file: `race_engine.py`) |
| **C** | 6 | DP (2 variants), Greedy, MST, Backtracking (5 algos) |

Roughly even. Member B owns the **critical path** (`race_engine.py`), so their work must not be blocked by anyone else's.

---

## 🚀 Milestones

| Milestone | Owner | Done when |
|---|---|---|
| **M0** — Starter pack handed off | A | App runs, 2 screens work, 4 algorithms done ✅ |
| **M1** — Racing screen playable | B | Human car moves, fuel drains, one lap completable on circuit 1 |
| **M2** — AI opponents race + events fire | B | 3 AI cars finish; 5 events fire in deterministic order |
| **M3** — DP + Greedy recommendations shown | C | Race screen highlights recommended pickups + refuel stops |
| **M4** — Circuits 2 and 3 valid + playable | C | Validator passes both; 3 AI opponents finish on each |
| **M5** — Championship flow end-to-end | A | 3 races, points awarded, dashboard shows standings, all 3 sorts agree |
| **M6** — Algorithm Lab functional | B | Every algorithm can be stepped through on current track data |
| **M7** — Experiments + CSVs | All | 5 scripts → 5 CSVs with ≥5 runs each |
| **M8** — Tests green | All | `pytest` passes all mandatory test cases |
| **M9** — Report + README + ZIP | All | Submission ZIP named `24I-XXXX_24I-YYYY_24I-ZZZZ_Section.zip` uploaded |

**Critical path:** M1 → M2 → M5 → M7 → M8 → M9

---

## 📂 Project Layout

```
src/
  core/         Graph, Vertex, Edge, Racer, Event, track_loader
  algorithms/   12 mandatory algorithms
  game/         Race engine, AI, scoring, event scheduler, route cost
  ui/           5 GUI screens
  utils/        Constants, drawing helpers, validators
assets/
  tracks/       Circuit JSON files
  sprites/      (reserved for Kenney Racing Pack if adopted)
experiments/    5 experiment scripts + raw results (CSV)
tests/          Unit tests
report/         Technical report
run.py          Entry point
```

---

## 🎮 Controls (Current)

| Screen | Input | Action |
|---|---|---|
| Main Menu | Mouse | Select mode |
| Main Menu | ESC | Quit |
| Track Explorer | Click vertex | Set start |
| Track Explorer | Shift + Click | Set target |
| Track Explorer | TAB | Cycle preset (Balanced / Speed / Economy / Safety) |
| Track Explorer | SPACE | Recompute all algorithms |
| Track Explorer | ESC | Back to Main Menu |

---

## 🖼️ Graphics Plan

Currently the game uses **procedural shapes** (`pygame.draw.circle` / `.line`) — fast, deterministic, zero dependencies. The PDF explicitly says graphics are not the focus.

We downloaded **Kenney's Racing Pack (2D)** as an optional polish. **It is not wired in yet.** During Week 8 (after the racing engine works), the team will decide whether to:

- **Stay all-shapes** (fastest, no integration work) — marks unaffected
- **Adopt Kenney sprites** for cars and road tiles — ~1 day of work

**Decision deferred.** No blocking on graphics.

---

## 🛠️ Setup & Run

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
python run.py
```

No assets required. Runs on Windows, macOS, Linux with Python 3.10+.

---

## 📋 Team Rules

1. **Every member reads every merged PR** — the viva asks any member about any algorithm.
2. **No commits to `main`** — use feature branches (`feature/race-engine`, `feature/dp-greedy`, `feature/sorting-dashboard`).
3. **Freeze game-rule constants** (in `src/utils/constants.py`) after M3. Freeze circuits after M4. Freeze comparator after M5. Experiments become invalid if these change afterward.
4. **All algorithms are pure functions** — Algorithm Lab and gameplay must call the *same* code. No duplication.
5. **Same comparator everywhere** — all 3 sorts and top-k import `championship_comparator` from `scoring.py`.
6. **Daily standup** in group chat: what you finished, what's blocked, what's next.

---

## 📜 License & Credits

- Framework: [Pygame](https://www.pygame.org) (LGPL)
- Optional assets: [Kenney.nl Racing Pack (2D)](https://kenney.nl/assets/racing-pack) (CC0 — no attribution required, credited as good practice)
- All code written by the three group members.
- No code copied from other groups.

---

## 👤 Group Members

| Registration | Name | Primary Role |
|---|---|---|
| 24I-XXXX | Member A | Core model, routing algorithms, sorting, dashboard |
| 24I-YYYY | Member B | Race engine, events, AI, racing screen, algorithm lab |
| 24I-ZZZZ | Member C | DP, greedy, MST, backtracking, circuits, validator |