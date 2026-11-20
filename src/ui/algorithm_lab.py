"""
Screen 4 — Algorithm Lab (Section 2.1).

Step-through visualization for every algorithm, using the SAME functions
that gameplay calls. The Lab receives the current Graph + config and lets
the user:
    * pick algorithm (BFS / DFS / Dijkstra / A* / Sorts / Event Heap)
    * step forward / back with SPACE / BACKSPACE
    * see the trace list, current step highlighted
    * see counters (expanded, relaxed, heap ops, comparisons, swaps)

No algorithm is re-implemented here. Every call imports from src.algorithms.
"""
from __future__ import annotations

import random

import pygame

from src.algorithms.astar import astar
from src.algorithms.bfs import bfs
from src.algorithms.dfs import dfs
from src.algorithms.dijkstra import dijkstra
from src.algorithms.heap_sort import heap_sort
from src.algorithms.merge_sort import merge_sort
from src.algorithms.quick_sort import quick_sort
from src.core.event import Event, EventType
from src.core.graph import Graph
from src.game.scoring import ChampionshipEntry, championship_comparator
from src.utils import constants as C
from src.utils import drawing as D


ALGO_LIST = ["BFS", "DFS", "Dijkstra", "A*", "Merge", "Quick", "Heap", "EventHeap"]


class AlgorithmLab:
    def __init__(self, screen: pygame.Surface, graph: Graph, config: dict):
        self.screen = screen
        self.graph = graph
        self.config = config
        self.font_s = pygame.font.SysFont("arial", 14)
        self.font_m = pygame.font.SysFont("arial", 16, bold=True)
        self.font_l = pygame.font.SysFont("arial", 22, bold=True)

        self.algo_idx = 0
        self.step = 0
        self.trace: list = []
        self.info: dict = {}
        self.entries: list[ChampionshipEntry] = []

        self._build_trace()

    # ------------------------------------------------------------------
    @property
    def algo_name(self) -> str:
        return ALGO_LIST[self.algo_idx]

    def _build_trace(self) -> None:
        g = self.graph
        start = self.config.get("start_vertex", 0)
        cps = self.config.get("mandatory_checkpoints", [])
        target = cps[0] if cps else start

        name = self.algo_name
        self.step = 0
        self.trace = []
        self.info = {}

        if name == "BFS":
            r = bfs(g, start, target, trace=True)
            self.trace = r.trace
            self.info = {"visited": r.visited_count,
                         "examined_edges": r.examined_edges,
                         "path_edges": r.edge_count,
                         "path": r.path}
        elif name == "DFS":
            r = dfs(g, start, trace=True)
            self.trace = [(v, i) for i, v in enumerate(r.trace)]
            self.info = {"visited": len(r.order),
                         "cycles": r.has_cycle,
                         "back_edges": len(r.back_edges)}
        elif name == "Dijkstra":
            r = dijkstra(g, start, target, preset="balanced", trace=True)
            self.trace = r.trace
            self.info = {"cost": f"{r.cost:.4f}",
                         "expanded": r.expanded_vertices,
                         "relaxed": r.relaxed_edges,
                         "heap_ops": r.heap_operations,
                         "path": r.path}
        elif name == "A*":
            r = astar(g, start, target, preset="balanced", trace=True)
            self.trace = r.trace
            self.info = {"cost": f"{r.cost:.4f}",
                         "expanded": r.expanded_vertices,
                         "relaxed": r.relaxed_edges,
                         "heap_ops": r.heap_operations,
                         "path": r.path}
        elif name in ("Merge", "Quick", "Heap"):
            self.entries = _fake_entries(20)
            key = {
                "Merge": merge_sort,
                "Quick": quick_sort,
                "Heap": heap_sort,
            }[name]
            result = key(self.entries, comparator=championship_comparator,
                         trace=True)
            sorted_entries, trace = result
            self.trace = trace
            self.info = {"n": len(sorted_entries)}
        elif name == "EventHeap":
            # simulate 5 events, show scheduling order
            self.trace = _simulate_event_heap()

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "main_menu"
            if event.key == pygame.K_TAB:
                self.algo_idx = (self.algo_idx + 1) % len(ALGO_LIST)
                self._build_trace()
            if event.key == pygame.K_SPACE:
                self.step = min(self.step + 1, max(0, len(self.trace) - 1))
            if event.key == pygame.K_BACKSPACE:
                self.step = max(0, self.step - 1)
        return None

    # ------------------------------------------------------------------
    def draw(self) -> None:
        D.draw_graph(self.screen, self.graph, font=self.font_s,
                     show_labels=True)

        # draw trace path if applicable
        if self.algo_name in ("BFS", "Dijkstra", "A*"):
            path = self.info.get("path", [])
            if path:
                D.draw_path(self.screen, self.graph, path,
                            color=C.BLUE, width=4)
            # highlight current step's vertex
            if 0 <= self.step < len(self.trace):
                vid = self.trace[self.step][0]
                v = self.graph.vertices[vid]
                pygame.draw.circle(self.screen, C.YELLOW,
                                   (int(v.x), int(v.y)), 18, 3)

        self._draw_panel()

    def _draw_panel(self) -> None:
        panel = pygame.Surface((400, C.SCREEN_HEIGHT))
        panel.set_alpha(210)
        panel.fill(C.BLACK)
        x0 = C.SCREEN_WIDTH - 400
        self.screen.blit(panel, (x0, 0))

        x = x0 + 12
        y = 12

        def line(text, font=None, col=C.WHITE):
            nonlocal y
            f = font or self.font_s
            self.screen.blit(f.render(text, True, col), (x, y))
            y += f.get_height() + 4

        line(f"Algorithm Lab  [{self.step+1}/{max(1,len(self.trace))}]",
             self.font_l, C.YELLOW)
        line(f"Algo: {self.algo_name}  (TAB to switch)", self.font_m, C.CYAN)
        y += 6

        for k, v in self.info.items():
            s = str(v)
            if len(s) > 34:
                s = s[:34] + "..."
            line(f"{k}: {s}")

        y += 10
        line("Controls", self.font_m, C.ORANGE)
        line("TAB: next algorithm")
        line("SPACE: step forward")
        line("BACKSPACE: step back")
        line("ESC: menu")

        y += 10
        line("Current trace entry", self.font_m, C.GREEN)
        if 0 <= self.step < len(self.trace):
            line(str(self.trace[self.step])[:42])


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _fake_entries(n: int) -> list[ChampionshipEntry]:
    rng = random.Random(42)
    out = []
    for i in range(n):
        e = ChampionshipEntry(racer_id=i)
        e.total_points = rng.randint(10, 100)
        e.wins = rng.randint(0, 3)
        e.sum_of_finish_positions = rng.randint(3, 30)
        e.best_fastest_lap = rng.uniform(20.0, 80.0)
        out.append(e)
    return out


def _simulate_event_heap() -> list[str]:
    """Push 5 fake events and pop them in scheduled order to show determinism."""
    from src.algorithms.event_heap import EventHeap
    heap = EventHeap()
    specs = [
        (1, EventType.ROAD_BLOCKAGE,       25.0, 1),
        (2, EventType.OIL_SPILL,           15.0, 3),
        (3, EventType.SPEED_RESTRICTION,   30.0, 4),
        (4, EventType.SHORTCUT_TOGGLE,     40.0, 2),
        (5, EventType.NITRO_BOOSTER,       10.0, 6),
    ]
    for eid, et, tt, tid in specs:
        heap.push(Event(event_id=eid, type=et, trigger_time=tt, target_id=tid))

    trace = []
    while not heap.is_empty():
        ev = heap.pop()
        if ev is None:
            break
        trace.append(f"pop t={ev.trigger_time:.1f} {ev.type.value} "
                     f"prio={ev.priority} id={ev.event_id}")
    return trace