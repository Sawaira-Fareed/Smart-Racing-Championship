"""
Screen 3 — Racing Screen (Section 2.1).

Full Neomorphic (Soft UI) visual overhaul with:
  * Fit-to-rect scaled race track with realistic road surfaces and lane markings
  * Context-aware node icons (checkered start/finish, pulsing checkpoints, pumps, nitro bolts)
  * Procedural top-down car sprites with directional rotation and shadows
  * Integrated Race HUD (Lap, Tabular Monospace Timer, Sim Speed, Interactive Action Pills)
  * Real-time Leaderboard with position badges, color dots, and fuel indicators
  * Dedicated Player Status panel (gradient fuel meter, nitro pips, speed, next CP)
  * Dynamic bottom event ticker displaying active road hazards and shortcuts
  * Tactile Pause and Race-Over modals with mouse and keyboard navigation
"""
from __future__ import annotations

import math
import os
import pygame

from src.core.graph import Graph, EdgeStatus, VertexType
from src.core.racer import Racer
from src.game.ai_opponents import create_ai_racers, create_human_racer, update_ai
from src.game.race_engine import RaceEngine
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
    RACER_COLORS,
    EVENT_COLORS,
    get_racer_color,
    blend_color,
    get_fonts,
)
from src.utils import constants as C
from src.utils import drawing as D


SIM_SPEEDS = [0.5, 1.0, 2.0, 4.0, 8.0]


def _safe_sys_font(name_list: list[str], size: int, bold: bool = False) -> pygame.font.Font:
    for name in name_list:
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f is not None:
                return f
        except Exception:
            pass
    return pygame.font.Font(None, size)


def _compute_graph_transform(vertices, card_rect: pygame.Rect, padding: int = 36):
    """Fit-to-rect coordinate mapping from world coords to screen coords."""
    xs = [v.x for v in vertices]
    ys = [v.y for v in vertices]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    world_w = max(1.0, max_x - min_x)
    world_h = max(1.0, max_y - min_y)

    usable_w = max(1.0, card_rect.width - 2 * padding)
    usable_h = max(1.0, card_rect.height - 2 * padding)

    scale = min(usable_w / world_w, usable_h / world_h)
    drawn_w = world_w * scale
    drawn_h = world_h * scale
    offset_x = card_rect.x + (card_rect.width - drawn_w) / 2.0 - min_x * scale
    offset_y = card_rect.y + (card_rect.height - drawn_h) / 2.0 - min_y * scale

    def to_screen(v) -> tuple[int, int]:
        return (int(round(v.x * scale + offset_x)),
                int(round(v.y * scale + offset_y)))

    def to_screen_pt(wx: float, wy: float) -> tuple[int, int]:
        return (int(round(wx * scale + offset_x)),
                int(round(wy * scale + offset_y)))

    return to_screen, to_screen_pt


class RacingScreen:
    def __init__(self, screen: pygame.Surface, graph: Graph, config: dict,
                 preset: str = "balanced",
                 start_id: int | None = None,
                 target_id: int | None = None,
                 mode: str = "quick_race",
                 is_final_championship_race: bool = False):
        self.screen = screen
        self.graph = graph
        self.config = config
        self.preset = preset or "balanced"
        self.start_id = start_id
        self.target_id = target_id
        self.mode = mode
        self.is_final_championship_race = is_final_championship_race

        # Typography
        self.fonts = get_fonts()
        self.font_title34 = _safe_sys_font(["Segoe UI", "Arial"], 34, bold=True)
        self.font_modal   = _safe_sys_font(["Segoe UI", "Arial"], 28, bold=True)
        self.font_header  = _safe_sys_font(["Segoe UI", "Arial"], 22, bold=True)
        self.font_subhead = _safe_sys_font(["Segoe UI", "Arial"], 18, bold=True)
        self.font_body    = _safe_sys_font(["Segoe UI", "Arial"], 16, bold=False)
        self.font_body_b  = _safe_sys_font(["Segoe UI", "Arial"], 16, bold=True)
        self.font_small   = _safe_sys_font(["Segoe UI", "Arial"], 14, bold=False)
        self.font_small_b = _safe_sys_font(["Segoe UI", "Arial"], 14, bold=True)
        self.font_timer   = _safe_sys_font(["Consolas", "Courier New", "monospace"], 24, bold=True)
        self.font_s       = self.font_small
        self.font_m       = self.font_body_b
        self.font_l       = self.font_header

        # Speed and Pause state
        self.speed_idx = 1   # default 1.0x
        self.paused = False
        self.pulse_time: float = 0.0
        self.ticker_scroll: float = 0.0

        # Human control UI feedback timers
        self.nitro_flash_timer: float = 0.0
        self.toast_message: str = ""
        self.toast_color: tuple[int, int, int] = TEXT_DARK
        self.toast_timer: float = 0.0

        # Layout Geometry
        # Top HUD: 88px (y=0..88)
        # Main Track + Sidebar: y=94..702 (h=608)
        # Bottom Control Hint Bar: y=708..738 (h=30)
        # Event ticker: 56px (y=744..800)
        self.graph_card_rect = pygame.Rect(20, 94, 890, 608)
        self.graph_well_rect = self.graph_card_rect.inflate(-16, -16)
        self.sidebar_rect    = pygame.Rect(930, 94, 330, 608)
        self.hint_bar_rect   = pygame.Rect(20, 708, C.SCREEN_WIDTH - 40, 30)

        # Coordinate transformation
        self.to_screen, self.to_screen_pt = _compute_graph_transform(
            self.graph.vertices.values(), self.graph_well_rect, padding=36
        )

        # Interactive HUD Buttons
        self.btn_pause = pygame.Rect(720, 24, 110, 40)
        self.btn_restart = pygame.Rect(842, 24, 116, 40)
        self.btn_exit = pygame.Rect(970, 24, 96, 40)
        self.hud_btn_hover: dict[str, float] = {"pause": 0.0, "restart": 0.0, "exit": 0.0}

        # Build race session
        self._build_race()

    # ------------------------------------------------------------------
    # Race initialization
    # ------------------------------------------------------------------
    def _build_race(self) -> None:
        human = create_human_racer(0)
        ais = create_ai_racers()
        self.racers: list[Racer] = [human] + ais
        self.engine = RaceEngine(self.graph, self.config, self.racers,
                                 preset=self.preset)
        self.human = human
        self.human_id = human.id

        # Apply Part A start_id selection if provided
        if self.start_id is not None and self.start_id in self.graph.vertices:
            v_start = self.graph.vertices[self.start_id]
            self.human.current_vertex = self.start_id
            self.human.position_x = v_start.x
            self.human.position_y = v_start.y
            self.engine._invalidate_racer(self.human)
            self.engine._ensure_route(self.human)

        self.last_car_angles: dict[int, float] = {r.id: 0.0 for r in self.racers}
        self.prev_positions: dict[int, tuple[float, float]] = {
            r.id: (r.position_x, r.position_y) for r in self.racers
        }
        self.nitro_flash_timer = 0.0
        self.toast_message = ""
        self.toast_timer = 0.0

    # ------------------------------------------------------------------
    # Input handling
    # ------------------------------------------------------------------
    def _show_toast(self, msg: str, color: tuple[int, int, int], duration: float = 1.2) -> None:
        self.toast_message = msg
        self.toast_color = color
        self.toast_timer = duration

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if self.engine.is_over() and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return "race_complete"
            if event.key == pygame.K_ESCAPE:
                return "main_menu"
            if event.key == pygame.K_p:
                self.paused = not self.paused
                return None
            if event.key == pygame.K_LEFTBRACKET:
                self.speed_idx = max(0, self.speed_idx - 1)
                return None
            if event.key == pygame.K_RIGHTBRACKET:
                self.speed_idx = min(len(SIM_SPEEDS) - 1, self.speed_idx + 1)
                return None

            if not self.paused and not self.engine.is_over():
                if event.key == pygame.K_SPACE:
                    ok = self.engine.request_human_nitro(self.human_id)
                    if ok:
                        self.nitro_flash_timer = 0.2
                        self._show_toast("Nitro activated!", (45, 175, 95), 1.0)
                    else:
                        self._show_toast("No nitro available", DANGER, 1.0)
                    return None

                if event.key == pygame.K_r:
                    if self.engine.request_human_refuel(self.human_id):
                        self._show_toast("Refuelling…", (45, 165, 95), C.FUEL_STATION_STOP_TIME)
                    else:
                        self._show_toast("Can't refuel here", TEXT_MUTED, 0.9)
                    return None

                if event.key == pygame.K_s:
                    new_pref = not self.human.prefer_shortcut
                    self.engine.set_human_prefer_shortcut(self.human.id, new_pref)
                    if new_pref:
                        self._show_toast("Shortcuts: PREFERRED", (45, 165, 95), 1.4)
                    else:
                        self._show_toast("Shortcuts: BALANCED", TEXT_MUTED, 1.4)
                    return None

                if event.key == pygame.K_f:
                    if getattr(self.human, "detour_target_station", None) is not None:
                        self.engine.cancel_human_detour(self.human_id)
                        self._show_toast("Detour cancelled", TEXT_MUTED, 1.2)
                    else:
                        res = self.engine.request_human_detour_to_fuel(self.human_id)
                        if res["ok"]:
                            self._show_toast(
                                f"Detour to station {res['station_id']} (cost {res['detour_cost']:.1f})",
                                (45, 175, 95), 1.6,
                            )
                        else:
                            msg = {
                                "not_human": "Only for human racer",
                                "tank_full": "Tank is full",
                                "already_at_station": "At station — press R to refuel",
                                "no_reachable_station": "No reachable fuel station",
                            }.get(res["reason"], "Cannot detour")
                            self._show_toast(msg, DANGER, 1.3)
                    return None

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            pos = event.pos
            # Modals handle clicks first
            if self.paused:
                # Modal Resume, Restart, Exit
                if pygame.Rect(440, 360, 400, 44).collidepoint(pos):
                    self.paused = False
                    return None
                if pygame.Rect(440, 416, 400, 44).collidepoint(pos):
                    self.paused = False
                    self._build_race()
                    return None
                if pygame.Rect(440, 472, 400, 44).collidepoint(pos):
                    return "main_menu"
                return None

            if self.engine.is_over():
                # Race Over Continue button
                if pygame.Rect(440, 480, 400, 50).collidepoint(pos):
                    return "race_complete"
                return None

            # Top HUD action pills
            if self.btn_pause.collidepoint(pos):
                self.paused = not self.paused
                return None
            if self.btn_restart.collidepoint(pos):
                self._build_race()
                return None
            if self.btn_exit.collidepoint(pos):
                return "main_menu"

        return None

    # ------------------------------------------------------------------
    # Physics & State Update
    # ------------------------------------------------------------------
    def update(self, dt_ms: int) -> None:
        real_dt = dt_ms / 1000.0
        self.pulse_time += real_dt
        self.ticker_scroll += real_dt * 45.0
        if self.nitro_flash_timer > 0.0:
            self.nitro_flash_timer = max(0.0, self.nitro_flash_timer - real_dt)
        if self.toast_timer > 0.0:
            self.toast_timer = max(0.0, self.toast_timer - real_dt)
            if self.toast_timer <= 0.0:
                self.toast_message = ""

        # Update button hover lerps
        m_pos = pygame.mouse.get_pos()
        for key, rect in [("pause", self.btn_pause), ("restart", self.btn_restart), ("exit", self.btn_exit)]:
            tgt = 1.0 if rect.collidepoint(m_pos) else 0.0
            self.hud_btn_hover[key] += (tgt - self.hud_btn_hover[key]) * min(1.0, dt_ms / 120.0)

        if self.paused or self.engine.is_over():
            return

        dt = (dt_ms / 1000.0) * SIM_SPEEDS[self.speed_idx]
        step = 1.0 / 60.0
        remaining = dt
        while remaining > 1e-6:
            slice_dt = min(step, remaining)
            self.engine.tick(slice_dt)
            for r in self.racers:
                if not r.is_human:
                    update_ai(r, self.engine)
            remaining -= slice_dt
            if self.engine.is_over():
                break

        # Compute travel angles from movement
        for r in self.racers:
            prev_x, prev_y = self.prev_positions.get(r.id, (r.position_x, r.position_y))
            dx = r.position_x - prev_x
            dy = r.position_y - prev_y
            if dx * dx + dy * dy > 1e-5:
                # Convert to screen angle
                ang = -math.degrees(math.atan2(dy, dx))
                self.last_car_angles[r.id] = ang
            self.prev_positions[r.id] = (r.position_x, r.position_y)

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def draw(self) -> None:
        self.screen.fill(BG_BASE)

        # 1. Top HUD Bar
        self._draw_hud_top_bar()

        # 2. Main Race Canvas (Left)
        self._draw_race_canvas()

        # 3. Sidebar (Right: Leaderboard + Player Status)
        self._draw_sidebar()

        # 4. Bottom Control Hint Bar
        self._draw_control_hint_bar()

        # 5. Bottom Event Ticker
        self._draw_event_ticker_bar()

        # 5. Modals / Overlays
        if self.paused:
            self._draw_pause_modal()
        elif self.engine.is_over():
            self._draw_race_over_modal()

    # ------------------------------------------------------------------
    def _draw_hud_top_bar(self) -> None:
        # Lap badge
        cur_lap = min(self.engine.laps_total, self.human.lap + 1)
        lap_rect = pygame.Rect(20, 20, 160, 48)
        D.draw_neu_raised(self.screen, lap_rect, 14, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)
        D.draw_neu_text(self.screen, f"LAP {cur_lap} / {self.engine.laps_total}",
                        self.font_header, ACCENT_DEEP, lap_rect.center)

        # Race Timer in monospace Consolas
        timer_rect = pygame.Rect(196, 20, 200, 48)
        D.draw_neu_raised(self.screen, timer_rect, 14, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)
        m = int(self.engine.elapsed // 60)
        s = self.engine.elapsed - m * 60
        timer_str = f"TIME {m:02d}:{s:04.1f}"
        D.draw_neu_text(self.screen, timer_str, self.font_timer, TEXT_DARK, timer_rect.center)

        # Sim speed badge
        speed = SIM_SPEEDS[self.speed_idx]
        speed_rect = pygame.Rect(412, 20, 150, 48)
        D.draw_neu_raised(self.screen, speed_rect, 14, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)
        D.draw_neu_text(self.screen, f"SIM {speed:g}× [[/]]", self.font_subhead, TEXT_DARK, speed_rect.center)

        # Interactive action pills: Pause, Restart, Exit
        for name, rect, label in [
            ("pause", self.btn_pause, "PAUSE [P]"),
            ("restart", self.btn_restart, "RESTART"),
            ("exit", self.btn_exit, "EXIT [ESC]"),
        ]:
            h_t = self.hud_btn_hover[name]
            fill_c = blend_color(BG_BASE, ACCENT_SOFT, h_t * 0.6)
            txt_c = blend_color(TEXT_DARK, ACCENT_DEEP, h_t)
            D.draw_neu_raised(self.screen, rect, 12, fill_c, BG_SHADOW_DARK, BG_LIGHT_HIGH)
            D.draw_neu_text(self.screen, label, self.font_small_b, txt_c, rect.center)

        # Active Hazards count badge
        active_hazards = sum(1 for e in self.graph.edges.values() if e.status != EdgeStatus.OPEN)
        hazard_rect = pygame.Rect(C.SCREEN_WIDTH - 20 - 180, 20, 180, 48)
        D.draw_neu_raised(self.screen, hazard_rect, 14, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)
        haz_col = DANGER if active_hazards > 0 else (60, 180, 120)
        D.draw_neu_text(self.screen, f"{active_hazards} HAZARDS", self.font_subhead, haz_col, hazard_rect.center)

    # ------------------------------------------------------------------
    def _draw_race_canvas(self) -> None:
        # Outer raised card
        D.draw_neu_raised(self.screen, self.graph_card_rect, 20,
                          BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        # Inset dark well
        well_col = blend_color(BG_BASE, BG_SHADOW_DARK, 0.15)
        pygame.draw.rect(self.screen, well_col, self.graph_well_rect, border_radius=16)

        # 1. Roads (edges)
        for edge in self.graph.edges.values():
            va = self.graph.vertices[edge.from_vertex]
            vb = self.graph.vertices[edge.to_vertex]
            p1 = self.to_screen(va)
            p2 = self.to_screen(vb)
            D.draw_road_segment(self.screen, p1, p2, edge=edge)

        # 2. Nodes (vertices)
        next_cp_id = None
        if self.human.next_checkpoint < len(self.engine.mandatory_checkpoints):
            next_cp_id = self.engine.mandatory_checkpoints[self.human.next_checkpoint]

        for v in self.graph.vertices.values():
            pt = self.to_screen(v)
            if v.type in (VertexType.START, VertexType.FINISH):
                D.draw_start_finish_node(self.screen, pt, radius=15)
            elif v.type == VertexType.CHECKPOINT and v.checkpoint_order is not None:
                is_next = (v.id == next_cp_id)
                # Check if human already passed this CP in the current lap
                passed = False
                if v.checkpoint_order <= self.human.next_checkpoint:
                    passed = True
                D.draw_checkpoint_node(self.screen, pt, v.checkpoint_order,
                                       is_next=is_next, is_passed=passed,
                                       pulse_time=self.pulse_time, font=self.font_small_b)
            elif v.type == VertexType.FUEL_STATION:
                D.draw_fuel_station_node(self.screen, pt, active=v.active)
            elif v.type == VertexType.NITRO_PICKUP:
                D.draw_nitro_pickup_node(self.screen, pt, active=v.active, pulse_time=self.pulse_time)
            elif v.type == VertexType.DEAD_END:
                cx, cy = pt
                pygame.draw.circle(self.screen, (150, 140, 165), (cx, cy), 8)
                pygame.draw.circle(self.screen, (58, 44, 88), (cx, cy), 8, 1)
                pygame.draw.line(self.screen, (90, 80, 105), (cx - 4, cy - 4), (cx + 4, cy + 4), 2)
                pygame.draw.line(self.screen, (90, 80, 105), (cx - 4, cy + 4), (cx + 4, cy - 4), 2)
            else:
                # Intersection
                cx, cy = pt
                pygame.draw.circle(self.screen, BG_LIGHT_HIGH, (cx, cy), 8)
                pygame.draw.circle(self.screen, ACCENT_SOFT, (cx, cy), 8, 2)

        # 3. Cars
        for r in self.racers:
            c_pos = self.to_screen_pt(r.position_x, r.position_y)
            c_col = get_racer_color(r.id)
            c_angle = self.last_car_angles.get(r.id, 0.0)
            c_name = "YOU" if r.is_human else r.name.split()[0]
            D.draw_car_sprite(self.screen, c_pos, c_angle, c_col,
                              is_player=r.is_human, name=c_name, font=self.font_small_b)

        # 4. Green flash border ONLY when nitro fires
        if self.nitro_flash_timer > 0.0:
            pygame.draw.rect(self.screen, (50, 200, 95), self.graph_card_rect, width=4, border_radius=20)

        # 5. Context prompt / Refuelling / Toast overlay inside canvas
        if self.engine.is_racer_refuelling(self.human_id):
            pill = pygame.Rect(self.graph_well_rect.x + 14, self.graph_well_rect.y + 12, 180, 32)
            D.draw_neu_raised(self.screen, pill, 12, blend_color(BG_BASE, (50, 175, 95), 0.22),
                              BG_SHADOW_DARK, BG_LIGHT_HIGH)
            D.draw_neu_text(self.screen, "Refuelling…", self.font_small_b, (35, 130, 70), pill.center)
        elif self.human.station_pause_remaining > 0.0:
            rem = self.human.station_pause_remaining
            prompt_str = f"R: Refuel here   (auto-continue in {rem:.1f}s)"
            p_surf = self.font_small_b.render(prompt_str, True, (30, 125, 65))
            pill = pygame.Rect(self.graph_well_rect.x + 14, self.graph_well_rect.y + 12,
                               max(280, p_surf.get_width() + 28), 32)
            D.draw_neu_raised(self.screen, pill, 12, blend_color(BG_BASE, (60, 180, 110), 0.2),
                              BG_SHADOW_DARK, BG_LIGHT_HIGH)
            self.screen.blit(p_surf, p_surf.get_rect(center=pill.center))
        elif self.engine.can_human_refuel(self.human_id):
            prompt_str = f"R: Refuel here (fuel: {int(round(self.human.fuel))}/100)"
            pill = pygame.Rect(self.graph_well_rect.x + 14, self.graph_well_rect.y + 12, 260, 32)
            D.draw_neu_raised(self.screen, pill, 12, blend_color(BG_BASE, (60, 180, 110), 0.2),
                              BG_SHADOW_DARK, BG_LIGHT_HIGH)
            D.draw_neu_text(self.screen, prompt_str, self.font_small_b, (30, 125, 65), pill.center)

        detour_id = getattr(self.human, "detour_target_station", None)
        if detour_id is not None:
            d_txt = f"Detour → Station {detour_id} (F: cancel)"
            d_surf = self.font_small_b.render(d_txt, True, (30, 130, 75))
            dw = max(220, d_surf.get_width() + 24)
            d_pill = pygame.Rect(self.graph_well_rect.right - dw - 14,
                                 self.graph_well_rect.y + 12, dw, 32)
            D.draw_neu_raised(self.screen, d_pill, 12, blend_color(BG_BASE, (60, 180, 110), 0.18),
                              BG_SHADOW_DARK, BG_LIGHT_HIGH)
            self.screen.blit(d_surf, d_surf.get_rect(center=d_pill.center))

        if self.toast_timer > 0.0 and self.toast_message:
            t_surf = self.font_subhead.render(self.toast_message, True, self.toast_color)
            tw = max(160, t_surf.get_width() + 36)
            toast_rect = pygame.Rect(self.graph_well_rect.centerx - tw // 2,
                                     self.graph_well_rect.y + 12, tw, 34)
            D.draw_neu_raised(self.screen, toast_rect, 14, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)
            self.screen.blit(t_surf, t_surf.get_rect(center=toast_rect.center))

    # ------------------------------------------------------------------
    def _draw_sidebar(self) -> None:
        # Leaderboard Card (Top)
        lb_rect = pygame.Rect(self.sidebar_rect.x, self.sidebar_rect.y,
                              self.sidebar_rect.width, 286)
        D.draw_neu_raised(self.screen, lb_rect, 18, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        head_surf = self.font_header.render("LEADERBOARD", True, TEXT_DARK)
        self.screen.blit(head_surf, (lb_rect.x + 20, lb_rect.y + 14))

        # Sort racers by progress
        def progress(r: Racer):
            if r.finished:
                return (3, -r.total_time)
            if r.dnf:
                return (-1, 0)
            return (1, r.lap, r.next_checkpoint, r.edge_progress)

        ordered = sorted(self.racers, key=progress, reverse=True)
        row_y = lb_rect.y + 50

        for rank, r in enumerate(ordered, start=1):
            row_rect = pygame.Rect(lb_rect.x + 14, row_y, lb_rect.width - 28, 48)
            if r.is_human:
                # Highlight player row
                D.draw_neu_pressed(self.screen, row_rect, 12,
                                   blend_color(BG_BASE, ACCENT_SOFT, 0.5),
                                   BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=2)
            else:
                pygame.draw.rect(self.screen, blend_color(BG_BASE, BG_LIGHT_HIGH, 0.5),
                                 row_rect, border_radius=12)

            # Rank badge
            b_center = (row_rect.x + 20, row_rect.centery)
            pygame.draw.circle(self.screen, ACCENT_DEEP if r.is_human else TEXT_DARK, b_center, 12)
            b_txt = self.font_small_b.render(str(rank), True, BG_LIGHT_HIGH)
            self.screen.blit(b_txt, b_txt.get_rect(center=b_center))

            # Racer color dot
            c_center = (row_rect.x + 44, row_rect.centery)
            pygame.draw.circle(self.screen, get_racer_color(r.id), c_center, 7)
            pygame.draw.circle(self.screen, TEXT_DARK, c_center, 7, 1)

            # Name
            disp_name = "YOU" if r.is_human else r.name[:10]
            name_surf = self.font_body_b.render(disp_name, True, TEXT_DARK)
            self.screen.blit(name_surf, (row_rect.x + 58, row_rect.centery - 14))

            # Tag / progress
            if r.finished:
                p_str = f"FIN {r.total_time:.1f}s"
                p_col = (60, 180, 100)
            elif r.dnf:
                p_str = "DNF"
                p_col = DANGER
            else:
                p_str = f"L{r.lap+1} CP{r.next_checkpoint}"
                p_col = TEXT_MUTED
            p_surf = self.font_small.render(p_str, True, p_col)
            self.screen.blit(p_surf, (row_rect.x + 58, row_rect.centery + 1))

            # Mini fuel meter right-aligned
            f_rect = pygame.Rect(row_rect.right - 64, row_rect.centery - 5, 56, 10)
            D.draw_fuel_bar(self.screen, f_rect, r.fuel, max_fuel=C.MAX_FUEL, show_label=False)

            row_y += 54

        # Player Status Card (Bottom)
        ps_rect = pygame.Rect(self.sidebar_rect.x, lb_rect.bottom + 12,
                              self.sidebar_rect.width, 310)
        D.draw_neu_raised(self.screen, ps_rect, 18, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        head_ps = self.font_header.render("YOUR STATUS", True, TEXT_DARK)
        self.screen.blit(head_ps, (ps_rect.x + 20, ps_rect.y + 14))

        # Fuel Meter (amber < 25%, red < 10%)
        fuel_lbl = self.font_small_b.render("FUEL CAPACITY", True, TEXT_MUTED)
        self.screen.blit(fuel_lbl, (ps_rect.x + 20, ps_rect.y + 44))
        detour_id = getattr(self.human, "detour_target_station", None)
        if detour_id is not None:
            dt_surf = self.font_small_b.render(f"Detour → St {detour_id} (F: cancel)", True, (35, 145, 85))
            self.screen.blit(dt_surf, (ps_rect.right - 20 - dt_surf.get_width(), ps_rect.y + 44))
        fuel_bar_rect = pygame.Rect(ps_rect.x + 20, ps_rect.y + 64, ps_rect.width - 40, 18)
        self._draw_human_fuel_bar(fuel_bar_rect, self.human.fuel, max_fuel=C.MAX_FUEL)

        # Nitro Pips + Manual SPACE key indicator
        nitro_lbl = self.font_small_b.render("NITRO CHARGES", True, TEXT_MUTED)
        self.screen.blit(nitro_lbl, (ps_rect.x + 20, ps_rect.y + 94))
        space_hint = f"SPACE  Nitro ({self.human.nitro_charges}/{C.MAX_NITRO})"
        space_col = ACCENT_DEEP if self.human.nitro_charges > 0 else TEXT_MUTED
        space_surf = self.font_small_b.render(space_hint, True, space_col)
        self.screen.blit(space_surf, (ps_rect.right - 20 - space_surf.get_width(), ps_rect.y + 94))
        D.draw_nitro_pips(self.screen, (ps_rect.x + 60, ps_rect.y + 118),
                          charges=self.human.nitro_charges, max_charges=C.MAX_NITRO,
                          font=self.font_small_b)

        # Speed & Boost indicator
        nitro_active = (self.human.nitro_active_until > self.engine.elapsed
                        or self.human.nitro_remaining_time > 0.0)
        speed_boost = "1.5× NITRO BOOST!" if nitro_active else "1.0× NORMAL"
        speed_col = (210, 145, 20) if nitro_active else TEXT_DARK
        sp_lbl = self.font_small.render("Engine Output:", True, TEXT_MUTED)
        sp_val = self.font_body_b.render(speed_boost, True, speed_col)
        self.screen.blit(sp_lbl, (ps_rect.x + 20, ps_rect.y + 144))
        self.screen.blit(sp_val, (ps_rect.x + 130, ps_rect.y + 142))

        # Next Waypoint / Checkpoint
        next_cp = self.human.next_checkpoint + 1
        cp_total = len(self.engine.mandatory_checkpoints)
        cp_txt = f"Checkpoint {next_cp} of {cp_total}" if next_cp <= cp_total else "Finish Line"
        wp_lbl = self.font_small.render("Next Waypoint:", True, TEXT_MUTED)
        wp_val = self.font_body_b.render(cp_txt, True, ACCENT_DEEP)
        self.screen.blit(wp_lbl, (ps_rect.x + 20, ps_rect.y + 170))
        self.screen.blit(wp_val, (ps_rect.x + 130, ps_rect.y + 168))

        # Node & Active Route Preset summary
        st_lbl = self.font_small.render("Current Node:", True, TEXT_MUTED)
        st_val = self.font_body_b.render(f"Node {self.human.current_vertex}", True, TEXT_DARK)
        self.screen.blit(st_lbl, (ps_rect.x + 20, ps_rect.y + 196))
        self.screen.blit(st_val, (ps_rect.x + 130, ps_rect.y + 194))

        active_preset = "Speed (Shortcuts)" if self.human.prefer_shortcut else "Balanced"
        pr_col = (45, 165, 95) if self.human.prefer_shortcut else ACCENT
        pr_lbl = self.font_small.render("Route Preset:", True, TEXT_MUTED)
        pr_val = self.font_body_b.render(active_preset, True, pr_col)
        self.screen.blit(pr_lbl, (ps_rect.x + 20, ps_rect.y + 222))
        self.screen.blit(pr_val, (ps_rect.x + 130, ps_rect.y + 220))

        # Shortcuts & Refuel Interactive Status Pills
        sc_state = "ON" if self.human.prefer_shortcut else "OFF"
        sc_col = (40, 155, 85) if self.human.prefer_shortcut else TEXT_MUTED
        sc_pill = pygame.Rect(ps_rect.x + 20, ps_rect.y + 252, ps_rect.width - 40, 22)
        sc_surf = self.font_small_b.render(f"S  Shortcuts [{sc_state}]", True, sc_col)
        self.screen.blit(sc_surf, (sc_pill.x, sc_pill.y))

        if self.engine.is_racer_refuelling(self.human_id):
            rf_txt = "Refuelling… (pit stop 2.0s)"
            rf_col = (40, 155, 85)
        elif self.human.station_pause_remaining > 0.0:
            rf_txt = f"R: Refuel here ({self.human.station_pause_remaining:.1f}s)"
            rf_col = (40, 155, 85)
        elif self.engine.can_human_refuel(self.human_id):
            rf_txt = f"R  Refuel here (fuel: {int(round(self.human.fuel))}/100)"
            rf_col = (40, 155, 85)
        else:
            rf_txt = "R  Refuel here (at fuel station)"
            rf_col = TEXT_MUTED
        rf_surf = self.font_small_b.render(rf_txt, True, rf_col)
        self.screen.blit(rf_surf, (ps_rect.x + 20, ps_rect.y + 276))

    def _draw_human_fuel_bar(self, rect: pygame.Rect, current_fuel: float,
                             max_fuel: float = 100.0) -> None:
        pygame.draw.rect(self.screen, (200, 190, 220), rect, border_radius=rect.height // 2)
        inner_trough = rect.inflate(-2, -2)
        pygame.draw.rect(self.screen, (45, 36, 62), inner_trough, border_radius=inner_trough.height // 2)

        pct = max(0.0, min(1.0, current_fuel / max(1.0, max_fuel)))
        if pct > 0.0:
            fill_w = max(rect.height, int(inner_trough.width * pct))
            fill_rect = pygame.Rect(inner_trough.x, inner_trough.y,
                                    min(fill_w, inner_trough.width), inner_trough.height)
            if pct < 0.10:
                bar_col = (225, 75, 85)     # Red < 10%
            elif pct < 0.25:
                bar_col = (245, 175, 45)    # Amber < 25%
            else:
                bar_col = (60, 195, 120)    # Green >= 25%
            pygame.draw.rect(self.screen, bar_col, fill_rect, border_radius=fill_rect.height // 2)

        txt = self.font_small_b.render(f"{int(current_fuel)} / {int(max_fuel)}", True, (248, 245, 255))
        self.screen.blit(txt, txt.get_rect(center=rect.center))

    # ------------------------------------------------------------------
    def _draw_control_hint_bar(self) -> None:
        D.draw_neu_raised(self.screen, self.hint_bar_rect, 12,
                          blend_color(BG_BASE, BG_LIGHT_HIGH, 0.25),
                          BG_SHADOW_DARK, BG_LIGHT_HIGH)
        sc_state = "ON" if self.human.prefer_shortcut else "OFF"
        if self.engine.is_racer_refuelling(self.human_id):
            refuel_hint = "R: Refuelling…"
        elif self.human.station_pause_remaining > 0.0:
            refuel_hint = f"R: Refuel here (auto-continue in {self.human.station_pause_remaining:.1f}s)"
        else:
            refuel_hint = "R: Refuel"
        detour_id = getattr(self.human, "detour_target_station", None)
        detour_hint = f"F: Detour→{detour_id} (cancel)" if detour_id is not None else "F: Detour to fuel"
        hint_text = (
            f"{detour_hint}"
            f"   |   SPACE: Nitro ({self.human.nitro_charges}/{C.MAX_NITRO})"
            f"   |   {refuel_hint}"
            f"   |   S: Shortcuts {sc_state}"
        )
        hint_col = (35, 135, 75) if (self.human.station_pause_remaining > 0.0 or self.engine.can_human_refuel(self.human_id)) else TEXT_DARK
        D.draw_neu_text(self.screen, hint_text, self.font_small_b, hint_col,
                        self.hint_bar_rect.center)

    # ------------------------------------------------------------------
    def _draw_event_ticker_bar(self) -> None:
        ticker_rect = pygame.Rect(0, 744, C.SCREEN_WIDTH, 56)
        active_events = []

        # Road blockages & restrictions
        for edge in self.graph.edges.values():
            if edge.status == EdgeStatus.BLOCKED:
                active_events.append((f"⚠ Road {edge.id} BLOCKED", DANGER))
            elif edge.status == EdgeStatus.RESTRICTED:
                active_events.append((f"▲ Road {edge.id} RESTRICTED", (240, 160, 40)))
            elif edge.is_shortcut:
                active_events.append((f"⚡ Shortcut {edge.id} OPEN", ACCENT))

        # Recent engine log messages
        for entry in self.engine.log[-4:]:
            active_events.append((f"[{entry.t:4.1f}s] {entry.message[:32]}", TEXT_MUTED))

        D.draw_event_ticker(self.screen, ticker_rect, active_events,
                            scroll_offset=self.ticker_scroll, font=self.font_small_b)

    # ------------------------------------------------------------------
    def _draw_pause_modal(self) -> None:
        dim = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((*BG_BASE, 195))
        self.screen.blit(dim, (0, 0))

        modal_rect = pygame.Rect(400, 240, 480, 310)
        D.draw_neu_raised(self.screen, modal_rect, 20, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        title = self.font_modal.render("RACE PAUSED", True, TEXT_DARK)
        self.screen.blit(title, title.get_rect(center=(C.SCREEN_WIDTH // 2, modal_rect.y + 45)))

        # Stacked action buttons
        for by, label in [(360, "▶ RESUME (P)"), (416, "↻ RESTART"), (472, "← EXIT (ESC)")]:
            brect = pygame.Rect(440, by, 400, 44)
            D.draw_neu_raised(self.screen, brect, 14, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)
            D.draw_neu_text(self.screen, label, self.font_subhead, ACCENT_DEEP, brect.center)

    # ------------------------------------------------------------------
    def _draw_race_over_modal(self) -> None:
        dim = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((*BG_BASE, 205))
        self.screen.blit(dim, (0, 0))

        modal_rect = pygame.Rect(380, 200, 520, 380)
        D.draw_neu_raised(self.screen, modal_rect, 20, BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        # Title based on player's position
        rank = 1
        for i, rid in enumerate(self.engine.finished_order, start=1):
            if rid == self.human.id:
                rank = i
                break
        if self.human.dnf:
            title_text = "RACE OVER — DNF"
            t_col = DANGER
        elif rank == 1:
            title_text = "VICTORY! YOU FINISHED 1ST!"
            t_col = ACCENT_DEEP
        else:
            suffix = "TH" if rank >= 4 else ("ND" if rank == 2 else "RD")
            title_text = f"YOU FINISHED {rank}{suffix}!"
            t_col = TEXT_DARK

        t_surf = self.font_modal.render(title_text, True, t_col)
        self.screen.blit(t_surf, t_surf.get_rect(center=(C.SCREEN_WIDTH // 2, modal_rect.y + 40)))

        # Subtitle
        sub_str = f"Final Elapsed: {self.engine.elapsed:.2f} seconds"
        s_surf = self.font_body.render(sub_str, True, TEXT_MUTED)
        self.screen.blit(s_surf, s_surf.get_rect(center=(C.SCREEN_WIDTH // 2, modal_rect.y + 75)))

        # Mini Standings Table
        ty = modal_rect.y + 115
        for i, rid in enumerate(self.engine.finished_order[:4], start=1):
            r = self.engine._racer_by_id(rid)
            r_str = f"{i}. {'YOU' if r.is_human else r.name} — {r.total_time:.2f}s"
            col = ACCENT if r.is_human else TEXT_DARK
            t_img = self.font_body_b.render(r_str, True, col)
            self.screen.blit(t_img, (modal_rect.x + 80, ty))
            ty += 28

        # Buttons
        ret_rect = pygame.Rect(440, 480, 400, 50)
        D.draw_neu_raised(self.screen, ret_rect, 16, ACCENT_SOFT, BG_SHADOW_DARK, BG_LIGHT_HIGH)
        if self.mode == "championship" and self.is_final_championship_race:
            btn_label = "VIEW FINAL STANDINGS (ENTER / SPACE) →"
        elif self.mode == "championship":
            btn_label = "NEXT CIRCUIT (ENTER / SPACE) →"
        else:
            btn_label = "VIEW DASHBOARD (ENTER / SPACE) →"
        D.draw_neu_text(self.screen, btn_label, self.font_subhead, ACCENT_DEEP, ret_rect.center)
