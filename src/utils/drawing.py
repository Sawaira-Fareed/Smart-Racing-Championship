"""
Pygame drawing helpers used by every screen.

Everything here is deterministic: no randomness, no animations, no
external assets required. The graph is drawn with pygame.draw primitives
so the project runs even if the Kenney kit is deleted.
"""
from __future__ import annotations

import pygame

from src.core.graph import Graph, Edge, EdgeStatus, Vertex, VertexType
from src.utils import constants as C


# ---------------------------------------------------------------
# Vertex styling (color + radius + label) by type
# ---------------------------------------------------------------
_VERTEX_STYLE = {
    VertexType.START:        (C.GREEN,   14),
    VertexType.FINISH:       (C.GREEN,   14),
    VertexType.CHECKPOINT:   (C.YELLOW,  12),
    VertexType.INTERSECTION: (C.LIGHT_GRAY, 8),
    VertexType.FUEL_STATION: (C.CYAN,    11),
    VertexType.NITRO_PICKUP: (C.PURPLE,  10),
    VertexType.DEAD_END:     (C.DARK_GRAY, 8),
}


def _edge_color(edge: Edge) -> tuple[int, int, int]:
    if edge.status == EdgeStatus.BLOCKED:
        return C.RED
    if edge.status == EdgeStatus.RESTRICTED:
        return C.ORANGE
    if edge.is_shortcut:
        return C.PURPLE
    return C.ROAD_COLOR


def _edge_width(edge: Edge) -> int:
    if edge.is_shortcut:
        return 4
    if edge.difficulty >= 4:
        return 5
    return 3


# ---------------------------------------------------------------
# Public drawing API
# ---------------------------------------------------------------
def draw_graph(surface: pygame.Surface,
               graph: Graph,
               font: pygame.font.Font | None = None,
               show_labels: bool = False,
               highlight_vertices: set[int] | None = None,
               highlight_edges: set[int] | None = None,
               highlight_color: tuple[int, int, int] = C.BLUE,
               dim_vertices: bool = False) -> None:
    """Draw the whole graph onto surface.

    highlight_vertices / highlight_edges: ids to draw with highlight_color.
    dim_vertices: if True, non-highlighted vertices are drawn faded (useful
                  for Algorithm Lab step-through).
    """
    surface.fill(C.GRASS_COLOR)

    # 1. Edges first (under vertices)
    for edge in graph.edges.values():
        a = graph.vertices[edge.from_vertex]
        b = graph.vertices[edge.to_vertex]
        color = _edge_color(edge)
        width = _edge_width(edge)

        # Arrow for directed edges
        pygame.draw.line(surface, color, (a.x, a.y), (b.x, b.y), width)
        if edge.directed:
            _draw_arrow(surface, (a.x, a.y), (b.x, b.y), color, width)

        if highlight_edges and edge.id in highlight_edges:
            pygame.draw.line(surface, highlight_color,
                             (a.x, a.y), (b.x, b.y), width + 3)

    # 2. Vertices on top
    for v in graph.vertices.values():
        color, radius = _VERTEX_STYLE.get(v.type, (C.WHITE, 8))
        if dim_vertices and (not highlight_vertices or v.id not in highlight_vertices):
            color = _fade(color, 0.35)

        # Circle
        pygame.draw.circle(surface, color, (int(v.x), int(v.y)), radius)
        pygame.draw.circle(surface, C.BLACK, (int(v.x), int(v.y)), radius, 1)

        # Checkpoint order label
        if v.type == VertexType.CHECKPOINT and v.checkpoint_order is not None:
            _draw_center_text(surface, str(v.checkpoint_order), v.x, v.y,
                              font, C.BLACK)

        # Optional id label
        if show_labels and font:
            _draw_center_text(surface, f"{v.id}", v.x, v.y - radius - 8,
                              font, C.BLACK)

        # Highlight ring
        if highlight_vertices and v.id in highlight_vertices:
            pygame.draw.circle(surface, highlight_color,
                               (int(v.x), int(v.y)), radius + 4, 3)


def draw_path(surface: pygame.Surface,
              graph: Graph,
              path: list[int],
              color: tuple[int, int, int] = C.BLUE,
              width: int = 6) -> None:
    """Draw a thick polyline through the vertex path."""
    if len(path) < 2:
        return
    points = [(graph.vertices[vid].x, graph.vertices[vid].y) for vid in path]
    pygame.draw.lines(surface, color, False, points, width)


def draw_racer(surface: pygame.Surface,
               graph: Graph,
               racer,
               color: tuple[int, int, int] | None = None,
               radius: int = 10,
               label: str | None = None,
               font: pygame.font.Font | None = None) -> None:
    """Draw a car as a circle at (position_x, position_y), falling back to
    the vertex coords if position fields are 0."""
    x = racer.position_x if racer.position_x else graph.vertices[racer.current_vertex].x
    y = racer.position_y if racer.position_y else graph.vertices[racer.current_vertex].y
    c = color if color else C.RACER_COLORS[racer.id % len(C.RACER_COLORS)]

    pygame.draw.circle(surface, C.BLACK, (int(x), int(y)), radius + 2)
    pygame.draw.circle(surface, c, (int(x), int(y)), radius)

    if label and font:
        _draw_center_text(surface, label, x, y - radius - 10, font, C.BLACK)


def draw_hud(surface: pygame.Surface,
             font: pygame.font.Font,
             racer,
             elapsed: float,
             lap: int,
             total_laps: int,
             next_checkpoint_id: int | None,
             preset: str) -> None:
    """Top-left HUD with fuel, nitro, lap, timer, preset, next checkpoint."""
    lines = [
        f"Time   : {_fmt_time(elapsed)}",
        f"Lap    : {lap}/{total_laps}",
        f"Fuel   : {racer.fuel:5.1f} / {C.MAX_FUEL:.0f}",
        f"Nitro  : {racer.nitro_charges} / {C.MAX_NITRO}",
        f"Next CP: {next_checkpoint_id if next_checkpoint_id is not None else '-'}",
        f"Preset : {preset}",
    ]
    # Panel background
    panel = pygame.Surface((260, 8 + 24 * len(lines)))
    panel.set_alpha(180)
    panel.fill(C.BLACK)
    surface.blit(panel, (10, 10))

    for i, line in enumerate(lines):
        text = font.render(line, True, C.WHITE)
        surface.blit(text, (20, 16 + i * 24))


# ---------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------
def _draw_arrow(surface, a, b, color, width):
    import math
    dx, dy = b[0] - a[0], b[1] - a[1]
    dist = math.hypot(dx, dy)
    if dist == 0:
        return
    ux, uy = dx / dist, dy / dist
    # Tip at 70% along the segment so it doesn't collide with the to-vertex
    tipx = a[0] + ux * dist * 0.7
    tipy = a[1] + uy * dist * 0.7
    size = 8
    left  = (tipx - ux * size - uy * size * 0.6,
             tipy - uy * size + ux * size * 0.6)
    right = (tipx - ux * size + uy * size * 0.6,
             tipy - uy * size - ux * size * 0.6)
    pygame.draw.polygon(surface, color, [(tipx, tipy), left, right])


def _draw_center_text(surface, text, cx, cy, font, color):
    if font is None:
        return
    img = font.render(text, True, color)
    rect = img.get_rect(center=(int(cx), int(cy)))
    surface.blit(img, rect)


def _fade(color, alpha):
    r, g, b = color
    return (int(r * alpha + C.GRASS_COLOR[0] * (1 - alpha)),
            int(g * alpha + C.GRASS_COLOR[1] * (1 - alpha)),
            int(b * alpha + C.GRASS_COLOR[2] * (1 - alpha)))


def _fmt_time(seconds: float) -> str:
    m = int(seconds // 60)
    s = seconds - m * 60
    return f"{m:02d}:{s:05.2f}"