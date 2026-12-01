"""
Racer, RaceResult, ChampionshipEntry records.

These match Section 3.2 of the project spec.
Keep this file dependency-free so every module can import it.
"""
from dataclasses import dataclass, field


# ---------------------------------------------------------------
# Strategy identifiers (AI opponents use deterministic strategies)
# ---------------------------------------------------------------
STRATEGY_HUMAN              = "human"
STRATEGY_FIXED_MAIN         = "fixed_main"
STRATEGY_SHORTCUT_PREFER    = "shortcut_prefer"
STRATEGY_SHORTEST_DISTANCE  = "shortest_distance"


@dataclass
class Racer:
    id: int
    name: str
    is_human: bool
    strategy_type: str
    current_vertex: int

    # state carried during a race
    fuel: float = 100.0
    nitro_charges: int = 0
    lap: int = 0
    next_checkpoint: int = 0            # index into the mandatory checkpoint list
    total_time: float = 0.0
    finished: bool = False
    dnf: bool = False

    # transient UI / engine fields (safe to ignore in algorithms)
    position_x: float = 0.0
    position_y: float = 0.0
    edge_progress: float = 0.0          # 0.0 = at from_vertex, 1.0 = at to_vertex
    current_edge_id: int = -1
    nitro_active_until: float = 0.0     # elapsed_time when nitro expires
    nitro_remaining_time: float = 0.0   # seconds of nitro boost remaining
    prefer_shortcut: bool = False       # human shortcut route preference
    station_pause_remaining: float = 0.0  # 2.0s human decision window at station

    def reset_for_race(self, start_vertex: int, full_fuel: float) -> None:
        self.current_vertex = start_vertex
        self.fuel = full_fuel
        self.nitro_charges = 0
        self.lap = 0
        self.next_checkpoint = 0
        self.total_time = 0.0
        self.finished = False
        self.dnf = False
        self.position_x = 0.0
        self.position_y = 0.0
        self.edge_progress = 0.0
        self.current_edge_id = -1
        self.nitro_active_until = 0.0
        self.nitro_remaining_time = 0.0
        self.prefer_shortcut = False
        self.station_pause_remaining = 0.0


@dataclass
class RaceResult:
    race_id: int
    racer_id: int
    finish_position: int              # 1-based
    finish_time: float                # seconds
    fastest_lap: float                # seconds (lower is better)
    bonus_points: int = 0
    points_awarded: int = 0


@dataclass
class ChampionshipEntry:
    """One row of the championship standings.

    The comparator in scoring.py uses these four fields for tie-breaking:
      (1) more wins
      (2) lower sum_of_finish_positions
      (3) lower best_fastest_lap
      (4) lower racer_id
    """
    racer_id: int
    total_points: int = 0
    wins: int = 0
    sum_of_finish_positions: int = 0
    best_fastest_lap: float = float("inf")

    def apply_result(self, result: RaceResult) -> None:
        self.total_points += result.points_awarded
        self.sum_of_finish_positions += result.finish_position
        if result.finish_position == 1:
            self.wins += 1
        if result.fastest_lap < self.best_fastest_lap:
            self.best_fastest_lap = result.fastest_lap