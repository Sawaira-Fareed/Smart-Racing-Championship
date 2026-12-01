"""
Pygame drawing helpers used by every screen.

Everything here is deterministic: no randomness, no animations, no
external assets required. The graph is drawn with pygame.draw primitives
so the project runs even if the Kenney kit is deleted.
"""
from __future__ import annotations

import math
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


# ---------------------------------------------------------------
# Neomorphic (Soft UI) drawing helpers
# ---------------------------------------------------------------
_neu_raised_cache: dict[tuple, tuple[int, pygame.Surface]] = {}
_neu_pressed_cache: dict[tuple, pygame.Surface] = {}


def _two_stage_blur(surf: pygame.Surface, target_w: int, target_h: int) -> pygame.Surface:
    """Apply a smooth two-stage downscale/upscale blur to eliminate stair-step rings."""
    s1_w = max(2, target_w // 4)
    s1_h = max(2, target_h // 4)
    down1 = pygame.transform.smoothscale(surf, (s1_w, s1_h))

    s2_w = max(1, s1_w // 2)
    s2_h = max(1, s1_h // 2)
    down2 = pygame.transform.smoothscale(down1, (s2_w, s2_h))

    up1 = pygame.transform.smoothscale(down2, (s1_w, s1_h))
    return pygame.transform.smoothscale(up1, (target_w, target_h))


def draw_neu_raised(surface: pygame.Surface,
                    rect: pygame.Rect,
                    radius: int,
                    base_color: tuple[int, int, int],
                    shadow_color: tuple[int, int, int],
                    highlight_color: tuple[int, int, int],
                    shadow_offset: int = 4,
                    shadow_blur: int = 10) -> None:
    """
    Draw a 'raised' neomorphic button/panel with smooth two-stage ambient blur.
    - Highlight offset (-offset, -offset) with soft alpha ~140.
    - Shadow offset (+offset, +offset) with ambient alpha ~100.
    - Fully cached composite surface for 60+ FPS performance.
    """
    w, h = rect.w, rect.h
    offset = max(2, min(8, shadow_offset))
    key = (w, h, radius, base_color, shadow_color, highlight_color, offset, shadow_blur)
    if key not in _neu_raised_cache:
        pad = max(14, offset * 2 + 8)
        total_w = w + 2 * pad
        total_h = h + 2 * pad

        # Highlight: ambient alpha 140, offset (-offset, -offset)
        s_hi = pygame.Surface((total_w, total_h), pygame.SRCALPHA)
        pygame.draw.rect(s_hi, (*highlight_color, 140),
                         (pad - offset, pad - offset, w, h),
                         border_radius=radius)
        s_hi_blur = _two_stage_blur(s_hi, total_w, total_h)

        # Shadow: ambient alpha 100, offset (+offset, +offset)
        s_sh = pygame.Surface((total_w, total_h), pygame.SRCALPHA)
        pygame.draw.rect(s_sh, (*shadow_color, 100),
                         (pad + offset, pad + offset, w, h),
                         border_radius=radius + 1)
        s_sh_blur = _two_stage_blur(s_sh, total_w, total_h)

        # Pre-composite the full raised element with base color on top
        comp = pygame.Surface((total_w, total_h), pygame.SRCALPHA)
        comp.blit(s_hi_blur, (0, 0))
        comp.blit(s_sh_blur, (0, 0))
        pygame.draw.rect(comp, base_color, (pad, pad, w, h), border_radius=radius)

        _neu_raised_cache[key] = (pad, comp)

    pad, comp = _neu_raised_cache[key]
    surface.blit(comp, (rect.x - pad, rect.y - pad))


def draw_neu_pressed(surface: pygame.Surface,
                     rect: pygame.Rect,
                     radius: int,
                     base_color: tuple[int, int, int],
                     shadow_color: tuple[int, int, int],
                     highlight_color: tuple[int, int, int],
                     inset: int = 3) -> None:
    """
    Draw a 'pressed-in' (inset) neomorphic element with smooth two-stage inner blur.
    """
    w, h = rect.w, rect.h
    key = (w, h, radius, base_color, shadow_color, highlight_color, inset)
    if key not in _neu_pressed_cache:
        pad = 16
        cw, ch = w + 2 * pad, h + 2 * pad

        # Shadow mask (soft dark top-left inner shadow)
        mask_sh = pygame.Surface((cw, ch), pygame.SRCALPHA)
        mask_sh.fill((*shadow_color, 110))
        pygame.draw.rect(mask_sh, (0, 0, 0, 0), (pad, pad, w, h), border_radius=radius)
        blurred_sh = _two_stage_blur(mask_sh, cw, ch)

        # Highlight mask (soft light bottom-right inner highlight)
        mask_hi = pygame.Surface((cw, ch), pygame.SRCALPHA)
        mask_hi.fill((*highlight_color, 140))
        pygame.draw.rect(mask_hi, (0, 0, 0, 0), (pad, pad, w, h), border_radius=radius)
        blurred_hi = _two_stage_blur(mask_hi, cw, ch)

        # Alpha clip mask
        alpha_mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(alpha_mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=radius)

        btn_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(btn_surf, base_color, (0, 0, w, h), border_radius=radius)
        btn_surf.blit(blurred_sh, (-pad + inset, -pad + inset))
        btn_surf.blit(blurred_hi, (-pad - inset, -pad - inset))
        btn_surf.blit(alpha_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        _neu_pressed_cache[key] = btn_surf

    surface.blit(_neu_pressed_cache[key], (rect.x, rect.y))


def draw_neu_text(surface: pygame.Surface,
                  text: str,
                  font: pygame.font.Font | None,
                  color: tuple[int, int, int],
                  center: tuple[int, int]) -> None:
    """Convenience: render text centered at 'center' with color."""
    if font is None or not text:
        return
    img = font.render(text, True, color)
    rect = img.get_rect(center=center)
    surface.blit(img, rect)


def draw_neu_divider(surface: pygame.Surface,
                     x1: int, x2: int, y: int,
                     shadow_color: tuple[int, int, int] = (200, 190, 220),
                     highlight_color: tuple[int, int, int] = (248, 245, 255)) -> None:
    """Draw a classic horizontal neomorphic groove divider (2px shadow, 1px highlight)."""
    pygame.draw.line(surface, shadow_color, (x1, y), (x2, y), 2)
    pygame.draw.line(surface, highlight_color, (x1, y + 2), (x2, y + 2), 1)


# ---------------------------------------------------------------
# Racing Screen Drawing Helpers (Phase 4)
# ---------------------------------------------------------------
_car_sprite_cache: dict[tuple, pygame.Surface] = {}
_car_rot_cache: dict[tuple, pygame.Surface] = {}


def draw_road_segment(surface: pygame.Surface,
                      p1: tuple[float, float],
                      p2: tuple[float, float],
                      edge: Edge | None = None,
                      is_shortcut: bool = False,
                      status: EdgeStatus = EdgeStatus.OPEN,
                      difficulty: int = 1) -> None:
    """
    Render an edge as a realistic road with asphalt body, curbs, and lane markings.
    - Shortcuts render with purple chevrons (>>).
    - Blocked roads render with danger tint + red X.
    - Restricted roads render with an amber warning triangle.
    - Road thickness scales with difficulty (4 + difficulty).
    """
    x1, y1 = p1
    x2, y2 = p2
    dx = x2 - x1
    dy = y2 - y1
    length = math.hypot(dx, dy)
    if length < 1.0:
        return

    ux = dx / length
    uy = dy / length
    nx = -uy
    ny = ux

    # Effective attributes
    if edge is not None:
        is_shortcut = edge.is_shortcut
        status = edge.status
        difficulty = edge.difficulty

    road_w = max(5, 4 + int(difficulty))

    # 1. Base asphalt and dark borders
    asphalt_col = (34, 28, 50)
    curb_col = (20, 16, 32)
    # Outer curbs
    pygame.draw.line(surface, curb_col, (int(x1), int(y1)), (int(x2), int(y2)), road_w + 3)
    # Asphalt surface
    pygame.draw.line(surface, asphalt_col, (int(x1), int(y1)), (int(x2), int(y2)), road_w)

    # 2. Lane markings
    if is_shortcut:
        # Purple chevron fast lane markers every 30px
        chev_col = (140, 108, 200)  # ACCENT
        for d in range(16, int(length) - 10, 30):
            cx = x1 + ux * d
            cy = y1 + uy * d
            tip = (int(cx + ux * 5), int(cy + uy * 5))
            l_pt = (int(cx - ux * 4 + nx * 4), int(cy - uy * 4 + ny * 4))
            r_pt = (int(cx - ux * 4 - nx * 4), int(cy - uy * 4 - ny * 4))
            pygame.draw.lines(surface, chev_col, False, [l_pt, tip, r_pt], 2)
    else:
        # Light dashed center line (dash 10px, gap 8px)
        dash_col = (200, 195, 210)
        step = 18
        for d in range(6, int(length) - 6, step):
            s_pt = (int(x1 + ux * d), int(y1 + uy * d))
            end_d = min(length - 2, d + 10)
            e_pt = (int(x1 + ux * end_d), int(y1 + uy * end_d))
            pygame.draw.line(surface, dash_col, s_pt, e_pt, 2)

    # 3. Status Overlays
    mx = (x1 + x2) / 2.0
    my = (y1 + y2) / 2.0

    if status == EdgeStatus.BLOCKED:
        # Red X across the road midpoint + danger tint
        danger_col = (200, 100, 130)
        pygame.draw.line(surface, danger_col, (int(mx - 8), int(my - 8)), (int(mx + 8), int(my + 8)), 3)
        pygame.draw.line(surface, danger_col, (int(mx - 8), int(my + 8)), (int(mx + 8), int(my - 8)), 3)
    elif status == EdgeStatus.RESTRICTED:
        # Amber warning triangle
        amber_col = (240, 160, 40)
        tri_pts = [(int(mx), int(my - 7)), (int(mx - 6), int(my + 6)), (int(mx + 6), int(my + 6))]
        pygame.draw.polygon(surface, amber_col, tri_pts)
        pygame.draw.polygon(surface, (58, 44, 88), tri_pts, 1)


def draw_car_sprite(surface: pygame.Surface,
                    pos: tuple[float, float],
                    angle_deg: float,
                    color: tuple[int, int, int],
                    is_player: bool = False,
                    name: str = "",
                    font: pygame.font.Font | None = None) -> pygame.Surface:
    """
    Render a top-down rotated car sprite with shadow and optional floating name label.
    Cached for fast 60 FPS drawing.
    """
    base_key = (color, is_player)
    if base_key not in _car_sprite_cache:
        # Create unrotated car sprite facing right (size: 24 x 14)
        c_surf = pygame.Surface((24, 14), pygame.SRCALPHA)
        # 4 small dark wheels
        wheel_col = (24, 20, 32)
        pygame.draw.rect(c_surf, wheel_col, (2, 0, 5, 3), border_radius=1)
        pygame.draw.rect(c_surf, wheel_col, (17, 0, 5, 3), border_radius=1)
        pygame.draw.rect(c_surf, wheel_col, (2, 11, 5, 3), border_radius=1)
        pygame.draw.rect(c_surf, wheel_col, (17, 11, 5, 3), border_radius=1)
        # Body
        pygame.draw.rect(c_surf, color, (3, 2, 18, 10), border_radius=4)
        if is_player:
            pygame.draw.rect(c_surf, (255, 255, 255), (3, 2, 18, 10), width=1, border_radius=4)
        # Windshield (lighter) & rear window
        pygame.draw.rect(c_surf, (230, 240, 255), (13, 4, 4, 6), border_radius=1)
        pygame.draw.rect(c_surf, (70, 60, 90), (6, 4, 3, 6), border_radius=1)
        # Headlights
        pygame.draw.circle(c_surf, (255, 255, 210), (21, 4), 1)
        pygame.draw.circle(c_surf, (255, 255, 210), (21, 9), 1)
        _car_sprite_cache[base_key] = c_surf

    base_car = _car_sprite_cache[base_key]

    # Rotate to nearest 5 degrees for cache efficiency
    rot_angle = round(angle_deg / 5.0) * 5.0
    rot_key = (color, is_player, rot_angle)
    if rot_key not in _car_rot_cache:
        _car_rot_cache[rot_key] = pygame.transform.rotate(base_car, rot_angle)

    rot_car = _car_rot_cache[rot_key]
    cx, cy = int(pos[0]), int(pos[1])

    # Elliptical drop shadow
    sh_surf = pygame.Surface((rot_car.get_width() + 4, rot_car.get_height() + 4), pygame.SRCALPHA)
    pygame.draw.ellipse(sh_surf, (20, 16, 32, 45), (2, 2, rot_car.get_width(), rot_car.get_height()))
    surface.blit(sh_surf, sh_surf.get_rect(center=(cx + 2, cy + 2)))

    # Blit rotated car
    surface.blit(rot_car, rot_car.get_rect(center=(cx, cy)))

    # Optional floating name label
    if name and font:
        label = font.render(name, True, (248, 245, 255) if is_player else (130, 118, 158))
        bg = pygame.Surface((label.get_width() + 6, label.get_height() + 2), pygame.SRCALPHA)
        bg.fill((40, 32, 58, 160))
        surface.blit(bg, bg.get_rect(center=(cx, cy - 14)))
        surface.blit(label, label.get_rect(center=(cx, cy - 14)))

    return rot_car


def draw_checkpoint_node(surface: pygame.Surface,
                         pos: tuple[float, float],
                         cp_num: int,
                         is_next: bool = False,
                         is_passed: bool = False,
                         pulse_time: float = 0.0,
                         font: pygame.font.Font | None = None,
                         radius: int = 13) -> None:
    """Render a checkpoint circle with number, status-aware coloring and pulsing next-glow."""
    cx, cy = int(pos[0]), int(pos[1])

    if is_next:
        # Soft pulsing glow ring
        glow_rad = int(radius + 5 + 3 * math.sin(pulse_time * 5.0))
        glow_alpha = int(70 + 40 * math.sin(pulse_time * 5.0))
        glow_surf = pygame.Surface((glow_rad * 2 + 4, glow_rad * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (140, 108, 200, glow_alpha), (glow_rad + 2, glow_rad + 2), glow_rad)
        surface.blit(glow_surf, (cx - glow_rad - 2, cy - glow_rad - 2))
        fill_col = (140, 108, 200)  # ACCENT
        txt_col = (248, 245, 255)
    elif is_passed:
        fill_col = (185, 178, 198)  # Dimmed
        txt_col = (110, 100, 125)
    else:
        fill_col = (180, 160, 225)  # ACCENT_SOFT
        txt_col = (58, 44, 88)

    pygame.draw.circle(surface, fill_col, (cx, cy), radius)
    pygame.draw.circle(surface, (58, 44, 88), (cx, cy), radius, 1)

    if font:
        txt = font.render(str(cp_num), True, txt_col)
        surface.blit(txt, txt.get_rect(center=(cx, cy)))


def draw_fuel_station_node(surface: pygame.Surface,
                           pos: tuple[float, float],
                           active: bool = True,
                           radius: int = 12) -> None:
    """Render a fuel station node with a stylized mini pump icon."""
    cx, cy = int(pos[0]), int(pos[1])
    fill_col = (90, 195, 145) if active else (160, 155, 175)
    pygame.draw.circle(surface, fill_col, (cx, cy), radius)
    pygame.draw.circle(surface, (58, 44, 88), (cx, cy), radius, 1)

    # Stylized fuel pump icon
    col = (58, 44, 88)
    pygame.draw.rect(surface, col, (cx - 4, cy - 5, 6, 9), border_radius=1)
    pygame.draw.rect(surface, fill_col, (cx - 3, cy - 4, 4, 3))
    pygame.draw.line(surface, col, (cx + 3, cy - 3), (cx + 4, cy + 2), 1)


def draw_nitro_pickup_node(surface: pygame.Surface,
                           pos: tuple[float, float],
                           active: bool = True,
                           pulse_time: float = 0.0,
                           radius: int = 12) -> None:
    """Render a nitro pickup node with a lightning bolt icon and active pulse."""
    cx, cy = int(pos[0]), int(pos[1])
    fill_col = (245, 205, 45) if active else (160, 155, 175)

    if active:
        glow_rad = int(radius + 3 + 2 * math.sin(pulse_time * 6.0))
        glow_surf = pygame.Surface((glow_rad * 2 + 2, glow_rad * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (245, 205, 45, 60), (glow_rad + 1, glow_rad + 1), glow_rad)
        surface.blit(glow_surf, (cx - glow_rad - 1, cy - glow_rad - 1))

    pygame.draw.circle(surface, fill_col, (cx, cy), radius)
    pygame.draw.circle(surface, (58, 44, 88), (cx, cy), radius, 1)

    # Lightning bolt polygon
    bolt_pts = [
        (cx + 1, cy - 6),
        (cx - 4, cy),
        (cx - 1, cy),
        (cx - 2, cy + 6),
        (cx + 4, cy - 1),
        (cx + 1, cy - 1),
    ]
    pygame.draw.polygon(surface, (58, 44, 88), bolt_pts)


def draw_start_finish_node(surface: pygame.Surface,
                           pos: tuple[float, float],
                           radius: int = 15) -> None:
    """Render a start/finish node with a 6-segment alternating checkered ring."""
    cx, cy = int(pos[0]), int(pos[1])
    pygame.draw.circle(surface, (248, 245, 255), (cx, cy), radius)

    # 6 alternating segments around the perimeter
    for i in range(6):
        if i % 2 == 0:
            ang1 = math.radians(i * 60)
            ang2 = math.radians((i + 1) * 60)
            p_arc1 = (cx + radius * math.cos(ang1), cy + radius * math.sin(ang1))
            p_arc2 = (cx + radius * math.cos(ang2), cy + radius * math.sin(ang2))
            mid_ang = math.radians(i * 60 + 30)
            p_mid = (cx + radius * math.cos(mid_ang), cy + radius * math.sin(mid_ang))
            pygame.draw.polygon(surface, (40, 32, 55), [(cx, cy), p_arc1, p_mid, p_arc2])

    pygame.draw.circle(surface, (140, 108, 200), (cx, cy), int(radius * 0.45))
    pygame.draw.circle(surface, (58, 44, 88), (cx, cy), radius, 2)


def draw_fuel_bar(surface: pygame.Surface,
                  rect: pygame.Rect,
                  current_fuel: float,
                  max_fuel: float = 100.0,
                  show_label: bool = True,
                  font: pygame.font.Font | None = None) -> None:
    """Render a smooth rounded horizontal fuel meter with gradient color coding."""
    # Background well
    pygame.draw.rect(surface, (200, 190, 220), rect, border_radius=rect.height // 2)
    inner_trough = rect.inflate(-2, -2)
    pygame.draw.rect(surface, (45, 36, 62), inner_trough, border_radius=inner_trough.height // 2)

    pct = max(0.0, min(1.0, current_fuel / max(1.0, max_fuel)))
    if pct > 0:
        fill_w = max(rect.height, int(inner_trough.width * pct))
        fill_rect = pygame.Rect(inner_trough.x, inner_trough.y, min(fill_w, inner_trough.width), inner_trough.height)
        if pct > 0.6:
            bar_col = (60, 195, 120)   # Green
        elif pct > 0.3:
            bar_col = (245, 175, 45)   # Amber
        else:
            bar_col = (225, 75, 85)    # Red / danger
        pygame.draw.rect(surface, bar_col, fill_rect, border_radius=fill_rect.height // 2)

    if show_label and font:
        txt = font.render(f"{int(current_fuel)} / {int(max_fuel)}", True, (248, 245, 255))
        surface.blit(txt, txt.get_rect(center=rect.center))


def draw_nitro_pips(surface: pygame.Surface,
                    center_pos: tuple[int, int],
                    charges: int,
                    max_charges: int = 3,
                    pip_radius: int = 8,
                    spacing: int = 24,
                    font: pygame.font.Font | None = None) -> None:
    """Render circular nitro charge pips with an 'N' key glyph."""
    cx, cy = center_pos
    total_w = (max_charges - 1) * spacing
    start_x = cx - total_w // 2

    for i in range(max_charges):
        px = start_x + i * spacing
        if i < charges:
            # Active charge: purple fill with bright highlight
            pygame.draw.circle(surface, (140, 108, 200), (px, cy), pip_radius)
            pygame.draw.circle(surface, (248, 245, 255), (px - 2, cy - 2), max(1, pip_radius // 3))
            pygame.draw.circle(surface, (58, 44, 88), (px, cy), pip_radius, 1)
        else:
            # Empty pip outline
            pygame.draw.circle(surface, (200, 190, 220), (px, cy), pip_radius, 2)

    if font:
        hint = font.render("[N]", True, (130, 118, 158))
        surface.blit(hint, (cx + total_w // 2 + 8, cy - hint.get_height() // 2))


def draw_event_ticker(surface: pygame.Surface,
                      rect: pygame.Rect,
                      events: list[tuple[str, tuple[int, int, int]]],
                      scroll_offset: float = 0.0,
                      font: pygame.font.Font | None = None) -> None:
    """Render horizontal ticker strip with status dots for active events."""
    # Background and border
    pygame.draw.rect(surface, (232, 226, 245), rect)
    draw_neu_divider(surface, rect.left, rect.right, rect.top)

    if not events:
        if font:
            txt = font.render("No active road hazards · All sectors clear", True, (130, 118, 158))
            surface.blit(txt, txt.get_rect(center=rect.center))
        return

    clip_rect = rect.inflate(-16, -4)
    old_clip = surface.get_clip()
    surface.set_clip(clip_rect)

    cur_x = rect.x + 20 - int(scroll_offset) % max(1, len(events) * 220)
    for _ in range(3):  # wrap around seamlessly
        for msg, dot_col in events:
            # Status dot
            pygame.draw.circle(surface, dot_col, (cur_x + 6, rect.centery), 5)
            if font:
                t_surf = font.render(msg, True, (58, 44, 88))
                surface.blit(t_surf, (cur_x + 18, rect.centery - t_surf.get_height() // 2))
                cur_x += t_surf.get_width() + 48
            else:
                cur_x += 180

    surface.set_clip(old_clip)


# ---------------------------------------------------------------
# Algorithm Lab Drawing Helpers (Phase 5)
# ---------------------------------------------------------------
def draw_neomorphic_table(surface: pygame.Surface,
                          rect: pygame.Rect,
                          headers: list[str],
                          rows: list[list[str]],
                          col_widths: list[int],
                          selected_row: int | None = None,
                          font: pygame.font.Font | None = None,
                          font_bold: pygame.font.Font | None = None) -> None:
    """Render a clean data table with headers and row highlights."""
    pygame.draw.rect(surface, (244, 240, 252), rect, border_radius=8)
    pygame.draw.rect(surface, (200, 190, 220), rect, width=1, border_radius=8)

    header_h = 28
    # Header background
    pygame.draw.rect(surface, (220, 210, 238), (rect.x, rect.y, rect.w, header_h),
                     border_top_left_radius=8, border_top_right_radius=8)
    draw_neu_divider(surface, rect.x, rect.right, rect.y + header_h)

    # Draw header text
    cur_x = rect.x + 12
    for h_txt, w in zip(headers, col_widths):
        if font_bold:
            txt = font_bold.render(h_txt, True, (58, 44, 88))
            surface.blit(txt, (cur_x, rect.y + 6))
        elif font:
            txt = font.render(h_txt, True, (58, 44, 88))
            surface.blit(txt, (cur_x, rect.y + 6))
        cur_x += w

    # Draw rows
    row_h = 26
    start_y = rect.y + header_h + 2
    for r_idx, row in enumerate(rows):
        ry = start_y + r_idx * row_h
        if ry + row_h > rect.bottom:
            break

        is_sel = (r_idx == selected_row)
        if is_sel:
            pygame.draw.rect(surface, (180, 160, 225), (rect.x + 2, ry, rect.w - 4, row_h - 1),
                             border_radius=4)
        elif r_idx % 2 == 1:
            pygame.draw.rect(surface, (238, 232, 248), (rect.x + 2, ry, rect.w - 4, row_h - 1),
                             border_radius=4)

        cur_x = rect.x + 12
        for cell_txt, w in zip(row, col_widths):
            if font:
                col = (100, 72, 160) if is_sel else (58, 44, 88)
                txt = font.render(str(cell_txt), True, col)
                surface.blit(txt, (cur_x, ry + 4))
            cur_x += w


def draw_timeline_nodes(surface: pygame.Surface,
                        rect: pygame.Rect,
                        nodes: list[dict],
                        active_idx: int = 0,
                        font: pygame.font.Font | None = None,
                        font_bold: pygame.font.Font | None = None) -> None:
    """
    Render horizontal sequence of stations or pipeline stages.
    Each node in nodes has: {"title": str, "sub": str, "val": str, "status": "done"|"active"|"pending"}
    """
    n = len(nodes)
    if n == 0:
        return

    cy = rect.y + rect.h // 2 - 8
    margin_x = 48
    spacing = (rect.w - 2 * margin_x) / max(1, n - 1)

    # Connecting line
    pygame.draw.line(surface, (200, 190, 220), (rect.x + margin_x, cy),
                     (rect.right - margin_x, cy), 3)

    for i, node in enumerate(nodes):
        nx = int(rect.x + margin_x + i * spacing)
        status = node.get("status", "pending")
        if i < active_idx:
            status = "done"
        elif i == active_idx:
            status = "active"

        # Circle node
        r = 16 if status == "active" else 13
        if status == "active":
            # Outer pulsing ring
            pygame.draw.circle(surface, (240, 200, 40), (nx, cy), r + 4, 2)
            pygame.draw.circle(surface, (140, 108, 200), (nx, cy), r)
        elif status == "done":
            pygame.draw.circle(surface, (65, 175, 110), (nx, cy), r)
        else:
            pygame.draw.circle(surface, (200, 190, 220), (nx, cy), r)

        # Inner text / index
        if font_bold:
            idx_surf = font_bold.render(str(i + 1), True, (255, 255, 255))
            surface.blit(idx_surf, idx_surf.get_rect(center=(nx, cy)))

        # Node Title above
        if font:
            t_str = node.get("title", f"Node {i}")
            t_col = (100, 72, 160) if status == "active" else (58, 44, 88)
            f_to_use = font_bold if status == "active" else font
            t_surf = f_to_use.render(t_str, True, t_col)
            surface.blit(t_surf, t_surf.get_rect(center=(nx, cy - 28)))

        # Subtitle / Value below
        if font:
            sub_str = node.get("sub", "")
            if sub_str:
                sub_surf = font.render(sub_str, True, (130, 118, 158))
                surface.blit(sub_surf, sub_surf.get_rect(center=(nx, cy + 26)))

            val_str = node.get("val", "")
            if val_str:
                val_surf = font.render(val_str, True, (100, 72, 160))
                surface.blit(val_surf, val_surf.get_rect(center=(nx, cy + 42)))


def draw_heap_tree(surface: pygame.Surface,
                   rect: pygame.Rect,
                   items: list[tuple[str, str]],
                   active_idx: int | None = None,
                   font: pygame.font.Font | None = None,
                   font_bold: pygame.font.Font | None = None) -> None:
    """Render a binary heap tree layout for up to 7-15 items."""
    n = len(items)
    if n == 0:
        return

    # Positions for 3 levels: level 0 (1), level 1 (2), level 2 (4), level 3 (8)
    coords: dict[int, tuple[int, int]] = {}
    cx = rect.centerx
    levels = [
        [(cx, rect.y + 36)],
        [(cx - 160, rect.y + 110), (cx + 160, rect.y + 110)],
        [(cx - 240, rect.y + 190), (cx - 80, rect.y + 190),
         (cx + 80, rect.y + 190), (cx + 240, rect.y + 190)],
        [(cx - 280, rect.y + 265), (cx - 200, rect.y + 265),
         (cx - 120, rect.y + 265), (cx - 40, rect.y + 265),
         (cx + 40, rect.y + 265), (cx + 120, rect.y + 265),
         (cx + 200, rect.y + 265), (cx + 280, rect.y + 265)],
    ]

    idx = 0
    for lvl in levels:
        for pos in lvl:
            if idx < n:
                coords[idx] = pos
                idx += 1
            else:
                break

    # Connecting edges
    for i in range(n):
        left_c = 2 * i + 1
        right_c = 2 * i + 2
        p_pos = coords[i]
        if left_c < n:
            pygame.draw.line(surface, (200, 190, 220), p_pos, coords[left_c], 2)
        if right_c < n:
            pygame.draw.line(surface, (200, 190, 220), p_pos, coords[right_c], 2)

    # Node circles
    for i, (label, val) in enumerate(items):
        if i not in coords:
            break
        px, py = coords[i]
        is_act = (i == active_idx)
        r = 22 if is_act else 18
        bg_col = (140, 108, 200) if is_act else (232, 226, 245)
        border_col = (240, 200, 40) if is_act else (100, 72, 160)

        pygame.draw.circle(surface, bg_col, (px, py), r)
        pygame.draw.circle(surface, border_col, (px, py), r, 2 if not is_act else 3)

        if font:
            t_col = (255, 255, 255) if is_act else (58, 44, 88)
            f_use = font_bold if is_act and font_bold else font
            t_surf = f_use.render(str(label), True, t_col)
            surface.blit(t_surf, t_surf.get_rect(center=(px, py - 4 if val else py)))

            if val:
                v_surf = font.render(str(val), True, (248, 245, 255) if is_act else (130, 118, 158))
                surface.blit(v_surf, v_surf.get_rect(center=(px, py + 8)))


def draw_dp_matrix(surface: pygame.Surface,
                   rect: pygame.Rect,
                   matrix: list[list[int]],
                   active_cell: tuple[int, int] | None = None,
                   source_cells: list[tuple[int, int]] | None = None,
                   col_labels: list[str] | None = None,
                   row_labels: list[str] | None = None,
                   font: pygame.font.Font | None = None) -> None:
    """Render a 2D dynamic programming grid with heat shading and active focus."""
    if not matrix or not matrix[0]:
        return

    rows = len(matrix)
    cols = len(matrix[0])

    # Margins for headers
    margin_left = 60 if row_labels else 16
    margin_top = 28 if col_labels else 16

    cell_w = max(18, min(60, (rect.w - margin_left - 16) // cols))
    cell_h = max(18, min(36, (rect.h - margin_top - 16) // rows))

    # Determine max value for heat map
    max_val = max(max(r) for r in matrix) if matrix else 1
    max_val = max(1, max_val)

    # Column labels
    if col_labels and font:
        for c in range(cols):
            cx = rect.x + margin_left + c * cell_w + cell_w // 2
            txt = font.render(col_labels[c] if c < len(col_labels) else str(c), True, (130, 118, 158))
            surface.blit(txt, txt.get_rect(center=(cx, rect.y + 14)))

    for r in range(rows):
        ry = rect.y + margin_top + r * cell_h
        # Row label
        if row_labels and font and r < len(row_labels):
            rtxt = font.render(row_labels[r], True, (130, 118, 158))
            surface.blit(rtxt, (rect.x + 8, ry + cell_h // 2 - rtxt.get_height() // 2))

        for c in range(cols):
            rx = rect.x + margin_left + c * cell_w
            val = matrix[r][c]
            is_active = (active_cell == (r, c))
            is_source = bool(source_cells and (r, c) in source_cells)

            # Intensity
            ratio = val / max_val
            # Gradient from (240, 235, 250) to (140, 108, 200)
            cell_bg = (
                int(240 - ratio * 100),
                int(235 - ratio * 127),
                int(250 - ratio * 50)
            )

            cell_rect = pygame.Rect(rx, ry, cell_w - 2, cell_h - 2)
            if is_active:
                pygame.draw.rect(surface, (255, 235, 160), cell_rect, border_radius=3)
                pygame.draw.rect(surface, (230, 160, 40), cell_rect, width=2, border_radius=3)
            elif is_source:
                pygame.draw.rect(surface, (200, 180, 235), cell_rect, border_radius=3)
                pygame.draw.rect(surface, (100, 72, 160), cell_rect, width=2, border_radius=3)
            else:
                pygame.draw.rect(surface, cell_bg, cell_rect, border_radius=3)
                pygame.draw.rect(surface, (215, 205, 230), cell_rect, width=1, border_radius=3)

            if font:
                t_col = (100, 72, 160) if is_active or is_source else (58, 44, 88)
                v_txt = font.render(str(val), True, t_col)
                surface.blit(v_txt, v_txt.get_rect(center=cell_rect.center))


