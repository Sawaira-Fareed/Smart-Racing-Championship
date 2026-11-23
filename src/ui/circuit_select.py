"""
Circuit Select screen (Phase 3).
Renders a full neomorphic (Soft UI) lilac interface for picking a circuit.
"""
from __future__ import annotations

import os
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
    blend_color,
    get_fonts,
)
from src.utils import constants as C
from src.utils import drawing as D


def _safe_sys_font(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ["Segoe UI", "segoeui", "Arial", "arial"]:
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f is not None:
                return f
        except Exception:
            pass
    return pygame.font.Font(None, size)


def _humanize_track_name(path: str, idx: int) -> str:
    """Format track filename into a clean title, e.g. circuit_1.json -> Circuit 1."""
    base = os.path.basename(path)
    name_no_ext = os.path.splitext(base)[0]
    cleaned = name_no_ext.replace("circuit_", "Circuit ").replace("_", " ").replace("-", " ")
    parts = cleaned.split()
    capitalized = " ".join(p.capitalize() for p in parts)
    return capitalized or f"Circuit {idx + 1}"


class CircuitCard:
    """Represents an interactive circuit item card."""

    def __init__(self, rect: pygame.Rect, index: int, name: str):
        self.rect = rect
        self.index = index
        self.name = name
        self.hover_t: float = 0.0
        self.is_pressed: bool = False

    def update(self, dt_ms: int, mouse_pos: tuple[int, int]) -> None:
        target = 1.0 if self.rect.collidepoint(mouse_pos) else 0.0
        step = min(1.0, max(0.0, dt_ms / 120.0))
        self.hover_t += (target - self.hover_t) * step


class CircuitSelect:
    """
    Neomorphic circuit picker screen.
    Displays loaded circuits as tactile cards with badge, title, and hint.
    """

    def __init__(self, screen: pygame.Surface, tracks: list[str],
                 mode: str = "championship", on_action=None,
                 current_idx: int = 0):
        self.screen = screen
        self.tracks = tracks
        self.mode = mode
        self.on_action = on_action
        self.current_idx = max(0, min(len(tracks) - 1, current_idx)) if tracks else 0

        # Typography
        self.fonts = get_fonts()
        self.font_title34   = _safe_sys_font(34, bold=True)
        self.font_header    = _safe_sys_font(22, bold=True)
        self.font_card_title = _safe_sys_font(22, bold=True)
        self.font_card_sub  = _safe_sys_font(16, bold=False)
        self.font_badge     = _safe_sys_font(22, bold=True)
        self.font_hint      = _safe_sys_font(20, bold=False)
        self.font_btn       = _safe_sys_font(20, bold=True)

        # Build cards
        self.cards: list[CircuitCard] = []
        card_w, card_h = 520, 88
        gap = 20
        total_h = len(tracks) * card_h + max(0, len(tracks) - 1) * gap
        mid_y = (72 + (C.SCREEN_HEIGHT - 96)) // 2
        start_y = max(90, mid_y - total_h // 2)
        center_x = (C.SCREEN_WIDTH - card_w) // 2

        for i, tpath in enumerate(tracks):
            cy = start_y + i * (card_h + gap)
            crect = pygame.Rect(center_x, cy, card_w, card_h)
            cname = _humanize_track_name(tpath, i)
            self.cards.append(CircuitCard(crect, i, cname))

        # Buttons
        # Top Bar: "← BACK" button (140x44)
        self.btn_back_rect = pygame.Rect(24, 14, 140, 44)
        self.btn_back_hover_t: float = 0.0
        self.btn_back_pressed: bool = False

        # Bottom Bar: "NEXT →" button (240x64)
        self.btn_next_rect = pygame.Rect(C.SCREEN_WIDTH - 24 - 240, 720, 240, 60)
        self.btn_next_hover_t: float = 0.0
        self.btn_next_pressed: bool = False

    # ------------------------------------------------------------------
    def _emit(self, action: str) -> str:
        if self.on_action:
            self.on_action(action)
        return action

    # ------------------------------------------------------------------
    # Frame Update
    # ------------------------------------------------------------------
    def update(self, dt_ms: int) -> None:
        mouse_pos = pygame.mouse.get_pos()
        for card in self.cards:
            card.update(dt_ms, mouse_pos)

        # Back button
        back_tgt = 1.0 if self.btn_back_rect.collidepoint(mouse_pos) else 0.0
        self.btn_back_hover_t += (back_tgt - self.btn_back_hover_t) * min(1.0, dt_ms / 120.0)

        # Next button
        next_tgt = 1.0 if self.btn_next_rect.collidepoint(mouse_pos) else 0.0
        self.btn_next_hover_t += (next_tgt - self.btn_next_hover_t) * min(1.0, dt_ms / 120.0)

    # ------------------------------------------------------------------
    # Event Handling
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return self._emit("back")

            if event.key == pygame.K_UP:
                if self.tracks:
                    self.current_idx = (self.current_idx - 1) % len(self.tracks)
                return None

            if event.key == pygame.K_DOWN:
                if self.tracks:
                    self.current_idx = (self.current_idx + 1) % len(self.tracks)
                return None

            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return self._emit(f"select:{self.current_idx}")

            # Number keys 1, 2, 3...
            if pygame.K_1 <= event.key <= pygame.K_9:
                idx = event.key - pygame.K_1
                if idx < len(self.tracks):
                    self.current_idx = idx
                    return self._emit(f"select:{self.current_idx}")

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.btn_back_rect.collidepoint(pos):
                self.btn_back_pressed = True
                return None
            if self.btn_next_rect.collidepoint(pos):
                self.btn_next_pressed = True
                return None
            for card in self.cards:
                if card.rect.collidepoint(pos):
                    card.is_pressed = True
                    self.current_idx = card.index
                    return None

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            pos = event.pos
            if self.btn_back_pressed:
                self.btn_back_pressed = False
                if self.btn_back_rect.collidepoint(pos):
                    return self._emit("back")

            if self.btn_next_pressed:
                self.btn_next_pressed = False
                if self.btn_next_rect.collidepoint(pos):
                    return self._emit(f"select:{self.current_idx}")

            for card in self.cards:
                if card.is_pressed:
                    card.is_pressed = False
                    if card.rect.collidepoint(pos):
                        self.current_idx = card.index
                        return self._emit(f"select:{card.index}")

        return None

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self) -> None:
        self.screen.fill(BG_BASE)

        # 1. Top Bar
        self._draw_top_bar()

        # 2. Circuit Cards
        self._draw_cards()

        # 3. Bottom Bar
        self._draw_bottom_bar()

    # ------------------------------------------------------------------
    def _draw_top_bar(self) -> None:
        # Left: Back button
        if self.btn_back_pressed:
            D.draw_neu_pressed(self.screen, self.btn_back_rect, 14,
                               blend_color(BG_BASE, ACCENT_DEEP, 0.35),
                               BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=3)
            D.draw_neu_text(self.screen, "← BACK", self.font_card_title,
                            BG_LIGHT_HIGH, self.btn_back_rect.center)
        else:
            fill_col = blend_color(BG_BASE, ACCENT_SOFT, self.btn_back_hover_t * 0.6)
            txt_col = blend_color(TEXT_DARK, ACCENT_DEEP, self.btn_back_hover_t)
            D.draw_neu_raised(self.screen, self.btn_back_rect, 14,
                              fill_col, BG_SHADOW_DARK, BG_LIGHT_HIGH)
            D.draw_neu_text(self.screen, "← BACK", self.font_card_title,
                            txt_col, self.btn_back_rect.center)

        # Center: Debossed title
        title_text = ("CHAMPIONSHIP — SELECT CIRCUIT" if self.mode == "championship"
                      else "QUICK RACE — SELECT CIRCUIT")
        # Debossed highlight underneath
        hi_surf = self.font_title34.render(title_text, True, BG_LIGHT_HIGH)
        self.screen.blit(hi_surf, hi_surf.get_rect(center=(C.SCREEN_WIDTH // 2 + 1, 37)))
        main_surf = self.font_title34.render(title_text, True, TEXT_DARK)
        self.screen.blit(main_surf, main_surf.get_rect(center=(C.SCREEN_WIDTH // 2, 36)))

        # Right: Total circuits count
        count_str = f"{len(self.tracks)} Circuits"
        count_img = self.font_header.render(count_str, True, TEXT_MUTED)
        self.screen.blit(count_img, (C.SCREEN_WIDTH - 24 - count_img.get_width(), 24))

    # ------------------------------------------------------------------
    def _draw_cards(self) -> None:
        for card in self.cards:
            is_sel = (card.index == self.current_idx)

            if is_sel:
                # Selected: sunken neomorphic look with soft purple accent fill
                D.draw_neu_pressed(self.screen, card.rect, 18,
                                   ACCENT_SOFT, BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=3)
                title_col = ACCENT_DEEP
                sub_col = blend_color(TEXT_DARK, ACCENT_DEEP, 0.4)
            elif card.is_pressed:
                # Mouse pressed
                D.draw_neu_pressed(self.screen, card.rect, 18,
                                   blend_color(BG_BASE, ACCENT_SOFT, 0.5),
                                   BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=3)
                title_col = TEXT_DARK
                sub_col = TEXT_MUTED
            else:
                # Raised card with hover lerp
                fill_col = blend_color(BG_BASE, ACCENT_SOFT, card.hover_t * 0.6)
                D.draw_neu_raised(self.screen, card.rect, 18,
                                  fill_col, BG_SHADOW_DARK, BG_LIGHT_HIGH)
                title_col = blend_color(TEXT_DARK, ACCENT_DEEP, card.hover_t)
                sub_col = TEXT_MUTED

            # Badge: 48px circle on left edge
            badge_center = (card.rect.x + 48, card.rect.centery)
            badge_rect = pygame.Rect(card.rect.x + 24, card.rect.centery - 24, 48, 48)
            if is_sel:
                D.draw_neu_raised(self.screen, badge_rect, 24,
                                  BG_LIGHT_HIGH, BG_SHADOW_DARK, BG_LIGHT_HIGH)
                D.draw_neu_text(self.screen, str(card.index + 1), self.font_badge,
                                ACCENT_DEEP, badge_center)
            else:
                D.draw_neu_raised(self.screen, badge_rect, 24,
                                  BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)
                D.draw_neu_text(self.screen, str(card.index + 1), self.font_badge,
                                TEXT_DARK, badge_center)

            # Main text & subtext
            tx = card.rect.x + 92
            title_surf = self.font_card_title.render(card.name, True, title_col)
            self.screen.blit(title_surf, (tx, card.rect.y + 18))

            sub_txt = "Selected · Press ENTER or NEXT to inspect" if is_sel else "Press ENTER to inspect"
            sub_surf = self.font_card_sub.render(sub_txt, True, sub_col)
            self.screen.blit(sub_surf, (tx, card.rect.y + 48))

    # ------------------------------------------------------------------
    def _draw_bottom_bar(self) -> None:
        # Center hint
        hint_str = "UP/DOWN choose · ENTER inspect · ESC back"
        hint_surf = self.font_hint.render(hint_str, True, TEXT_MUTED)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(C.SCREEN_WIDTH // 2, 750)))

        # Right: NEXT button
        if self.btn_next_pressed:
            D.draw_neu_pressed(self.screen, self.btn_next_rect, 18,
                               ACCENT_DEEP, BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=3)
            D.draw_neu_text(self.screen, "NEXT →", self.font_btn,
                            BG_LIGHT_HIGH, self.btn_next_rect.center)
        else:
            fill_col = blend_color(ACCENT_SOFT, ACCENT_DEEP, self.btn_next_hover_t)
            txt_col = BG_LIGHT_HIGH if self.btn_next_hover_t > 0.4 else ACCENT_DEEP
            D.draw_neu_raised(self.screen, self.btn_next_rect, 18,
                              fill_col, BG_SHADOW_DARK, BG_LIGHT_HIGH)
            D.draw_neu_text(self.screen, "NEXT →", self.font_btn,
                            txt_col, self.btn_next_rect.center)

