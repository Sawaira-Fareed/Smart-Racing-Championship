"""
Screen 1 — Main Menu (Section 2.1).
Neomorphic (Soft UI) redesign in a soft lilac/purple palette.

Provides:
  * Championship
  * Quick Race
  * Track Explorer (direct shortcut)
  * Algorithm Lab
  * Dashboard
  * Instructions & Rules (neomorphic modal overlay)
  * Quit

Returns an action string from handle_event() so run.py can route to the
next screen. No game logic here.
"""
from __future__ import annotations

import pygame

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
from src.utils.drawing import draw_neu_raised, draw_neu_pressed, draw_neu_text, draw_neu_divider


class MainMenu:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.fonts = get_fonts()

        # Typography for menu & instructions modal
        self.font_btn = pygame.font.SysFont("segoe ui", 24, bold=True)
        self.font_modal_title = pygame.font.SysFont("segoe ui", 28, bold=True)
        self.font_modal_head = pygame.font.SysFont("segoe ui", 17, bold=True)
        self.font_modal_body = pygame.font.SysFont("segoe ui", 14, bold=False)

        # Layout constants (7 buttons cleanly centered below title)
        btn_w = 360
        btn_h = 52
        gap = 13
        start_y = 232
        center_x = C.SCREEN_WIDTH // 2

        btn_defs = [
            ("Championship", "championship"),
            ("Quick Race", "quick_race"),
            ("Track Explorer", "track_explorer"),
            ("Algorithm Lab", "algorithm_lab"),
            ("Dashboard", "dashboard"),
            ("Instructions & Rules", "instructions"),
            ("Quit", "quit"),
        ]

        self.buttons: list[dict] = [
            {
                "text": text,
                "action": action,
                "rect": pygame.Rect(center_x - btn_w // 2, start_y + i * (btn_h + gap), btn_w, btn_h),
                "progress": 0.0,  # 0.0 (idle) -> 1.0 (hovered)
            }
            for i, (text, action) in enumerate(btn_defs)
        ]

        # Interaction tracking
        self.hover_index: int | None = None
        self.pressed_index: int | None = None

        # Instructions modal state
        self.show_instructions: bool = False
        self.modal_rect = pygame.Rect(190, 96, 900, 608)
        self.modal_close_rect = pygame.Rect(C.SCREEN_WIDTH // 2 - 140, self.modal_rect.bottom - 64, 280, 44)
        self.modal_close_pressed: bool = False

        # Entrance animation: subtle title fade-in once over 400ms (no loop)
        self.title_timer: float = 0.0
        self.title_fade_duration: float = 0.4
        self._build_title_surface()

    def _build_title_surface(self) -> None:
        """Pre-render title text block to an alpha surface for smooth fade-in."""
        self.title_surf = pygame.Surface((C.SCREEN_WIDTH, 230), pygame.SRCALPHA)
        center_x = C.SCREEN_WIDTH // 2

        draw_neu_text(self.title_surf, "SMART RACING", self.fonts["title"], TEXT_DARK, (center_x, 62))
        draw_neu_text(self.title_surf, "CHAMPIONSHIP", self.fonts["subtitle"], ACCENT, (center_x, 126))
        draw_neu_text(self.title_surf, "Design & Analysis of Algorithms", self.fonts["hint"], TEXT_MUTED, (center_x, 174))

    # ---------- input ----------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        # Modal input captures priority when open
        if self.show_instructions:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_i, pygame.K_h):
                    self.show_instructions = False
                    return None
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.modal_close_rect.collidepoint(event.pos):
                    self.modal_close_pressed = True
                elif not self.modal_rect.collidepoint(event.pos):
                    self.show_instructions = False
                return None
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if self.modal_close_pressed:
                    self.modal_close_pressed = False
                    if self.modal_close_rect.collidepoint(event.pos):
                        self.show_instructions = False
                return None
            return None

        # Keyboard shortcuts on menu
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "quit"
            if event.key in (pygame.K_i, pygame.K_h):
                self.show_instructions = True
                return None

        # Mouse motion -> update hover index
        if event.type == pygame.MOUSEMOTION:
            self.hover_index = None
            for i, btn in enumerate(self.buttons):
                if btn["rect"].collidepoint(event.pos):
                    self.hover_index = i
                    break

        # Left mouse click down
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.pressed_index = None
            for i, btn in enumerate(self.buttons):
                if btn["rect"].collidepoint(event.pos):
                    self.pressed_index = i
                    break

        # Left mouse click up -> fire action if released over the same button
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.pressed_index is not None:
                idx = self.pressed_index
                self.pressed_index = None
                if 0 <= idx < len(self.buttons):
                    if self.buttons[idx]["rect"].collidepoint(event.pos):
                        act = self.buttons[idx]["action"]
                        if act == "instructions":
                            self.show_instructions = True
                            return None
                        return act

        return None

    # ---------- update / animation ----------
    def update(self, dt_ms: int = 16) -> None:
        """Step hover lerp and entrance fade timers (target 60 FPS)."""
        dt_sec = min(dt_ms, 50) / 1000.0

        if self.title_timer < self.title_fade_duration:
            self.title_timer = min(self.title_fade_duration, self.title_timer + dt_sec)

        if self.show_instructions:
            return

        mouse_pos = pygame.mouse.get_pos()
        self.hover_index = None
        for i, btn in enumerate(self.buttons):
            if btn["rect"].collidepoint(mouse_pos):
                self.hover_index = i
                break

        step = (min(dt_ms, 50)) / 120.0
        for i, btn in enumerate(self.buttons):
            if i == self.hover_index:
                btn["progress"] = min(1.0, btn["progress"] + step)
            else:
                btn["progress"] = max(0.0, btn["progress"] - step)

    # ---------- draw ----------
    def draw(self) -> None:
        self.screen.fill(BG_BASE)

        # 1. Top area: Title block with entrance fade-in
        alpha = min(255, int((self.title_timer / self.title_fade_duration) * 255))
        if alpha < 255:
            temp_title = self.title_surf.copy()
            temp_title.set_alpha(alpha)
            self.screen.blit(temp_title, (0, 0))
        else:
            self.screen.blit(self.title_surf, (0, 0))

        quit_hover_bg = blend_color(BG_BASE, DANGER, 0.4)

        # 2. Center area: Vertical stack of neomorphic buttons
        for i, btn in enumerate(self.buttons):
            rect = btn["rect"]
            is_hovered = (i == self.hover_index)
            is_pressed = (i == self.pressed_index and is_hovered)
            p = btn["progress"]
            is_quit = (btn["action"] == "quit")

            target_hover_bg = quit_hover_bg if is_quit else ACCENT_SOFT

            if is_pressed:
                draw_rect = rect.inflate(-int(rect.w * 0.03), -int(rect.h * 0.03))
                base_color = target_hover_bg
                label_color = ACCENT_DEEP
                draw_neu_pressed(
                    self.screen,
                    draw_rect,
                    radius=16,
                    base_color=base_color,
                    shadow_color=BG_SHADOW_DARK,
                    highlight_color=BG_LIGHT_HIGH,
                    inset=4,
                )
            else:
                draw_rect = rect
                base_color = blend_color(BG_BASE, target_hover_bg, p)
                label_color = TEXT_DARK
                draw_neu_raised(
                    self.screen,
                    draw_rect,
                    radius=16,
                    base_color=base_color,
                    shadow_color=BG_SHADOW_DARK,
                    highlight_color=BG_LIGHT_HIGH,
                    shadow_offset=5,
                    shadow_blur=10,
                )

            draw_neu_text(
                self.screen,
                btn["text"],
                self.font_btn,
                label_color,
                draw_rect.center,
            )

        # 3. Bottom area: Subtle hint text
        draw_neu_text(
            self.screen,
            "Click a mode to start  ·  I: Instructions  ·  ESC: Quit",
            self.fonts["body"],
            TEXT_MUTED,
            (C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT - 34),
        )

        # 4. Instructions & Rules modal overlay
        if self.show_instructions:
            self._draw_instructions_modal()

    def _draw_instructions_modal(self) -> None:
        dim = pygame.Surface((C.SCREEN_WIDTH, C.SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((*BG_BASE, 200))
        self.screen.blit(dim, (0, 0))

        draw_neu_raised(
            self.screen, self.modal_rect, radius=22,
            base_color=BG_BASE, shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH,
            shadow_offset=6, shadow_blur=14,
        )

        title = self.font_modal_title.render("INSTRUCTIONS & GAME RULES", True, TEXT_DARK)
        self.screen.blit(title, title.get_rect(center=(C.SCREEN_WIDTH // 2, self.modal_rect.y + 38)))
        draw_neu_divider(
            self.screen, self.modal_rect.x + 32, self.modal_rect.right - 32, self.modal_rect.y + 66,
            shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH,
        )

        sections = [
            (
                "GAME MODES",
                [
                    "• Championship: Race across 3 circuits (2 laps each) toward the final Championship Dashboard.",
                    "• Quick Race: Pick any circuit, inspect its routes, and run a single race.",
                    "• Track Explorer: Compare BFS, DFS (dead-ends & alternatives), Dijkstra, and A* across 4 cost presets.",
                    "• Algorithm Lab: Step-by-step playback of all 14 algorithms using the real engine implementations.",
                ],
            ),
            (
                "RACE MECHANICS (SPEC §4)",
                [
                    "• Mandatory Checkpoints: Visit all 10 checkpoints in exact sequential order (1 -> 10) before each lap counts.",
                    "• Fuel & Refuel: Max tank 100. Edge burn = fuelCost * (1 + 0.1*(eff_diff - 1)). Fuel stations add up to +40 with 2.0s stop.",
                    "• Nitro Boost: Max 3 charges. Grants 1.5x speed for 4.0s with 2.0x fuel consumption while active.",
                    "• Dynamic Events: Min-heap scheduler fires road blockages, shortcut toggles, oil spills, and restrictions live.",
                ],
            ),
            (
                "CONTROLS & SHORTCUTS",
                [
                    "• Track Explorer: Click vertex = Start  |  Shift+Click = Target  |  TAB = Cycle preset  |  SPACE = Recompute",
                    "• Racing: N = Fire Nitro  |  [ / ] = Sim Speed (0.5x..8x)  |  P = Pause  |  R = Restart  |  ESC = Menu",
                    "• Algorithm Lab & Dashboard: TAB = Switch algorithm/sort  |  SPACE/BACKSPACE = Step  |  +/- = Top-k",
                ],
            ),
        ]

        y = self.modal_rect.y + 84
        x = self.modal_rect.x + 40
        for head_txt, lines in sections:
            h_surf = self.font_modal_head.render(head_txt, True, ACCENT_DEEP)
            self.screen.blit(h_surf, (x, y))
            y += 26
            for ln in lines:
                b_surf = self.font_modal_body.render(ln, True, TEXT_DARK)
                self.screen.blit(b_surf, (x + 8, y))
                y += 22
            y += 14

        # Close button
        if self.modal_close_pressed:
            draw_neu_pressed(
                self.screen, self.modal_close_rect, radius=14,
                base_color=ACCENT_SOFT, shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH, inset=3,
            )
        else:
            draw_neu_raised(
                self.screen, self.modal_close_rect, radius=14,
                base_color=ACCENT_SOFT, shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH,
                shadow_offset=4, shadow_blur=8,
            )
        draw_neu_text(self.screen, "CLOSE (ESC / ENTER)", self.font_modal_head, ACCENT_DEEP, self.modal_close_rect.center)
