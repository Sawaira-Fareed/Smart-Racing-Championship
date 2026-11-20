"""
Global constants for Smart Racing Championship.
Freeze all game rule values here BEFORE running experiments.
Document any change in the technical report.
"""

# ---------------------------------------------------------------
# Screen
# ---------------------------------------------------------------
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 800
FPS = 60

# ---------------------------------------------------------------
# Colors (RGB tuples)
# ---------------------------------------------------------------
WHITE       = (255, 255, 255)
BLACK       = (0, 0, 0)
GRAY        = (150, 150, 150)
LIGHT_GRAY  = (220, 220, 220)
DARK_GRAY   = (80, 80, 80)
RED         = (220, 50, 50)
GREEN       = (50, 200, 50)
BLUE        = (50, 100, 220)
YELLOW      = (240, 200, 40)
ORANGE      = (240, 140, 40)
PURPLE      = (160, 60, 200)
CYAN        = (60, 200, 220)
ROAD_COLOR  = (60, 60, 60)
GRASS_COLOR = (40, 110, 50)

# Racer colors (index -> color)
RACER_COLORS = [
    BLUE,    # human
    RED,     # AI 1
    ORANGE,  # AI 2
    PURPLE,  # AI 3
]

# ---------------------------------------------------------------
# Game rules — freeze these before testing
# ---------------------------------------------------------------
MAX_FUEL                 = 100.0
MAX_NITRO                = 3
FUEL_STATION_MAX_PURCHASE = 40.0
FUEL_STATION_STOP_TIME   = 2.0   # seconds fixed stop time per positive purchase
NITRO_SPEED_MULTIPLIER   = 1.5
NITRO_FUEL_PENALTY       = 2.0
NITRO_DURATION           = 4.0   # seconds

def fuel_difficulty_multiplier(difficulty: int) -> float:
    """Multiplier = 1.0 + 0.1 * (difficulty - 1). Difficulty 1..5."""
    return 1.0 + 0.1 * (difficulty - 1)

# ---------------------------------------------------------------
# Championship scoring
# ---------------------------------------------------------------
POINTS_TABLE = {
    1: 25, 2: 18, 3: 15, 4: 12, 5: 10,
    6: 8,  7: 6,  8: 4,  9: 2, 10: 1,
}

# ---------------------------------------------------------------
# Route cost normalization reference values
# (Documented in report; must match route_cost.py)
# ---------------------------------------------------------------
REF_DISTANCE = 200.0
REF_TIME     = 5.0
REF_FUEL     = 15.0

# Preset weights — all non-negative, sum to 1.0
COST_PRESETS = {
    "balanced": {"w_d": 0.2, "w_t": 0.2, "w_f": 0.2, "w_r": 0.2, "w_o": 0.2},
    "speed":    {"w_d": 0.1, "w_t": 0.6, "w_f": 0.1, "w_r": 0.1, "w_o": 0.1},
    "economy":  {"w_d": 0.1, "w_t": 0.1, "w_f": 0.6, "w_r": 0.1, "w_o": 0.1},
    "safety":   {"w_d": 0.1, "w_t": 0.1, "w_f": 0.1, "w_r": 0.4, "w_o": 0.3},
}

# ---------------------------------------------------------------
# Race structure
# ---------------------------------------------------------------
DEFAULT_LAPS = 2
RACE_TIME_LIMIT = 600.0  # seconds; set to None to disable

# ---------------------------------------------------------------
# AI thresholds
# ---------------------------------------------------------------
AI_REFUEL_THRESHOLD = 0.25  # refuel when fuel < 25% of MAX_FUEL

# ---------------------------------------------------------------
# Paths
# ---------------------------------------------------------------
TRACKS_DIR = "assets/tracks"