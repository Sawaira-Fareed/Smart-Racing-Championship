"""
Smart Racing Championship — entry point.

Run from the project root:
    python run.py

Flow
----
  Main Menu
    ├─ Championship  -> select circuit -> Race -> Dashboard -> next circuit
    │                   -> ... after 3 races: final standings
    ├─ Quick Race    -> select circuit -> Race -> Dashboard
    ├─ Dashboard     -> view live or empty standings anytime
    └─ Algorithm Lab -> step through algorithms on circuit 1

Screens implemented:
    1. Main Menu
    2. Track Explorer / Route Planner
    3. Racing Screen
    4. Algorithm Lab
    5. Championship Dashboard
"""
from __future__ import annotations

import os
import sys

import pygame

# Ensure project root importable
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from src.core.racer import ChampionshipEntry
from src.core.track_loader import load_track, list_tracks
from src.game.scoring import apply_race_results
from src.ui.algorithm_lab import AlgorithmLab
from src.ui.circuit_select import CircuitSelect
from src.ui.dashboard import Dashboard
from src.ui.main_menu import MainMenu
from src.ui.racing_screen import RacingScreen
from src.ui.track_explorer import TrackExplorer
from src.utils import constants as C


# ---------------------------------------------------------------------
# Track selection screen (simple list, no fancy UI)
# ---------------------------------------------------------------------
class TrackSelect:
    """Let the user pick one of the loaded circuits."""

    def __init__(self, screen: pygame.Surface, tracks: list[str],
                 title: str = "Select Circuit"):
        self.screen = screen
        self.tracks = tracks
        self.title = title
        self.font_l = pygame.font.SysFont("arial", 32, bold=True)
        self.font_m = pygame.font.SysFont("arial", 22)
        self.selected_idx = 0

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "main_menu"
            if event.key == pygame.K_DOWN:
                self.selected_idx = (self.selected_idx + 1) % len(self.tracks)
            if event.key == pygame.K_UP:
                self.selected_idx = (self.selected_idx - 1) % len(self.tracks)
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return f"select:{self.selected_idx}"
        return None

    def draw(self) -> None:
        self.screen.fill(C.DARK_GRAY)
        title = self.font_l.render(self.title, True, C.YELLOW)
        self.screen.blit(title, title.get_rect(
            center=(C.SCREEN_WIDTH // 2, 100)))
        y = 220
        for i, path in enumerate(self.tracks):
            fname = os.path.basename(path)
            prefix = "> " if i == self.selected_idx else "  "
            color = C.YELLOW if i == self.selected_idx else C.WHITE
            line = self.font_m.render(f"{prefix}{fname}", True, color)
            self.screen.blit(line, line.get_rect(
                center=(C.SCREEN_WIDTH // 2, y)))
            y += 40
        help_txt = self.font_m.render(
            "UP/DOWN: choose   ENTER: start   ESC: back",
            True, C.LIGHT_GRAY)
        self.screen.blit(help_txt, help_txt.get_rect(
            center=(C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT - 60)))


# ---------------------------------------------------------------------
# App
# ---------------------------------------------------------------------
class App:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((C.SCREEN_WIDTH, C.SCREEN_HEIGHT))
        pygame.display.set_caption("Smart Racing Championship")
        self.clock = pygame.time.Clock()
        self.running = True

        # Load all circuits
        self.track_paths = list_tracks(C.TRACKS_DIR)
        if not self.track_paths:
            raise FileNotFoundError(
                f"No track JSONs found in {C.TRACKS_DIR}")

        # Persistent state
        self.current_screen_name: str = "main_menu"
        self.championship_entries: dict[int, ChampionshipEntry] = {}
        self.championship_circuit_idx: int = 0
        self.championship_results: list = []
        self.latest_standings: list[ChampionshipEntry] = []
        self.mode: str = "menu"  # menu | championship | quick_race

        self.screens: dict[str, object] = {}
        self._build_main_menu()
        self.current_circuit_idx: int = 0
        self._pending_circuit_idx: int = 0
        self._last_circuit_idx_for_championship: int = -1
        self._last_circuit_idx_for_quick: int = -1

    # ------------------------------------------------------------------
    def _build_main_menu(self) -> None:
        self.screens = {"main_menu": MainMenu(self.screen)}

    def _goto(self, name: str) -> None:
        if name == "quit":
            self.running = False
            return
        if name == "main_menu":
            self.mode = "menu"
            self.screens = {"main_menu": MainMenu(self.screen)}
            self.current_screen_name = "main_menu"
            return
        if name in self.screens:
            self.current_screen_name = name
            return
        print(f"[run.py] Unknown screen '{name}', staying on "
              f"'{self.current_screen_name}'")

    # ------------------------------------------------------------------
    # Screen-building helpers
    # ------------------------------------------------------------------
    def _open_track_explorer(self, circuit_idx: int) -> None:
        path = self.track_paths[circuit_idx]
        graph, config = load_track(path)
        self.current_circuit_idx = circuit_idx
        self._pending_circuit_idx = circuit_idx
        self.screens["track_explorer"] = TrackExplorer(
            self.screen, graph, config, circuit_idx=circuit_idx,
            total_circuits=len(self.track_paths),
            on_action=self._handle_action)
        self.current_screen_name = "track_explorer"

    def _open_racing(self, circuit_idx: int,
                     start_id: int | None = None,
                     target_id: int | None = None,
                     preset: str | None = None) -> None:
        path = self.track_paths[circuit_idx]
        graph, config = load_track(path)
        # fresh graph per race so events don't leak between sessions
        is_final = (
            self.mode == "championship"
            and self.championship_circuit_idx >= len(self.track_paths) - 1
        )
        self.screens["racing"] = RacingScreen(
            self.screen, graph, config,
            preset=preset or "balanced",
            start_id=start_id,
            target_id=target_id,
            mode=self.mode,
            is_final_championship_race=is_final)
        self.current_screen_name = "racing"
        self._pending_circuit_idx = circuit_idx

    def _open_track_select(self, mode: str) -> None:
        self.mode = mode
        if mode == "championship" and self.championship_circuit_idx == 0 and not self.championship_results:
            self.championship_entries = {}
        start_idx = self.championship_circuit_idx if mode == "championship" else 0
        self.screens["track_select"] = CircuitSelect(
            self.screen, self.track_paths, mode,
            on_action=self._handle_action,
            current_idx=start_idx)
        self.current_screen_name = "track_select"

    def _open_dashboard(self, entries: list[ChampionshipEntry] | None = None) -> None:
        if entries is None:
            entries = (
                list(self.championship_entries.values())
                if self.championship_entries
                else list(self.latest_standings)
            )
        self.screens["dashboard"] = Dashboard(self.screen, entries)
        self.current_screen_name = "dashboard"

    def _open_algorithm_lab(self) -> None:
        path = self.track_paths[0]
        graph, config = load_track(path)
        self.screens["algorithm_lab"] = AlgorithmLab(
            self.screen, graph, config)
        self.current_screen_name = "algorithm_lab"

    # ------------------------------------------------------------------
    # Championship handoff: called when a race ends
    # ------------------------------------------------------------------
    def _finalize_race(self) -> None:
        racing: RacingScreen = self.screens["racing"]  # type: ignore
        result = racing.engine.build_result()

        if self.mode == "championship":
            apply_race_results(self.championship_entries, result.results)
            self.championship_results.append(result)
            self.latest_standings = list(self.championship_entries.values())
            self.championship_circuit_idx += 1
            if self.championship_circuit_idx >= len(self.track_paths):
                # Championship over
                self._open_dashboard(self.latest_standings)
                return
            # Next circuit
            self._open_track_select("championship")
        else:
            # Quick race: compute single-race standings and open Dashboard
            quick_entries: dict[int, ChampionshipEntry] = {}
            apply_race_results(quick_entries, result.results)
            self.latest_standings = list(quick_entries.values())
            self._open_dashboard(self.latest_standings)

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self) -> None:
        while self.running:
            dt_ms = self.clock.tick(C.FPS)

            # ---- events ----
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    break

                scr = self.screens[self.current_screen_name]
                action = scr.handle_event(event)

                # Racing screen check: transition ONLY on explicit Race Over confirm
                if (action == "race_complete"
                        and self.current_screen_name == "racing"
                        and scr.engine.is_over()):     # type: ignore
                    self._finalize_race()
                    action = "handled"

                if action:
                    self._handle_action(action)

            if not self.running:
                break

            # ---- update ----
            scr = self.screens[self.current_screen_name]
            if hasattr(scr, "update"):
                scr.update(dt_ms)   # type: ignore

            # ---- draw ----
            scr.draw()
            pygame.display.flip()

        pygame.quit()

    # ------------------------------------------------------------------
    def _handle_action(self, action) -> None:
        if isinstance(action, tuple) and action and action[0] == "start_race":
            _, start_id, target_id, preset = action
            circuit_idx = getattr(self, "current_circuit_idx", self._pending_circuit_idx)
            self._open_racing(circuit_idx, start_id=start_id, target_id=target_id, preset=preset)
            return

        if action == "quit":
            self.running = False
            return
        if action == "handled":
            return

        # action from TrackSelect: "select:<idx>"
        if isinstance(action, str) and action.startswith("select:"):
            idx = int(action.split(":", 1)[1])
            self._open_track_explorer(idx)
            return

        if action == "back":
            if self.current_screen_name == "track_explorer" and self.mode in ("championship", "quick_race"):
                self._open_track_select(self.mode)
            else:
                self._goto("main_menu")
            return

        if action == "track_explorer":
            self.mode = "menu"
            self._open_track_explorer(0)
            return

        if action == "start_race":
            circuit_idx = getattr(self, "current_circuit_idx", self._pending_circuit_idx)
            self._open_racing(circuit_idx)
            return

        if action in ("championship", "quick_race"):
            self._open_track_select(action)
            return

        if action == "algorithm_lab":
            self._open_algorithm_lab()
            return

        if action == "dashboard":
            self._open_dashboard()
            return

        if action == "main_menu":
            self._goto("main_menu")
            return

        # Fallback: direct screen swap
        self._goto(action)


# ---------------------------------------------------------------------
def main() -> None:
    try:
        App().run()
    except FileNotFoundError as exc:
        print(f"[FATAL] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()