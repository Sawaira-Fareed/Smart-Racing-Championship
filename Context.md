# Smart Racing Championship — Context

**Repo:** https://github.com/Sawaira-Fareed/Smart-Racing-Championship
**Last verified commit:** `4e0dbc0` (complete implementation pushed)
**Team:** 3 members (Sawaira Fareed `24I-3043`, Ermish Tabassum `24I-3180`, Hanzala Ahsan `24I-3150`) · **Section:** `SE-C` · **Course:** Design & Analysis of Algorithms · **Deadline:** 05 Dec 2026

---

## ✅ Done

### Core + Algorithms (12/12)
- Graph, Vertex, Edge, Racer, Event, TrackLoader
- BFS, DFS, Dijkstra, A*, DP (Knapsack + Refuel), Greedy, Backtracking, Prim MST, Event Heap, Merge/Quick/Heap Sort, Top-k
- All wired into gameplay **and** Algorithm Lab (same function, `trace=True`)

### Game systems
- `route_cost.py` — 5-term weighted cost + 4 presets (Balanced/Speed/Economy/Safety)
- `event_scheduler.py` — min-heap events, lazy cancellation, overlapping-effect resolution
- `race_engine.py` — tick loop, fuel/nitro/lap/checkpoint/DNF, 3 deterministic AI
- `scoring.py` — points table + single total comparator (`total_points` → wins → sum pos → best lap → racer id)
- Circuits 1, 2, 3 — validated (10 CPs, 2 shortcuts, cycle, dead end each)

### 5 UI screens (functional)
- Main Menu, Track Explorer, Racing, Algorithm Lab, Dashboard
- `run.py` routes between them; Championship auto-advances 3 races → Dashboard

### Experiments + Challenges
- 5 experiments → CSVs in `experiments/results/`
- Challenge 1: generator + rejection evidence
- Challenge 2: 4 divergent pairs on circuit 1 + 3 weight-sweep route switches
- Challenge 3: top-k 7–11× faster than full sort (n up to 20k)

### Tests
- 137/137 pass across 18 files (`tests/test_*.py`)

---

## ⏳ Open

| # | Task | Priority |
|---|------|----------|
| 1 | Run `python run.py` — **not yet confirmed working** | 🔴 |
| 2 | Verify Challenge 1 "REJECTED" output | 🟡 |
| 3 | Verify exp4 6/6 pass (backtracking row patched) | 🟡 |
| 4 | Add Track Explorer button to Main Menu (1-line) | 🟢 |
| 5 | Technical report (15–25 pages) | 🔴 |
| 6 | ZIP `24I-3043_24I-3180_24I-3150_SE-C.zip` | 🔴 |
| 7 | Viva prep — all 3 members explain all code | 🔴 |

---

## Known Limitations (for report)
- Backtracking generator: 0/N valid yield → hand-authored circuits used instead
- `find_dead_ends` uses reverse-reachability (narrower than spec)
- Quick Sort slower than Merge at n=10000 in CPython (function-call overhead)
- `_try_pickup_service` in race_engine is a stub (DNF if no adjacent station)

---

# UI Screens — Target Look & How to Achieve It

Current style: **pygame.draw primitives only** — colored circles for cars, lines for roads, text panels. Fully functional, not pretty.

Goal: **cleaner visual hierarchy**, no scope creep. All achievable in <1 day total.

---

## 1. Main Menu
**Should look:** Title top-center, 5 stacked buttons (Championship, Quick Race, Track Explorer, Algorithm Lab, Quit), footer hint.
**Current:** 4 buttons, no Track Explorer.
**To achieve:**
- Add `{"text": "Track Explorer", "action": "track_explorer", "rect": ...}` to `MainMenu.buttons`
- In `run.py._handle_action`: `if action == "track_explorer": self._open_track_explorer(0)`
- Optional polish: gradient background, small car icon — 20 lines.

## 2. Track Explorer
**Should look:** Circuit graph center, side panel right with algorithm results (BFS/DFS/Dijkstra/A* path + counters), status bar bottom.
**Current:** ✅ already has this.
**To achieve:** Nothing required. Optional: color-code preset in status bar.

## 3. Racing Screen
**Should look:** Graph with cars as numbered circles, HUD top-left (Time/Lap/Fuel/Nitro/NextCP), leaderboard top-right, event log bottom-left, speed indicator bottom-right.
**Current:** ✅ all present.
**To achieve:** Nothing required. Optional polish:
- Draw a small nitro bar next to fuel in HUD (10 lines in `draw_hud`)
- Show `+NITRO` text popup when collected (engine already logs it)

## 4. Algorithm Lab
**Should look:** Graph center with current-step vertex highlighted, side panel right with algorithm name, step counter, counters, trace entry, controls.
**Current:** ✅ all present.
**To achieve:** Nothing required. Optional: highlight edges examined at current step (needs trace to include edge ids — currently only vertices).

## 5. Championship Dashboard
**Should look:** Table of standings (rank, racer, points, wins, sum pos, best lap), sort-method indicator, top-k panel.
**Current:** ✅ all present.
**To achieve:** Nothing required. Optional: bar chart of points (pygame.draw.rect per row — 15 lines).

---

## Quick Wins (ordered by impact/effort)

| Polish | Where | Effort | Impact |
|--------|-------|--------|--------|
| Add Track Explorer button | `main_menu.py` + `run.py` | 5 min | 🔴 required by spec |
| Nitro bar in HUD | `drawing.py::draw_hud` | 10 min | 🟢 nice |
| Points bar chart in Dashboard | `dashboard.py` | 15 min | 🟢 nice |
| Gradient background on Main Menu | `main_menu.py` | 20 min | 🟢 nice |
| Procedural Pygame rendering (all screens) | `src/utils/drawing.py` | done | High |

**All graphics are drawn procedurally using Pygame primitive functions (`pygame.draw.circle`, `.line`, `.rect`). No external sprite or asset packs were used.**

---

## Verification before submitting

```powershell
python run.py                             # must open and reach Dashboard
python tests\test_graph.py                # 8 pass
python tests\test_bfs_dfs.py              # 9 pass
python tests\test_dijkstra_astar.py       # 11 pass
python tests\test_dp_greedy.py            # 11 pass
python tests\test_sorting.py              # 11 pass
python tools\check_circuits.py            # 3 OK
python experiments\exp1_bfs_dfs.py        # writes CSV
python experiments\challenge1_track_generation.py  # shows REJECTED
python experiments\challenge2_multi_objective.py   # shows route switches
python experiments\challenge3_live_topk.py         # shows speedups