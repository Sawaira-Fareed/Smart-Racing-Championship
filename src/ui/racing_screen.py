"""
Screen 3 — Racing Screen (Section 2.1).

Runs the live race. Calls RaceEngine.tick(dt * sim_speed) each frame.
Handles:
    * human nitro key (N)
    * sim speed control ([ / ])
    * pause (P)
    * restart (R)
    * ESC to main menu

Renders graph, all racers, HUD, event log, and a mini leaderboard.
"""
from __future__ import annotations

import pygame

from src.core.graph import Graph
from src.core.racer import Racer, STRATEGY_HUMAN
from src.game.ai_opponents import create_ai_racers, create_human_racer, update_ai
from src.game.race_engine import RaceEngine
from src.utils import constants as C
from src.utils import drawing as D


SIM_SPEEDS = [0.5, 1.0, 2.0, 4.0, 8.0]


class RacingScreen:
    def __init__(self, screen: pygame.Surface, graph: Graph, config: dict,
                 preset: str = "balanced"):
        self.screen = screen
        self.graph = graph
        self.config = config
        self.preset = preset

        self.font_s = pygame.font.SysFont("arial", 14)
        self.font_m = pygame.font.SysFont("arial", 16, bold=True)
        self.font_l = pygame.font.SysFont("arial", 22, bold=True)

        self.speed_idx = 1   # default 1.0x
        self.paused = False

        self._build_race()

    # ------------------------------------------------------------------
    def _build_race(self) -> None:
        human = create_human_racer(0)
        ais = create_ai_racers()
        self.racers: list[Racer] = [human] + ais
        self.engine = RaceEngine(self.graph, self.config, self.racers,
                                 preset=self.preset)
        self.human = human
        self._log_seen = 0

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "main_menu"
            if event.key == pygame.K_p:
                self.paused = not self.paused
            if event.key == pygame.K_n:
                self.engine.activate_nitro(self.human.id)
            if event.key == pygame.K_r:
                self._build_race()
            if event.key == pygame.K_LEFTBRACKET:
                self.speed_idx = max(0, self.speed_idx - 1)
            if event.key == pygame.K_RIGHTBRACKET:
                self.speed_idx = min(len(SIM_SPEEDS) - 1, self.speed_idx + 1)
        return None

    # ------------------------------------------------------------------
    def update(self, dt_ms: int) -> None:
        if self.paused or self.engine.is_over():
            return
        dt = (dt_ms / 1000.0) * SIM_SPEEDS[self.speed_idx]
        # subdivide big dt into 1/60 slices so physics stays sane at 8x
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

    # ------------------------------------------------------------------
    def draw(self) -> None:
        D.draw_graph(self.screen, self.graph, font=self.font_s,
                     show_labels=False,
                     highlight_vertices={self.human.current_vertex})

        # draw racers
        for r in self.racers:
            D.draw_racer(self.screen, self.graph, r,
                         label=r.name.split()[0] if r.is_human is False else "YOU",
                         font=self.font_s)

        # HUD
        next_cp = None
        if self.human.next_checkpoint < len(self.engine.mandatory_checkpoints):
            next_cp = self.engine.mandatory_checkpoints[self.human.next_checkpoint]
        D.draw_hud(self.screen, self.font_m, self.human,
                   elapsed=self.engine.elapsed,
                   lap=self.human.lap + 1,
                   total_laps=self.engine.laps_total,
                   next_checkpoint_id=next_cp,
                   preset=self.preset)

        self._draw_leaderboard()
        self._draw_event_log()
        self._draw_speed_indicator()

        if self.paused:
            self._draw_banner("PAUSED", C.YELLOW)
        if self.engine.is_over():
            self._draw_banner("RACE OVER — R to restart, ESC for menu", C.RED)

    # ------------------------------------------------------------------
    def _draw_leaderboard(self) -> None:
        panel_w = 260
        panel = pygame.Surface((panel_w, 200))
        panel.set_alpha(190)
        panel.fill(C.BLACK)
        x0 = C.SCREEN_WIDTH - panel_w - 10
        self.screen.blit(panel, (x0, 10))

        y = 16
        title = self.font_m.render("Standings", True, C.YELLOW)
        self.screen.blit(title, (x0 + 8, y))
        y += 24

        # sort by progress
        def progress(r: Racer):
            if r.finished:
                return (2, -r.total_time)
            if r.dnf:
                return (0, 0)
            return (1, r.lap, r.next_checkpoint, r.current_vertex)
        ordered = sorted(self.racers, key=progress, reverse=True)

        for i, r in enumerate(ordered, start=1):
            if r.finished:
                tag = f"FIN  {r.total_time:5.1f}s"
                col = C.GREEN
            elif r.dnf:
                tag = "DNF"
                col = C.RED
            else:
                tag = f"L{r.lap+1} CP{r.next_checkpoint}/{len(self.engine.mandatory_checkpoints)}"
                col = C.WHITE
            line = f"{i}. {r.name[:14]:<14} {tag}"
            self.screen.blit(self.font_s.render(line, True, col),
                             (x0 + 8, y))
            y += 20

    def _draw_event_log(self) -> None:
        panel_w = 380
        panel_h = 160
        panel = pygame.Surface((panel_w, panel_h))
        panel.set_alpha(180)
        panel.fill(C.BLACK)
        x0 = 10
        y0 = C.SCREEN_HEIGHT - panel_h - 10
        self.screen.blit(panel, (x0, y0))

        visible = self.engine.log[-7:]
        for i, entry in enumerate(visible):
            text = f"[{entry.t:6.1f}] {entry.message[:40]}"
            self.screen.blit(self.font_s.render(text, True, C.WHITE),
                             (x0 + 8, y0 + 8 + i * 20))

    def _draw_speed_indicator(self) -> None:
        speed = SIM_SPEEDS[self.speed_idx]
        text = f"SIM x{speed:g}  ([/])"
        img = self.font_m.render(text, True, C.CYAN)
        rect = img.get_rect()
        rect.bottomright = (C.SCREEN_WIDTH - 10, C.SCREEN_HEIGHT - 10)
        bg = pygame.Surface((rect.w + 12, rect.h + 6))
        bg.set_alpha(170)
        bg.fill(C.BLACK)
        self.screen.blit(bg, (rect.x - 6, rect.y - 3))
        self.screen.blit(img, rect)

    def _draw_banner(self, text: str, color) -> None:
        img = self.font_l.render(text, True, color)
        rect = img.get_rect(center=(C.SCREEN_WIDTH // 2, 80))
        bg = pygame.Surface((rect.w + 40, rect.h + 20))
        bg.set_alpha(200)
        bg.fill(C.BLACK)
        self.screen.blit(bg, (rect.x - 20, rect.y - 10))
        self.screen.blit(img, rect)