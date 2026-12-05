"""
Generate all architecture, state-machine, and experiment charts (Appendix C)
directly from experiments/results/*.csv.

Outputs in report/charts/:
  C1_architecture.png
  C2_state_machine.png
  C3_bfs_dfs_time.png
  C4_dij_astar_expanded.png
  C5_dp_greedy_gap.png
  C6_sorting_vs_n.png
  C7_topk_speedup.png
  C8_weight_sweep.png
  C9_event_heap_timing.png
"""
from __future__ import annotations

import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_DIR = os.path.join(ROOT, "experiments", "results")
OUT_DIR = os.path.join(ROOT, "report", "charts")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.9,
})


def _read_csv(name: str) -> list[dict]:
    path = os.path.join(RES_DIR, name)
    with open(path, "r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _box(ax, x, y, w, h, title, body, fc="#E8F1FA", ec="#1F4E78", lw=1.6, title_fs=10.0, body_fs=8.0):
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.018",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(p)
    ax.text(x + w / 2, y + h - 0.014, title, ha="center", va="top",
            fontsize=title_fs, fontweight="bold", color="#111111")
    ax.text(x + w / 2, y + (h - 0.032) / 2, body, ha="center", va="center",
            fontsize=body_fs, color="#222222", linespacing=1.28)


def _arrow(ax, x1, y1, x2, y2, label="", rad=0.0, color="#2C3E50"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.35,head_length=0.55",
            color=color, lw=1.4,
            connectionstyle=f"arc3,rad={rad}",
        ),
    )
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my + 0.015, label, ha="center", va="bottom",
                fontsize=8, fontweight="bold", color=color,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))


def make_c1_architecture():
    fig, ax = plt.subplots(figsize=(11, 6.5), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "Smart Racing Championship — Layered Module Architecture",
            ha="center", va="top", fontsize=13.5, fontweight="bold", color="#111111")

    _box(ax, 0.35, 0.79, 0.30, 0.12, "run.py (Entry & Router)",
         "App loop, screen transitions,\nTrackSelect, championship flow",
         fc="#FFF4E5", ec="#B45309")

    _box(ax, 0.04, 0.55, 0.28, 0.17, "src/ui/ (5 Screens + Theme)",
         "main_menu.py | circuit_select.py\ntrack_explorer.py | racing_screen.py\nalgorithm_lab.py | dashboard.py",
         fc="#EDE9FE", ec="#5B21B6")

    _box(ax, 0.36, 0.55, 0.28, 0.17, "src/game/ (Simulation)",
         "race_engine.py | event_scheduler.py\nai_opponents.py | route_cost.py\nscoring.py",
         fc="#E0F2FE", ec="#0369A1")

    _box(ax, 0.68, 0.55, 0.28, 0.17, "src/utils/ (Rules & GFX)",
         "constants.py (frozen rules)\ndrawing.py (procedural pygame.draw)\nvalidators.py (validate_graph)",
         fc="#ECFDF5", ec="#047857")

    _box(ax, 0.06, 0.28, 0.44, 0.19, "src/algorithms/ (14 Modules — Single Source)",
         "bfs.py, dfs.py, dijkstra.py, astar.py\nknapsack_dp.py, refuel_dp.py, knapsack_greedy.py\nmst.py, backtracking_gen.py, event_heap.py\nmerge_sort.py, quick_sort.py, heap_sort.py, topk.py",
         fc="#FEF2F2", ec="#B91C1C", title_fs=9.8)

    _box(ax, 0.54, 0.28, 0.42, 0.19, "src/core/ & assets/tracks/",
         "graph.py (Vertex, Edge, Graph adj-list)\nracer.py (Racer, RaceResult, ChampionshipEntry)\nevent.py (Event, EventType, ActiveEffect)\ntrack_loader.py -> circuit_1..3.json",
         fc="#F3F4F6", ec="#374151")

    _box(ax, 0.04, 0.04, 0.28, 0.16, "tests/ (18 Files, 137 Tests)",
         "Unit & integration tests covering\ngraph, routing, DP, events, sorting,\nAI, human controls, UI traces",
         fc="#F0FDF4", ec="#15803D")

    _box(ax, 0.36, 0.04, 0.28, 0.16, "experiments/ (Exp 1-5 & Ch 1-3)",
         "common.py, exp1..5*.py\nchallenge1..3*.py -> results/*.csv",
         fc="#EFF6FF", ec="#1D4ED8")

    _box(ax, 0.68, 0.04, 0.28, 0.16, "tools/ (CLI Utilities)",
         "check_circuits.py (validate 3 JSONs)\ngenerate_circuits.py (MST+BT)",
         fc="#FAF5FF", ec="#7E22CE")

    # Arrows
    _arrow(ax, 0.41, 0.79, 0.20, 0.72)
    _arrow(ax, 0.50, 0.79, 0.50, 0.72)
    _arrow(ax, 0.59, 0.79, 0.80, 0.72)
    _arrow(ax, 0.18, 0.55, 0.22, 0.47, "Lab + Explorer")
    _arrow(ax, 0.47, 0.55, 0.37, 0.47, "Engine + Scoring")
    _arrow(ax, 0.54, 0.55, 0.68, 0.47)
    _arrow(ax, 0.50, 0.37, 0.54, 0.37)
    _arrow(ax, 0.80, 0.55, 0.76, 0.47)
    _arrow(ax, 0.18, 0.20, 0.25, 0.28)
    _arrow(ax, 0.50, 0.20, 0.38, 0.28)
    _arrow(ax, 0.82, 0.20, 0.76, 0.28)

    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "C1_architecture.png"), dpi=300)
    plt.close(fig)


def make_c2_state_machine():
    fig, ax = plt.subplots(figsize=(12, 6.8), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "Screen Navigation State Machine (run.py)",
            ha="center", va="top", fontsize=13.5, fontweight="bold", color="#111111")

    _box(ax, 0.03, 0.56, 0.19, 0.18, "1. Main Menu",
         "Championship | Quick Race\nTrack Explorer | Algo Lab\nInstructions | Quit",
         fc="#EDE9FE", ec="#5B21B6")
    _box(ax, 0.03, 0.18, 0.19, 0.16, "Instructions Modal",
         "Overlay (I / Click)\nESC / Close -> Menu",
         fc="#F3F4F6", ec="#4B5563")
    _box(ax, 0.29, 0.56, 0.18, 0.18, "Circuit Select",
         "Pick circuit_1..3.json\nUP/DOWN, ENTER, ESC",
         fc="#E0F2FE", ec="#0369A1")
    _box(ax, 0.54, 0.56, 0.19, 0.18, "2. Track Explorer",
         "BFS/DFS/Dijkstra/A*\nPresets | Plan Resources\nSTART RACE ->",
         fc="#ECFDF5", ec="#047857")
    _box(ax, 0.54, 0.18, 0.19, 0.16, "Plan Resources Modal",
         "Knapsack DP vs Greedy\nRefuel DP Schedule",
         fc="#F3F4F6", ec="#4B5563")
    _box(ax, 0.80, 0.56, 0.18, 0.18, "3. Racing Screen",
         "Live tick loop + AI\nSPACE/R/S/F/P/[/]\nRace Over -> Continue",
         fc="#FFF4E5", ec="#B45309")
    _box(ax, 0.29, 0.18, 0.18, 0.16, "4. Algorithm Lab",
         "14 algorithms step-by-step\nPlay/Pause, Step, Speed",
         fc="#FEF2F2", ec="#B91C1C")
    _box(ax, 0.80, 0.18, 0.18, 0.16, "5. Dashboard",
         "Merge/Quick/Heap Sort\nTop-k View (+/-)\nESC -> Main Menu",
         fc="#EFF6FF", ec="#1D4ED8")

    # Main Menu <-> Instructions
    _arrow(ax, 0.10, 0.56, 0.10, 0.34, "I / Rules")
    _arrow(ax, 0.15, 0.34, 0.15, 0.56, "Close", color="#6B7280")

    # Main Menu <-> Circuit Select
    _arrow(ax, 0.22, 0.68, 0.29, 0.68, "Champ / Quick")
    _arrow(ax, 0.29, 0.61, 0.22, 0.61, "ESC", color="#6B7280")

    # Circuit Select <-> Track Explorer
    _arrow(ax, 0.47, 0.68, 0.54, 0.68, "select:idx")
    _arrow(ax, 0.54, 0.61, 0.47, 0.61, "ESC / Back", color="#6B7280")

    # Main Menu -> Track Explorer direct shortcut (top arc)
    _arrow(ax, 0.12, 0.74, 0.63, 0.74, "Track Explorer (direct)", rad=-0.20, color="#047857")

    # Track Explorer <-> Plan Resources Modal
    _arrow(ax, 0.60, 0.56, 0.60, 0.34, "Plan Res.")
    _arrow(ax, 0.66, 0.34, 0.66, 0.56, "Close", color="#6B7280")

    # Track Explorer -> Racing Screen
    _arrow(ax, 0.73, 0.66, 0.80, 0.66, "START", color="#B45309")

    # Racing -> Next Circuit (Championship loop, arc between bottom of Racing/Explorer/Select)
    _arrow(ax, 0.84, 0.56, 0.38, 0.56, "Next Circuit (Championship)", rad=-0.20, color="#0369A1")

    # Racing -> Dashboard
    _arrow(ax, 0.89, 0.56, 0.89, 0.34, "3 Races Done", color="#1D4ED8")

    # Main Menu <-> Algorithm Lab
    _arrow(ax, 0.22, 0.58, 0.31, 0.34, "Algo Lab", rad=-0.12, color="#B91C1C")
    _arrow(ax, 0.34, 0.34, 0.20, 0.56, "", rad=-0.16, color="#6B7280")
    ax.text(0.24, 0.43, "ESC", fontsize=8, fontweight="bold", color="#6B7280",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))

    # Dashboard -> Main Menu (bottom arc cleanly below all modal boxes)
    _arrow(ax, 0.89, 0.18, 0.12, 0.18, "ESC -> Main Menu", rad=-0.14, color="#6B7280")

    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "C2_state_machine.png"), dpi=300)
    plt.close(fig)


def make_c3_bfs_dfs_time():
    rows = _read_csv("exp1_bfs_dfs.csv")
    labels = [f"{r['graph']}\n(V={r['V']}, E={r['E']})" for r in rows]
    vp_e = [int(r["V"]) + int(r["E"]) for r in rows]
    bfs_ms = [float(r["bfs_mean_ms"]) for r in rows]
    bfs_sd = [float(r["bfs_stddev_ms"]) for r in rows]
    dfs_ms = [float(r["dfs_mean_ms"]) for r in rows]
    dfs_sd = [float(r["dfs_stddev_ms"]) for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=300)

    x = np.arange(len(rows))
    w = 0.36
    ax1.bar(x - w / 2, bfs_ms, w, yerr=bfs_sd, capsize=3, label="BFS", color="#2563EB", alpha=0.88)
    ax1.bar(x + w / 2, dfs_ms, w, yerr=dfs_sd, capsize=3, label="DFS", color="#DC2626", alpha=0.88)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8, rotation=18, ha="right")
    ax1.set_ylabel("Mean Runtime (ms)")
    ax1.set_title("BFS vs. DFS Runtime by Graph Configuration")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend()

    order = np.argsort(vp_e)
    vp_sorted = [vp_e[i] for i in order]
    bfs_sorted = [bfs_ms[i] for i in order]
    dfs_sorted = [dfs_ms[i] for i in order]
    ax2.plot(vp_sorted, bfs_sorted, "o-", color="#2563EB", lw=2, label="BFS (stops on target)")
    ax2.plot(vp_sorted, dfs_sorted, "s-", color="#DC2626", lw=2, label="DFS (full component)")
    ax2.set_xlabel("|V| + |E|")
    ax2.set_ylabel("Mean Runtime (ms)")
    ax2.set_title("Runtime Scaling vs. |V| + |E|")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend()

    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "C3_bfs_dfs_time.png"), dpi=300)
    plt.close(fig)


def make_c4_dij_astar_expanded():
    rows = _read_csv("exp2_dijkstra_astar.csv")
    cases = [r["case"] for r in rows]
    dij_exp = [int(r["dij_expanded"]) for r in rows]
    ast_exp = [int(r["ast_expanded"]) for r in rows]
    dij_heap = [int(r["dij_heap_ops"]) for r in rows]
    ast_heap = [int(r["ast_heap_ops"]) for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=300)
    x = np.arange(len(cases))
    w = 0.36

    b1 = ax1.bar(x - w / 2, dij_exp, w, label="Dijkstra", color="#0284C7")
    b2 = ax1.bar(x + w / 2, ast_exp, w, label="A*", color="#16A34A")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cases, rotation=28, ha="right", fontsize=8)
    ax1.set_ylabel("Expanded Vertices")
    ax1.set_title("Expanded Vertices: Dijkstra vs. A*")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend()
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 2, f"{int(h)}", ha="center", va="bottom", fontsize=7)

    b3 = ax2.bar(x - w / 2, dij_heap, w, label="Dijkstra", color="#0284C7")
    b4 = ax2.bar(x + w / 2, ast_heap, w, label="A*", color="#16A34A")
    ax2.set_xticks(x)
    ax2.set_xticklabels(cases, rotation=28, ha="right", fontsize=8)
    ax2.set_ylabel("Heap Operations")
    ax2.set_title("Heap Operations: Dijkstra vs. A*")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend()
    for bar in list(b3) + list(b4):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 5, f"{int(h)}", ha="center", va="bottom", fontsize=7)

    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "C4_dij_astar_expanded.png"), dpi=300)
    plt.close(fig)


def make_c5_dp_greedy_gap():
    rows = _read_csv("exp3_dp_greedy.csv")
    sub_cases = [r for r in rows if r["case"] in ("spec_ABC", "team_1", "team_2")]
    perf_cases = [r for r in rows if r["case"].startswith("perf_")]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=300)

    names = [r["case"] for r in sub_cases]
    dp_vals = [int(r["dp_value"]) for r in sub_cases]
    gr_vals = [int(r["greedy_value"]) for r in sub_cases]
    gaps = [float(r["gap_pct"]) for r in sub_cases]
    x = np.arange(len(names))
    w = 0.35

    b1 = ax1.bar(x - w / 2, dp_vals, w, label="0/1 Knapsack DP (Optimal)", color="#2563EB")
    b2 = ax1.bar(x + w / 2, gr_vals, w, label="Greedy Ratio Heuristic", color="#EA580C")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{n}\n(gap={g:.1f}%)" for n, g in zip(names, gaps)], fontsize=9)
    ax1.set_ylabel("Total Benefit Value")
    ax1.set_title("Greedy Suboptimality Cases (DP vs. Greedy)")
    ax1.set_ylim(0, max(dp_vals) * 1.2)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend()
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.8, f"{int(h)}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    plabels = [f"n={r['n']}, B={r['budget']}" for r in perf_cases]
    dp_t = [float(r["dp_time_ms"]) for r in perf_cases]
    gr_t = [float(r["greedy_time_ms"]) for r in perf_cases]
    px = np.arange(len(perf_cases))
    ax2.plot(px, dp_t, "o-", color="#2563EB", lw=2, label="DP O(m·B)")
    ax2.plot(px, gr_t, "s-", color="#EA580C", lw=2, label="Greedy O(m log m)")
    ax2.set_xticks(px)
    ax2.set_xticklabels(plabels)
    ax2.set_ylabel("Mean Runtime (ms)")
    ax2.set_title("Scaling: Pseudo-Polynomial DP vs. Greedy")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend()
    ax2.set_ylim(0, max(dp_t) * 1.18)
    for i, (dt, gt) in enumerate(zip(dp_t, gr_t)):
        ax2.text(i, dt + max(dp_t) * 0.03, f"{dt:.2f}ms", ha="center", fontsize=8, color="#2563EB")
        ax2.text(i, gt + max(dp_t) * 0.03, f"{gt:.2f}ms", ha="center", fontsize=8, color="#EA580C")

    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "C5_dp_greedy_gap.png"), dpi=300)
    plt.close(fig)


def make_c6_sorting_vs_n():
    rows = _read_csv("exp5_sorting.csv")
    perf = [r for r in rows if r["case"].startswith("perf_")]

    def _get(method, n):
        for r in perf:
            if r["method"] == method and int(r["n"]) == n:
                return float(r["mean_ms"]), float(r["stddev_ms"])
        return 0.0, 0.0

    ns = [1000, 10000]
    methods = [("merge", "Merge Sort", "#2563EB", "o-"),
               ("quick", "Quick Sort (3-way)", "#16A34A", "s-"),
               ("heap", "Heap Sort", "#DC2626", "^-"),
               ("topk", "Top-k (k=10)", "#9333EA", "D--")]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=300)

    x = np.arange(len(methods))
    for idx_n, (n, ax) in enumerate([(1000, ax1), (10000, ax2)]):
        means = []
        stds = []
        cols = []
        lbls = []
        for mkey, mname, col, _ in methods:
            if mkey == "topk":
                r_match = [r for r in perf if r["case"] == f"perf_topk_k10_n{n}"][0]
                m, s = float(r_match["mean_ms"]), float(r_match["stddev_ms"])
            else:
                m, s = _get(mkey, n)
            means.append(m)
            stds.append(s)
            cols.append(col)
            lbls.append(mname)
        bars = ax.bar(x, means, yerr=stds, capsize=4, color=cols, alpha=0.88)
        ax.set_xticks(x)
        ax.set_xticklabels(lbls, fontsize=8.5, rotation=12, ha="right")
        ax.set_ylabel("Mean Runtime (ms)")
        ax.set_title(f"Championship Sorting vs. Top-k (n = {n:,})")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.set_ylim(0, max(m + s for m, s in zip(means, stds)) * 1.15)
        for bar, m, s in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, m + s + max(means) * 0.03,
                    f"{m:.2f}ms", ha="center", va="bottom", fontsize=8, fontweight="bold")

    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "C6_sorting_vs_n.png"), dpi=300)
    plt.close(fig)


def make_c7_topk_speedup():
    rows = _read_csv("challenge3_live_topk.csv")
    ns = sorted({int(r["n"]) for r in rows})
    ks = sorted({int(r["k"]) for r in rows})

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=300)
    palette = {1000: ("#2563EB", "o-"), 5000: ("#16A34A", "s-"), 20000: ("#DC2626", "^-")}

    for n in ns:
        sub = sorted([r for r in rows if int(r["n"]) == n], key=lambda r: int(r["k"]))
        col, fmt = palette.get(n, ("#333333", "o-"))
        ax1.plot([int(r["k"]) for r in sub],
                 [float(r["speedup_fullsort_over_topk"]) for r in sub],
                 fmt, color=col, lw=2, label=f"n = {n:,}")

    ax1.set_xlabel("k (Top-k Size)")
    ax1.set_ylabel("Speedup (Full Sort / Size-k Heap)")
    ax1.set_title("Challenge 3: Top-k Speedup vs. k")
    ax1.set_xticks(ks)
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend()

    sub_20k = sorted([r for r in rows if int(r["n"]) == 20000], key=lambda r: int(r["k"]))
    xk = np.arange(len(sub_20k))
    w = 0.25
    ax2.bar(xk - w, [float(r["topk_ms"]) for r in sub_20k], w, label="top_k O(n log k)", color="#16A34A")
    ax2.bar(xk, [float(r["heapify_ms"]) for r in sub_20k], w, label="heapify+k O(n + k log n)", color="#2563EB")
    ax2.bar(xk + w, [float(r["fullsort_ms"]) for r in sub_20k], w, label="full sort O(n log n)", color="#DC2626")
    ax2.set_xticks(xk)
    ax2.set_xticklabels([f"k = {r['k']}" for r in sub_20k])
    ax2.set_ylabel("Mean Runtime (ms)")
    ax2.set_title("Runtime at n = 20,000 by Retrieval Strategy")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "C7_topk_speedup.png"), dpi=300)
    plt.close(fig)


def make_c8_weight_sweep():
    rows = _read_csv("challenge2_presets.csv")
    syn = [r for r in rows if r["circuit"] == "synthetic"]

    fig, ax = plt.subplots(figsize=(11, 4.8), dpi=300)
    labels = [r["preset"] for r in syn]
    costs = [float(r["cost"]) for r in syn]
    paths = [r["path"] for r in syn]
    colors = ["#DC2626" if "0->1->2->5" in p else "#2563EB" for p in paths]

    x = np.arange(len(syn))
    bars = ax.bar(x, costs, color=colors, alpha=0.88, width=0.62)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=28, ha="right", fontsize=8.5)
    ax.set_ylabel("Normalized Path Cost")
    ax.set_title("Challenge 2: Weight Sweeps Triggering Route Switches (Synthetic Graph 0 → 5)")
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    for idx in (3.5, 7.5):
        ax.axvline(idx, color="#666666", linestyle=":", lw=1.3)

    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(facecolor="#DC2626", label="Route A: 0->1->2->5 (short, fast, thirsty, hard)"),
        Patch(facecolor="#2563EB", label="Route B: 0->3->4->5 (long, slow, fuel-efficient, easy)"),
    ], loc="upper right")

    for bar, c in zip(bars, costs):
        ax.text(bar.get_x() + bar.get_width() / 2, c + 0.03, f"{c:.2f}",
                ha="center", va="bottom", fontsize=7.5)

    ax.set_ylim(0, max(costs) * 1.22)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "C8_weight_sweep.png"), dpi=300)
    plt.close(fig)


def make_c9_event_heap_timing():
    rows = _read_csv("exp4_heap_timing.csv")
    ns = [int(r["n"]) for r in rows]
    ins_m = [float(r["insert_mean_ms"]) for r in rows]
    ins_s = [float(r["insert_stddev_ms"]) for r in rows]
    ext_m = [float(r["extract_mean_ms"]) for r in rows]
    ext_s = [float(r["extract_stddev_ms"]) for r in rows]

    fig, ax = plt.subplots(figsize=(8.5, 4.5), dpi=300)
    ax.errorbar(ns, ins_m, yerr=ins_s, fmt="o-", capsize=4, lw=2, color="#2563EB", label="Push n events (O(n log n))")
    ax.errorbar(ns, ext_m, yerr=ext_s, fmt="s-", capsize=4, lw=2, color="#DC2626", label="Pop n events (O(n log n))")
    ax.set_xlabel("Event Count (n)")
    ax.set_ylabel("Mean Runtime (ms)")
    ax.set_title("Experiment 4: EventHeap Insert & Extract Scaling vs. n")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "C9_event_heap_timing.png"), dpi=300)
    plt.close(fig)


def main():
    make_c1_architecture()
    make_c2_state_machine()
    make_c3_bfs_dfs_time()
    make_c4_dij_astar_expanded()
    make_c5_dp_greedy_gap()
    make_c6_sorting_vs_n()
    make_c7_topk_speedup()
    make_c8_weight_sweep()
    make_c9_event_heap_timing()
    print("Generated 9 charts in", OUT_DIR)


if __name__ == "__main__":
    main()
