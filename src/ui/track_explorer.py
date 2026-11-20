"""
Screen 2 — Track Explorer / Route Planner (Section 2.1).

Lets the player:
  * see the graph of the loaded circuit
  * pick a start vertex and a target vertex
  * run BFS (minimum edges) and DFS (traversal, cycle/dead-end info)
  * run Dijkstra / A* with a chosen cost preset
  * compare BFS path vs Dijkstra path vs A* path
  * cycle through cost presets (Balanced / Speed / Economy / Safety)

Returns action strings from handle_event() so run.py can route.
"""
from __future__ import annotations

import pygame

from src.algorithms.astar import astar
from src.algorithms.bfs import bfs
from src.algorithms.dfs import dfs, find_dead_ends
from src.algorithms.dijkstra import dijkstra
from src.core.graph import Graph, VertexType
from src.utils import constants as C
from src.utils import drawing as D


PRESET_CYCLE = ["balanced", "speed", "economy", "safety"]


class TrackExplorer:
    def __init__(self, screen: pygame.Surface,
                 graph: Graph, config: dict):
        self.screen = screen
        self.graph = graph
        self.config = config

        self.font_s  = pygame.font.SysFont("arial", 16)
        self.font_m  = pygame.font.SysFont("arial", 18, bold=True)
        self.font_l  = pygame.font.SysFont("arial", 22, bold=True)

        # selection state
        self.start_id: int = config.get("start_vertex", 0)
        self.target_id: int = (config["mandatory_checkpoints"][0]
                               if config.get("mandatory_checkpoints") else 0)
        self.preset_idx: int = 0

        # last computed results
        self.bfs_result = None
        self.dfs_result = None
        self.dij_result = None
        self.astar_result = None
        self.dead_ends: list[int] = []
        self.status_msg: str = "Click a vertex to set start. Shift+Click to set target."

        self.run_all()

    # ---------- helpers ----------
    @property
    def preset(self) -> str:
        return PRESET_CYCLE[self.preset_idx]

    def _vertex_at(self, pos: tuple[int, int]) -> int | None:
        for v in self.graph.vertices.values():
            if (v.x - pos[0]) ** 2 + (v.y - pos[1]) ** 2 <= 14 ** 2:
                return v.id
        return None

    def run_all(self) -> None:
        g = self.graph
        self.bfs_result   = bfs(g, self.start_id, self.target_id, trace=True)
        self.dfs_result   = dfs(g, self.start_id, trace=True)
        self.dij_result   = dijkstra(g, self.start_id, self.target_id,
                                     preset=self.preset, trace=True)
        self.astar_result = astar(g, self.start_id, self.target_id,
                                  preset=self.preset, trace=True)
        finish = self.config.get("finish_vertex", 0)
        self.dead_ends = find_dead_ends(g, finish)

    # ---------- input ----------
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "main_menu"
            if event.key == pygame.K_TAB:
                self.preset_idx = (self.preset_idx + 1) % len(PRESET_CYCLE)
                self.run_all()
                self.status_msg = f"Preset -> {self.preset}"
            if event.key == pygame.K_SPACE:
                self.run_all()
                self.status_msg = "Recomputed on current graph state."

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            vid = self._vertex_at(event.pos)
            if vid is not None:
                if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                    self.target_id = vid
                    self.status_msg = f"Target set to {vid}."
                else:
                    self.start_id = vid
                    self.status_msg = f"Start set to {vid}."
                self.run_all()

        return None

    # ---------- draw ----------
    def draw(self) -> None:
        D.draw_graph(self.screen, self.graph, font=self.font_s,
                     show_labels=True,
                     highlight_vertices={self.start_id, self.target_id})

        # Overlay: BFS path (thin cyan) and Dijkstra path (thick yellow)
        if self.bfs_result and self.bfs_result.path:
            D.draw_path(self.screen, self.graph, self.bfs_result.path,
                        color=C.CYAN, width=3)
        if self.dij_result and self.dij_result.path:
            D.draw_path(self.screen, self.graph, self.dij_result.path,
                        color=C.YELLOW, width=6)
        if self.astar_result and self.astar_result.path:
            D.draw_path(self.screen, self.graph, self.astar_result.path,
                        color=C.BLUE, width=2)

        self._draw_side_panel()
        self._draw_status()

    def _draw_side_panel(self) -> None:
        panel = pygame.Surface((420, C.SCREEN_HEIGHT))
        panel.set_alpha(210)
        panel.fill(C.BLACK)
        self.screen.blit(panel, (C.SCREEN_WIDTH - 420, 0))

        x0 = C.SCREEN_WIDTH - 410
        y = 12

        def line(text, font=None, color=C.WHITE):
            nonlocal y
            f = font or self.font_s
            self.screen.blit(f.render(text, True, color), (x0, y))
            y += f.get_height() + 4

        line(f"Circuit: {self.config.get('name', '')}", self.font_l, C.YELLOW)
        line(f"Vertices: {len(self.graph.vertices)}   "
             f"Edges: {len(self.graph.edges)}")
        line(f"Start: {self.start_id}   Target: {self.target_id}   "
             f"Preset: {self.preset}", self.font_m, C.CYAN)
        y += 6

        line("── BFS (min edges) ──", self.font_m, C.CYAN)
        if self.bfs_result:
            br = self.bfs_result
            line(f"reachable: {br.reachable}  edge_count: {br.edge_count}")
            line(f"visited: {br.visited_count}  examined_edges: {br.examined_edges}")
            line(f"path: {self._short_path(br.path)}")
        y += 6

        line("── DFS (traversal / cycles) ──", self.font_m, C.GREEN)
        if self.dfs_result:
            dr = self.dfs_result
            line(f"visited: {len(dr.order)}  cycle: {dr.has_cycle}  "
                 f"back_edges: {len(dr.back_edges)}")
            line(f"dead ends: {self.dead_ends}")
        y += 6

        line("── Dijkstra (optimal) ──", self.font_m, C.YELLOW)
        if self.dij_result:
            r = self.dij_result
            line(f"cost: {r.cost:.4f}  edges: {max(0, len(r.path) - 1)}")
            line(f"expanded: {r.expanded_vertices}  relaxed: {r.relaxed_edges}  "
                 f"heap_ops: {r.heap_operations}")
            line(f"path: {self._short_path(r.path)}")
        y += 6

        line("── A* (heuristic) ──", self.font_m, C.BLUE)
        if self.astar_result:
            r = self.astar_result
            line(f"cost: {r.cost:.4f}  edges: {max(0, len(r.path) - 1)}")
            line(f"expanded: {r.expanded_vertices}  relaxed: {r.relaxed_edges}  "
                 f"heap_ops: {r.heap_operations}")
            line(f"path: {self._short_path(r.path)}")
        y += 6

        line("Controls", self.font_m, C.ORANGE)
        line("Click vertex: set start")
        line("Shift+Click: set target")
        line("TAB: cycle preset (balanced/speed/economy/safety)")
        line("SPACE: recompute    ESC: back to menu")

    def _draw_status(self) -> None:
        s = self.font_s.render(self.status_msg, True, C.WHITE)
        bg = pygame.Surface((s.get_width() + 20, s.get_height() + 8))
        bg.set_alpha(180)
        bg.fill(C.BLACK)
        self.screen.blit(bg, (10, C.SCREEN_HEIGHT - bg.get_height() - 8))
        self.screen.blit(s, (20, C.SCREEN_HEIGHT - bg.get_height()))

    @staticmethod
    def _short_path(path: list[int], max_len: int = 9) -> str:
        if not path:
            return "(none)"
        if len(path) <= max_len:
            return "->".join(str(v) for v in path)
        return ("->".join(str(v) for v in path[:max_len // 2])
                + " ... "
                + "->".join(str(v) for v in path[-(max_len // 2):]))