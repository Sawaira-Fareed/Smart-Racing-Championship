"""
Screen 2 — Track Explorer / Route Planner (Section 2.1).

Redesigned with a Neomorphic (Soft UI) design system in the Lilac / Purple theme.
Lets the player:
  * see the graph of the loaded circuit inside a soft raised well
  * pick a start vertex and a target vertex (click / shift-click)
  * run BFS (minimum edges) and DFS (traversal, cycle/dead-end info)
  * run Dijkstra / A* with a chosen cost preset
  * cycle through cost presets (Balanced / Speed / Economy / Safety)
  * inspect path metrics (cost, distance, time) and graph structural stats
  * launch the race with the selected circuit ("START RACE →")

Returns action strings from handle_event() and invokes on_action callback so run.py can route.
"""
from __future__ import annotations

import pygame

from src.algorithms.astar import astar
from src.algorithms.bfs import bfs
from src.algorithms.dfs import dfs, find_dead_ends, all_components, find_alternative_paths
from src.algorithms.dijkstra import dijkstra
from src.core.graph import Graph, VertexType
from src.ui.theme import (
    BG_BASE,
    BG_SHADOW_DARK,
    BG_LIGHT_HIGH,
    ACCENT,
    ACCENT_DEEP,
    ACCENT_SOFT,
    TEXT_DARK,
    TEXT_MUTED,
    DANGER,
    blend_color,
    get_fonts,
)
from src.utils import constants as C
from src.utils import drawing as D


PRESET_CYCLE = ["balanced", "speed", "economy", "safety"]


def _safe_sys_font(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ["Segoe UI", "segoeui", "Arial", "arial"]:
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f is not None:
                return f
        except Exception:
            pass
    return pygame.font.Font(None, size)


def _compute_graph_transform(vertices, card_rect: pygame.Rect, padding: int = 40):
    """
    Compute a fit-to-rect coordinate mapping from world coords to screen coords.
    Ensures all vertices fit inside card_rect with at least padding px margin.
    """
    xs = [v.x for v in vertices]
    ys = [v.y for v in vertices]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    world_w = max(1.0, max_x - min_x)
    world_h = max(1.0, max_y - min_y)

    usable_w = max(1.0, card_rect.width - 2 * padding)
    usable_h = max(1.0, card_rect.height - 2 * padding)

    scale = min(usable_w / world_w, usable_h / world_h)

    # Center the scaled graph inside the card
    drawn_w = world_w * scale
    drawn_h = world_h * scale
    offset_x = card_rect.x + (card_rect.width - drawn_w) / 2.0 - min_x * scale
    offset_y = card_rect.y + (card_rect.height - drawn_h) / 2.0 - min_y * scale

    def to_screen(v) -> tuple[int, int]:
        return (int(round(v.x * scale + offset_x)),
                int(round(v.y * scale + offset_y)))
    return to_screen


class NeuButton:
    """Helper for neomorphic interactive buttons and pills."""

    def __init__(self, rect: pygame.Rect, label: str, action: str,
                 base_color: tuple[int, int, int] = BG_BASE,
                 text_color: tuple[int, int, int] = TEXT_DARK,
                 radius: int = 14,
                 font_type: str = "body",
                 is_pill: bool = False):
        self.rect = rect
        self.label = label
        self.action = action
        self.base_color = base_color
        self.text_color = text_color
        self.radius = radius
        self.font_type = font_type
        self.is_pill = is_pill
        self.hover_t: float = 0.0
        self.is_pressed: bool = False
        self.is_selected: bool = False

    def update(self, dt_ms: int, mouse_pos: tuple[int, int]) -> None:
        target = 1.0 if self.rect.collidepoint(mouse_pos) else 0.0
        step = min(1.0, max(0.0, dt_ms / 120.0))
        self.hover_t += (target - self.hover_t) * step

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        if self.is_selected:
            D.draw_neu_pressed(surface, self.rect, self.radius,
                               ACCENT_SOFT, BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=3)
            D.draw_neu_text(surface, self.label, font, ACCENT_DEEP, self.rect.center)
            return

        if self.is_pressed:
            pressed_fill = blend_color(self.base_color, ACCENT_DEEP, 0.35)
            D.draw_neu_pressed(surface, self.rect, self.radius,
                               pressed_fill, BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=3)
            D.draw_neu_text(surface, self.label, font, BG_LIGHT_HIGH, self.rect.center)
            return

        # Normal / hover state
        if self.action == "start_race":
            fill_col = blend_color(ACCENT, ACCENT_DEEP, self.hover_t)
            txt_col = BG_LIGHT_HIGH if self.hover_t > 0.4 else ACCENT_DEEP
            D.draw_neu_raised(surface, self.rect, self.radius,
                              fill_col, BG_SHADOW_DARK, BG_LIGHT_HIGH)
            D.draw_neu_text(surface, self.label, font, txt_col, self.rect.center)
        else:
            fill_col = blend_color(self.base_color, ACCENT_SOFT, self.hover_t * 0.6)
            txt_col = blend_color(self.text_color, ACCENT_DEEP, self.hover_t)
            D.draw_neu_raised(surface, self.rect, self.radius,
                              fill_col, BG_SHADOW_DARK, BG_LIGHT_HIGH)
            D.draw_neu_text(surface, self.label, font, txt_col, self.rect.center)


class TrackExplorer:
    def __init__(self, screen: pygame.Surface,
                 graph: Graph, config: dict,
                 circuit_idx: int = 0,
                 total_circuits: int = 3,
                 on_action=None):
        self.screen = screen
        self.graph = graph
        self.config = config
        self.circuit_idx = circuit_idx
        self.total_circuits = total_circuits
        self.on_action = on_action

        # Fonts
        self.fonts = get_fonts()
        self.font_title34 = _safe_sys_font(34, bold=True)
        self.font_header  = _safe_sys_font(22, bold=True)
        self.font_subhead = _safe_sys_font(18, bold=True)
        self.font_body    = _safe_sys_font(16, bold=False)
        self.font_body_b  = _safe_sys_font(16, bold=True)
        self.font_small   = _safe_sys_font(14, bold=False)
        self.font_small_b = _safe_sys_font(14, bold=True)
        self.font_s       = self.font_small  # preserve legacy font_s attribute

        # Selection state
        self.start_id: int = config.get("start_vertex", 0)
        self.target_id: int = (config["mandatory_checkpoints"][0]
                               if config.get("mandatory_checkpoints") else 0)
        self.preset_idx: int = 0

        # Fit-to-rect coordinate transform for graph rendering & hit-testing
        # Inner well is at (28, 84, 874, 608); usable area ends above status pill (y=646)
        self.card_rect = pygame.Rect(28, 84, 874, 550)
        self.to_screen = _compute_graph_transform(self.graph.vertices.values(),
                                                  self.card_rect, padding=40)

        # Last computed results
        self.bfs_result = None
        self.dfs_result = None
        self.dij_result = None
        self.astar_result = None
        self.alt_result = None
        self.dead_ends: list[int] = []
        self.comp_count: int = 1
        self.status_msg: str = "Click a vertex to set start. Shift+Click to set target."

        # Cached graph surface for fast 60 FPS rendering
        self._cached_graph_surf: pygame.Surface | None = None

        # Build UI Buttons
        self._init_buttons()

        # Compute initial routes and graph properties
        self.run_all()

    # ------------------------------------------------------------------
    # UI Layout & Buttons
    # ------------------------------------------------------------------
    def _init_buttons(self) -> None:
        # Top Bar: "← BACK" button (140x44)
        self.btn_back = NeuButton(
            pygame.Rect(24, 14, 140, 44),
            "← BACK", "back",
            base_color=BG_BASE, text_color=TEXT_DARK,
            radius=14, font_type="body_b"
        )

        # Bottom Bar: "Recompute (SPACE)" (190x52) and "START RACE →" (260x64)
        self.btn_recompute = NeuButton(
            pygame.Rect(24, 720, 190, 52),
            "Recompute (SPACE)", "recompute",
            base_color=BG_BASE, text_color=TEXT_MUTED,
            radius=16, font_type="small_b"
        )
        self.btn_start_race = NeuButton(
            pygame.Rect(C.SCREEN_WIDTH - 24 - 260, 716, 260, 60),
            "START RACE →", "start_race",
            base_color=ACCENT_SOFT, text_color=ACCENT_DEEP,
            radius=18, font_type="subhead"
        )

        # Info Panel Preset selector pills (2x2 grid, compact)
        # Info panel x=930, y=76, w=330.
        self.preset_buttons: list[NeuButton] = [
            NeuButton(pygame.Rect(946, 114, 140, 28), "Balanced", "preset:0",
                      base_color=BG_BASE, text_color=TEXT_DARK, radius=10, font_type="small_b"),
            NeuButton(pygame.Rect(1102, 114, 140, 28), "Speed", "preset:1",
                      base_color=BG_BASE, text_color=TEXT_DARK, radius=10, font_type="small_b"),
            NeuButton(pygame.Rect(946, 148, 140, 28), "Economy", "preset:2",
                      base_color=BG_BASE, text_color=TEXT_DARK, radius=10, font_type="small_b"),
            NeuButton(pygame.Rect(1102, 148, 140, 28), "Safety", "preset:3",
                      base_color=BG_BASE, text_color=TEXT_DARK, radius=10, font_type="small_b"),
        ]

    # ------------------------------------------------------------------
    # Properties & Algorithm helpers
    # ------------------------------------------------------------------
    @property
    def preset(self) -> str:
        return PRESET_CYCLE[self.preset_idx]

    def _vertex_at(self, pos: tuple[int, int]) -> int | None:
        """Hit test clicking against screen-transformed vertex coordinates."""
        for v in self.graph.vertices.values():
            sx, sy = self.to_screen(v)
            color, radius = D._VERTEX_STYLE.get(v.type, (C.WHITE, 8))
            hit_radius = radius + 6
            if (sx - pos[0]) ** 2 + (sy - pos[1]) ** 2 <= hit_radius ** 2:
                return v.id
        return None

    def run_all(self) -> None:
        """Run BFS, DFS, Dijkstra, A*, alternative paths, dead ends & components."""
        g = self.graph
        self.bfs_result   = bfs(g, self.start_id, self.target_id, trace=True)
        self.dfs_result   = dfs(g, self.start_id, trace=True)
        self.dij_result   = dijkstra(g, self.start_id, self.target_id,
                                     preset=self.preset, trace=True)
        self.astar_result = astar(g, self.start_id, self.target_id,
                                  preset=self.preset, trace=True)
        dij_path = self.dij_result.path if self.dij_result else None
        self.alt_result = find_alternative_paths(
            g, self.start_id, self.target_id,
            main_path=dij_path, max_paths=5, preset=self.preset,
        )
        finish = self.config.get("finish_vertex", 0)
        self.dead_ends = find_dead_ends(g, finish)
        try:
            self.comp_count = len(all_components(g))
        except Exception:
            self.comp_count = len(self.dfs_result.components) if self.dfs_result else 1

        # Invalidate graph surface cache so path updates are re-rendered
        self._cached_graph_surf = None

    def _compute_path_metrics(self, path: list[int] | None) -> tuple[float, float]:
        if not path or len(path) < 2:
            return 0.0, 0.0
        dist = 0.0
        time = 0.0
        for i in range(len(path) - 1):
            edge = self.graph.get_edge_between(path[i], path[i + 1])
            if edge:
                dist += edge.distance
                time += edge.base_time
        return dist, time

    @staticmethod
    def _short_path(path: list[int], max_len: int = 9) -> str:
        if not path:
            return "(none)"
        if len(path) <= max_len:
            return "->".join(str(v) for v in path)
        return ("->".join(str(v) for v in path[:max_len // 2])
                + " ... "
                + "->".join(str(v) for v in path[-(max_len // 2):]))

    def get_race_config(self) -> tuple[int, int, str]:
        """Return selected (start_id, target_id, preset)."""
        return (self.start_id, self.target_id, self.preset)

    def _emit(self, action) -> object:
        if self.on_action:
            self.on_action(action)
        return action

    # ------------------------------------------------------------------
    # Frame update & Animations
    # ------------------------------------------------------------------
    def update(self, dt_ms: int) -> None:
        mouse_pos = pygame.mouse.get_pos()
        self.btn_back.update(dt_ms, mouse_pos)
        self.btn_start_race.update(dt_ms, mouse_pos)
        self.btn_recompute.update(dt_ms, mouse_pos)

        for i, btn in enumerate(self.preset_buttons):
            btn.is_selected = (i == self.preset_idx)
            btn.update(dt_ms, mouse_pos)

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return self._emit("back")
            if event.key == pygame.K_TAB:
                self.preset_idx = (self.preset_idx + 1) % len(PRESET_CYCLE)
                self.run_all()
                self.status_msg = f"Preset -> {self.preset}"
                return None
            if event.key == pygame.K_SPACE:
                self.run_all()
                self.status_msg = "Recomputed on current graph state."
                return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            # Check UI buttons first
            if self.btn_back.rect.collidepoint(pos):
                self.btn_back.is_pressed = True
                return None
            if self.btn_start_race.rect.collidepoint(pos):
                self.btn_start_race.is_pressed = True
                return None
            if self.btn_recompute.rect.collidepoint(pos):
                self.btn_recompute.is_pressed = True
                return None
            for btn in self.preset_buttons:
                if btn.rect.collidepoint(pos):
                    btn.is_pressed = True
                    return None

            # Check vertex selection if no button was clicked
            vid = self._vertex_at(pos)
            if vid is not None:
                if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                    self.target_id = vid
                    self.status_msg = f"Target set to Node {vid}."
                else:
                    self.start_id = vid
                    self.status_msg = f"Start set to Node {vid}."
                self.run_all()
                return None

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            pos = event.pos
            if self.btn_back.is_pressed:
                self.btn_back.is_pressed = False
                if self.btn_back.rect.collidepoint(pos):
                    return self._emit("back")

            if self.btn_start_race.is_pressed:
                self.btn_start_race.is_pressed = False
                if self.btn_start_race.rect.collidepoint(pos):
                    return self._emit(("start_race", self.start_id, self.target_id, self.preset))

            if self.btn_recompute.is_pressed:
                self.btn_recompute.is_pressed = False
                if self.btn_recompute.rect.collidepoint(pos):
                    self.run_all()
                    self.status_msg = "Recomputed on current graph state."
                    return None

            for i, btn in enumerate(self.preset_buttons):
                if btn.is_pressed:
                    btn.is_pressed = False
                    if btn.rect.collidepoint(pos):
                        self.preset_idx = i
                        self.run_all()
                        self.status_msg = f"Preset -> {self.preset}"
                        return None

        return None

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _get_font(self, font_type: str) -> pygame.font.Font:
        if font_type == "title34":
            return self.font_title34
        if font_type == "header":
            return self.font_header
        if font_type == "subhead":
            return self.font_subhead
        if font_type == "body_b":
            return self.font_body_b
        if font_type == "small_b":
            return self.font_small_b
        if font_type == "small":
            return self.font_small
        return self.font_body

    def _render_graph_overlay(self) -> pygame.Surface:
        """Render circuit graph and paths scaled to fit inside the graph well."""
        ts = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT), pygame.SRCALPHA)

        # 1. Edges first (under vertices)
        for edge in self.graph.edges.values():
            a = self.graph.vertices[edge.from_vertex]
            b = self.graph.vertices[edge.to_vertex]
            p1 = self.to_screen(a)
            p2 = self.to_screen(b)
            color = D._edge_color(edge)
            width = D._edge_width(edge)

            pygame.draw.line(ts, color, p1, p2, width)
            if edge.directed:
                D._draw_arrow(ts, p1, p2, color, width)

        # 2. Path overlays
        if self.bfs_result and self.bfs_result.path and len(self.bfs_result.path) >= 2:
            pts = [self.to_screen(self.graph.vertices[vid]) for vid in self.bfs_result.path]
            pygame.draw.lines(ts, C.CYAN, False, pts, 3)

        if self.dij_result and self.dij_result.path and len(self.dij_result.path) >= 2:
            pts = [self.to_screen(self.graph.vertices[vid]) for vid in self.dij_result.path]
            pygame.draw.lines(ts, C.YELLOW, False, pts, 6)

        if self.astar_result and self.astar_result.path and len(self.astar_result.path) >= 2:
            pts = [self.to_screen(self.graph.vertices[vid]) for vid in self.astar_result.path]
            pygame.draw.lines(ts, C.BLUE, False, pts, 2)

        # 3. Vertices on top
        for v in self.graph.vertices.values():
            sx, sy = self.to_screen(v)
            color, radius = D._VERTEX_STYLE.get(v.type, (C.WHITE, 8))

            # Circle & border
            pygame.draw.circle(ts, color, (sx, sy), radius)
            pygame.draw.circle(ts, C.BLACK, (sx, sy), radius, 1)

            # Checkpoint order label
            if v.type == VertexType.CHECKPOINT and v.checkpoint_order is not None:
                txt = self.font_small_b.render(str(v.checkpoint_order), True, C.BLACK)
                ts.blit(txt, txt.get_rect(center=(sx, sy)))

            # Node ID label
            txt_id = self.font_small.render(str(v.id), True, C.BLACK)
            ts.blit(txt_id, txt_id.get_rect(center=(sx, sy - radius - 8)))

            # Highlight ring for start and target
            if v.id in {self.start_id, self.target_id}:
                ring_col = C.GREEN if v.id == self.start_id else C.YELLOW
                pygame.draw.circle(ts, ring_col, (sx, sy), radius + 5, 3)

        return ts

    def draw(self) -> None:
        # Full canvas soft lilac background
        self.screen.fill(BG_BASE)

        # 1. Top Bar (72px)
        self._draw_top_bar()

        # 2. Graph Canvas (Left: 890x624)
        self._draw_graph_canvas()

        # 3. Info Panel (Right: 330x624)
        self._draw_info_panel()

        # 4. Bottom Bar (96px)
        self._draw_bottom_bar()

    # ------------------------------------------------------------------
    def _draw_top_bar(self) -> None:
        # Left: Back button
        self.btn_back.draw(self.screen, self._get_font(self.btn_back.font_type))

        # Center: Debossed title "TRACK EXPLORER"
        title_text = "TRACK EXPLORER"
        # Debossed highlight underneath
        hi_surf = self.font_title34.render(title_text, True, BG_LIGHT_HIGH)
        self.screen.blit(hi_surf, hi_surf.get_rect(center=(C.SCREEN_WIDTH // 2 + 1, 37)))
        # Main title text
        main_surf = self.font_title34.render(title_text, True, TEXT_DARK)
        self.screen.blit(main_surf, main_surf.get_rect(center=(C.SCREEN_WIDTH // 2, 36)))

        # Right: Circuit index + name
        circuit_name = self.config.get("name", f"Circuit {self.circuit_idx + 1}")
        circ_str = f"Circuit {self.circuit_idx + 1} / {self.total_circuits}"
        tag_img = self.font_header.render(circ_str, True, TEXT_MUTED)
        self.screen.blit(tag_img, (C.SCREEN_WIDTH - 24 - tag_img.get_width(), 24))

    # ------------------------------------------------------------------
    def _draw_graph_canvas(self) -> None:
        graph_rect = pygame.Rect(20, 76, 890, 624)

        # Outer raised neomorphic card
        D.draw_neu_raised(self.screen, graph_rect, 20,
                          BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        # Inset graph well (softly shaded surface for graph contrast)
        well_rect = graph_rect.inflate(-16, -16)
        well_color = blend_color(BG_BASE, BG_SHADOW_DARK, 0.15)
        pygame.draw.rect(self.screen, well_color, well_rect, border_radius=16)

        # Blit cached graph
        if self._cached_graph_surf is None:
            self._cached_graph_surf = self._render_graph_overlay()
        self.screen.blit(self._cached_graph_surf, (0, 0))

        # Status pill at bottom of graph well
        status_rect = pygame.Rect(36, 650, 858, 38)
        D.draw_neu_pressed(self.screen, status_rect, 12,
                           well_color, BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=2)
        D.draw_neu_text(self.screen, self.status_msg, self.font_body_b, TEXT_DARK,
                        status_rect.center)

    # ------------------------------------------------------------------
    def _draw_info_panel(self) -> None:
        info_rect = pygame.Rect(930, 76, 330, 624)

        # Draw raised panel
        D.draw_neu_raised(self.screen, info_rect, 20,
                          BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        font_xs = _safe_sys_font(12, bold=False)
        font_xs_b = _safe_sys_font(12, bold=True)

        # SECTION 1: Route Planner (y: 86 .. 200)
        head1 = self.font_subhead.render("ROUTE PLANNER", True, TEXT_DARK)
        self.screen.blit(head1, (946, 88))

        # Preset pills
        for btn in self.preset_buttons:
            btn.draw(self.screen, self._get_font(btn.font_type))

        st_txt = f"Start: Node {self.start_id}   →   Target: Node {self.target_id}"
        st_surf = self.font_small_b.render(st_txt, True, ACCENT_DEEP)
        self.screen.blit(st_surf, (946, 182))

        D.draw_neu_divider(self.screen, 946, 1244, 204,
                           shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH)

        # SECTION 2: Dijkstra vs A* Weighted Comparison (y: 210 .. 336)
        head_da = self.font_small_b.render(f"DIJKSTRA vs A* ({self.preset.upper()})", True, TEXT_DARK)
        self.screen.blit(head_da, (946, 210))

        # Column headers
        self.screen.blit(font_xs_b.render("Metric", True, TEXT_MUTED), (946, 230))
        self.screen.blit(font_xs_b.render("Dijkstra", True, ACCENT_DEEP), (1095, 230))
        self.screen.blit(font_xs_b.render("A*", True, ACCENT_DEEP), (1195, 230))

        dij_cost = f"{self.dij_result.cost:.3f}" if (self.dij_result and self.dij_result.cost < float("inf")) else "inf"
        ast_cost = f"{self.astar_result.cost:.3f}" if (self.astar_result and self.astar_result.cost < float("inf")) else "inf"
        dist_m, time_s = self._compute_path_metrics(self.dij_result.path if self.dij_result else None)

        da_rows = [
            ("Cost:", dij_cost, ast_cost),
            ("Dist / Time:", f"{dist_m:.0f}m / {time_s:.1f}s", f"{dist_m:.0f}m / {time_s:.1f}s"),
            ("Expanded:", str(self.dij_result.expanded_vertices if self.dij_result else 0),
                          str(self.astar_result.expanded_vertices if self.astar_result else 0)),
            ("Relaxed:", str(self.dij_result.relaxed_edges if self.dij_result else 0),
                         str(self.astar_result.relaxed_edges if self.astar_result else 0)),
            ("Heap Ops:", str(self.dij_result.heap_operations if self.dij_result else 0),
                          str(self.astar_result.heap_operations if self.astar_result else 0)),
        ]
        dy = 248
        for lbl, v_d, v_a in da_rows:
            self.screen.blit(font_xs.render(lbl, True, TEXT_MUTED), (946, dy))
            sd = font_xs_b.render(v_d, True, TEXT_DARK)
            sa = font_xs_b.render(v_a, True, ACCENT)
            self.screen.blit(sd, (1152 - sd.get_width(), dy))
            self.screen.blit(sa, (1242 - sa.get_width(), dy))
            dy += 16

        D.draw_neu_divider(self.screen, 946, 1244, 334,
                           shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH)

        # SECTION 3: BFS & DFS Analysis (y: 340 .. 446)
        head_bd = self.font_small_b.render("BFS & DFS ANALYSIS", True, TEXT_DARK)
        self.screen.blit(head_bd, (946, 340))

        bfs_hops = self.bfs_result.edge_count if self.bfs_result else 0
        bfs_vis = self.bfs_result.visited_count if self.bfs_result else 0
        bfs_ex = self.bfs_result.examined_edges if self.bfs_result else 0
        dfs_cyc = "Yes" if (self.dfs_result and self.dfs_result.has_cycle) else "No"
        de_str = ", ".join(str(x) for x in self.dead_ends) if self.dead_ends else "None"

        bd_rows = [
            ("BFS Hops / Visited:", f"{bfs_hops} hops | {bfs_vis} nodes"),
            ("BFS Examined Edges:", f"{bfs_ex}"),
            ("DFS Cycle / Comps:", f"{dfs_cyc} | {self.comp_count} comp(s)"),
            ("Dead Ends (DFS):", de_str),
            ("Vertices / Edges:", f"{len(self.graph.vertices)} / {len(self.graph.edges)}"),
        ]
        by = 360
        for lbl, val in bd_rows:
            self.screen.blit(font_xs.render(lbl, True, TEXT_MUTED), (946, by))
            sv = font_xs_b.render(val, True, TEXT_DARK)
            self.screen.blit(sv, (1242 - sv.get_width(), by))
            by += 16

        D.draw_neu_divider(self.screen, 946, 1244, 444,
                           shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH)

        # SECTION 4: Bounded Alternative Paths (y: 450 .. 582)
        head_alt = self.font_small_b.render("ALTERNATIVE PATHS (DFS BOUNDED)", True, TEXT_DARK)
        self.screen.blit(head_alt, (946, 450))

        ay = 470
        alt_paths = self.alt_result.paths if self.alt_result else []
        alt_costs = self.alt_result.costs if self.alt_result else []
        if not alt_paths:
            self.screen.blit(font_xs.render("No alternative paths found.", True, TEXT_MUTED), (946, ay))
        else:
            for idx, (ap, ac) in enumerate(zip(alt_paths[:4], alt_costs[:4]), start=1):
                p_txt = self._short_path(ap, max_len=6)
                line = f"{idx}. {p_txt} ({len(ap)-1}h, c={ac:.2f})"
                if len(line) > 46:
                    line = line[:44] + ".."
                self.screen.blit(font_xs.render(line, True, TEXT_DARK), (946, ay))
                ay += 18

        D.draw_neu_divider(self.screen, 946, 1244, 550,
                           shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH)

        # SECTION 5: Controls (y: 556 .. 688)
        head3 = self.font_small_b.render("CONTROLS", True, TEXT_DARK)
        self.screen.blit(head3, (946, 558))

        ctrl_lines = [
            "• Click node: set start | Shift+Click: target",
            "• Cyan=BFS  Yellow=Dijkstra  Blue=A*",
            "• TAB: cycle preset  |  SPACE: recompute",
            "• ESC: return back",
        ]
        cy = 580
        for cline in ctrl_lines:
            c_surf = font_xs.render(cline, True, TEXT_MUTED)
            self.screen.blit(c_surf, (946, cy))
            cy += 18

    # ------------------------------------------------------------------
    def _draw_bottom_bar(self) -> None:
        self.btn_recompute.draw(self.screen, self._get_font(self.btn_recompute.font_type))
        self.btn_start_race.draw(self.screen, self._get_font(self.btn_start_race.font_type))
