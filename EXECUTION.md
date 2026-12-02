
# Smart Racing Championship — Execution Guide

How to run, test, and verify the project from a clean checkout.
Repo: https://github.com/Sawaira-Fareed/Smart-Racing-Championship
Last verified commit: 4e0dbc0

---

## 1. Prerequisites

- Python 3.10+ (tested on 3.13.15)
- pip
- Git (for cloning)

No assets are required to run — graphics are drawn procedurally with pygame.draw.
Kenney Racing Pack is optional (see ASSETS.md).

---

## 2. Fresh Setup

git clone https://github.com/Sawaira-Fareed/Smart-Racing-Championship.git
cd Smart-Racing-Championship

python -m pip install --upgrade pip
pip install -r requirements.txt

If requirements.txt is empty or missing pygame:

pip install pygame

Verify pygame installed:

python -c "import pygame; print(pygame.version.ver)"

---

## 3. Run the Game

From the project root (the folder containing run.py):

python run.py

Expected: a Pygame window titled "Smart Racing Championship" opens with the Main Menu.

If you see "ModuleNotFoundError: No module named 'src'", you are running from the wrong directory. cd into the project root first.

---

## 4. Game Controls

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
  Plan Resources      Open DP + Greedy nitro/refuel recommendation modal
  ESC                 Back to Main Menu

Racing
  SPACE       Fire nitro (human)
  R           Refuel / skip station pause
  S           Toggle shortcut route preference
  F           Detour to nearest active fuel station (or cancel detour)
  [ / ]       Decrease / increase sim speed (0.5x .. 8x)
  P           Pause
  ESC         Abandon, back to Main Menu
  Refuel flow: Auto-refuel on station arrival (up to 40 units, capped at
               MAX_FUEL, 2.0s pit-stop pause with AI parity; human can
               also trigger/skip pause with R).

Algorithm Lab
  TAB         Next algorithm (BFS / DFS / Dijkstra / A* / Merge / Quick / Heap / EventHeap)
  SPACE       Step forward
  BACKSPACE   Step back
  ESC         Back to Main Menu

Dashboard
  TAB         Cycle sort method (Merge / Quick / Heap)
  + / -       Adjust top-k
  ESC         Back to Main Menu

---

## 5. Full Championship Flow

1. Main Menu -> Championship
2. Track Select -> pick circuit 1 (or any)
3. Racing -> human + 3 AI race 2 laps; verify fuel drains, checkpoints update, HUD moves
4. Race ends -> auto-advance to next circuit's Track Select
5. Repeat for circuits 2 and 3
6. After circuit 3 -> Dashboard opens with standings, points, top-k
7. Dashboard -> TAB cycles sort method (all must give same order), +/- adjusts top-k
8. ESC -> Main Menu

This is the acceptance test. If step 6 fails (Dashboard does not appear),
the championship handoff in run.py._finalize_race is broken — check that
engine.is_over() returns True.

---

## 6. Run the Unit Tests

Each test file is standalone (works without pytest installed):

python tests\test_graph.py
python tests\test_bfs_dfs.py
python tests\test_dijkstra_astar.py
python tests\test_dp_greedy.py
python tests\test_sorting.py

If pytest is installed, you can also run:

pytest tests\ -v

Expected: 123 baseline tests + integration tests pass (0 failures).

---

## 7. Validate the Circuits

python tools\check_circuits.py

Expected output:

circuit_1.json: OK  V=19  E=30  checkpoints=10  shortcuts=2
circuit_2.json: OK  V=19  E=28  checkpoints=10  shortcuts=2
circuit_3.json: OK  V=21  E=30  checkpoints=10  shortcuts=2

Any "FAIL" line means a circuit violates a rule. Fix before submitting.

---

## 8. Run the Experiments

Each writes a CSV to experiments/results/.

python experiments\exp1_bfs_dfs.py
python experiments\exp2_dijkstra_astar.py
python experiments\exp3_dp_greedy.py
python experiments\exp4_events_mst.py
python experiments\exp5_sorting.py

Expected: each prints a summary table and ends with
"Wrote experiments\results\expN_*.csv".

exp4 prints 9/9 passing correctness rows plus heap timing rows (exp4_heap_timing.csv).

---

## 9. Run the Advanced Challenges

python experiments\challenge1_track_generation.py
python experiments\challenge2_multi_objective.py
python experiments\challenge3_live_topk.py

Expected highlights:

Challenge 1: prints "Invalid candidate validation result: REJECTED" with
             concrete reasons (missing shortcuts, unreachable checkpoint),
             and 60/60 (100%) generated seeds accepted by validator.

Challenge 2: Part A finds >=1 divergent pair where presets pick different
             routes. Part B shows a weight sweep where the chosen route
             switches (e.g. low w_t -> route B, high w_t -> route A).

Challenge 3: prints a table of top-k vs full-sort timings with speedup
             column. Expected speedups: 5x-15x for k << n.

Each challenge writes a .txt report and a .csv to experiments/results/challengeN/.

---

## 10. Optional: Regenerate Circuits

If you want new generated circuits (or to see Challenge 1 in action):

python tools\generate_circuits.py

The generator achieves 60/60 (100%) valid yield on Challenge 1 seeds, and the
shipped circuits 1-3 are hand-authored and validated for deterministic gameplay.
Human controls are complete (SPACE=nitro, R=skip pause/refuel, S=shortcut
toggle, F=detour to fuel station).

---

## 11. Common Errors and Fixes

Error: ModuleNotFoundError: No module named 'src'
Fix: run from the project root (folder containing run.py), not from
     tools/ or tests/.

Error: pygame.error: video system not initialized
Fix: do not import pygame subsystems before pygame.init(); check the
     order in run.py.App.__init__.

Error: ImportError: cannot import name 'create_ai_racers'
Fix: src/game/ai_opponents.py must define create_ai_racers and
     create_human_racer. Verify with:
     python -c "from src.game.ai_opponents import create_ai_racers; print('OK')"

Error: FileNotFoundError: No track JSONs found in assets/tracks
Fix: ensure circuit_1.json, circuit_2.json, circuit_3.json exist in
     assets/tracks/. Run tools\check_circuits.py to confirm.

Error: git pull fails with "local changes would be overwritten"
Fix: git stash
     git pull origin main
     git stash pop

---

## 12. Submission Checklist

Before zipping and uploading:

[ ] python run.py opens and you can complete one full championship to Dashboard
[ ] pytest tests\ -v passes (123 baseline + integration tests)
[ ] tools\check_circuits.py shows 3 OK
[ ] All 5 experiments write CSVs to experiments/results/
[ ] All 3 challenge scripts write reports to experiments/results/challengeN/
[ ] report/technical_report.pdf exists
[ ] No __pycache__ folders committed (git status should be clean)
[ ] README.md, Context.md, EXECUTION.md, ASSETS.md committed

ZIP naming: 24I-XXXX_24I-YYYY_24I-ZZZZ_Section.zip
(use actual registration numbers and section)

ZIP contents:
  run.py
  requirements.txt
  README.md, Context.md, EXECUTION.md, ASSETS.md
  assets/ (with tracks/ and optional sprites/)
  src/
  experiments/ (with results/)
  tests/
  tools/
  report/technical_report.pdf

Exclude: __pycache__/, .venv/, .git/

---

## 13. Quick Verification Script (copy-paste)

Run all checks in one go:

python tests\test_graph.py ; python tests\test_bfs_dfs.py ; python tests\test_dijkstra_astar.py ; python tests\test_dp_greedy.py ; python tests\test_sorting.py ; python tools\check_circuits.py

If every line says "ALL PASSED" or "OK", you are ready to play the game.

---

## 14. Contact

Group members (registration numbers to be filled before submission):
- 24I-XXXX — Member A — core, routing, sorting
- 24I-YYYY — Member B — engine, events, AI
- 24I-ZZZZ — Member C — DP, greedy, MST, tracks
