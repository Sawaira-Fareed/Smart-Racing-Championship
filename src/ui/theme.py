"""
Neomorphic (Soft UI) design system for Smart Racing Championship.
Defines the Lilac / Purple color palette, typography helpers, and color utilities.
"""
from __future__ import annotations

import pygame

# ---------------------------------------------------------------------
# Neomorphic Color Palette — LILAC / PURPLE FAMILY
# ---------------------------------------------------------------------
BG_BASE        = (232, 226, 245)   # soft lilac background (main surface)
BG_SHADOW_DARK = (200, 190, 220)   # shadow (bottom-right of raised elements)
BG_LIGHT_HIGH  = (248, 245, 255)   # highlight (top-left of raised elements)
ACCENT         = (140, 108, 200)   # primary purple accent
ACCENT_DEEP    = (100, 72, 160)    # darker purple (pressed / active)
ACCENT_SOFT    = (180, 160, 225)   # soft purple (hover fill)
TEXT_DARK      = (58, 44, 88)      # near-black purple for text
TEXT_MUTED     = (130, 118, 158)   # muted purple-gray for secondary text
DANGER         = (200, 100, 130)   # for "Quit" button (a soft rose)
WARNING        = (225, 145, 50)    # amber/orange for warnings
SUCCESS        = (65, 175, 110)    # calm green for success / pass badges


# ---------------------------------------------------------------------
# Color Utilities
# ---------------------------------------------------------------------
def blend_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    """Linearly interpolate between color c1 and c2 by factor t in [0.0, 1.0]."""
    factor = max(0.0, min(1.0, float(t)))
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * factor)),
        int(round(c1[1] + (c2[1] - c1[1]) * factor)),
        int(round(c1[2] + (c2[2] - c1[2]) * factor)),
    )


# ---------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------
_font_cache: dict[str, pygame.font.Font] | None = None


def _load_sys_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Attempt Segoe UI, fallback to Arial, then default pygame font."""
    font_candidates = ["Segoe UI", "segoeui", "segoe ui", "Arial", "arial"]
    for name in font_candidates:
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f is not None:
                return f
        except Exception:
            pass
    return pygame.font.Font(None, size)


def get_fonts() -> dict[str, pygame.font.Font]:
    """
    Return dictionary of named fonts for the application:
      - 'title': 64px bold (TEXT_DARK)
      - 'subtitle': 44px bold (ACCENT)
      - 'button': 30px bold / semibold (TEXT_DARK / ACCENT_DEEP)
      - 'hint': 22px normal (TEXT_MUTED)
      - 'body': 20px normal (TEXT_MUTED / secondary)
    """
    global _font_cache
    if not pygame.font.get_init():
        pygame.font.init()
    if _font_cache is None:
        _font_cache = {
            "title": _load_sys_font(64, bold=True),
            "subtitle": _load_sys_font(44, bold=True),
            "button": _load_sys_font(30, bold=True),
            "hint": _load_sys_font(22, bold=False),
            "body": _load_sys_font(20, bold=False),
        }
    return _font_cache


# ---------------------------------------------------------------------
# Racer & Event Color Mappings
# ---------------------------------------------------------------------
RACER_COLORS: dict[int, tuple[int, int, int]] = {
    0: (220, 80, 180),   # Human: vibrant magenta
    1: (80, 200, 220),   # AI 1: cyan
    2: (230, 150, 70),   # AI 2: warm orange
    3: (140, 200, 100),  # AI 3: lime green
    4: (220, 100, 100),  # AI 4+: coral
}

EVENT_COLORS: dict[str, tuple[int, int, int]] = {
    "road_blockage":       DANGER,
    "shortcut_toggle":     ACCENT,
    "oil_spill":           (230, 170, 50),
    "speed_restriction":   (220, 140, 60),
    "fuel_station_toggle": (60, 180, 120),
    "nitro_booster":       (240, 200, 40),
}


def get_racer_color(racer_id: int) -> tuple[int, int, int]:
    """Return distinct color for racer, with procedural fallback for higher IDs."""
    if racer_id in RACER_COLORS:
        return RACER_COLORS[racer_id]
    import colorsys
    hue = (racer_id * 0.618033988749895) % 1.0
    r, g, b = colorsys.hsv_to_rgb(hue, 0.75, 0.85)
    return (int(r * 255), int(g * 255), int(b * 255))


