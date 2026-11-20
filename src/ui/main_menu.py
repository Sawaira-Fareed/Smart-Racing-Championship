"""
Screen 1 — Main Menu (Section 2.1).

Returns an action string from handle_event() so run.py can route to the
next screen. No game logic here.
"""
from __future__ import annotations

import pygame

from src.utils import constants as C


class MainMenu:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.title_font = pygame.font.SysFont("arial", 48, bold=True)
        self.sub_font   = pygame.font.SysFont("arial", 22)
        self.btn_font   = pygame.font.SysFont("arial", 26, bold=True)

        self.buttons: list[dict] = [
            {"text": "Championship", "action": "championship",
             "rect": pygame.Rect(C.SCREEN_WIDTH // 2 - 160, 300, 320, 56)},
            {"text": "Quick Race",   "action": "quick_race",
             "rect": pygame.Rect(C.SCREEN_WIDTH // 2 - 160, 370, 320, 56)},
            {"text": "Algorithm Lab","action": "algorithm_lab",
             "rect": pygame.Rect(C.SCREEN_WIDTH // 2 - 160, 440, 320, 56)},
            {"text": "Quit",         "action": "quit",
             "rect": pygame.Rect(C.SCREEN_WIDTH // 2 - 160, 510, 320, 56)},
        ]

    # ---------- input ----------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for btn in self.buttons:
                if btn["rect"].collidepoint(event.pos):
                    return btn["action"]
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "quit"
        return None

    # ---------- draw ----------
    def draw(self) -> None:
        self.screen.fill(C.DARK_GRAY)

        # Title
        title = self.title_font.render("SMART RACING CHAMPIONSHIP",
                                       True, C.YELLOW)
        self.screen.blit(title, title.get_rect(
            center=(C.SCREEN_WIDTH // 2, 140)))

        subtitle = self.sub_font.render(
            "Design and Analysis of Algorithms — Racing Challenge",
            True, C.LIGHT_GRAY)
        self.screen.blit(subtitle, subtitle.get_rect(
            center=(C.SCREEN_WIDTH // 2, 200)))

        # Buttons
        mouse = pygame.mouse.get_pos()
        for btn in self.buttons:
            hover = btn["rect"].collidepoint(mouse)
            bg = C.YELLOW if hover else C.BLACK
            fg = C.BLACK  if hover else C.WHITE
            pygame.draw.rect(self.screen, bg, btn["rect"], border_radius=8)
            pygame.draw.rect(self.screen, C.YELLOW, btn["rect"], 2,
                             border_radius=8)
            label = self.btn_font.render(btn["text"], True, fg)
            self.screen.blit(label, label.get_rect(center=btn["rect"].center))

        # Footer
        footer = self.sub_font.render(
            "Arrow keys / mouse to navigate — ESC to quit",
            True, C.LIGHT_GRAY)
        self.screen.blit(footer, footer.get_rect(
            center=(C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT - 40)))