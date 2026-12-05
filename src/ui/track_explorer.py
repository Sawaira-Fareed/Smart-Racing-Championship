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
from src.algorithms.knapsack_dp import PickupItem, knapsack_dp
from src.algorithms.knapsack_greedy import knapsack_greedy
from src.algorithms.refuel_dp import refuel_dp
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

        # Resource Planner modal state (DP + Greedy integration, Spec §2.3)
        self.show_resource_modal: bool = False
        self.resource_plan: dict | None = None
        self.modal_rect = pygame.Rect(190, 76, 900, 636)
        self.modal_close_rect = pygame.Rect(
            C.SCREEN_WIDTH // 2 - 110, self.modal_rect.bottom - 56, 220, 42
        )
        self.modal_close_pressed: bool = False
        self._slider_rect = pygame.Rect(self.modal_rect.x + 150, self.modal_rect.y + 92, 540, 14)
        self._slider_dragging: bool = False
        self._plan_items: list[PickupItem] = []
        self._plan_rows: list[dict] = []
        self._plan_budget: int = 50
        self._plan_dp = None
        self._plan_greedy = None
        self._plan_refuel = None
        self._plan_station_ids: list[int] = []
        self._plan_fuel_required: list[int] = []
        self._plan_selected_item_id: int | None = None
        self._item_row_rects: list[tuple[int, pygame.Rect]] = []
        self._delta_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)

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

        # Bottom Bar: "Recompute (SPACE)", "Plan Resources", and "START RACE →"
        self.btn_recompute = NeuButton(
            pygame.Rect(24, 720, 190, 52),
            "Recompute (SPACE)", "recompute",
            base_color=BG_BASE, text_color=TEXT_MUTED,
            radius=16, font_type="small_b"
        )
        self.btn_plan_resources = NeuButton(
            pygame.Rect(230, 720, 200, 52),
            "Plan Resources", "plan_resources",
            base_color=BG_BASE, text_color=ACCENT_DEEP,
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

    def _has_valid_route(self) -> bool:
        return bool(
            self.dij_result
            and self.dij_result.path
            and self.dij_result.cost < float("inf")
        )

    def _build_plan_items(self, current_fuel: float = C.MAX_FUEL) -> tuple[list[PickupItem], list[dict]]:
        """Build PickupItem list and display rows from current route & active nitro pickups.

        Detour cost scales scalar route detour by 3.5 to integer budget units
        (0 when pickup already lies on the optimal route). Benefit reflects the
        remaining onward travel time where nitro's 1.5x speed boost applies
        (15 + 1.5 * onward_time_s, minimum 15).
        """
        g = self.graph
        direct_res = self.dij_result
        direct_cost = direct_res.cost if direct_res else float("inf")
        route_path = list(direct_res.path) if direct_res else []

        pickup_rows: list[dict] = []
        items: list[PickupItem] = []
        nitro_vertices = sorted(
            (v for v in g.vertices.values()
             if v.type == VertexType.NITRO_PICKUP and v.active),
            key=lambda v: v.id,
        )

        for pv in nitro_vertices:
            if pv.id in route_path:
                raw_detour = 0.0
                int_cost = 0
                idx_on_route = route_path.index(pv.id)
                onward_time = sum(
                    ed.base_time
                    for a, b in zip(route_path[idx_on_route:], route_path[idx_on_route + 1:])
                    if (ed := g.get_edge_between(a, b)) is not None
                )
            else:
                leg1 = dijkstra(g, self.start_id, pv.id, preset=self.preset)
                leg2 = dijkstra(g, pv.id, self.target_id, preset=self.preset)
                if leg1.cost == float("inf") or leg2.cost == float("inf"):
                    continue
                raw_detour = max(0.0, (leg1.cost + leg2.cost) - direct_cost)
                int_cost = 0 if raw_detour <= 1e-6 else max(1, int(round(raw_detour * 3.5)))
                onward_time = sum(
                    ed.base_time
                    for a, b in zip(leg2.path, leg2.path[1:])
                    if (ed := g.get_edge_between(a, b)) is not None
                )

            benefit = max(15, int(round(15.0 + onward_time * 1.5)))
            items.append(PickupItem(item_id=pv.id, cost=int_cost, value=benefit))
            pickup_rows.append({
                "vertex_id": pv.id,
                "label": f"Pickup {pv.id}",
                "detour_cost": raw_detour,
                "int_cost": int_cost,
                "benefit": float(benefit),
            })

        # Place zero-detour items first per greedy ordering rule
        items.sort(key=lambda it: (0 if it.cost == 0 else 1, it.item_id))
        pickup_rows.sort(key=lambda r: (0 if r["int_cost"] == 0 else 1, r["vertex_id"]))
        return items, pickup_rows

    def _on_slider_change(self, new_budget: int) -> None:
        self.set_plan_budget(new_budget)

    def set_plan_budget(self, budget: int) -> None:
        """Update budget slider value (0..100) and recompute DP & Greedy live."""
        self._plan_budget = max(0, min(100, int(budget)))
        dp_res = knapsack_dp(self._plan_items, int(self._plan_budget))
        greedy_res = knapsack_greedy(self._plan_items, int(self._plan_budget))
        self._plan_dp = dp_res
        self._plan_greedy = greedy_res

        dp_ids = {it.item_id for it in dp_res.selected}
        greedy_ids = {it.item_id for it in greedy_res.selected}
        for row in self._plan_rows:
            row["dp_selected"] = row["vertex_id"] in dp_ids
            row["greedy_selected"] = row["vertex_id"] in greedy_ids

        self.resource_plan = {
            "budget": self._plan_budget,
            "nitro_rows": self._plan_rows,
            "dp_result": dp_res,
            "greedy_result": greedy_res,
            "dp_total_benefit": dp_res.total_value,
            "greedy_total_benefit": greedy_res.total_value,
            "benefit_delta": dp_res.total_value - greedy_res.total_value,
            "station_ids": self._plan_station_ids,
            "fuel_required_list": self._plan_fuel_required,
            "refuel_plan": self._plan_refuel,
        }

    def _budget_from_mouse_x(self, mx: int) -> int:
        ratio = (mx - self._slider_rect.x) / max(1, self._slider_rect.w)
        ratio = max(0.0, min(1.0, ratio))
        return int(round(ratio * 100))

    def compute_resource_plan(self, current_fuel: float = C.MAX_FUEL) -> dict:
        """Build DP + Greedy pickup and refuel recommendations for current route.

        Uses the exact knapsack_dp, knapsack_greedy, and refuel_dp functions
        from src/algorithms/.
        """
        g = self.graph
        direct_res = self.dij_result
        route_path = list(direct_res.path) if direct_res else []

        # --- 1. Nitro pickups (0/1 Knapsack DP vs Greedy) ----------------
        self._plan_items, self._plan_rows = self._build_plan_items(current_fuel)
        default_budget = min(100, max(0, int(current_fuel * 0.5)))

        # --- 2. Refuel plan (Refuel DP) ----------------------------------
        def _edge_fuel(u: int, v: int) -> float:
            ed = g.get_edge_between(u, v)
            if ed is None:
                return 0.0
            return ed.fuel_cost * C.fuel_difficulty_multiplier(ed.difficulty)

        station_indices = [
            idx for idx, vid in enumerate(route_path)
            if g.vertices[vid].type == VertexType.FUEL_STATION and g.vertices[vid].active
        ]
        self._plan_station_ids = [route_path[idx] for idx in station_indices]

        fuel_required_list: list[int] = []
        if station_indices:
            fuel_to_first = sum(
                _edge_fuel(route_path[k], route_path[k + 1])
                for k in range(station_indices[0])
            )
            arrival_fuel = max(0, int(current_fuel) - int(round(fuel_to_first)))
            for s_pos, r_idx in enumerate(station_indices):
                next_idx = (
                    station_indices[s_pos + 1]
                    if s_pos + 1 < len(station_indices)
                    else len(route_path) - 1
                )
                seg_fuel = sum(
                    _edge_fuel(route_path[k], route_path[k + 1])
                    for k in range(r_idx, next_idx)
                )
                fuel_required_list.append(max(0, int(-(-seg_fuel // 1))))
        else:
            arrival_fuel = max(0, min(int(C.MAX_FUEL), int(current_fuel)))

        self._plan_fuel_required = fuel_required_list
        self._plan_refuel = refuel_dp(
            fuel_required_list,
            capacity=int(C.MAX_FUEL),
            start_fuel=arrival_fuel,
            max_buy=int(C.FUEL_STATION_MAX_PURCHASE),
            stop_time=C.FUEL_STATION_STOP_TIME,
        )

        self.set_plan_budget(default_budget)
        return self.resource_plan

    def open_resource_planner(self) -> None:
        if not self._has_valid_route():
            self.status_msg = "No valid route for resource planning."
            return
        self._plan_selected_item_id = None
        self._slider_dragging = False
        self.resource_plan = self.compute_resource_plan()
        self.show_resource_modal = True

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
        if self._has_valid_route():
            self.btn_plan_resources.update(dt_ms, mouse_pos)

        for i, btn in enumerate(self.preset_buttons):
            btn.is_selected = (i == self.preset_idx)
            btn.update(dt_ms, mouse_pos)

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if self.show_resource_modal:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                    self._slider_dragging = False
                    self.show_resource_modal = False
                    return None
                if event.key in (pygame.K_LEFT, pygame.K_MINUS):
                    step = 1 if (pygame.key.get_mods() & pygame.KMOD_SHIFT) else 5
                    self.set_plan_budget(self._plan_budget - step)
                    return None
                if event.key in (pygame.K_RIGHT, pygame.K_PLUS, pygame.K_EQUALS):
                    step = 1 if (pygame.key.get_mods() & pygame.KMOD_SHIFT) else 5
                    self.set_plan_budget(self._plan_budget + step)
                    return None
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self._slider_rect.inflate(28, 28).collidepoint(event.pos):
                    self._slider_dragging = True
                    self.set_plan_budget(self._budget_from_mouse_x(event.pos[0]))
                    return None
                if self.modal_close_rect.collidepoint(event.pos):
                    self.modal_close_pressed = True
                    return None
                for vid, r_rect in self._item_row_rects:
                    if r_rect.collidepoint(event.pos):
                        self._plan_selected_item_id = None if self._plan_selected_item_id == vid else vid
                        return None
                if not self.modal_rect.collidepoint(event.pos):
                    self._slider_dragging = False
                    self.show_resource_modal = False
                return None
            elif event.type == pygame.MOUSEMOTION:
                if self._slider_dragging:
                    self.set_plan_budget(self._budget_from_mouse_x(event.pos[0]))
                return None
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if self._slider_dragging:
                    self._slider_dragging = False
                    self.set_plan_budget(self._budget_from_mouse_x(event.pos[0]))
                    return None
                if self.modal_close_pressed:
                    self.modal_close_pressed = False
                    if self.modal_close_rect.collidepoint(event.pos):
                        self.show_resource_modal = False
                return None
            return None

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
            if self.btn_plan_resources.rect.collidepoint(pos) and self._has_valid_route():
                self.btn_plan_resources.is_pressed = True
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

            if self.btn_plan_resources.is_pressed:
                self.btn_plan_resources.is_pressed = False
                if self.btn_plan_resources.rect.collidepoint(pos):
                    self.open_resource_planner()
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

        # 5. Resource Planner Modal (if open)
        if self.show_resource_modal and self.resource_plan is not None:
            self._draw_resource_modal()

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
        if self._has_valid_route():
            self.btn_plan_resources.draw(
                self.screen, self._get_font(self.btn_plan_resources.font_type)
            )
        else:
            D.draw_neu_pressed(
                self.screen, self.btn_plan_resources.rect, self.btn_plan_resources.radius,
                blend_color(BG_BASE, BG_SHADOW_DARK, 0.15), BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=2
            )
            D.draw_neu_text(
                self.screen, "Plan Resources", self._get_font("small_b"),
                TEXT_MUTED, self.btn_plan_resources.rect.center
            )
        self.btn_start_race.draw(self.screen, self._get_font(self.btn_start_race.font_type))

    def _draw_resource_modal(self) -> None:
        plan = self.resource_plan
        if plan is None:
            return

        dim = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((*BG_BASE, 200))
        self.screen.blit(dim, (0, 0))

        D.draw_neu_raised(self.screen, self.modal_rect, 20,
                          BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        title = self.font_header.render(
            "RESOURCE PLANNER (spec §2.3 — live DP & Greedy)", True, TEXT_DARK
        )
        self.screen.blit(title, title.get_rect(
            center=(self.modal_rect.centerx, self.modal_rect.y + 30)
        ))

        sub = self.font_small.render(
            f"Route {self.start_id} → {self.target_id} ({self.preset.upper()}) | "
            "Drag budget slider or press ←/→ to compare DP vs Greedy live",
            True, TEXT_MUTED,
        )
        self.screen.blit(sub, sub.get_rect(
            center=(self.modal_rect.centerx, self.modal_rect.y + 54)
        ))

        x0 = self.modal_rect.x + 36
        w_inner = self.modal_rect.w - 72
        D.draw_neu_divider(self.screen, x0, x0 + w_inner, self.modal_rect.y + 72,
                           shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH)

        # --- Interactive Budget Slider (0..100) ---
        lbl_b = self.font_subhead.render("Budget:", True, TEXT_DARK)
        self.screen.blit(lbl_b, (x0, self.modal_rect.y + 84))

        pygame.draw.rect(self.screen, (215, 205, 232), self._slider_rect, border_radius=7)
        fill_w = int(self._slider_rect.w * (self._plan_budget / 100.0))
        if fill_w > 0:
            fill_rect = pygame.Rect(self._slider_rect.x, self._slider_rect.y, fill_w, self._slider_rect.h)
            pygame.draw.rect(self.screen, ACCENT, fill_rect, border_radius=7)
        knob_x = self._slider_rect.x + fill_w
        knob_y = self._slider_rect.centery
        pygame.draw.circle(self.screen, BG_LIGHT_HIGH, (knob_x, knob_y), 12)
        pygame.draw.circle(self.screen, ACCENT_DEEP, (knob_x, knob_y), 10)

        b_val_surf = self.font_header.render(str(self._plan_budget), True, ACCENT_DEEP)
        self.screen.blit(b_val_surf, (self._slider_rect.right + 22, self.modal_rect.y + 82))
        b_range_surf = self.font_small.render("/ 100", True, TEXT_MUTED)
        self.screen.blit(b_range_surf, (self._slider_rect.right + 66, self.modal_rect.y + 88))

        D.draw_neu_divider(self.screen, x0, x0 + w_inner, self.modal_rect.y + 118,
                           shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH)

        # --- Section A: Nitro Pickups ---
        sec_a = self.font_subhead.render("NITRO PICKUPS (Knapsack DP vs Greedy)", True, ACCENT_DEEP)
        self.screen.blit(sec_a, (x0, self.modal_rect.y + 128))

        cols = [
            ("Item", x0 + 10),
            ("Cost", x0 + 220),
            ("Ben", x0 + 380),
            ("DP", x0 + 530),
            ("Greedy", x0 + 660),
        ]
        hdr_y = self.modal_rect.y + 160
        for h_txt, cx in cols:
            self.screen.blit(self.font_small_b.render(h_txt, True, TEXT_MUTED), (cx, hdr_y))

        ry = hdr_y + 26
        self._item_row_rects = []
        nitro_rows = plan["nitro_rows"]
        if not nitro_rows:
            self.screen.blit(
                self.font_small.render("No active nitro pickups reachable.", True, TEXT_MUTED),
                (x0 + 10, ry),
            )
            ry += 28
        else:
            for row in nitro_rows[:6]:
                row_rect = pygame.Rect(x0, ry - 4, w_inner, 28)
                self._item_row_rects.append((row["vertex_id"], row_rect))
                is_sel = (self._plan_selected_item_id == row["vertex_id"])
                bg_row = ACCENT_SOFT if is_sel else (242, 238, 250)
                pygame.draw.rect(self.screen, bg_row, row_rect, border_radius=6)
                if is_sel:
                    pygame.draw.rect(self.screen, ACCENT_DEEP, row_rect, width=1, border_radius=6)

                self.screen.blit(self.font_small_b.render(row["label"], True, TEXT_DARK), (x0 + 10, ry))
                self.screen.blit(
                    self.font_small.render(f"{row['int_cost']} ({row['detour_cost']:.2f})", True, TEXT_DARK),
                    (x0 + 220, ry),
                )
                self.screen.blit(
                    self.font_small.render(f"{row['benefit']:.0f}", True, TEXT_DARK),
                    (x0 + 380, ry),
                )
                dp_mark = "✓" if row["dp_selected"] else "—"
                gr_mark = "✓" if row["greedy_selected"] else "—"
                dp_col = (40, 155, 85) if row["dp_selected"] else TEXT_MUTED
                gr_col = ACCENT_DEEP if row["greedy_selected"] else TEXT_MUTED
                self.screen.blit(self.font_small_b.render(dp_mark, True, dp_col), (x0 + 536, ry))
                self.screen.blit(self.font_small_b.render(gr_mark, True, gr_col), (x0 + 676, ry))
                ry += 32

        delta = plan["benefit_delta"]
        delta_tag = f"Δ=+{delta} DP better" if delta > 0 else f"Δ={delta}"
        footer_a = (
            f"DP total: {plan['dp_total_benefit']}  |  "
            f"Greedy total: {plan['greedy_total_benefit']}  |  "
            f"{delta_tag}"
        )
        fa_surf = self.font_small_b.render(footer_a, True, ACCENT_DEEP)
        self._delta_rect = fa_surf.get_rect(topleft=(x0 + 10, ry + 8))
        self.screen.blit(fa_surf, self._delta_rect)

        note_offset = 0
        if 0 < len(nitro_rows) <= 3:
            note_txt = (
                f"Note: with current route, only {len(nitro_rows)} pickups available. "
                "Adjust route or try circuit 2/3 for more item diversity."
            )
            self.screen.blit(
                self.font_small.render(note_txt, True, TEXT_MUTED),
                (x0 + 10, ry + 28),
            )
            note_offset = 18

        # --- Section B: Refuel Plan (Refuel DP) ---
        sec_b_y = ry + 48 + note_offset
        D.draw_neu_divider(self.screen, x0, x0 + w_inner, sec_b_y - 10,
                           shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH)
        sec_b = self.font_subhead.render("REFUEL PLAN (Refuel DP)", True, ACCENT_DEEP)
        self.screen.blit(sec_b, (x0, sec_b_y))

        rf_y = sec_b_y + 32
        rplan = plan["refuel_plan"]
        station_ids = plan["station_ids"]
        if not station_ids:
            self.screen.blit(
                self.font_small.render("No refuel needed (no stations on selected leg).", True, TEXT_DARK),
                (x0 + 10, rf_y),
            )
            rf_y += 24
        elif not rplan.feasible:
            self.screen.blit(
                self.font_small_b.render("Infeasible route under current fuel constraints.", True, DANGER),
                (x0 + 10, rf_y),
            )
            rf_y += 24
        elif all(p == 0 for p in rplan.purchases):
            self.screen.blit(
                self.font_small.render("No refuel needed.", True, TEXT_DARK),
                (x0 + 10, rf_y),
            )
            rf_y += 24
        else:
            for sid, qty in zip(station_ids, rplan.purchases):
                txt = f"Station {sid}: buy {qty} units" if qty > 0 else f"Station {sid}: pass (buy 0 units)"
                self.screen.blit(self.font_small.render(txt, True, TEXT_DARK), (x0 + 10, rf_y))
                rf_y += 24

        stop_t = rplan.min_time if rplan.feasible else 0.0
        self.screen.blit(
            self.font_small_b.render(f"Total pit-stop time: {stop_t:.1f} s", True, ACCENT_DEEP),
            (x0 + 10, rf_y + 4),
        )

        # Close button
        if self.modal_close_pressed:
            D.draw_neu_pressed(self.screen, self.modal_close_rect, 14,
                               ACCENT_SOFT, BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=2)
        else:
            D.draw_neu_raised(self.screen, self.modal_close_rect, 14,
                              ACCENT_SOFT, BG_SHADOW_DARK, BG_LIGHT_HIGH)
        D.draw_neu_text(self.screen, "Close", self.font_body_b, ACCENT_DEEP, self.modal_close_rect.center)

        # Hover tooltip on DP vs Greedy delta summary
        mouse_pos = pygame.mouse.get_pos()
        if self._delta_rect.collidepoint(mouse_pos):
            tip_text = (
                "0/1 Knapsack DP evaluates combinations up to budget B; Greedy can get trapped by high value/cost ratio."
                if delta > 0
                else "DP is optimal for any budget B; drag slider lower to observe ratio traps where Greedy diverges."
            )
            tip_surf = self.font_small.render(tip_text, True, TEXT_DARK)
            tip_rect = tip_surf.get_rect(topleft=(x0 + 10, self._delta_rect.bottom + 6))
            tip_box = tip_rect.inflate(14, 8)
            pygame.draw.rect(self.screen, (252, 248, 255), tip_box, border_radius=8)
            pygame.draw.rect(self.screen, ACCENT, tip_box, width=1, border_radius=8)
            self.screen.blit(tip_surf, tip_rect)
