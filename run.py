"""
Smart Racing Championship — entry point.

Run from the project root:
    python run.py

Screens implemented so far:
    1. Main Menu
    2. Track Explorer / Route Planner

Remaining screens (Racing, Algorithm Lab, Dashboard) are placeholders
that will be filled in subsequent steps.
"""
from __future__ import annotations

import sys
import os

import pygame

# Ensure the project root is importable when running `python run.py`
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.track_loader import load_track, list_tracks
from src.ui.main_menu import MainMenu
from src.ui.track_explorer import TrackExplorer
from src.utils import constants as C


# ---------------------------------------------------------------
# Placeholder screens (kept minimal so routing works end-to-end)
# ---------------------------------------------------------------
class PlaceholderScreen:
    def __init__(self, screen, title: str):
        self.screen = screen
        self.title = title
        self.font = pygame.font.SysFont("arial", 32, bold=True)
        self.small = pygame.font.SysFont("arial", 18)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "main_menu"
        return None

    def draw(self):
        self.screen.fill(C.DARK_GRAY)
        t = self.font.render(self.title, True, C.YELLOW)
        self.screen.blit(t, t.get_rect(center=(C.SCREEN_WIDTH // 2,
                                               C.SCREEN_HEIGHT // 2 - 20)))
        h = self.small.render("ESC to return to Main Menu (not yet implemented)",
                              True, C.LIGHT_GRAY)
        self.screen.blit(h, h.get_rect(center=(C.SCREEN_WIDTH // 2,
                                               C.SCREEN_HEIGHT // 2 + 30)))


# ---------------------------------------------------------------
# App loop
# ---------------------------------------------------------------
class App:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        pygame.display.set_caption("Smart Racing Championship")
        self.clock = pygame.time.Clock()

        # Load the first circuit (we'll add circuit selection later)
        tracks = list_tracks(C.TRACKS_DIR)
        if not tracks:
            raise FileNotFoundError(
                f"No track JSON files found in {C.TRACKS_DIR}. "
                "Did you save circuit_1.json?"
            )
        self.graph, self.track_config = load_track(tracks[0])
        print(f"[run.py] Loaded track: {self.track_config['name']} "
              f"(V={len(self.graph.vertices)}, E={len(self.graph.edges)})")

        # Screen registry
        self.current_screen_name = "main_menu"
        self.screens: dict[str, object] = {
            "main_menu": MainMenu(self.screen),
            "track_explorer": TrackExplorer(self.screen, self.graph,
                                            self.track_config),
            "racing": PlaceholderScreen(self.screen, "Racing Screen"),
            "algorithm_lab": PlaceholderScreen(self.screen, "Algorithm Lab"),
            "dashboard": PlaceholderScreen(self.screen, "Championship Dashboard"),
        }

        self.running = True

    def _goto(self, name: str) -> None:
        if name == "quit":
            self.running = False
            return
        if name not in self.screens:
            print(f"[run.py] Unknown screen '{name}', staying on current.")
            return
        self.current_screen_name = name

    def run(self) -> None:
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    break
                action = self.screens[self.current_screen_name].handle_event(event)
                if action:
                    if action == "championship" or action == "quick_race":
                        # Both currently go through Track Explorer first
                        self._goto("track_explorer")
                    else:
                        self._goto(action)

            if not self.running:
                break

            self.screens[self.current_screen_name].draw()
            pygame.display.flip()
            self.clock.tick(C.FPS)

        pygame.quit()


def main() -> None:
    try:
        App().run()
    except FileNotFoundError as exc:
        print(f"[FATAL] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()