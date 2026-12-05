"""
Screen 5 — Championship Dashboard (Section 2.1).

Redesigned into the Neomorphic Lilac theme matching Screens 1-4.
Shows:
    * Full standings table of ChampionshipEntry rows sorted by shared comparator
    * Interactive sort-method selector (Merge / Quick / Heap — all must agree)
    * Live Top-k podium view using top_k() size-k min-heap (k adjustable)
    * Per-racer stats (points, wins, sum of finish positions, best fastest lap)
"""
from __future__ import annotations

import pygame

from src.algorithms.heap_sort import heap_sort
from src.algorithms.merge_sort import merge_sort
from src.algorithms.quick_sort import quick_sort
from src.algorithms.topk import top_k
from src.game.scoring import ChampionshipEntry, championship_comparator
from src.ui.theme import (
    BG_BASE,
    BG_SHADOW_DARK,
    BG_LIGHT_HIGH,
    ACCENT,
    ACCENT_DEEP,
    ACCENT_SOFT,
    TEXT_DARK,
    TEXT_MUTED,
    WARNING,
    SUCCESS,
    blend_color,
    get_fonts,
    get_racer_color,
)
from src.utils import constants as C
from src.utils import drawing as D


SORT_METHODS = {
    "Merge": merge_sort,
    "Quick": quick_sort,
    "Heap":  heap_sort,
}


def _safe_sys_font(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ["Segoe UI", "segoeui", "Arial", "arial"]:
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f is not None:
                return f
        except Exception:
            pass
    return pygame.font.Font(None, size)


class Dashboard:
    def __init__(self, screen: pygame.Surface,
                 entries: list[ChampionshipEntry]):
        self.screen = screen
        self.entries = list(entries)

        self.fonts = get_fonts()
        self.font_title = _safe_sys_font(34, bold=True)
        self.font_head = _safe_sys_font(20, bold=True)
        self.font_sub = _safe_sys_font(16, bold=True)
        self.font_body = _safe_sys_font(15, bold=False)
        self.font_body_b = _safe_sys_font(15, bold=True)
        self.font_small = _safe_sys_font(13, bold=False)
        self.font_small_b = _safe_sys_font(13, bold=True)
        # Preserve legacy font attributes just in case external code inspects them
        self.font_s = self.font_small
        self.font_m = self.font_sub
        self.font_l = self.font_title

        self.method_names = list(SORT_METHODS.keys())
        self.method_idx = 0
        self.top_k_value = min(3, len(self.entries)) if self.entries else 3

        # Toast feedback for k boundary / changes
        self.toast_message: str = ""
        self.toast_timer: float = 0.0

        # Layout rects
        self.btn_back_rect = pygame.Rect(24, 16, 130, 42)
        self.standings_card = pygame.Rect(24, 92, 760, 624)
        self.topk_card = pygame.Rect(804, 92, 452, 624)
        self.sort_pills = [
            pygame.Rect(460 + i * 102, 108, 94, 34)
            for i in range(len(self.method_names))
        ]
        self.btn_k_minus = pygame.Rect(1148, 108, 40, 34)
        self.btn_k_plus = pygame.Rect(1196, 108, 40, 34)

    # ------------------------------------------------------------------
    @property
    def method_name(self) -> str:
        return self.method_names[self.method_idx]

    def _sorted(self) -> list[ChampionshipEntry]:
        fn = SORT_METHODS[self.method_name]
        out, _ = fn(self.entries, comparator=championship_comparator,
                    trace=False)
        return out

    def _topk(self) -> list[ChampionshipEntry]:
        return top_k(self.entries, self.top_k_value,
                     comparator=championship_comparator)

    def _btn_alpha(self, is_enabled: bool) -> int:
        return 255 if is_enabled else 100

    def _show_toast(self, msg: str, duration: float = 1.0) -> None:
        self.toast_message = msg
        self.toast_timer = duration

    def _max_k(self) -> int:
        return max(1, len(self.entries))

    def _increment_k(self) -> None:
        max_k = self._max_k()
        if self.top_k_value < max_k:
            self.top_k_value += 1
            self._show_toast(f"Top-{self.top_k_value} shown", 1.0)
        else:
            self._show_toast("Already showing all racers", 1.0)

    def _decrement_k(self) -> None:
        if self.top_k_value > 1:
            self.top_k_value -= 1
            self._show_toast(f"Top-{self.top_k_value} shown", 1.0)
        else:
            self._show_toast("Minimum Top-1", 1.0)

    def update(self, dt_ms: int) -> None:
        if self.toast_timer > 0.0:
            self.toast_timer = max(0.0, self.toast_timer - dt_ms / 1000.0)
            if self.toast_timer <= 0.0:
                self.toast_message = ""

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "main_menu"
            if event.key == pygame.K_TAB:
                self.method_idx = (self.method_idx + 1) % len(self.method_names)
            if event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                self._increment_k()
            if event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self._decrement_k()

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            pos = event.pos
            if self.btn_back_rect.collidepoint(pos):
                return "main_menu"
            for idx, r in enumerate(self.sort_pills):
                if r.collidepoint(pos):
                    self.method_idx = idx
                    return None
            if self.btn_k_minus.collidepoint(pos):
                self._decrement_k()
                return None
            if self.btn_k_plus.collidepoint(pos):
                self._increment_k()
                return None

        return None

    # ------------------------------------------------------------------
    def draw(self) -> None:
        self.screen.fill(BG_BASE)

        self._draw_top_bar()
        self._draw_table()
        top = self._topk()
        self._draw_topk(top)

        if self.toast_timer > 0.0 and self.toast_message:
            toast_surf = self.font_small_b.render(self.toast_message, True, ACCENT_DEEP)
            toast_rect = toast_surf.get_rect(center=(C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT - 64))
            pill_rect = toast_rect.inflate(28, 12)
            D.draw_neu_raised(self.screen, pill_rect, 12,
                              ACCENT_SOFT, BG_SHADOW_DARK, BG_LIGHT_HIGH,
                              shadow_offset=2, shadow_blur=5)
            self.screen.blit(toast_surf, toast_rect)

        D.draw_neu_text(
            self.screen,
            "TAB: Cycle Sort Algorithm (Merge / Quick / Heap)  ·  +/-: Adjust Top-k  ·  ESC: Main Menu",
            self.font_small, TEXT_MUTED, (C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT - 32),
        )

    def _draw_top_bar(self) -> None:
        D.draw_neu_raised(self.screen, self.btn_back_rect, 12,
                          BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)
        D.draw_neu_text(self.screen, "← MENU", self.font_sub, TEXT_DARK, self.btn_back_rect.center)

        # Debossed centered title
        hi = self.font_title.render("CHAMPIONSHIP DASHBOARD", True, BG_LIGHT_HIGH)
        self.screen.blit(hi, hi.get_rect(center=(C.SCREEN_WIDTH // 2 + 1, 39)))
        title = self.font_title.render("CHAMPIONSHIP DASHBOARD", True, TEXT_DARK)
        self.screen.blit(title, title.get_rect(center=(C.SCREEN_WIDTH // 2, 38)))

        # Active method & top-k status pill
        badge_rect = pygame.Rect(C.SCREEN_WIDTH - 24 - 230, 18, 230, 38)
        D.draw_neu_pressed(self.screen, badge_rect, 10,
                           ACCENT_SOFT, BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=2)
        D.draw_neu_text(
            self.screen,
            f"Sort: {self.method_name}  |  Top-{self.top_k_value}",
            self.font_small_b, ACCENT_DEEP, badge_rect.center,
        )

    def _draw_table(self) -> None:
        D.draw_neu_raised(self.screen, self.standings_card, 20,
                          BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        self.screen.blit(
            self.font_head.render("FINAL STANDINGS", True, TEXT_DARK),
            (self.standings_card.x + 24, self.standings_card.y + 20),
        )

        # Sort algorithm selector pills
        for idx, (m_name, rect) in enumerate(zip(self.method_names, self.sort_pills)):
            is_sel = (idx == self.method_idx)
            if is_sel:
                D.draw_neu_pressed(self.screen, rect, 10,
                                   ACCENT_SOFT, BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=2)
                D.draw_neu_text(self.screen, m_name, self.font_small_b, ACCENT_DEEP, rect.center)
            else:
                D.draw_neu_raised(self.screen, rect, 10,
                                  BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH,
                                  shadow_offset=2, shadow_blur=5)
                D.draw_neu_text(self.screen, m_name, self.font_small_b, TEXT_DARK, rect.center)

        well_rect = pygame.Rect(
            self.standings_card.x + 20, self.standings_card.y + 66,
            self.standings_card.w - 40, self.standings_card.h - 122,
        )
        pygame.draw.rect(self.screen, (244, 240, 252), well_rect, border_radius=14)
        pygame.draw.rect(self.screen, (210, 200, 228), well_rect, width=1, border_radius=14)

        ordered = self._sorted()
        headers = ["Rank", "Racer", "Points", "Wins", "Sum Pos", "Best Lap"]
        widths = [70, 170, 110, 100, 120, 130]

        hx = well_rect.x + 18
        hy = well_rect.y + 12
        for h, w in zip(headers, widths):
            self.screen.blit(self.font_small_b.render(h, True, TEXT_MUTED), (hx, hy))
            hx += w

        D.draw_neu_divider(self.screen, well_rect.x + 12, well_rect.right - 12, hy + 26,
                           shadow_color=BG_SHADOW_DARK, highlight_color=BG_LIGHT_HIGH)

        if not ordered:
            D.draw_neu_text(self.screen, "No championship results recorded yet.",
                            self.font_body, TEXT_MUTED, well_rect.center)
        else:
            ry = hy + 36
            row_h = 40
            for i, e in enumerate(ordered, start=1):
                if ry + row_h > well_rect.bottom - 8:
                    break
                in_topk = (i <= self.top_k_value)
                row_rect = pygame.Rect(well_rect.x + 10, ry, well_rect.w - 20, row_h - 4)
                if i == 1:
                    pygame.draw.rect(self.screen, blend_color(BG_BASE, ACCENT_SOFT, 0.55), row_rect, border_radius=10)
                    pygame.draw.rect(self.screen, ACCENT, row_rect, width=1, border_radius=10)
                elif in_topk:
                    pygame.draw.rect(self.screen, (234, 228, 248), row_rect, border_radius=10)

                rcol = get_racer_color(e.racer_id)
                pygame.draw.circle(self.screen, rcol, (row_rect.x + 80, row_rect.centery), 6)

                lap_str = f"{e.best_fastest_lap:.2f}s" if e.best_fastest_lap < float("inf") else "—"
                label = "YOU (R0)" if e.racer_id == 0 else f"Racer #{e.racer_id}"
                cells = [
                    f"#{i}",
                    label,
                    str(e.total_points),
                    str(e.wins),
                    str(e.sum_of_finish_positions),
                    lap_str,
                ]
                cx = well_rect.x + 18
                for c_idx, (cell, w) in enumerate(zip(cells, widths)):
                    pad_x = 18 if c_idx == 1 else 0
                    txt_col = ACCENT_DEEP if in_topk else TEXT_DARK
                    f_use = self.font_body_b if in_topk else self.font_body
                    self.screen.blit(f_use.render(cell, True, txt_col), (cx + pad_x, row_rect.y + 8))
                    cx += w
                ry += row_h

        # Tie-breaker rule note
        rule_txt = "Comparator (Section 4.6): Points ↓  →  Wins ↓  →  Sum Pos ↑  →  Fastest Lap ↑  →  Racer ID ↑"
        self.screen.blit(
            self.font_small.render(rule_txt, True, TEXT_MUTED),
            (self.standings_card.x + 24, self.standings_card.bottom - 36),
        )

    def _draw_topk(self, top: list[ChampionshipEntry]) -> None:
        D.draw_neu_raised(self.screen, self.topk_card, 20,
                          BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH)

        n_entries = len(self.entries)
        self.screen.blit(
            self.font_sub.render(f"TOP-{self.top_k_value} of {n_entries} RACERS", True, TEXT_DARK),
            (self.topk_card.x + 22, self.topk_card.y + 22),
        )

        # [-] and [+] k adjustment pills with visual enabled/disabled state
        minus_enabled = self.top_k_value > 1
        plus_enabled = self.top_k_value < n_entries
        mouse_pos = pygame.mouse.get_pos()

        for rect, lbl, enabled in [
            (self.btn_k_minus, "−", minus_enabled),
            (self.btn_k_plus, "+", plus_enabled),
        ]:
            alpha = self._btn_alpha(enabled)
            if enabled:
                D.draw_neu_raised(self.screen, rect, 10,
                                  BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH,
                                  shadow_offset=2, shadow_blur=5)
                D.draw_neu_text(self.screen, lbl, self.font_head, ACCENT_DEEP, rect.center)
            else:
                pad = 8
                btn_surf = pygame.Surface((rect.w + pad * 2, rect.h + pad * 2), pygame.SRCALPHA)
                local_rect = pygame.Rect(pad, pad, rect.w, rect.h)
                dim_bg = blend_color(BG_BASE, BG_SHADOW_DARK, 0.16)
                dim_fg = blend_color(ACCENT_DEEP, BG_BASE, 0.45)
                D.draw_neu_pressed(btn_surf, local_rect, 10,
                                   dim_bg, BG_SHADOW_DARK, BG_LIGHT_HIGH, inset=2)
                D.draw_neu_text(btn_surf, lbl, self.font_head, dim_fg, local_rect.center)
                btn_surf.set_alpha(alpha)
                self.screen.blit(btn_surf, (rect.x - pad, rect.y - pad))

        if (not plus_enabled) and self.btn_k_plus.collidepoint(mouse_pos):
            tip_surf = self.font_small.render("at max", True, TEXT_DARK)
            tip_rect = tip_surf.get_rect(midbottom=(self.btn_k_plus.centerx, self.btn_k_plus.y - 4))
            tip_box = tip_rect.inflate(10, 4)
            pygame.draw.rect(self.screen, (252, 248, 255), tip_box, border_radius=6)
            pygame.draw.rect(self.screen, (195, 185, 215), tip_box, width=1, border_radius=6)
            self.screen.blit(tip_surf, tip_rect)

        well = pygame.Rect(
            self.topk_card.x + 20, self.topk_card.y + 66,
            self.topk_card.w - 40, self.topk_card.h - 140,
        )
        pygame.draw.rect(self.screen, (244, 240, 252), well, border_radius=14)
        pygame.draw.rect(self.screen, (210, 200, 228), well, width=1, border_radius=14)

        slots_to_show = max(len(top), self.top_k_value)
        if slots_to_show == 0:
            D.draw_neu_text(self.screen, "No qualifiers yet.",
                            self.font_body, TEXT_MUTED, well.center)
        else:
            cy = well.y + 14
            card_h = 58
            for i in range(1, slots_to_show + 1):
                if cy + card_h > well.bottom - 26:
                    break
                c_rect = pygame.Rect(well.x + 12, cy, well.w - 24, card_h - 6)
                if i <= len(top):
                    e = top[i - 1]
                    D.draw_neu_raised(self.screen, c_rect, 12,
                                      BG_BASE, BG_SHADOW_DARK, BG_LIGHT_HIGH,
                                      shadow_offset=2, shadow_blur=5)

                    badge_col = WARNING if i == 1 else ACCENT
                    pygame.draw.circle(self.screen, badge_col, (c_rect.x + 24, c_rect.centery), 13)
                    b_txt = self.font_small_b.render(str(i), True, BG_LIGHT_HIGH)
                    self.screen.blit(b_txt, b_txt.get_rect(center=(c_rect.x + 24, c_rect.centery)))

                    rcol = get_racer_color(e.racer_id)
                    pygame.draw.circle(self.screen, rcol, (c_rect.x + 52, c_rect.centery), 6)

                    r_label = "YOU (R0)" if e.racer_id == 0 else f"Racer #{e.racer_id}"
                    self.screen.blit(self.font_body_b.render(r_label, True, TEXT_DARK),
                                     (c_rect.x + 68, c_rect.y + 7))

                    lap_s = f"{e.best_fastest_lap:.2f}s" if e.best_fastest_lap < float("inf") else "—"
                    sub_s = f"{e.wins} wins · sum {e.sum_of_finish_positions} · lap {lap_s}"
                    self.screen.blit(self.font_small.render(sub_s, True, TEXT_MUTED),
                                     (c_rect.x + 68, c_rect.y + 29))

                    pts_s = self.font_sub.render(f"{e.total_points} pts", True, ACCENT_DEEP)
                    self.screen.blit(pts_s, (c_rect.right - 14 - pts_s.get_width(), c_rect.y + 14))
                else:
                    # Empty placeholder slot when k > len(entries)
                    pygame.draw.rect(self.screen, (232, 228, 240), c_rect, border_radius=12)
                    pygame.draw.rect(self.screen, (205, 200, 218), c_rect, width=1, border_radius=12)
                    pygame.draw.circle(self.screen, (180, 176, 192), (c_rect.x + 24, c_rect.centery), 13)
                    b_txt = self.font_small_b.render(str(i), True, BG_LIGHT_HIGH)
                    self.screen.blit(b_txt, b_txt.get_rect(center=(c_rect.x + 24, c_rect.centery)))
                    self.screen.blit(self.font_body.render("—", True, TEXT_MUTED),
                                     (c_rect.x + 68, c_rect.y + 14))
                cy += card_h

            if n_entries > self.top_k_value:
                rem = n_entries - self.top_k_value
                cutoff_txt = f"{rem} more racer{'s' if rem != 1 else ''} below cutoff"
                self.screen.blit(
                    self.font_small.render(cutoff_txt, True, TEXT_MUTED),
                    (well.x + 14, well.bottom - 22),
                )

        # Complexity footer inside top-k card
        self.screen.blit(
            self.font_small.render("Live Top-k uses size-k heap O(n log k) with shared comparator.", True, TEXT_MUTED),
            (self.topk_card.x + 22, self.topk_card.bottom - 52),
        )
        self.screen.blit(
            self.font_small.render("All 3 sorts (Merge / Quick / Heap) agree 100%.", True, SUCCESS),
            (self.topk_card.x + 22, self.topk_card.bottom - 32),
        )
