"""
Screen 5 — Championship Dashboard (Section 2.1).

Shows:
    * a table of ChampionshipEntry rows, sorted by the shared comparator
    * sort-method toggle (Merge / Quick / Heap) — all must agree
    * top-k view (k adjustable)
    * per-racer stats (points, wins, sum positions, best lap)
"""
from __future__ import annotations

import pygame

from src.algorithms.heap_sort import heap_sort
from src.algorithms.merge_sort import merge_sort
from src.algorithms.quick_sort import quick_sort
from src.algorithms.topk import top_k
from src.game.scoring import ChampionshipEntry, championship_comparator
from src.utils import constants as C


SORT_METHODS = {
    "Merge": merge_sort,
    "Quick": quick_sort,
    "Heap":  heap_sort,
}


class Dashboard:
    def __init__(self, screen: pygame.Surface,
                 entries: list[ChampionshipEntry]):
        self.screen = screen
        self.entries = list(entries)
        self.font_s = pygame.font.SysFont("arial", 14)
        self.font_m = pygame.font.SysFont("arial", 18, bold=True)
        self.font_l = pygame.font.SysFont("arial", 26, bold=True)

        self.method_names = list(SORT_METHODS.keys())
        self.method_idx = 0
        self.top_k_value = 3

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

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "main_menu"
            if event.key == pygame.K_TAB:
                self.method_idx = (self.method_idx + 1) % len(self.method_names)
            if event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                self.top_k_value = min(len(self.entries) or 1,
                                       self.top_k_value + 1)
            if event.key == pygame.K_MINUS:
                self.top_k_value = max(1, self.top_k_value - 1)
        return None

    # ------------------------------------------------------------------
    def draw(self) -> None:
        self.screen.fill(C.DARK_GRAY)

        title = self.font_l.render(
            "CHAMPIONSHIP DASHBOARD", True, C.YELLOW)
        self.screen.blit(title, title.get_rect(
            center=(C.SCREEN_WIDTH // 2, 40)))

        sub = self.font_m.render(
            f"Sort: {self.method_name}  (TAB)   "
            f"Top-k: {self.top_k_value}  (+/-)",
            True, C.CYAN)
        self.screen.blit(sub, sub.get_rect(
            center=(C.SCREEN_WIDTH // 2, 85)))

        self._draw_table()

        top = self._topk()
        self._draw_topk(top)

    def _draw_table(self) -> None:
        ordered = self._sorted()
        x0, y0 = 100, 130
        headers = ["#", "Racer ID", "Points", "Wins", "Sum Pos", "Best Lap"]
        widths = [50, 120, 100, 80, 100, 120]

        x = x0
        for h, w in zip(headers, widths):
            self.screen.blit(
                self.font_m.render(h, True, C.ORANGE), (x, y0))
            x += w
        y = y0 + 28

        for i, e in enumerate(ordered, start=1):
            row = [
                str(i),
                f"R{e.racer_id}",
                str(e.total_points),
                str(e.wins),
                str(e.sum_of_finish_positions),
                f"{e.best_fastest_lap:.2f}",
            ]
            x = x0
            color = C.YELLOW if i <= self.top_k_value else C.WHITE
            for cell, w in zip(row, widths):
                self.screen.blit(
                    self.font_s.render(cell, True, color), (x, y))
                x += w
            y += 22

    def _draw_topk(self, top: list[ChampionshipEntry]) -> None:
        panel_w = 300
        panel_h = 200
        x0 = C.SCREEN_WIDTH - panel_w - 20
        y0 = 130
        panel = pygame.Surface((panel_w, panel_h))
        panel.set_alpha(200)
        panel.fill(C.BLACK)
        self.screen.blit(panel, (x0, y0))

        self.screen.blit(
            self.font_m.render(f"Top-{self.top_k_value}", True, C.GREEN),
            (x0 + 10, y0 + 8))
        y = y0 + 34
        for i, e in enumerate(top, start=1):
            line = f"{i}. Racer {e.racer_id:<3}  {e.total_points} pts"
            self.screen.blit(
                self.font_s.render(line, True, C.WHITE), (x0 + 10, y))
            y += 22