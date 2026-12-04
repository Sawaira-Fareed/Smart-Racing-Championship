"""
Capture real GUI screenshots directly from run.py (App) and verbatim terminal
evidence images into report/screenshots/ and report/terminal/.
"""
from __future__ import annotations

import os
import subprocess
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from run import App
from src.utils import constants as C

SS_DIR = os.path.join(ROOT, "report", "screenshots")
TERM_DIR = os.path.join(ROOT, "report", "terminal")
os.makedirs(SS_DIR, exist_ok=True)
os.makedirs(TERM_DIR, exist_ok=True)


def capture_gui_screenshots() -> list[str]:
    saved = []
    app = App()

    # A1: Main Menu (complete fade-in)
    mm = app.screens["main_menu"]
    for _ in range(35):
        mm.update(20)
    mm.draw()
    p = os.path.join(SS_DIR, "A1_main_menu.png")
    pygame.image.save(app.screen, p)
    saved.append(p)

    # A8: Instructions Modal on Main Menu
    mm.show_instructions = True
    mm.draw()
    p = os.path.join(SS_DIR, "A8_instructions.png")
    pygame.image.save(app.screen, p)
    saved.append(p)
    mm.show_instructions = False

    # A2: Circuit Select (Championship)
    app._handle_action("championship")
    cs = app.screens["track_select"]
    cs.update(16)
    cs.draw()
    p = os.path.join(SS_DIR, "A2_circuit_select.png")
    pygame.image.save(app.screen, p)
    saved.append(p)

    # A3: Track Explorer on Circuit 1
    app._handle_action("select:0")
    te = app.screens["track_explorer"]
    te.update(16)
    te.draw()
    p = os.path.join(SS_DIR, "A3_track_explorer.png")
    pygame.image.save(app.screen, p)
    saved.append(p)

    # A4: Track Explorer -> Plan Resources modal (target=6 shows more route nodes & pickups)
    te.target_id = 6
    te.run_all()
    te.open_resource_planner()
    te.draw()
    p = os.path.join(SS_DIR, "A4_plan_resources.png")
    pygame.image.save(app.screen, p)
    saved.append(p)
    te.show_resource_modal = False

    # A5: Racing Screen mid-race (Circuit 1 at ~18s so cars + nitro + oil spill event visible)
    app._open_racing(0)
    rs = app.screens["racing"]
    for _ in range(360):  # 360 * 50ms = 18.0s
        rs.update(50)
        if rs.engine.is_over():
            break
    rs.draw()
    p = os.path.join(SS_DIR, "A5_racing_mid_race.png")
    pygame.image.save(app.screen, p)
    saved.append(p)

    # A6: Algorithm Lab -> BFS -> SPACE twice (step=2)
    app._open_algorithm_lab()
    lab = app.screens["algorithm_lab"]
    for _ in range(2):
        lab.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    lab.draw()
    p = os.path.join(SS_DIR, "A6_algorithm_lab.png")
    pygame.image.save(app.screen, p)
    saved.append(p)

    # Extra A6b: Algorithm Lab -> Top-k at final step (shows horizontal box array + diagnostic panel)
    lab.algo_idx = 13  # Top-k is index 13 in ALGO_LIST
    lab._build_trace()
    lab.step = max(0, len(lab.trace) - 1)
    lab.draw()
    p = os.path.join(SS_DIR, "A6b_algorithm_lab_topk.png")
    pygame.image.save(app.screen, p)
    saved.append(p)

    # Extra A6c: Algorithm Lab -> Knapsack DP (DP table visualization)
    lab.algo_idx = 5  # Knapsack DP
    lab._build_trace()
    lab.step = max(0, len(lab.trace) - 1)
    lab.draw()
    p = os.path.join(SS_DIR, "A6c_algorithm_lab_knapsack.png")
    pygame.image.save(app.screen, p)
    saved.append(p)

    # Extra A6d: Algorithm Lab -> Prim MST
    lab.algo_idx = 8  # Prim MST
    lab._build_trace()
    lab.step = max(0, len(lab.trace) - 1)
    lab.draw()
    p = os.path.join(SS_DIR, "A6d_algorithm_lab_mst.png")
    pygame.image.save(app.screen, p)
    saved.append(p)

    # Extra A6e: Algorithm Lab -> Backtracking Track Generator
    lab.algo_idx = 9  # Backtracking
    lab._build_trace()
    lab.step = max(0, len(lab.trace) - 1)
    lab.draw()
    p = os.path.join(SS_DIR, "A6e_algorithm_lab_backtracking.png")
    pygame.image.save(app.screen, p)
    saved.append(p)

    # A7: Complete 3-race Championship -> Dashboard (human refuels at stations so all 4 racers finish)
    app2 = App()
    app2.mode = "championship"
    for c_idx in range(len(app2.track_paths)):
        app2._open_racing(c_idx)
        r_scr = app2.screens["racing"]
        for _ in range(12000):
            if r_scr.engine.is_over():
                break
            if r_scr.engine.can_human_refuel(0):
                r_scr.engine.request_human_refuel(0)
            r_scr.update(100)
        app2._finalize_race()
    dash = app2.screens["dashboard"]
    dash.draw()
    p = os.path.join(SS_DIR, "A7_dashboard.png")
    pygame.image.save(app2.screen, p)
    saved.append(p)

    pygame.quit()
    return saved


def _render_terminal_png(title_cmd: str, output_text: str, out_path: str, max_lines: int = 44) -> None:
    lines_raw = output_text.splitlines()
    if len(lines_raw) > max_lines:
        half = (max_lines - 2) // 2
        lines_raw = lines_raw[:half] + [f"... ({len(lines_raw) - max_lines + 2} lines omitted; full log in verify_report.txt) ..."] + lines_raw[-half:]

    display_lines = [f"PS E:\\DAA\\Smart-Racing-Championship> {title_cmd}", ""] + lines_raw

    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 15)
        font_hdr = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
        font_hdr = font

    line_h = 20
    pad_x, pad_y = 18, 16
    hdr_h = 34
    max_chars = max((len(ln) for ln in display_lines), default=60)
    img_w = max(860, min(1450, pad_x * 2 + max_chars * 9 + 20))
    img_h = hdr_h + pad_y * 2 + len(display_lines) * line_h

    img = Image.new("RGB", (img_w, img_h), (24, 24, 28))
    draw = ImageDraw.Draw(img)

    # Window title bar
    draw.rectangle([0, 0, img_w, hdr_h], fill=(42, 42, 48))
    for i, col in enumerate([(235, 87, 87), (242, 201, 76), (39, 174, 96)]):
        cx = 18 + i * 20
        draw.ellipse([cx - 5, hdr_h // 2 - 5, cx + 5, hdr_h // 2 + 5], fill=col)
    draw.text((84, 8), "Windows PowerShell — Smart Racing Championship Verification", font=font_hdr, fill=(220, 220, 225))

    y = hdr_h + pad_y
    for i, ln in enumerate(display_lines):
        if i == 0:
            col = (125, 211, 252)
        elif "PASSED" in ln or "OK" in ln or "True" in ln or "Wrote " in ln:
            col = (134, 239, 172)
        elif "REJECTED" in ln or "FAIL" in ln or "False" in ln:
            col = (252, 165, 165)
        else:
            col = (232, 232, 236)
        draw.text((pad_x, y), ln, font=font, fill=col)
        y += line_h

    img.save(out_path)


def _extract_verify_section(full_text: str, marker: str, next_marker: str | None) -> str:
    idx = full_text.find(marker)
    if idx < 0:
        return ""
    start = idx + len(marker)
    if next_marker:
        end = full_text.find(next_marker, start)
        if end >= 0:
            return full_text[start:end].strip()
    return full_text[start:].strip()


def capture_terminal_screenshots() -> list[str]:
    saved = []
    py = sys.executable

    # D1: Standalone test runs for the 5 core test files + full pytest summary
    standalone_tests = [
        ("D1_tests_graph.png", "python tests\\test_graph.py", [py, "tests/test_graph.py"]),
        ("D1_tests_bfs_dfs.png", "python tests\\test_bfs_dfs.py", [py, "tests/test_bfs_dfs.py"]),
        ("D1_tests_dijkstra_astar.png", "python tests\\test_dijkstra_astar.py", [py, "tests/test_dijkstra_astar.py"]),
        ("D1_tests_dp_greedy.png", "python tests\\test_dp_greedy.py", [py, "tests/test_dp_greedy.py"]),
        ("D1_tests_sorting.png", "python tests\\test_sorting.py", [py, "tests/test_sorting.py"]),
    ]
    for fname, cmd_str, cmd in standalone_tests:
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        out_p = os.path.join(TERM_DIR, fname)
        _render_terminal_png(cmd_str, res.stdout.strip(), out_p)
        saved.append(out_p)

    # D1_pytest_all137.png
    res_all = subprocess.run([py, "-m", "pytest", "tests/", "-v"], cwd=ROOT, capture_output=True, text=True)
    out_p = os.path.join(TERM_DIR, "D1_pytest_all137.png")
    _render_terminal_png("pytest tests\\ -v", res_all.stdout.strip(), out_p, max_lines=48)
    saved.append(out_p)

    # D2: check_circuits.py
    res_cc = subprocess.run([py, "tools/check_circuits.py"], cwd=ROOT, capture_output=True, text=True)
    out_p = os.path.join(TERM_DIR, "D2_check_circuits.png")
    _render_terminal_png("python tools\\check_circuits.py", res_cc.stdout.strip(), out_p)
    saved.append(out_p)

    # D3 & D4: Use exact captured output from verify_report.txt so CSVs & terminal match 100%
    with open(os.path.join(ROOT, "verify_report.txt"), "r", encoding="utf-8") as fh:
        vr = fh.read()

    sections = [
        ("D3_exp1.png", "python experiments\\exp1_bfs_dfs.py", "=== EXPERIMENT 1 ===", "=== EXPERIMENT 2 ==="),
        ("D3_exp2.png", "python experiments\\exp2_dijkstra_astar.py", "=== EXPERIMENT 2 ===", "=== EXPERIMENT 3 ==="),
        ("D3_exp3.png", "python experiments\\exp3_dp_greedy.py", "=== EXPERIMENT 3 ===", "=== EXPERIMENT 4 ==="),
        ("D3_exp4.png", "python experiments\\exp4_events_mst.py", "=== EXPERIMENT 4 ===", "=== EXPERIMENT 5 ==="),
        ("D3_exp5.png", "python experiments\\exp5_sorting.py", "=== EXPERIMENT 5 ===", "=== CHALLENGE 1 ==="),
        ("D4_challenge1.png", "python experiments\\challenge1_track_generation.py", "=== CHALLENGE 1 ===", "=== CHALLENGE 2 ==="),
        ("D4_challenge2.png", "python experiments\\challenge2_multi_objective.py", "=== CHALLENGE 2 ===", "=== CHALLENGE 3 ==="),
        ("D4_challenge3.png", "python experiments\\challenge3_live_topk.py", "=== CHALLENGE 3 ===", None),
    ]
    for fname, cmd_str, m1, m2 in sections:
        txt = _extract_verify_section(vr, m1, m2)
        out_p = os.path.join(TERM_DIR, fname)
        ml = 90 if fname == "D4_challenge2.png" else 48
        _render_terminal_png(cmd_str, txt, out_p, max_lines=ml)
        saved.append(out_p)

    return saved


def main():
    gui_files = capture_gui_screenshots()
    term_files = capture_terminal_screenshots()
    print(f"Captured {len(gui_files)} GUI screenshots and {len(term_files)} terminal captures.")


if __name__ == "__main__":
    main()
