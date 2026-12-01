"""
Screen 1 — Main Menu (Section 2.1).
Neomorphic (Soft UI) redesign in a soft lilac/purple palette.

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
from src.utils.drawing import draw_neu_raised, draw_neu_pressed, draw_neu_text


class MainMenu:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.fonts = get_fonts()

        # Layout constants
        btn_w = 360
        btn_h = 72
        gap = 28
        start_y = 270
        center_x = C.SCREEN_WIDTH // 2

        btn_defs = [
            ("Championship", "championship"),
            ("Quick Race", "quick_race"),
            ("Algorithm Lab", "algorithm_lab"),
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

        # Entrance animation: subtle title fade-in once over 400ms (no loop)
        self.title_timer: float = 0.0
        self.title_fade_duration: float = 0.4
        self._build_title_surface()

    def _build_title_surface(self) -> None:
        """Pre-render title text block to an alpha surface for smooth fade-in."""
        self.title_surf = pygame.Surface((C.SCREEN_WIDTH, 240), pygame.SRCALPHA)
        center_x = C.SCREEN_WIDTH // 2

        # Title: 64px bold, TEXT_DARK
        draw_neu_text(self.title_surf, "SMART RACING", self.fonts["title"], TEXT_DARK, (center_x, 70))
        # Subtitle: 44px bold, ACCENT
        draw_neu_text(self.title_surf, "CHAMPIONSHIP", self.fonts["subtitle"], ACCENT, (center_x, 136))
        # Tiny hint: 22px normal, TEXT_MUTED
        draw_neu_text(self.title_surf, "Design & Analysis of Algorithms", self.fonts["hint"], TEXT_MUTED, (center_x, 186))

    # ---------- input ----------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        # ESC -> Quit
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "quit"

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
                        return self.buttons[idx]["action"]

        return None

    # ---------- update / animation ----------
    def update(self, dt_ms: int = 16) -> None:
        """Step hover lerp and entrance fade timers (target 60 FPS)."""
        dt_sec = min(dt_ms, 50) / 1000.0

        # Title fade timer (clamp at 0.4s)
        if self.title_timer < self.title_fade_duration:
            self.title_timer = min(self.title_fade_duration, self.title_timer + dt_sec)

        # Track mouse hover continuously even if no mousemotion event was posted
        mouse_pos = pygame.mouse.get_pos()
        self.hover_index = None
        for i, btn in enumerate(self.buttons):
            if btn["rect"].collidepoint(mouse_pos):
                self.hover_index = i
                break

        # Hover progress transition over ~120ms
        step = (min(dt_ms, 50)) / 120.0
        for i, btn in enumerate(self.buttons):
            if i == self.hover_index:
                btn["progress"] = min(1.0, btn["progress"] + step)
            else:
                btn["progress"] = max(0.0, btn["progress"] - step)

    # ---------- draw ----------
    def draw(self) -> None:
        # Full window background: uniform soft lilac surface
        self.screen.fill(BG_BASE)

        # 1. Top area: Title block with entrance fade-in
        alpha = min(255, int((self.title_timer / self.title_fade_duration) * 255))
        if alpha < 255:
            temp_title = self.title_surf.copy()
            temp_title.set_alpha(alpha)
            self.screen.blit(temp_title, (0, 0))
        else:
            self.screen.blit(self.title_surf, (0, 0))

        # Softened danger color for Quit button hover (blend DANGER with BG_BASE at 40%)
        quit_hover_bg = blend_color(BG_BASE, DANGER, 0.4)

        # 2. Center area: Vertical stack of 4 neomorphic buttons
        for i, btn in enumerate(self.buttons):
            rect = btn["rect"]
            is_hovered = (i == self.hover_index)
            is_pressed = (i == self.pressed_index and is_hovered)
            p = btn["progress"]
            is_quit = (btn["action"] == "quit")

            target_hover_bg = quit_hover_bg if is_quit else ACCENT_SOFT

            if is_pressed:
                # Pressed state: scale down to 0.97 around center, inset neomorphic shadow
                draw_rect = rect.inflate(-int(rect.w * 0.03), -int(rect.h * 0.03))
                base_color = target_hover_bg
                label_color = ACCENT_DEEP
                draw_neu_pressed(
                    self.screen,
                    draw_rect,
                    radius=18,
                    base_color=base_color,
                    shadow_color=BG_SHADOW_DARK,
                    highlight_color=BG_LIGHT_HIGH,
                    inset=4,
                )
            else:
                # Default / Hover state: raised neomorphic surface, smooth color lerp
                draw_rect = rect
                base_color = blend_color(BG_BASE, target_hover_bg, p)
                label_color = TEXT_DARK
                draw_neu_raised(
                    self.screen,
                    draw_rect,
                    radius=18,
                    base_color=base_color,
                    shadow_color=BG_SHADOW_DARK,
                    highlight_color=BG_LIGHT_HIGH,
                    shadow_offset=6,
                    shadow_blur=12,
                )

            # Center button text
            draw_neu_text(
                self.screen,
                btn["text"],
                self.fonts["button"],
                label_color,
                draw_rect.center,
            )

        # 3. Bottom area: Subtle hint text
        draw_neu_text(
            self.screen,
            "Use mouse to select  ·  ESC to quit",
            self.fonts["body"],
            TEXT_MUTED,
            (C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT - 45),
        )
