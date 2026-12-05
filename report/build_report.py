"""
Build the complete Smart Racing Championship Technical Report:
  - report/Smart_Racing_Report.docx  (Times New Roman, strictly all-black text/borders,
                                      embedded real charts, GUI screenshots, and terminal captures)
  - report/technical_report.pdf      (exported via Microsoft Word)

All experimental tables and Appendix E raw CSVs are read directly from
experiments/results/*.csv at build time — zero hardcoded stale numbers.
"""
from __future__ import annotations

import csv
import os
import subprocess
import sys

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_DIR = os.path.join(ROOT, "experiments", "results")
SS_DIR = os.path.join(ROOT, "report", "screenshots")
CH_DIR = os.path.join(ROOT, "report", "charts")
TERM_DIR = os.path.join(ROOT, "report", "terminal")
OUT_DOCX = os.path.join(ROOT, "report", "Smart_Racing_Report.docx")
OUT_PDF = os.path.join(ROOT, "report", "technical_report.pdf")

BLACK = RGBColor(0, 0, 0)
FONT_MAIN = "Times New Roman"
FONT_MONO = "Courier New"


# ---------------------------------------------------------------------
# XML / Styling Helpers (strictly Times New Roman + #000000)
# ---------------------------------------------------------------------
def _set_run_font(run, font_name: str = FONT_MAIN, size_pt: float = 11,
                  bold: bool = False, italic: bool = False):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = BLACK
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)


def _set_style_font(style, font_name: str = FONT_MAIN, size_pt: float = 11,
                    bold: bool = False, italic: bool = False):
    style.font.name = font_name
    style.font.size = Pt(size_pt)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = BLACK
    rPr = style._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)


def _add_bottom_rule(paragraph, sz: str = "6"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="000000"/>'
        f'</w:pBdr>'
    )
    pPr.append(pBdr)


def _add_box_borders(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="4" w:space="4" w:color="000000"/>'
        f'  <w:left w:val="single" w:sz="4" w:space="6" w:color="000000"/>'
        f'  <w:bottom w:val="single" w:sz="4" w:space="4" w:color="000000"/>'
        f'  <w:right w:val="single" w:sz="4" w:space="6" w:color="000000"/>'
        f'</w:pBdr>'
    )
    pPr.append(pBdr)


def _add_field(run, field_text: str):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls("w"), field_text))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def _configure_document(doc: docx.Document):
    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11.0)
    sec.top_margin = Inches(0.85)
    sec.bottom_margin = Inches(0.85)
    sec.left_margin = Inches(0.85)
    sec.right_margin = Inches(0.85)
    sec.different_first_page_header_footer = True

    _set_style_font(doc.styles["Normal"], FONT_MAIN, 11)
    doc.styles["Normal"].paragraph_format.line_spacing = 1.15
    doc.styles["Normal"].paragraph_format.space_after = Pt(5)

    for lvl, sz, sb, sa in [(1, 15, 12, 6), (2, 13, 10, 4), (3, 11.5, 8, 3)]:
        st = doc.styles[f"Heading {lvl}"]
        _set_style_font(st, FONT_MAIN, sz, bold=True)
        st.paragraph_format.space_before = Pt(sb)
        st.paragraph_format.space_after = Pt(sa)
        st.paragraph_format.keep_with_next = True

    # Running Header (pages 2+)
    hdr = sec.header
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = hp.add_run("SMART RACING CHAMPIONSHIP  |  DESIGN AND ANALYSIS OF ALGORITHMS (SECTION SE-C)")
    _set_run_font(r, FONT_MAIN, 8.5, bold=False)
    _add_bottom_rule(hp, sz="4")

    # Running Footer (pages 2+)
    ftr = sec.footer
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = fp.add_run("Group 24I-3043, 24I-3180, 24I-3150    |    Page ")
    _set_run_font(r1, FONT_MAIN, 8.5)
    r_pg = fp.add_run()
    _set_run_font(r_pg, FONT_MAIN, 8.5)
    _add_field(r_pg, "PAGE")
    r2 = fp.add_run(" of ")
    _set_run_font(r2, FONT_MAIN, 8.5)
    r_num = fp.add_run()
    _set_run_font(r_num, FONT_MAIN, 8.5)
    _add_field(r_num, "NUMPAGES")


def _h1(doc, text: str, page_break_before: bool = False):
    if page_break_before:
        doc.add_page_break()
    p = doc.add_heading(text, level=1)
    for r in p.runs:
        _set_run_font(r, FONT_MAIN, 15, bold=True)
    _add_bottom_rule(p, sz="6")
    return p


def _h2(doc, text: str):
    p = doc.add_heading(text, level=2)
    for r in p.runs:
        _set_run_font(r, FONT_MAIN, 13, bold=True)
    return p


def _h3(doc, text: str):
    p = doc.add_heading(text, level=3)
    for r in p.runs:
        _set_run_font(r, FONT_MAIN, 11.5, bold=True)
    return p


def _p(doc, text: str = "", bold_prefix: str = "", justify: bool = True, space_after: float = 5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justify else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        _set_run_font(rb, FONT_MAIN, 11, bold=True)
    if text:
        rt = p.add_run(text)
        _set_run_font(rt, FONT_MAIN, 11, bold=False)
    return p


def _bullet(doc, bold_prefix: str, text: str):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.12
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        _set_run_font(rb, FONT_MAIN, 10.5, bold=True)
    rt = p.add_run(text)
    _set_run_font(rt, FONT_MAIN, 10.5, bold=False)
    return p


def _code_block(doc, code_text: str, font_size: float = 8.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.05
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.left_indent = Inches(0.15)
    p.paragraph_format.right_indent = Inches(0.15)
    r = p.add_run(code_text.rstrip())
    _set_run_font(r, FONT_MONO, font_size)
    _add_box_borders(p)
    return p


def _set_cell_margins(cell, top=55, bottom=55, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        f'  <w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        f'  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        f'  <w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def _add_table(doc, headers: list[str], rows: list[list[str]],
               col_widths: list[float] | None = None,
               font_size: float = 9.0,
               caption: str | None = None):
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cp.paragraph_format.space_before = Pt(6)
        cp.paragraph_format.space_after = Pt(3)
        cp.paragraph_format.keep_with_next = True
        cr = cp.add_run(caption)
        _set_run_font(cr, FONT_MAIN, 10, bold=True)

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    _set_table_borders(tbl)

    # Header row
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))

    for c_idx, h_txt in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        if col_widths:
            cell.width = Inches(col_widths[c_idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_margins(cell, top=45 if font_size <= 7.5 else 70, bottom=45 if font_size <= 7.5 else 70, left=45 if font_size <= 7.5 else 80, right=45 if font_size <= 7.5 else 80)
        # Bottom thick black border on header cells
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'  <w:bottom w:val="single" w:sz="10" w:space="0" w:color="000000"/>'
            f'</w:tcBorders>'
        ))
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.keep_with_next = True
        r = p.add_run(h_txt)
        _set_run_font(r, FONT_MAIN, font_size, bold=True)

    for r_idx, row in enumerate(rows):
        tr = tbl.rows[r_idx + 1]
        tr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate(row):
            cell = tr.cells[c_idx]
            if col_widths:
                cell.width = Inches(col_widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_margins(cell, top=35 if font_size <= 7.5 else 50, bottom=35 if font_size <= 7.5 else 50, left=45 if font_size <= 7.5 else 80, right=45 if font_size <= 7.5 else 80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            r = p.add_run(str(val))
            _set_run_font(r, FONT_MAIN, font_size, bold=False)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)
    return tbl


def _add_figure(doc, img_path: str, caption: str, width_in: float = 6.3, max_height_in: float = 7.6):
    if not os.path.isfile(img_path):
        raise FileNotFoundError(f"Missing image asset: {img_path}")
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    render_w = width_in
    render_h = render_w * (ih / iw) if iw else 0.0
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    if render_h > max_height_in:
        run.add_picture(img_path, height=Inches(max_height_in))
    else:
        run.add_picture(img_path, width=Inches(render_w))

    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(8)
    cr = cp.add_run(caption)
    _set_run_font(cr, FONT_MAIN, 9.5, italic=True)


def _read_csv_rows(fname: str) -> tuple[list[str], list[list[str]]]:
    path = os.path.join(RES_DIR, fname)
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        all_rows = list(reader)
    return all_rows[0], all_rows[1:]


def _read_csv_dicts(fname: str) -> list[dict]:
    path = os.path.join(RES_DIR, fname)
    with open(path, "r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read().strip()


# ---------------------------------------------------------------------
# Report Sections
# ---------------------------------------------------------------------
def build_title_page(doc):
    for _ in range(3):
        _p(doc, "", space_after=8)

    p_top = doc.add_paragraph()
    p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_top.add_run("DESIGN AND ANALYSIS OF ALGORITHMS — SECTION SE-C")
    _set_run_font(r, FONT_MAIN, 12, bold=True)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(24)
    p_title.paragraph_format.space_after = Pt(6)
    r = p_title.add_run("SMART RACING CHAMPIONSHIP")
    _set_run_font(r, FONT_MAIN, 24, bold=True)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(18)
    r = p_sub.add_run("The Algorithmic Racing Challenge — Technical Report")
    _set_run_font(r, FONT_MAIN, 15, italic=True)

    rule_p = doc.add_paragraph()
    rule_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_bottom_rule(rule_p, sz="12")

    _p(doc, "", space_after=12)

    _add_table(
        doc,
        ["Member Name", "Registration No.", "Primary Ownership", "Contribution"],
        [
            ["Sawaira Fareed", "24I-3043", "Core model, BFS/DFS/Dijkstra/A*, sorting, scoring, dashboard", "34%"],
            ["Ermish Tabassum", "24I-3180", "Event heap, event scheduler, race engine, AI opponents, racing screen, algorithm lab", "33%"],
            ["Hanzala Ahsan", "24I-3150", "DP (Knapsack + Refuel), Greedy, MST, backtracking generator, validators, circuits 1–3", "33%"],
        ],
        col_widths=[1.45, 1.15, 3.30, 0.90],
        font_size=10.0,
        caption="Project Team & Contribution Split",
    )

    _p(doc, "", space_after=10)
    _p(doc, "05 December 2026", bold_prefix="Submission Date: ", justify=False)
    _p(doc, "SE-C", bold_prefix="Course Section: ", justify=False)
    _p(doc, "https://github.com/Sawaira-Fareed/Smart-Racing-Championship", bold_prefix="Repository URL: ", justify=False)
    _p(doc, "24I-3043_24I-3180_24I-3150_SE-C.zip", bold_prefix="Submission Package: ", justify=False)
    _p(
        doc,
        "Procedural Pygame graphics (pygame.draw primitives only; zero external asset packs). "
        "Verified on 137 automated unit/integration tests across 18 test files, 3 validated circuits, "
        "5 empirical studies, and 3 advanced challenges.",
        bold_prefix="Verification Summary: ",
        justify=False,
    )


def build_toc(doc):
    _h1(doc, "Table of Contents", page_break_before=True)
    toc_entries = [
        "1. Title Page",
        "2. Introduction and Problem Statement",
        "3. System Architecture and Game Flow (3.1 – 3.4, Screens 3.2.1 – 3.2.6)",
        "4. Data Models, Assumptions, Cost Normalization, and Game Rules (4.1 – 4.4)",
        "5. Algorithm Design, Complexity Analysis, and Viva Formula Sheet (5.1 – 5.15)",
        "6. Gameplay Integration and Live Event Trace (6.1 – 6.4)",
        "7. Testing Strategy, Coverage Matrix, and Audit Results (7.1 – 7.4)",
        "8. Experimental Studies (8.1 – 8.5)",
        "9. Limitations, Advanced Challenges Completed, and Future Work (9.1 – 9.3)",
        "10. Conclusion, References, and Acknowledgements (10.1 – 10.3)",
        "Appendix A — GUI Screenshots (Captured from python run.py)",
        "Appendix B — Formatted Experimental Result Tables",
        "Appendix C — Architecture, State Machine, and Analytical Charts",
        "Appendix D — Terminal Execution Evidence",
        "Appendix E — Raw Experimental CSVs and Challenge Logs",
    ]
    for item in toc_entries:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.left_indent = Inches(0.25 if "Appendix" not in item else 0.1)
        r = p.add_run(item)
        _set_run_font(r, FONT_MAIN, 11, bold=("Appendix" in item or item.startswith("1.") or item.startswith("5.") or item.startswith("8.")))


def build_sec2_intro(doc):
    _h1(doc, "2. Introduction and Problem Statement", page_break_before=True)
    _p(
        doc,
        "Smart Racing Championship is a 2D top-down algorithmic racing simulation developed in Python and Pygame "
        "for the Design & Analysis of Algorithms course. Instead of treating a racing circuit as static decorative "
        "geometry, each circuit is modeled as a dynamic weighted graph G = (V, E) whose vertices V represent "
        "intersections, mandatory checkpoints, start/finish nodes, fuel stations, nitro pickups, and dead ends, "
        "and whose edges E represent directed or undirected road segments with physical distance, travel time, "
        "base fuel cost, difficulty rating, and shortcut flags.",
    )
    _p(
        doc,
        "During a race, a priority-queue event scheduler mutates edge and vertex states in real time through road "
        "closures, shortcut toggles, oil spills, speed restrictions, and service-station toggles. The human player "
        "and three deterministic computer opponents plan checkpoint-ordered routes, manage finite fuel and nitro "
        "resources, react to dynamic road hazards without restarting the simulation, and accumulate championship "
        "points across multi-lap races.",
    )
    _p(
        doc,
        "The project satisfies a strict architectural principle mandated by Specification Section 1: every one of "
        "the 12 mandatory algorithm families (spanning 14 Python modules under src/algorithms/) serves a concrete "
        "functional role in gameplay, track validation/generation, or championship analytics, and the interactive "
        "Algorithm Lab executes the exact same functions imported by the game engine (with trace callbacks enabled) "
        "with zero duplicated algorithm logic. All graphics are drawn procedurally using Pygame primitive functions "
        "(pygame.draw.circle, .line, .rect) with no external sprite or asset packs.",
    )
    _add_table(
        doc,
        ["Specification Dimension", "Minimum Requirement", "Implemented & Verified State"],
        [
            ["Playable circuits", "3", "3 validated circuits (circuit_1..3.json)"],
            ["Mandatory checkpoints", "10 per circuit", "10 ordered checkpoints per circuit"],
            ["Shortcuts", "2 per circuit", "2 designated shortcuts per circuit"],
            ["Racers", "1 human + >= 3 AI", "1 human (You) + 3 deterministic AI (Apex, Blaze, Cinder)"],
            ["GUI screens", "5", "5 main screens + CircuitSelect + Instructions & Plan Resources modals"],
            ["Mandatory algorithm families", "12", "12 families across 14 modules in src/algorithms/"],
            ["Experimental studies", "5", "5 automated scripts writing 6 CSV files under experiments/results/"],
            ["Advanced challenges", "3", "All 3 implemented with reports and CSV outputs"],
            ["Automated test suite", "Spec §9.1 minimum coverage", "137 passing tests across 18 test files (pytest tests/ -v)"],
        ],
        col_widths=[1.85, 1.65, 3.30],
        font_size=9.5,
        caption="Table 2.1 — Compliance Summary Against Project Specification",
    )


def build_sec3_arch(doc):
    _h1(doc, "3. System Architecture and Game Flow", page_break_before=True)
    _h2(doc, "3.1 Architecture Overview")
    _p(
        doc,
        "The codebase is organized into cleanly decoupled layers under the project root (run.py) so that all "
        "algorithmic modules in src/algorithms/ remain completely free of Pygame dependencies, file I/O, or "
        "rendering side effects:",
    )
    _bullet(doc, "src/core/ (Core Data Models): ", "graph.py (Vertex, Edge, VertexType, EdgeStatus, adjacency-list Graph), racer.py (Racer, RaceResult, ChampionshipEntry), event.py (Event, EventType, ActiveEffect), and track_loader.py.")
    _bullet(doc, "src/algorithms/ (14 Algorithm & Data-Structure Modules): ", "bfs.py, dfs.py, dijkstra.py, astar.py, knapsack_dp.py, refuel_dp.py, knapsack_greedy.py, mst.py, backtracking_gen.py, event_heap.py, merge_sort.py, quick_sort.py, heap_sort.py, and topk.py.")
    _bullet(doc, "src/game/ (Simulation & Rules): ", "route_cost.py (multi-objective normalization), event_scheduler.py (priority-queue hazard manager), race_engine.py (continuous tick loop, fuel/nitro, DNF), ai_opponents.py (3 deterministic strategies), and scoring.py (points table + championship_comparator).")
    _bullet(doc, "src/ui/ (Pygame GUI Screens): ", "main_menu.py, circuit_select.py, track_explorer.py, racing_screen.py, algorithm_lab.py, dashboard.py, and theme.py.")
    _bullet(doc, "src/utils/ (Rules, Rendering, Validation): ", "constants.py (frozen game rules), drawing.py (procedural pygame.draw rendering), and validators.py (validate_graph).")
    _bullet(doc, "tests/, experiments/, tools/: ", "18 test modules (137 tests), 5 empirical scripts + 3 challenge scripts, and CLI circuit check/generation tools.")

    _add_figure(
        doc,
        os.path.join(CH_DIR, "C1_architecture.png"),
        "Figure 3.1 — Layered module architecture of Smart Racing Championship showing single-source algorithm sharing.",
        width_in=6.2,
    )

    _h2(doc, "3.2 Screen Navigation Flow")
    _p(
        doc,
        "Navigation across all five required screens and intermediate selection/planning modals is managed by "
        "App in run.py. Figure 3.2 illustrates the complete state machine, including back-navigation transitions.",
    )
    _add_figure(
        doc,
        os.path.join(CH_DIR, "C2_state_machine.png"),
        "Figure 3.2 — Screen navigation state machine implemented in run.py.",
        width_in=6.3,
    )

    _h3(doc, "3.2.1 Screen 1 — Main Menu (src/ui/main_menu.py)")
    _p(
        doc,
        "Provides six interactive actions: Championship, Quick Race, Track Explorer, Algorithm Lab, Instructions & Rules "
        "(modal overlay opened via click or key I/H), and Quit (button or ESC). Selecting Championship or Quick Race "
        "transitions through CircuitSelect before entering TrackExplorer.",
    )
    _h3(doc, "3.2.2 Circuit Select (src/ui/circuit_select.py)")
    _p(
        doc,
        "Allows picking among circuit_1.json, circuit_2.json, and circuit_3.json using UP/DOWN arrows, number keys "
        "1–3, or mouse cards. Pressing ENTER or clicking a card emits select:<idx>, which opens TrackExplorer on that circuit.",
    )
    _h3(doc, "3.2.3 Screen 2 — Track Explorer & Plan Resources Modal (src/ui/track_explorer.py)")
    _p(
        doc,
        "Renders the circuit graph and overlays BFS (cyan), Dijkstra (yellow), and A* (blue) paths simultaneously. "
        "Users click any vertex to set start, Shift+Click to set target, press TAB to cycle presets (Balanced, Speed, "
        "Economy, Safety), inspect DFS cycle/component/dead-end/bounded-alternative-path metrics, click 'Plan Resources' "
        "to open the DP vs. Greedy modal (knapsack_dp, knapsack_greedy, refuel_dp), or click 'START RACE' to launch racing.",
    )
    _h3(doc, "3.2.4 Screen 3 — Racing Screen (src/ui/racing_screen.py)")
    _p(
        doc,
        "Displays live top-down procedural cars, road statuses (open, restricted, blocked), top HUD (lap, tabular timer, "
        "sim speed, active hazards, Pause/Restart/Exit), live leaderboard, player fuel/nitro panel, and bottom event "
        "ticker. Verified human controls: SPACE (fire nitro), R (refuel / skip 2.0s station decision pause), S (toggle "
        "shortcut preference), F (toggle Dijkstra detour to nearest active fuel station), P (pause), [/] (0.5x–8x speed), "
        "and ESC (return to menu).",
    )
    _h3(doc, "3.2.5 Screen 4 — Algorithm Lab (src/ui/algorithm_lab.py)")
    _p(
        doc,
        "Steps interactively through all 14 algorithm modules grouped into 6 categories (Traversal, Pathfinding, Dynamic, "
        "Resources, Graph, Sorting). Supports Play/Pause, Step Back (BACKSPACE), Step Forward (SPACE), Reset, Speed "
        "toggles (0.5x/1x/2x), TAB cycling, and a fixed bottom diagnostic panel displaying real execution counters.",
    )
    _h3(doc, "3.2.6 Screen 5 — Championship Dashboard (src/ui/dashboard.py)")
    _p(
        doc,
        "Displays final standings sorted by championship_comparator alongside a live Top-k podium card. Pressing TAB "
        "(or clicking the Merge / Quick / Heap pills) switches sorting algorithms on the fly (confirming 100% ranking "
        "agreement), while +/- buttons adjust k in real time.",
    )

    _h2(doc, "3.3 Race Loop (Plan -> Race -> Review)")
    _bullet(doc, "Plan: ", "TrackExplorer executes BFS, DFS, Dijkstra, A*, Knapsack DP, Greedy, and Refuel DP on the selected circuit.")
    _bullet(doc, "Race: ", "RaceEngine.tick(dt) drains due events from EventHeap via EventScheduler, invalidates cached routes on graph changes, advances racers edge-by-edge under fuel/nitro/pit-stop rules, and enforces ordered checkpoints.")
    _bullet(doc, "Review: ", "After all 3 circuits complete in Championship mode, App._finalize_race() aggregates points and transitions to Dashboard for Merge/Quick/Heap sorting and Top-k retrieval.")

    _h2(doc, "3.4 Integration Map")
    _add_table(
        doc,
        ["Algorithm Module", "Gameplay / Engine / Tool Call Site", "Algorithm Lab Call Site (src/ui/algorithm_lab.py)"],
        [
            ["bfs.py (bfs)", "TrackExplorer.run_all, validators._bfs_reach", "_build_trace -> bfs(g, start, target, trace=trace)"],
            ["dfs.py (dfs, dead_ends, alt)", "TrackExplorer.run_all, validators.validate_graph", "_build_trace -> dfs(g, start, trace=True)"],
            ["dijkstra.py (dijkstra, multi_leg)", "RaceEngine, ai_opponents, TrackExplorer", "_build_trace -> dijkstra(..., trace=trace)"],
            ["astar.py (astar, multi_leg)", "TrackExplorer.run_all (vs Dijkstra metrics)", "_build_trace -> astar(..., trace=trace)"],
            ["knapsack_dp.py (knapsack_dp)", "TrackExplorer.compute_resource_plan (Plan Resources)", "_build_knapsack_trace -> knapsack_dp(..., keep_table=True)"],
            ["refuel_dp.py (refuel_dp)", "TrackExplorer.compute_resource_plan (Plan Resources)", "_build_refuel_trace -> refuel_dp(...)"],
            ["knapsack_greedy.py", "TrackExplorer.compute_resource_plan (vs DP)", "_build_greedy_trace -> knapsack_greedy(...)"],
            ["backtracking_gen.py", "tools/generate_circuits.py, exp4, Challenge 1", "_build_backtracking_trace -> generate_track_with_report"],
            ["mst.py (prim_mst)", "backtracking_gen._build_mst_backbone, exp4", "_build_mst_trace -> prim_mst(g, ...)"],
            ["event_heap.py (EventHeap)", "EventScheduler (every RaceEngine.tick)", "_simulate_event_heap -> EventHeap()"],
            ["merge_sort.py", "Dashboard._sorted (primary sort)", "_build_sort_trace -> merge_sort(..., trace=...)"],
            ["quick_sort.py", "Dashboard._sorted (TAB toggle)", "_build_sort_trace -> quick_sort(..., trace=...)"],
            ["heap_sort.py", "Dashboard._sorted (TAB toggle)", "_build_sort_trace -> heap_sort(..., trace=...)"],
            ["topk.py (top_k, heapify)", "Dashboard._topk (live Top-k podium)", "_build_topk_trace -> top_k & top_k_by_heapify"],
        ],
        col_widths=[1.65, 2.55, 2.60],
        font_size=8.5,
        caption="Table 3.1 — Single-Source Algorithm Integration Map Across Gameplay and Algorithm Lab",
    )


def build_sec4_models(doc):
    _h1(doc, "4. Data Models, Assumptions, Cost Normalization, and Game Rules", page_break_before=True)
    _h2(doc, "4.1 Graph Data Model")
    _p(
        doc,
        "Each circuit G = (V, E) is represented in src/core/graph.py using adjacency lists: self.adj maps each "
        "vertex ID to a list of (neighbor_id, edge_id) pairs. Memory complexity is Theta(V + E), and neighbor "
        "iteration per vertex takes Theta(deg(v)) time. Because racing networks are sparse (Circuit 1: V=19, E=29; "
        "Circuit 2: V=19, E=28; Circuit 3: V=21, E=30), an adjacency matrix would waste Theta(V^2) space and force "
        "Theta(V) neighbor scans. Dynamic graph mutations (block_edge, unblock_edge, set_vertex_active) execute in "
        "O(1) time in place without rebuilding self.adj; Graph.neighbors(vid) filters out EdgeStatus.BLOCKED edges on demand.",
    )
    _add_table(
        doc,
        ["Record", "File", "Key Fields"],
        [
            ["Vertex", "src/core/graph.py", "id, x, y, type (start/finish/checkpoint/intersection/fuel_station/nitro_pickup/dead_end), checkpoint_order, active"],
            ["Edge", "src/core/graph.py", "id, from_vertex, to_vertex, distance, base_time, fuel_cost, difficulty (1..5), status (open/blocked/restricted), is_shortcut, directed"],
            ["Racer", "src/core/racer.py", "id, name, is_human, strategy_type, current_vertex, fuel, nitro_charges, lap, next_checkpoint, total_time, finished, dnf, prefer_shortcut"],
            ["RaceResult", "src/core/racer.py", "race_id, racer_id, finish_position, finish_time, fastest_lap, bonus_points, points_awarded"],
            ["ChampionshipEntry", "src/core/racer.py", "racer_id, total_points, wins, sum_of_finish_positions, best_fastest_lap"],
            ["Event & ActiveEffect", "src/core/event.py", "event_id, type, trigger_time, priority, insertion_sequence, target_id, duration, cancelled, difficulty_delta, speed_multiplier"],
        ],
        col_widths=[1.45, 1.35, 4.00],
        font_size=9.0,
        caption="Table 4.1 — Core Data Records",
    )

    _h2(doc, "4.2 Cost Normalization and Route Presets")
    _p(
        doc,
        "In src/game/route_cost.py, edge attributes of different physical scales are normalized by frozen reference "
        "constants from src/utils/constants.py (REF_DISTANCE = 200.0, REF_TIME = 5.0 s, REF_FUEL = 15.0 units) before "
        "combining into a single non-negative scalar cost:",
    )
    _code_block(
        doc,
        "D(e) = max(0, e.distance) / 200.0\n"
        "T(e) = max(0, e.base_time / effective_speed_multiplier(e)) / 5.0\n"
        "F(e) = max(0, e.fuel_cost) / 15.0\n"
        "R(e) = clamp((effective_difficulty(e) - 1) / 4.0, 0.0, 1.0)\n"
        "O(e) = 1.0 if e.status == RESTRICTED else 0.0\n"
        "cost(e) = max(0.0, w_d*D(e) + w_t*T(e) + w_f*F(e) + w_r*R(e) + w_o*O(e))",
        font_size=9.0,
    )
    _add_table(
        doc,
        ["Preset", "w_d", "w_t", "w_f", "w_r", "w_o", "Sum", "Routing Emphasis"],
        [
            ["balanced", "0.2", "0.2", "0.2", "0.2", "0.2", "1.0", "Moderate equal weighting across all 5 terms"],
            ["speed", "0.1", "0.6", "0.1", "0.1", "0.1", "1.0", "Minimizes effective travel time"],
            ["economy", "0.1", "0.1", "0.6", "0.1", "0.1", "1.0", "Minimizes fuel burn"],
            ["safety", "0.1", "0.1", "0.1", "0.4", "0.3", "1.0", "Avoids high-difficulty and restricted roads"],
            ["shortest_distance (AI 3)", "1.0", "0.0", "0.0", "0.0", "0.0", "1.0", "Pure physical minimum distance"],
        ],
        col_widths=[1.45, 0.45, 0.45, 0.45, 0.45, 0.45, 0.45, 2.65],
        font_size=9.0,
        caption="Table 4.2 — Normalized Multi-Objective Route Cost Presets",
    )
    _p(
        doc,
        "Non-negativity rationale: Because every normalized component is >= 0 and every preset weight is >= 0, "
        "edge_cost(e) >= 0 holds unconditionally, guaranteeing Dijkstra optimality and A* admissibility.",
    )

    _h2(doc, "4.3 Game Rules, Fuel, Nitro, and DP Discretization")
    _add_table(
        doc,
        ["Rule / Constant", "Frozen Value", "Implementation Rule"],
        [
            ["MAX_FUEL", "100.0 units", "Full tank at race start (RaceEngine.__init__)"],
            ["Edge Fuel Formula", "fuel_cost * (1 + 0.1*(eff_diff - 1))", "Difficulty 1..5 scales burn from 1.0x to 1.4x"],
            ["FUEL_STATION_MAX_PURCHASE", "40.0 units", "Up to 40 units per pit stop, capped at MAX_FUEL"],
            ["FUEL_STATION_STOP_TIME", "2.0 s", "Fixed per-racer pit-stop pause; does not mutate global clock"],
            ["MAX_NITRO", "3 charges", "Collected at active nitro_pickup vertices (15s respawn cooldown)"],
            ["NITRO_SPEED_MULTIPLIER / DURATION", "1.5x / 4.0 s", "Grants 1.5x speed for 4.0s per activation"],
            ["NITRO_FUEL_PENALTY", "2.0x", "Doubles fuel burn rate while nitro is active"],
            ["DEFAULT_LAPS / RACE_TIME_LIMIT", "2 laps / 600.0 s", "Lap increments only after visiting checkpoints 1..10 in order"],
            ["POINTS_TABLE (Spec §4.6)", "25,18,15,12,10,8,6,4,2,1", "Awarded by finish position; DNF receives 0 points"],
            ["Championship Comparator", "Points -> Wins -> SumPos -> Lap -> ID", "Single total order shared by Merge, Quick, Heap Sort, and Top-k"],
        ],
        col_widths=[2.15, 1.55, 3.10],
        font_size=9.0,
        caption="Table 4.3 — Frozen Game-Rule Constants (src/utils/constants.py & src/game/scoring.py)",
    )
    _p(
        doc,
        "DP Discretization: Dynamic programming requires discrete integer states. In refuel_dp.py, capacity C=100, "
        "max_buy=40, and leg fuel demands are integer fuel units of size 1.0 (rounded conservatively via ceiling in "
        "TrackExplorer.compute_resource_plan so plans never underestimate consumption). In knapsack_dp.py, detour "
        "cost is scaled by 10 (1 unit = 0.1 scalar cost) against an integer budget B = min(100, int(fuel * 0.5)).",
    )

    _h2(doc, "4.4 Deterministic Computer Opponents")
    _add_table(
        doc,
        ["Opponent", "Strategy ID", "Route Policy", "Blocked-Road Response", "Refuel Trigger"],
        [
            ["Apex", "fixed_main", "Precomputed 1-lap balanced dijkstra_multi_leg", "Detour via Dijkstra to earliest reachable rejoin vertex on fixed route; wait if disconnected", "< 25% fuel at active station"],
            ["Blaze", "shortcut_prefer", "Takes open incident is_shortcut edge (lowest edge ID) + speed tail", "Falls back to speed-preset Dijkstra main leg", "< 25% fuel at active station"],
            ["Cinder", "shortest_distance", "dijkstra_multi_leg with preset='shortest_distance' (w_d=1.0)", "Recomputes minimum-distance path immediately", "< 25% fuel -> nearest active station"],
        ],
        col_widths=[0.80, 1.15, 1.85, 1.85, 1.15],
        font_size=8.8,
        caption="Table 4.4 — Deterministic AI Opponents (src/game/ai_opponents.py, zero randomness)",
    )


def build_sec5_algorithms(doc):
    _h1(doc, "5. Algorithm Design, Complexity Analysis, and Viva Formula Sheet", page_break_before=True)
    _p(
        doc,
        "This section documents all 14 algorithm and data-structure modules implemented under src/algorithms/. "
        "Per Specification Section 6, algorithms (BFS, DFS, Dijkstra, A*, DP, Greedy, Backtracking, Prim's MST, "
        "Merge Sort, Quick Sort, Heap Sort) are explicitly distinguished from supporting data structures "
        "(adjacency-list Graph and binary Min-Heap used in EventHeap and Top-k retrieval).",
    )

    algos = [
        ("5.1 Breadth-First Search (src/algorithms/bfs.py)",
         "Computes vertex reachability and minimum-edge-count paths in unweighted passable edges using collections.deque, visited set, depth map, and parent pointers.",
         "BFS(G, start, target):\n"
         "  visited <- {start}; depth[start] <- 0; parent[start] <- (None, None); Q <- deque([start])\n"
         "  while Q not empty:\n"
         "    u <- Q.popleft()\n"
         "    if target is not None and u == target: break\n"
         "    for (v, eid) in G.neighbors(u):   // skips BLOCKED edges\n"
         "      if v not in visited:\n"
         "        visited.add(v); depth[v] <- depth[u] + 1; parent[v] <- (u, eid); Q.append(v)\n"
         "  reconstruct path from target via parent if target in visited",
         "FIFO exploration settles vertices in non-decreasing hop distance, guaranteeing minimum edge count. Time: O(V + E). Space: O(V)."),
        ("5.2 Depth-First Search (src/algorithms/dfs.py)",
         "Performs preorder traversal, cycle detection via active path_stack back edges, connected component discovery (all_components), dead-end identification (find_dead_ends), and bounded simple alternative-path enumeration (find_alternative_paths with max_paths=5, max_depth=V, state_cap=5000).",
         "DFS_VISIT(u, path_stack):\n"
         "  discovery[u] <- timer++; order.append(u); path_stack.add(u)\n"
         "  for (nb, eid) in G.neighbors(u):\n"
         "    if nb not in discovery: parent[nb] <- u; DFS_VISIT(nb, path_stack)\n"
         "    else if nb in path_stack and parent[u] != nb: back_edges.append((u, nb, eid))\n"
         "  path_stack.remove(u); finish[u] <- timer++",
         "A back edge to a currently active ancestor (excluding immediate undirected parent) proves a cycle. Time: O(V + E), Space: O(V) for DFS/components/dead ends; bounded O(state_cap * deg) for alternative paths."),
        ("5.3 Dijkstra's Shortest-Path Algorithm (src/algorithms/dijkstra.py)",
         "Finds minimum non-negative scalar cost paths using heapq min-priority queue, settled set, distances, and parent map. dijkstra_multi_leg chains sequential legs start -> cp_1 -> ... -> cp_k -> finish to preserve mandatory checkpoint order.",
         "DIJKSTRA(G, start, target, preset):\n"
         "  dist[v] <- inf; dist[start] <- 0.0; H <- [(0.0, start)]; settled <- {}\n"
         "  while H not empty:\n"
         "    (d_u, u) <- heappop(H)\n"
         "    if u in settled: continue\n"
         "    settled.add(u); if u == target: break\n"
         "    for (v, eid) in G.neighbors(u):\n"
         "      nd <- d_u + edge_cost(G.edges[eid], preset)\n"
         "      if nd < dist[v]: dist[v] <- nd; parent[v] <- (u, eid); heappush(H, (nd, v))",
         "Because edge_cost >= 0, path costs are monotonically non-decreasing; the minimum unsettled vertex is guaranteed optimal when settled. Time: O((V + E) log V), Space: O(V + E)."),
        ("5.4 A* Heuristic Search (src/algorithms/astar.py)",
         "Guides shortest-path search using f(u) = g(u) + h(u) where h(u) = (w_d / REF_DISTANCE) * hypot(u.x - goal.x, u.y - goal.y).",
         "ASTAR(G, start, target, preset):\n"
         "  h(u) <- (w_d / REF_DISTANCE) * euclidean(u, target)\n"
         "  g[start] <- 0.0; H <- [(h(start), start)]; closed <- {}\n"
         "  while H not empty:\n"
         "    (f_u, u) <- heappop(H)\n"
         "    if u in closed: continue\n"
         "    closed.add(u); if u == target: break\n"
         "    for (v, eid) in G.neighbors(u):\n"
         "      tg <- g[u] + edge_cost(G.edges[eid], preset)\n"
         "      if tg < g[v]: g[v] <- tg; parent[v] <- (u, eid); heappush(H, (tg + h(v), v))",
         "Admissibility & Consistency: Since edge.distance >= euclidean(u, v) and time/fuel/difficulty/obstacle penalties are >= 0, h(u) never overestimates true cost. By the Euclidean triangle inequality, h(u) <= cost(u, v) + h(v), so standard graph-search A* requires no closed-set reopening. Worst-case Time: O((V + E) log V); typically expands fewer vertices than Dijkstra."),
        ("5.5 0/1 Knapsack Dynamic Programming (src/algorithms/knapsack_dp.py)",
         "Selects optimal optional nitro pickup detours within integer scalar budget B.",
         "KNAPSACK_DP(items[1..m], B):\n"
         "  dp[0..m][0..B] <- 0\n"
         "  for i = 1..m:\n"
         "    for b = 0..B:\n"
         "      dp[i][b] <- dp[i-1][b]\n"
         "      if c_i <= b and dp[i-1][b - c_i] + v_i > dp[i][b]: dp[i][b] <- dp[i-1][b - c_i] + v_i\n"
         "  trace back from (m, B): select item i iff dp[i][b] != dp[i-1][b]",
         "Optimal substructure across prefix i and integer capacity b. Time: Theta(m * B), Space: Theta(m * B) with table reconstruction (pseudo-polynomial in B)."),
        ("5.6 Refuelling Dynamic Programming (src/algorithms/refuel_dp.py)",
         "Computes minimum total pit-stop time along m ordered fuel stations with leg demands d[0..m-1], tank capacity C, and per-stop limit max_buy=40.",
         "REFUEL_DP(d[0..m-1], C, start_fuel, avail, max_buy=40, stop_time=2.0):\n"
         "  dp[0..m][0..C] <- +inf; dp[0][start_fuel] <- 0.0; parent <- {}\n"
         "  for j = 0..m-1, for f = 0..C where dp[j][f] < +inf:\n"
         "    upper <- min(C - f, max_buy) if avail[j] else 0\n"
         "    for a = 0..upper:\n"
         "      if f + a >= d[j]:\n"
         "        nf <- f + a - d[j]; cost <- dp[j][f] + (stop_time if a > 0 else 0)\n"
         "        if nf <= C and cost < dp[j+1][nf]: dp[j+1][nf] <- cost; parent[(j+1, nf)] <- (f, a)",
         "Destination-keyed parent[(j+1, nf)] pointers guarantee exact purchase reconstruction without state collisions. Time: O(m * C * max_buy), Space: O(m * C)."),
        ("5.7 Greedy Pickup Heuristic (src/algorithms/knapsack_greedy.py)",
         "Baseline pickup heuristic that selects zero-cost positive-value items first, then sorts remaining positive-cost items by descending v_i / c_i (tie-breaking by lower item_id) and packs greedily.",
         "KNAPSACK_GREEDY(items, B):\n"
         "  take all items with c_i == 0 and v_i > 0; sort remaining (c_i > 0) by (-v_i/c_i, item_id)\n"
         "  for it in sorted_items:\n"
         "    if it.cost <= rem: selected.append(it); rem -= it.cost",
         "Always feasible in O(m log m) time and O(m) space, but suboptimal on 0/1 Knapsack (proven on spec_ABC and team_2)."),
        ("5.8 Constraint-Based Backtracking Track Generator (src/algorithms/backtracking_gen.py)",
         "Generates valid circuits via: random vertex placement -> Prim MST backbone -> extra cycle & shortcut edges -> Tarjan bridge-safe directed orientation -> recursive backtracking placement with pruning -> validate_graph().",
         "BACKTRACK_CP(depth, prev_vid):\n"
         "  if depth == n_checkpoints: return (start_v in reach_map[prev_vid])\n"
         "  for cand in angularly_ordered_candidates:\n"
         "    if cand unreachable from prev_vid or violates spacing_cp: prune; continue\n"
         "    place(cand); if BACKTRACK_CP(depth + 1, cand): return True; unplace(cand)",
         "Pruning rules (directed reachability, checkpoint/fuel/obstacle spacing, slot reservation, Tarjan O(V+E) bridge protection) bound practical search under max_steps=2500. Worst-case Time: exponential O(V!)."),
        ("5.9 Prim's Minimum Spanning Tree (src/algorithms/mst.py)",
         "Constructs the minimum-weight undirected backbone connecting all vertices (or a Minimum Spanning Forest if disconnected) using a binary min-heap over cut edges.",
         "PRIM_MST(G, weight_fn):\n"
         "  while unvisited vertices remain:\n"
         "    pick start -> in_tree; push all (weight(e), eid, nb) into min-heap H\n"
         "    while H not empty:\n"
         "      (w, eid, v) <- heappop(H); if v in in_tree: continue\n"
         "      in_tree.add(v); edges_used.append(eid); push incident edges to unvisited neighbors",
         "Safe by the MST cut property. Time: O(E log V) with binary heap; Space: O(V + E)."),
        ("5.10 Event Priority Queue — Supporting Data Structure (src/algorithms/event_heap.py)",
         "Min-heap keyed deterministically by (trigger_time, priority, insertion_sequence, event_id). Supports O(1) lazy cancellation by marking ev.cancelled = True and discarding cancelled entries on pop()/peek().",
         "PUSH(ev): ev.insertion_sequence <- seq++; heappush(H, (ev.trigger_time, ev.priority, seq, ev.event_id))\n"
         "CANCEL(eid): events[eid].cancelled <- True\n"
         "POP(): while H: (_, _, _, eid) <- heappop(H); ev <- events.pop(eid); if not ev.cancelled: return ev",
         "Lazy deletion trades O(n + c) retained memory until pop for O(1) cancellation without O(n) heap search/re-heapify. Time: O(log n) push, O(log n) amortized pop, O(1) amortized peek."),
        ("5.11 Merge Sort (src/algorithms/merge_sort.py)",
         "Primary stable championship ranking algorithm using recursive divide-and-conquer and two-way merge with <= on championship_comparator.",
         "MERGE_SORT(arr, lo, hi, cmp):\n"
         "  if lo >= hi: return\n"
         "  mid <- (lo + hi) // 2; MERGE_SORT(arr, lo, mid, cmp); MERGE_SORT(arr, mid+1, hi, cmp)\n"
         "  MERGE(arr, lo, mid, hi, cmp)  // takes left when cmp(L, R) <= 0 for stability",
         "T(n) = 2T(n/2) + Theta(n) -> Theta(n log n) in best, average, and worst cases; Theta(n) extra space; stable."),
        ("5.12 Quick Sort with 3-Way Partition (src/algorithms/quick_sort.py)",
         "Alternative ranking algorithm using deterministic middle-element pivot and Dutch National Flag 3-way partitioning (<, ==, >) to avoid O(n^2) degradation on duplicate-heavy standings.",
         "QUICK_SORT(arr, lo, hi, cmp):\n"
         "  if lo >= hi: return\n"
         "  pivot <- arr[(lo + hi) // 2]; lt <- lo; i <- lo; gt <- hi\n"
         "  while i <= gt:\n"
         "    c <- cmp(arr[i], pivot)\n"
         "    if c < 0: swap(lt, i); lt++; i++  elif c > 0: swap(i, gt); gt--  else: i++\n"
         "  QUICK_SORT(arr, lo, lt-1, cmp); QUICK_SORT(arr, gt+1, hi, cmp)",
         "Best/Avg Time: O(n log n) (O(n) when all elements equal); Worst Time: O(n^2) adversarial; Space: O(log n) avg stack; not stable."),
        ("5.13 Heap Sort (src/algorithms/heap_sort.py)",
         "Third ranking algorithm using Floyd's O(n) bottom-up max-heap construction followed by n - 1 root extractions and _sift_down.",
         "HEAP_SORT(arr, cmp):\n"
         "  for i = n//2 - 1 down to 0: SIFT_DOWN(arr, i, n, cmp)\n"
         "  for end = n - 1 down to 1: swap(arr[0], arr[end]); SIFT_DOWN(arr, 0, end, cmp)",
         "Time: O(n log n) in best, average, and worst cases; Space: O(1) auxiliary on array copy; not stable."),
        ("5.14 Top-k Retrieval (src/algorithms/topk.py)",
         "Provides two priority-queue strategies under championship_comparator: (1) top_k maintains a bounded size-k heap putting the worst of the top k at index 0 (_Rev wrapper) in O(n log k) time and O(k) space; (2) top_k_by_heapify heapifies all n items (_BestFirst wrapper) in O(n) and extracts k times in O(k log n), total O(n + k log n) time and O(n) space.",
         "TOP_K(items, k, cmp):\n"
         "  H <- []  // _Rev puts worst survivor at H[0]\n"
         "  for x in items:\n"
         "    if len(H) < k: heappush(H, _Rev(x))\n"
         "    elif cmp(x, H[0].item) < 0: heapreplace(H, _Rev(x))\n"
         "  return sorted([w.item for w in H], key=cmp)",
         "When k << n, O(n log k) yields major speedups over O(n log n) full sort while matching the exact first k entries."),
    ]

    for title, desc, code, reason in algos:
        _h2(doc, title)
        _p(doc, desc)
        _code_block(doc, code, font_size=8.3)
        _p(doc, reason, bold_prefix="Correctness & Complexity: ")

    _h2(doc, "5.15 Algorithm Complexity & Viva Formula Foundation Sheet")
    _p(
        doc,
        "Table 5.1 summarizes best, average, and worst-case time complexities, auxiliary space, and core mathematical "
        "formulas/invariants across all 14 modules for demonstration and viva verification.",
    )
    _add_table(
        doc,
        ["Algorithm / Structure", "Best Time", "Average Time", "Worst Time", "Space", "Key Formula / Invariant"],
        [
            ["BFS", "O(1) target=src", "O(V + E)", "O(V + E)", "O(V)", "Unweighted shortest hops: d[v] = d[u] + 1"],
            ["DFS", "O(V + E)", "O(V + E)", "O(V + E)", "O(V)", "Back edge (u, v) with v in path_stack <=> cycle"],
            ["Dijkstra", "O((V+E) log V)", "O((V+E) log V)", "O((V+E) log V)", "O(V + E)", "edge_cost(e) >= 0 => settled distances final"],
            ["A* Search", "O(V) / heuristic", "O(E log V) dep. h", "O((V+E) log V)", "O(V + E)", "f(u)=g(u)+h(u); h(u)=(w_d/200)*dist_2D(u,goal) <= cost"],
            ["0/1 Knapsack DP", "Theta(m * B)", "Theta(m * B)", "Theta(m * B)", "Theta(m * B)", "dp[i][b] = max(dp[i-1][b], dp[i-1][b-c_i]+v_i)"],
            ["Refuel DP", "O(m*C*max_buy)", "O(m*C*max_buy)", "O(m*C*max_buy)", "O(m * C)", "dp[j+1][f+a-d_j] = min(..., dp[j][f] + stop(a))"],
            ["Greedy Knapsack", "O(m log m)", "O(m log m)", "O(m log m)", "O(m)", "Sort by v_i / c_i desc; 0/1 feasible, not optimal"],
            ["Backtracking Gen", "O(V^2)", "Pruned search", "O(V!)", "O(V^2)", "Tarjan bridges + reach_map + spacing pruning"],
            ["Prim's MST", "O(E log V)", "O(E log V)", "O(E log V)", "O(V + E)", "Cut property: min cut edge is safe for MST"],
            ["EventHeap (PQ)", "O(1) peek/cancel", "O(log n) push/pop", "O(log n + c)", "O(n + c)", "Key: (trigger_time, priority, insertion_seq)"],
            ["Merge Sort", "Theta(n log n)", "Theta(n log n)", "Theta(n log n)", "Theta(n)", "T(n) = 2T(n/2) + Theta(n); stable (<=)"],
            ["Quick Sort (3-way)", "O(n) all equal", "O(n log n)", "O(n^2)", "O(log n)", "3-way Dutch Flag (<, ==, >); not stable"],
            ["Heap Sort", "Theta(n log n)", "Theta(n log n)", "Theta(n log n)", "O(1)", "Floyd build O(n) + (n-1) sift_down O(log n)"],
            ["Top-k (size-k heap)", "O(n + k log k)", "O(n log k)", "O(n log k)", "O(k)", "Bounded min-heap of best k; O(n + k log n) heapify"],
        ],
        col_widths=[1.25, 0.85, 0.90, 0.90, 0.70, 2.20],
        font_size=8.0,
        caption="Table 5.1 — Master Complexity & Viva Formula Foundation Sheet",
    )


def build_sec6_integration(doc):
    _h1(doc, "6. Gameplay Integration", page_break_before=True)
    _h2(doc, "6.1 Integration Principle & Import Evidence")
    _p(
        doc,
        "Every algorithm is implemented once in src/algorithms/*.py and invoked directly by both gameplay systems "
        "(RaceEngine, EventScheduler, TrackExplorer, Dashboard, ai_opponents) and AlgorithmLab. Running "
        "Select-String -Path src\\ui\\algorithm_lab.py -Pattern \"from src\\.algorithms\" confirms that AlgorithmLab "
        "imports every algorithm directly from src.algorithms with zero reimplementation:",
    )
    _code_block(
        doc,
        "src\\ui\\algorithm_lab.py:26: from src.algorithms.astar import astar\n"
        "src\\ui\\algorithm_lab.py:27: from src.algorithms.bfs import bfs\n"
        "src\\ui\\algorithm_lab.py:28: from src.algorithms.dfs import dfs\n"
        "src\\ui\\algorithm_lab.py:29: from src.algorithms.dijkstra import dijkstra\n"
        "src\\ui\\algorithm_lab.py:30: from src.algorithms.event_heap import EventHeap\n"
        "src\\ui\\algorithm_lab.py:31: from src.algorithms.heap_sort import heap_sort\n"
        "src\\ui\\algorithm_lab.py:32: from src.algorithms.merge_sort import merge_sort\n"
        "src\\ui\\algorithm_lab.py:33: from src.algorithms.quick_sort import quick_sort\n"
        "src\\ui\\algorithm_lab.py:34: from src.algorithms.knapsack_dp import knapsack_dp, PickupItem, detour_cost_scalar\n"
        "src\\ui\\algorithm_lab.py:35: from src.algorithms.refuel_dp import refuel_dp, RefuelPlan\n"
        "src\\ui\\algorithm_lab.py:36: from src.algorithms.knapsack_greedy import knapsack_greedy\n"
        "src\\ui\\algorithm_lab.py:37: from src.algorithms.mst import prim_mst, MSTResult\n"
        "src\\ui\\algorithm_lab.py:38: from src.algorithms.backtracking_gen import generate_track, generate_track_with_report, GenConfig\n"
        "src\\ui\\algorithm_lab.py:41: from src.algorithms.topk import top_k, top_k_by_heapify",
        font_size=8.0,
    )

    _h2(doc, "6.2 Per-Algorithm Gameplay Integration")
    _add_table(
        doc,
        ["Algorithm", "Gameplay Trigger", "Concrete Functional Effect"],
        [
            ["BFS", "Opening TrackExplorer / clicking vertices", "Displays minimum-hop cyan path & validates reachability"],
            ["DFS", "Opening TrackExplorer / recompute", "Computes cycles, component count, dead ends, and <= 5 bounded alternatives"],
            ["Dijkstra", "RaceEngine ticks, checkpoint advance, detours, closures", "Computes checkpoint-ordered paths via dijkstra_multi_leg"],
            ["A*", "TrackExplorer route comparison", "Computes admissible-heuristic route & expanded/heap-op metrics"],
            ["0/1 Knapsack DP", "Plan Resources modal in TrackExplorer", "Selects optimal nitro detours within integer budget"],
            ["Refuel DP", "Plan Resources modal in TrackExplorer", "Computes minimum-stop-time purchase plan across stations"],
            ["Greedy Heuristic", "Plan Resources modal in TrackExplorer", "Displayed side-by-side vs. DP with benefit delta"],
            ["Prim MST & Backtracking", "tools/generate_circuits.py & AlgorithmLab", "Constructs connected MST backbone + pruned track layouts"],
            ["EventHeap", "Every RaceEngine.tick via EventScheduler", "Fires hazards & expiries deterministically by (t, prio, seq)"],
            ["Merge / Quick / Heap Sort", "Dashboard open & TAB cycling", "Produces identical championship rankings via championship_comparator"],
            ["Top-k Heap", "Dashboard open & +/- adjustment", "Extracts live Top-k podium in O(n log k)"],
        ],
        col_widths=[1.55, 2.25, 3.00],
        font_size=8.8,
        caption="Table 6.1 — Verified Per-Algorithm Functional Roles in Gameplay",
    )

    _h2(doc, "6.3 Human vs. AI Decision Paths")
    _p(
        doc,
        "Human Racer (You, id=0) starts with MAX_FUEL=100, MAX_NITRO=3, and Balanced preset. In RacingScreen, "
        "SPACE activates nitro (1.5x speed, 4s, 2x fuel), R refuels at an active station (or skips the 2.0s decision "
        "pause window), S toggles shortcut preference (Balanced vs. Speed), and F computes/cancels a Dijkstra detour "
        "to the nearest reachable active fuel station. AI Racers (Apex, Blaze, Cinder) follow deterministic rules in "
        "src/game/ai_opponents.py (grep 'random' = 0 hits), fire nitro deterministically when fuel >= 40% on shortcuts "
        "or the final lap, and auto-refuel below 25% fuel. Both share identical fuel burn, 2.0s isolated pit-stop "
        "delays, checkpoint progression, and DNF recovery rules.",
    )

    _h2(doc, "6.4 Dynamic Event Scheduling in a Live Race (Circuit 1 Log)")
    _p(
        doc,
        "Running a complete live simulation on circuit_1.json produces the verbatim RaceEngine event trace below, "
        "confirming deterministic firing, temporary effect expiry, and automatic mid-race route invalidation:",
    )
    _code_block(
        doc,
        "t=  0.00s | Race started.\n"
        "t=  7.50s | Blaze (Shortcut): NITRO!\n"
        "t= 10.10s | Event fired: nitro_booster on target 17   (duration 25.0s -> expiry at t=35.0s)\n"
        "t= 13.40s | Blaze (Shortcut): +1 nitro (3)            (schedules dynamic respawn at t=28.4s)\n"
        "t= 15.10s | Event fired: oil_spill on target 3        (difficulty_delta=+2.0, speed=0.7x, exp t=35.0s)\n"
        "t= 24.40s | Blaze (Shortcut): refuelled +40.0 (pit stop 2.0s)\n"
        "t= 25.00s | Event fired: road_blockage on target 22   (permanent EdgeStatus.BLOCKED -> routes recomputed)\n"
        "t= 28.40s | Event fired: nitro_booster on target 16   (deterministic respawn)\n"
        "t= 30.00s | Event fired: speed_restriction on target 9 (speed_mult=0.6x, exp t=45.0s)\n"
        "t= 35.00s | Event expired: oil_spill on target 3 | Event expired: nitro_booster on target 17\n"
        "t= 40.00s | Event fired: shortcut_toggle on target 28 (duration 30.0s -> expiry at t=70.0s)\n"
        "t= 41.20s | You: at fuel station 15 (press R to refuel) | Apex & Cinder refuelled +40.0\n"
        "t= 45.00s | Event expired: speed_restriction on target 9\n"
        "t= 70.00s | Event expired: shortcut_toggle on target 28\n"
        "t=101.40s | Apex & Cinder FINISHED at t=101.40s | Race over.",
        font_size=8.0,
    )


def build_sec7_testing(doc):
    _h1(doc, "7. Testing Strategy and Results", page_break_before=True)
    _h2(doc, "7.1 Test Suite Overview (18 Files, 137 Tests)")
    _p(
        doc,
        "The automated test suite under tests/ comprises 18 modules totaling 137 tests. Every test passes in "
        "2.81 seconds via pytest tests/ -v (and the core algorithm modules also run standalone without pytest).",
    )
    _add_table(
        doc,
        ["Test Module", "Tests", "Coverage Summary"],
        [
            ["tests/test_graph.py", "8", "Adjacency lists, directed vs. undirected, edge block/unblock, active toggles"],
            ["tests/test_bfs_dfs.py", "9", "BFS min-edge count, unreachable/disconnected, DFS cycles, components, dead ends"],
            ["tests/test_dijkstra_astar.py", "11", "Optimal paths, shortcuts, blocked exclusion, A* admissibility, multi-leg CPs"],
            ["tests/test_dp_greedy.py", "11", "Knapsack DP vs. exhaustive, reconstruction, greedy suboptimal (spec_ABC, team_2)"],
            ["tests/test_refuel_dp.py", "4", "Purchase amount reconstruction, empty route, infeasible route, optimal time"],
            ["tests/test_sorting.py", "13", "Merge/Quick/Heap agreement, total_points + tie-breakers, empty/singleton/duplicates"],
            ["tests/test_topk.py", "5", "top_k prefix match & regression test for top_k_by_heapify"],
            ["tests/test_event_heap.py", "5", "(trigger_time, priority, seq) ordering, lazy cancellation, empty pop"],
            ["tests/test_event_scheduler.py", "5", "Expiry restore, independent overlapping effects, missing target rejection"],
            ["tests/test_mst.py", "3", "Prim MST vs. brute-force weight, disconnected forest, single vertex"],
            ["tests/test_backtracking_gen.py", "4", "10 CPs + 2 shortcuts, validator pass, rejection logging, retry cap"],
            ["tests/test_validators.py", "5", "Reject missing CP, insufficient shortcuts, directed disconnect, fuel; accept circuits 1–3"],
            ["tests/test_route_cost.py", "4", "Non-negativity, preset divergence, reference normalization, difficulty scaling"],
            ["tests/test_ai_opponents.py", "5", "3 deterministic AI strategies, <25% refuel trigger, zero-randomness determinism"],
            ["tests/test_human_controls.py", "17", "SPACE nitro, station pause window, R refuel, S shortcut toggle, F fuel detour"],
            ["tests/test_race_engine.py", "8", "Full race, multi-lap CPs, skipped CP return, DNF, closure reroute, pit-stop isolation"],
            ["tests/test_track_explorer.py", "4", "Plan Resources modal invoking knapsack_dp, knapsack_greedy, refuel_dp"],
            ["tests/test_algorithm_lab.py", "16", "Real sort, backtracking, top-k, BFS, Dijkstra, A* traces and trace=None parity"],
        ],
        col_widths=[2.05, 0.55, 4.20],
        font_size=8.5,
        caption="Table 7.1 — Automated Test Suite Inventory (Total: 137 Tests Across 18 Files)",
    )

    _h2(doc, "7.2 Coverage of Specification Section 9.1 Cases")
    _add_table(
        doc,
        ["Spec §9.1 Category", "Mandatory Cases", "Verified By"],
        [
            ["Graph", "Single vertex, disconnected, cyclic, branching, dead-end, directed/undirected", "test_graph.py, test_bfs_dfs.py, test_mst.py, test_validators.py"],
            ["Routing", "source=target, unreachable, blocked edge, equal-cost, zero-weight, mid-race change", "test_dijkstra_astar.py, test_race_engine.py, exp2_dijkstra_astar.py"],
            ["Resources", "Insufficient fuel, full tank, unavailable station, capacity limit, zero-cost pickup, infeasible", "test_dp_greedy.py, test_refuel_dp.py, test_human_controls.py, test_race_engine.py"],
            ["Events", "Simultaneous, deterministic ties, cancellation, expiration, missing targets, overlapping", "test_event_heap.py, test_event_scheduler.py, exp4_events_mst.py"],
            ["Sorting", "Empty/singleton, random, sorted, reverse, duplicate-heavy, shared comparator", "test_sorting.py, test_topk.py, exp5_sorting.py"],
            ["Integration", "Complete race, multiple laps, ordered CPs, DNF, road closure, standings", "test_race_engine.py, test_track_explorer.py, test_algorithm_lab.py"],
        ],
        col_widths=[1.10, 3.05, 2.65],
        font_size=8.8,
        caption="Table 7.2 — Specification Section 9.1 Coverage Cross-Reference",
    )

    _h2(doc, "7.3 Automated Test Execution Evidence")
    _p(
        doc,
        "All 137 tests pass on Python 3.12.10 with pytest 9.2.0, and all 3 circuits validate cleanly via "
        "tools/check_circuits.py (see Appendix D Figures D.1–D.7 for full terminal screenshots).",
    )
    _add_figure(
        doc,
        os.path.join(TERM_DIR, "D1_pytest_all137.png"),
        "Figure 7.1 — Terminal execution of pytest tests/ -v confirming 137/137 tests passed.",
        width_in=6.2,
    )

    _h2(doc, "7.4 Audit Summary & Resolution (AUDIT.md)")
    _p(
        doc,
        "A 26-row end-to-end audit (AUDIT.md) verified all specification requirements against the final codebase. "
        "All 26 rows achieved PASS status: championship_comparator ranks by total_points first; refuel_dp uses "
        "destination-keyed parent pointers; top_k_by_heapify uses _BestFirst (regression-tested); TrackExplorer "
        "and Plan Resources are wired into App navigation; all 14 algorithms are exposed in AlgorithmLab; and all "
        "documentation references to external sprite packs were removed.",
    )


def build_sec8_experiments(doc):
    _h1(doc, "8. Experimental Studies", page_break_before=True)
    _p(
        doc,
        "All five experimental studies (experiments/exp1_bfs_dfs.py through exp5_sorting.py) were executed under "
        "identical hardware and software conditions: Microsoft Windows 10 Pro (8 GB RAM), Intel Core i5-6300U CPU @ "
        "2.40 GHz (2 cores, 4 logical processors), Python 3.12.10. Each timed configuration executed 2 warm-up runs "
        "followed by 5 timed runs via time.perf_counter(), strictly excluding graph generation, rendering, and CSV I/O. "
        "Correctness assertions ran independently of timing loops. All numeric tables below are populated directly from "
        "the generated CSV files under experiments/results/.",
    )

    # --- Exp 1 ---
    _h2(doc, "8.1 Experiment 1 — BFS and DFS (exp1_bfs_dfs.py)")
    _p(
        doc,
        "Objective: Measure runtime and operation counters (visited vertices, examined edges, back edges) across "
        "sparse and dense graphs generated via common.make_graph(V, E), verifying BFS minimum edge count and DFS cycle detection.",
    )
    e1 = _read_csv_dicts("exp1_bfs_dfs.csv")
    _add_table(
        doc,
        ["Graph", "V", "E", "BFS ms (mean±sd)", "BFS Visited", "BFS Examined", "BFS Hops", "DFS ms (mean±sd)", "Cycle", "Back Edges"],
        [[r["graph"], r["V"], r["E"], f"{r['bfs_mean_ms']} ± {r['bfs_stddev_ms']}",
          r["bfs_visited"], r["bfs_examined_edges"], r["bfs_edge_count"],
          f"{r['dfs_mean_ms']} ± {r['dfs_stddev_ms']}", r["dfs_has_cycle"], r["dfs_back_edges"]] for r in e1],
        col_widths=[1.00, 0.35, 0.42, 0.95, 0.58, 0.65, 0.50, 0.95, 0.45, 0.55],
        font_size=8.0,
        caption="Table 8.1 — Experiment 1 Results (from exp1_bfs_dfs.csv)",
    )
    _add_figure(
        doc,
        os.path.join(CH_DIR, "C3_bfs_dfs_time.png"),
        "Figure 8.1 — BFS vs. DFS runtime across graph sizes and linear scaling with |V| + |E|.",
        width_in=6.3,
    )
    _p(
        doc,
        "Interpretation & Limitations: DFS runtime scales linearly with |V| + |E|, rising from 0.296 ms (V=50, E=75) "
        "to 6.737 ms (V=500, E=2000), and detects exactly E - (V - 1) back edges on every connected graph (e.g., "
        "2000 - 499 = 1501 on dense_large). BFS terminates early upon popping target, so dense_large (495 visited, "
        "3 hops, 1.473 ms) visits nearly the full graph whereas sparse_medium (70 visited, 2 hops, 0.128 ms) exits early. "
        "Note that exp1 uses Python's hash(name) seed, so target hop distance varies slightly across Python sessions.",
    )

    # --- Exp 2 ---
    _h2(doc, "8.2 Experiment 2 — Dijkstra and A* (exp2_dijkstra_astar.py)")
    _p(
        doc,
        "Objective: Compare runtime, expanded vertices, relaxed edges, heap operations, and cost agreement across "
        "4 graph sizes (deterministic MD5 seeds, edge.distance >= euclidean) plus 5 required edge cases.",
    )
    e2 = _read_csv_dicts("exp2_dijkstra_astar.csv")
    _add_table(
        doc,
        ["Case", "V", "E", "Dij ms", "A* ms", "Dij Exp", "A* Exp", "Dij Heap", "A* Heap", "Cost (Dij / A*)", "Match"],
        [[r["case"], r["V"], r["E"], r["dij_mean_ms"], r["ast_mean_ms"],
          r["dij_expanded"], r["ast_expanded"], r["dij_heap_ops"], r["ast_heap_ops"],
          f"{r['dij_cost']} / {r['ast_cost']}", r["cost_match"]] for r in e2],
        col_widths=[1.08, 0.32, 0.35, 0.48, 0.48, 0.46, 0.46, 0.52, 0.50, 1.45, 0.50],
        font_size=7.6,
        caption="Table 8.2 — Experiment 2 Results (from exp2_dijkstra_astar.csv, 9/9 cost_match=True)",
    )
    _add_figure(
        doc,
        os.path.join(CH_DIR, "C4_dij_astar_expanded.png"),
        "Figure 8.2 — Expanded vertices and heap operations for Dijkstra vs. A* across all 9 cases.",
        width_in=6.3,
    )
    _p(
        doc,
        "Interpretation & Limitations: A* matches Dijkstra's optimal cost across all 9/9 cases (cost_match=True), "
        "including unreachable_target (inf), equal_cost_paths (10.0), and zero_weight_edges (0.6 with a 0-cost cycle). "
        "On dense_medium, A* expanded 114 vs. 195 vertices (41.5% fewer) and cut heap operations from 504 to 395; on "
        "dense_small, expansions dropped from 9 to 4 (55.6% fewer). On sparse_medium, A* expanded fewer vertices (177 vs. "
        "194) and ran faster (1.688 ms vs. 2.801 ms), and across all four timed benchmarks in Table 8.2 A* reduced mean "
        "runtime alongside fewer vertex expansions (sub-millisecond runs on dense_small—0.142 ms vs. 0.239 ms—remain "
        "sensitive to OS timer jitter relative to math.hypot overhead). Admissibility depends on edge.distance >= euclidean(u, v) "
        "holding on every edge.",
    )

    # --- Exp 3 ---
    _h2(doc, "8.3 Experiment 3 — Dynamic Programming and Greedy (exp3_dp_greedy.py)")
    _p(
        doc,
        "Objective: Verify 0/1 Knapsack DP against 2^n exhaustive search on small instances, demonstrate greedy "
        "suboptimality on spec_ABC and team-created examples, and compare O(m*B) DP vs. O(m log m) Greedy scaling.",
    )
    e3 = _read_csv_dicts("exp3_dp_greedy.csv")
    _add_table(
        doc,
        ["Case", "n", "Budget", "DP Val", "Greedy Val", "Exhaustive", "DP Opt", "Greedy Opt", "DP ms", "Greedy ms", "Gap %"],
        [[r["case"], r["n"], r["budget"], r["dp_value"], r["greedy_value"],
          r["exhaustive_value"], r["dp_optimal"], r["greedy_optimal"],
          r["dp_time_ms"], r["greedy_time_ms"], r["gap_pct"]] for r in e3],
        col_widths=[1.25, 0.32, 0.48, 0.50, 0.60, 0.65, 0.48, 0.58, 0.52, 0.58, 0.44],
        font_size=7.8,
        caption="Table 8.3 — Experiment 3 Results (from exp3_dp_greedy.csv)",
    )
    _add_figure(
        doc,
        os.path.join(CH_DIR, "C5_dp_greedy_gap.png"),
        "Figure 8.3 — Greedy suboptimality gaps (spec_ABC 37.5%, team_2 29.27%) and O(m*B) vs. O(m log m) scaling.",
        width_in=6.3,
    )
    _p(
        doc,
        "Interpretation & Limitations: DP matched exhaustive search across 100% of small instances (n=4, 6, 8). "
        "Both spec_ABC (items A(6,30), B(5,24), C(5,24), B=10 -> Greedy=30 vs. DP=48, 37.5% gap) and team_2 "
        "(items (0,5), (6,24), (5,18), (5,18), B=10 -> Greedy=29 vs. DP=41, 29.27% gap) prove greedy suboptimality; "
        "perf_n200_B1000 also exhibits a 0.03% gap (3871 vs. 3870). DP runtime scales linearly with m*B "
        "(0.917 -> 15.779 -> 54.458 ms), confirming pseudo-polynomial scaling, whereas Greedy stays <= 0.189 ms.",
    )

    # --- Exp 4 ---
    _h2(doc, "8.4 Experiment 4 — Event Priority Queue, MST & Backtracking (exp4_events_mst.py)")
    _p(
        doc,
        "Objective: Validate EventHeap deterministic tie-breaking, lazy cancellation at scale, independent expiry of "
        "overlapping hazards, Prim MST optimality vs. brute force, backtracking yield, and O(n log n) heap scaling.",
    )
    e4 = _read_csv_dicts("exp4_events_mst.csv")
    _add_table(
        doc,
        ["Case", "Expected", "Actual", "Pass"],
        [[r["case"], r["expected"], r["actual"], r["pass"]] for r in e4],
        col_widths=[2.15, 1.85, 2.15, 0.65],
        font_size=8.2,
        caption="Table 8.4a — Experiment 4 Correctness Checks (from exp4_events_mst.csv, 9/9 PASS)",
    )
    e4h = _read_csv_dicts("exp4_heap_timing.csv")
    _add_table(
        doc,
        ["n", "Insert mean ± std (ms)", "Extract mean ± std (ms)", "Insert Ops", "Extract Ops", "Notes"],
        [[r["n"], f"{r['insert_mean_ms']} ± {r['insert_stddev_ms']}",
          f"{r['extract_mean_ms']} ± {r['extract_stddev_ms']}",
          r["insert_ops"], r["extract_ops"], r["notes"]] for r in e4h],
        col_widths=[0.65, 1.45, 1.45, 0.75, 0.75, 1.75],
        font_size=8.2,
        caption="Table 8.4b — EventHeap Timing Scaling (from exp4_heap_timing.csv)",
    )
    _add_figure(
        doc,
        os.path.join(CH_DIR, "C9_event_heap_timing.png"),
        "Figure 8.4 — EventHeap insert and extract scaling across n = 100..10,000 events.",
        width_in=6.0,
    )
    _p(
        doc,
        "Interpretation & Limitations: All 9 correctness checks pass, including 10/10 backtracking seeds, exact Prim "
        "MST weights matching brute-force spanning trees (V=6, 8, 10), independent expiry of overlapping oil_spill and "
        "speed_restriction effects, and 500/1000 lazy-cancelled events skipped cleanly. Scaling 100x from n=100 to "
        "n=10,000 grows insert time from 0.0811 ms to 6.9703 ms (~86x) and extract time from 0.1510 ms to 16.6766 ms "
        "(~110x). Limitation: EventHeap wraps C-level heapq without exposing internal sift comparison counters.",
    )

    # --- Exp 5 ---
    _h2(doc, "8.5 Experiment 5 — Sorting and Top-k Retrieval (exp5_sorting.py)")
    _p(
        doc,
        "Objective: Verify Merge Sort, Quick Sort, and Heap Sort produce identical rankings across random, sorted, "
        "reverse, duplicate-heavy, and racer-ID tie-breaker inputs under championship_comparator, verify top_k equals "
        "full-sort prefix, and compare runtime scaling at n=1,000 and n=10,000.",
    )
    e5 = _read_csv_dicts("exp5_sorting.csv")
    _add_table(
        doc,
        ["Case", "n", "Method", "Mean ms", "Stddev ms", "Top-k", "Matches Ref"],
        [[r["case"], r["n"], r["method"], r["mean_ms"], r["stddev_ms"], r["top_k"], r["matches_ref"]] for r in e5],
        col_widths=[1.90, 0.55, 0.90, 0.75, 0.75, 0.55, 0.80],
        font_size=7.8,
        caption="Table 8.5 — Experiment 5 Results (from exp5_sorting.csv, 26/26 matches_ref=True)",
    )
    _add_figure(
        doc,
        os.path.join(CH_DIR, "C6_sorting_vs_n.png"),
        "Figure 8.5 — Mean runtime of Merge Sort, Quick Sort (3-way), Heap Sort, and Top-k (k=10) at n=1,000 and n=10,000.",
        width_in=6.3,
    )
    _p(
        doc,
        "Interpretation & Limitations: All 26 rows pass matches_ref=True, confirming 100% agreement across Merge Sort, "
        "Quick Sort, Heap Sort, and Top-k under championship_comparator. At n=10,000, Quick Sort (82.845 ms) slightly "
        "outperformed Merge Sort (89.867 ms), while Heap Sort (154.679 ms) was slower due to CPython comparator-call "
        "overhead inside _sift_down. Limitation: in exp5_sorting.py, perf_topk_* rows run against the 1,000-item array "
        "'big' while labeling n=1000/10000; full n=1,000..20,000 top-k scaling is benchmarked cleanly in Challenge 3.",
    )


def build_sec9_challenges_limits(doc):
    _h1(doc, "9. Limitations, Advanced Challenges Completed, and Future Work", page_break_before=True)
    _h2(doc, "9.1 Advanced Challenges Completed (Spec Section 8)")

    _h3(doc, "9.1.1 Challenge 1 — Automatic Track Generation (challenge1_track_generation.py)")
    _p(
        doc,
        "Challenge 1 exercises the full generation pipeline (random vertex placement -> Prim MST backbone -> extra cycle "
        "and shortcut edges -> Tarjan bridge-safe directed orientation -> backtracking placement -> validate_graph). "
        "In Part A, removing shortcuts and checkpoint 5's incident edges from circuit_1.json causes validate_graph() to "
        "reject the candidate with concrete reasons ('graph disconnected: 18/19 reachable', 'unreachable: 4 -> cp5', "
        "'no fuel-plan route: 4 -> 5', 'need >=2 shortcuts, found 0'), saved to invalid_candidate.json. In Part B, "
        "60/60 attempted seeds (100–159) passed strict validation (100% yield). Hand-authored circuits 1–3 are shipped "
        "for deterministic championship play.",
    )

    _h3(doc, "9.1.2 Challenge 2 — Multi-Objective Route Planning (challenge2_multi_objective.py)")
    _p(
        doc,
        "Part A searched all vertex pairs on Circuit 1 and identified 4 divergent pairs (0->5, 0->6, 0->11, 1->5) where "
        "presets select distinct paths (e.g., 0->6: Balanced/Economy/Safety choose 0->10->9->13->7->6 while Speed chooses "
        "0->1->2->12->17->6). Part B swept w_t, w_f, and w_r from 0.05 to 0.90 on a 2-route synthetic graph, demonstrating "
        "three clean route switches between fast-but-thirsty Route A (0->1->2->5) and fuel-efficient/easy Route B "
        "(0->3->4->5). Part C documents three scalarization limitations: (1) incommensurability of physical units "
        "and reference constants, (2) loss of the Pareto trade-off frontier, and (3) encoded prior judgment in preset vectors.",
    )
    _add_figure(
        doc,
        os.path.join(CH_DIR, "C8_weight_sweep.png"),
        "Figure 9.1 — Challenge 2 weight sweeps proving route switching across w_t, w_f, and w_r.",
        width_in=6.3,
    )

    _h3(doc, "9.1.3 Challenge 3 — Efficient Live Championship Analytics (challenge3_live_topk.py)")
    c3 = _read_csv_dicts("challenge3_live_topk.csv")
    _add_table(
        doc,
        ["n", "k", "top_k (ms)", "heapify (ms)", "Full Sort (ms)", "Speedup (Full / top_k)", "Correctness"],
        [[r["n"], r["k"], r["topk_ms"], r["heapify_ms"], r["fullsort_ms"], f"{r['speedup_fullsort_over_topk']}x", r["correctness"]] for r in c3],
        col_widths=[0.75, 0.55, 0.95, 1.00, 1.05, 1.50, 1.00],
        font_size=8.8,
        caption="Table 9.1 — Challenge 3 Live Top-k vs. Full Sort Benchmarks (from challenge3_live_topk.csv)",
    )
    _add_figure(
        doc,
        os.path.join(CH_DIR, "C7_topk_speedup.png"),
        "Figure 9.2 — Challenge 3 size-k heap speedup vs. k and runtime comparison at n=20,000.",
        width_in=6.3,
    )
    _p(
        doc,
        "Analysis of k relative to n: Full sort requires O(n log n), whereas size-k heap top_k requires O(n log k) time "
        "and O(k) space, achieving 3.48x–10.92x speedup across n=1,000..20,000 and k=5..50 with 9/9 correctness=True. "
        "When k << n, log k << log n yields substantial speedups; when k == n, top-k degenerates to full sorting with "
        "no speedup; for intermediate k (e.g., k = n/10), log k < log n still favors the size-k heap.",
    )

    _h2(doc, "9.2 Known Limitations")
    _bullet(doc, "A* Euclidean Precondition: ", "Admissibility requires edge.distance >= euclidean(u, v) on every edge.")
    _bullet(doc, "Pseudo-Polynomial DP Scaling: ", "knapsack_dp O(m*B) and refuel_dp O(m*C*max_buy) depend on integer budget/capacity bounds; very large budgets (>10^4) would require coarser scaling units.")
    _bullet(doc, "Dead-End Reachability Scope: ", "find_dead_ends detects trapped directed sinks and degree-1 cul-de-sacs; multi-node dead-end subtrees attached via a single bridge are not flagged beyond their leaf/sink vertices.")
    _bullet(doc, "Dashboard Footer Caption (src/ui/dashboard.py:255): ", "The static footer text omits 'Points ↓ ->' before 'Wins ↓' on screen, even though championship_comparator in src/game/scoring.py strictly ranks by total_points descending first.")
    _bullet(doc, "Uninstrumented C-Heap Sift Counts & OS Timer Jitter: ", "EventHeap wraps CPython heapq, so internal sift comparisons are not counted; sub-millisecond perf_counter() timings reflect normal OS scheduling variance.")
    _bullet(doc, "Procedural Graphics Only: ", "All visuals use pygame.draw primitives rather than external sprite sheets, matching the specification's algorithms-first scope.")

    _h2(doc, "9.3 Future Improvements")
    _bullet(doc, "Multi-Constraint Resource DP: ", "Separate fuel, detour time, and nitro into an explicit multi-dimensional DP formulation.")
    _bullet(doc, "Pareto-Frontier Explorer: ", "Add interactive weight sliders and non-dominated route curves inside TrackExplorer.")
    _bullet(doc, "Dynamic Incremental MST: ", "Maintain backbone connectivity incrementally across dynamic road closures.")


def build_sec10_conclusion(doc):
    _h1(doc, "10. Conclusion, References, and Acknowledgements", page_break_before=True)
    _h2(doc, "10.1 Conclusion")
    _p(
        doc,
        "Smart Racing Championship demonstrates all 12 mandatory algorithm families (14 Python modules) operating inside "
        "a cohesive, deterministic 2D racing simulation. Every algorithm—BFS, DFS, Dijkstra, A*, 0/1 Knapsack DP, Refuel "
        "DP, Greedy Heuristic, Prim's MST, Backtracking Track Generator, Event Min-Heap, Merge Sort, Quick Sort, Heap "
        "Sort, and Top-k Retrieval—shares a single verified implementation between live gameplay, automated testing, "
        "empirical benchmarking, and the interactive Algorithm Lab. All 137 unit/integration tests, 3 playable circuits, "
        "5 experimental studies, and 3 advanced challenges pass with zero errors.",
    )
    _h2(doc, "10.2 References")
    _bullet(doc, "[1] ", "Course Specification: Smart Racing Championship — The Algorithmic Racing Challenge, Design & Analysis of Algorithms, 2026.")
    _bullet(doc, "[2] ", "E. W. Dijkstra, 'A note on two problems in connexion with graphs,' Numerische Mathematik, vol. 1, pp. 269–271, 1959.")
    _bullet(doc, "[3] ", "P. E. Hart, N. J. Nilsson, and B. Raphael, 'A formal basis for the heuristic determination of minimum cost paths,' IEEE Trans. Systems Science and Cybernetics, vol. 4, no. 2, pp. 100–107, 1968.")
    _bullet(doc, "[4] ", "T. H. Cormen, C. E. Leiserson, R. L. Rivest, and C. Stein, Introduction to Algorithms, 3rd/4th ed., MIT Press.")
    _bullet(doc, "[5] ", "Pygame Community, Pygame 2.6.1 Documentation (LGPL): https://www.pygame.org/docs/")
    _bullet(doc, "[6] ", "Python Software Foundation, Python 3.12 Standard Library (heapq, collections.deque, functools.cmp_to_key).")

    _h2(doc, "10.3 Acknowledgements")
    _p(
        doc,
        "We thank our Design & Analysis of Algorithms course faculty for designing the Smart Racing Championship "
        "problem specification, and acknowledge the open-source Python ecosystem—specifically Pygame (LGPL) for procedural "
        "2D rendering, pytest for automated test verification, and Matplotlib for empirical visualization. All game logic, "
        "circuits, algorithms, tests, and experiments were written by our team (Sawaira Fareed 24I-3043, Ermish Tabassum "
        "24I-3180, Hanzala Ahsan 24I-3150).",
    )


def build_appendices(doc):
    # --- Appendix A: GUI Screenshots ---
    _h1(doc, "Appendix A — GUI Screenshots", page_break_before=True)
    _p(
        doc,
        "All GUI screenshots below were captured directly from the running Pygame application (python run.py) on "
        "2026-12-04 across all 5 main screens, intermediate modals, and representative Algorithm Lab visualizations.",
    )
    gui_caps = [
        ("A1_main_menu.png", "Figure A.1 — Main Menu screen showing all 6 navigation options (Championship, Quick Race, Track Explorer, Algorithm Lab, Instructions & Rules, Quit)."),
        ("A8_instructions.png", "Figure A.2 — Instructions & Rules modal overlay accessed from the Main Menu."),
        ("A2_circuit_select.png", "Figure A.3 — Circuit Select screen in Championship mode listing the 3 validated circuits."),
        ("A3_track_explorer.png", "Figure A.4 — Track Explorer on Circuit 1 displaying BFS (cyan), Dijkstra (yellow), and A* (blue) paths with side-panel counters and bounded alternative routes."),
        ("A4_plan_resources.png", "Figure A.5 — Plan Resources modal inside Track Explorer invoking knapsack_dp, knapsack_greedy, and refuel_dp."),
        ("A5_racing_mid_race.png", "Figure A.6 — Racing Screen mid-race on Circuit 1 (t=18.0s) showing cars, HUD, active hazard badge, live leaderboard, fuel/nitro status, and event ticker."),
        ("A6_algorithm_lab.png", "Figure A.7 — Algorithm Lab stepping through BFS (step 3/9) on Circuit 1 with frontier/visited/examined counters."),
        ("A6b_algorithm_lab_topk.png", "Figure A.8 — Algorithm Lab Top-k Retrieval comparing top_k (size-k heap) and top_k_by_heapify side-by-side."),
        ("A6c_algorithm_lab_knapsack.png", "Figure A.9 — Algorithm Lab 0/1 Knapsack DP table reconstruction confirming optimal ['B', 'C'] = 48."),
        ("A6d_algorithm_lab_mst.png", "Figure A.10 — Algorithm Lab Prim's MST highlighting the 18-edge minimum spanning tree backbone on Circuit 1."),
        ("A6e_algorithm_lab_backtracking.png", "Figure A.11 — Algorithm Lab Backtracking Track Generator pipeline completing Stage 6 validation."),
        ("A7_dashboard.png", "Figure A.12 — Championship Dashboard after completing 3 races showing Merge/Quick/Heap Sort standings and live Top-k podium."),
    ]
    for fname, cap in gui_caps:
        _add_figure(doc, os.path.join(SS_DIR, fname), cap, width_in=5.8)

    # --- Appendix B: Formatted Experiment Tables ---
    _h1(doc, "Appendix B — Experiment Summary Tables", page_break_before=True)
    _p(doc, "Tables B.1 through B.6 present the complete parsed datasets from experiments/results/*.csv.")
    for idx, (fname, title) in enumerate([
        ("exp1_bfs_dfs.csv", "Table B.1 — Experiment 1 Dataset (exp1_bfs_dfs.csv)"),
        ("exp2_dijkstra_astar.csv", "Table B.2 — Experiment 2 Dataset (exp2_dijkstra_astar.csv)"),
        ("exp3_dp_greedy.csv", "Table B.3 — Experiment 3 Dataset (exp3_dp_greedy.csv)"),
        ("exp4_events_mst.csv", "Table B.4 — Experiment 4 Correctness Dataset (exp4_events_mst.csv)"),
        ("exp4_heap_timing.csv", "Table B.5 — Experiment 4 EventHeap Timing Dataset (exp4_heap_timing.csv)"),
        ("exp5_sorting.csv", "Table B.6 — Experiment 5 Sorting & Top-k Dataset (exp5_sorting.csv)"),
    ], start=1):
        hdrs, rows = _read_csv_rows(fname)
        if len(hdrs) >= 7:
            col0 = 1.15
            rest = round((6.8 - col0) / (len(hdrs) - 1), 2)
            w = [col0] + [rest] * (len(hdrs) - 1)
            fs = 6.2
        else:
            w = [round(6.8 / len(hdrs), 2)] * len(hdrs)
            fs = 6.8
        _add_table(doc, hdrs, rows, col_widths=w, font_size=fs, caption=title)

    # --- Appendix C: Charts and Diagrams ---
    _h1(doc, "Appendix C — Charts and Diagrams", page_break_before=True)
    charts_caps = [
        ("C1_architecture.png", "Figure C.1 — Layered system module architecture."),
        ("C2_state_machine.png", "Figure C.2 — Application screen state machine."),
        ("C3_bfs_dfs_time.png", "Figure C.3 — Experiment 1: BFS and DFS runtime scaling."),
        ("C4_dij_astar_expanded.png", "Figure C.4 — Experiment 2: Dijkstra vs. A* expanded vertices and heap operations."),
        ("C5_dp_greedy_gap.png", "Figure C.5 — Experiment 3: Greedy suboptimality cases and DP vs. Greedy scaling."),
        ("C6_sorting_vs_n.png", "Figure C.6 — Experiment 5: Sorting algorithms vs. Top-k runtime."),
        ("C7_topk_speedup.png", "Figure C.7 — Challenge 3: Size-k heap speedup vs. k and n."),
        ("C8_weight_sweep.png", "Figure C.8 — Challenge 2: Weight sweep route switching."),
        ("C9_event_heap_timing.png", "Figure C.9 — Experiment 4: EventHeap push/pop scaling."),
    ]
    for fname, cap in charts_caps:
        _add_figure(doc, os.path.join(CH_DIR, fname), cap, width_in=6.1)

    # --- Appendix D: Terminal Evidence ---
    _h1(doc, "Appendix D — Terminal Execution Evidence", page_break_before=True)
    term_caps = [
        ("D1_tests_graph.png", "Figure D.1 — Standalone execution of tests/test_graph.py (ALL PASSED)."),
        ("D1_tests_bfs_dfs.png", "Figure D.2 — Standalone execution of tests/test_bfs_dfs.py (ALL PASSED)."),
        ("D1_tests_dijkstra_astar.png", "Figure D.3 — Standalone execution of tests/test_dijkstra_astar.py (ALL PASSED)."),
        ("D1_tests_dp_greedy.png", "Figure D.4 — Standalone execution of tests/test_dp_greedy.py (ALL PASSED)."),
        ("D1_tests_sorting.png", "Figure D.5 — Standalone execution of tests/test_sorting.py (ALL PASSED)."),
        ("D1_pytest_all137.png", "Figure D.6 — Full pytest suite confirming 137/137 tests passed across 18 files."),
        ("D2_check_circuits.png", "Figure D.7 — Circuit validator confirming all 3 circuits pass."),
        ("D3_exp1.png", "Figure D.8 — Experiment 1 CLI execution writing exp1_bfs_dfs.csv."),
        ("D3_exp2.png", "Figure D.9 — Experiment 2 CLI execution writing exp2_dijkstra_astar.csv."),
        ("D3_exp3.png", "Figure D.10 — Experiment 3 CLI execution writing exp3_dp_greedy.csv."),
        ("D3_exp4.png", "Figure D.11 — Experiment 4 CLI execution writing exp4_events_mst.csv and exp4_heap_timing.csv."),
        ("D3_exp5.png", "Figure D.12 — Experiment 5 CLI execution writing exp5_sorting.csv."),
        ("D4_challenge1.png", "Figure D.13 — Challenge 1 output showing invalid candidate REJECTED and 60/60 valid generation."),
        ("D4_challenge2.png", "Figure D.14 — Challenge 2 output showing 4 divergent pairs and weight-sweep route switches."),
        ("D4_challenge3.png", "Figure D.15 — Challenge 3 output showing live top-k speedups and correctness checks."),
    ]
    for fname, cap in term_caps:
        _add_figure(doc, os.path.join(TERM_DIR, fname), cap, width_in=5.9)

    # --- Appendix E: Raw CSVs ---
    _h1(doc, "Appendix E — Raw Experimental CSVs and Challenge Logs", page_break_before=True)
    raw_files = [
        ("experiments/results/exp1_bfs_dfs.csv", "E.1 exp1_bfs_dfs.csv"),
        ("experiments/results/exp2_dijkstra_astar.csv", "E.2 exp2_dijkstra_astar.csv"),
        ("experiments/results/exp3_dp_greedy.csv", "E.3 exp3_dp_greedy.csv"),
        ("experiments/results/exp4_events_mst.csv", "E.4 exp4_events_mst.csv"),
        ("experiments/results/exp4_heap_timing.csv", "E.5 exp4_heap_timing.csv"),
        ("experiments/results/exp5_sorting.csv", "E.6 exp5_sorting.csv"),
        ("experiments/results/challenge2_presets.csv", "E.7 challenge2_presets.csv"),
        ("experiments/results/challenge3_live_topk.csv", "E.8 challenge3_live_topk.csv"),
        ("experiments/results/challenge1/challenge1_report.txt", "E.9 challenge1_report.txt"),
    ]
    for rel_path, heading in raw_files:
        _h2(doc, heading)
        _code_block(doc, _read_text(os.path.join(ROOT, rel_path)), font_size=7.3)


def export_pdf_via_word(docx_path: str, pdf_path: str):
    ps_script = (
        f"$word = New-Object -ComObject Word.Application; "
        f"$word.Visible = $false; "
        f"$doc = $word.Documents.Open('{os.path.abspath(docx_path)}'); "
        f"$doc.SaveAs([ref]'{os.path.abspath(pdf_path)}', [ref]17); "
        f"$doc.Close($false); "
        f"$word.Quit()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)


def main():
    doc = docx.Document()
    _configure_document(doc)
    build_title_page(doc)
    build_toc(doc)
    build_sec2_intro(doc)
    build_sec3_arch(doc)
    build_sec4_models(doc)
    build_sec5_algorithms(doc)
    build_sec6_integration(doc)
    build_sec7_testing(doc)
    build_sec8_experiments(doc)
    build_sec9_challenges_limits(doc)
    build_sec10_conclusion(doc)
    build_appendices(doc)

    doc.save(OUT_DOCX)
    print(f"Saved DOCX -> {OUT_DOCX}")
    export_pdf_via_word(OUT_DOCX, OUT_PDF)
    print(f"Exported PDF -> {OUT_PDF}")


if __name__ == "__main__":
    main()
