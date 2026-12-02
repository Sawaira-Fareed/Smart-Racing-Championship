"""
Championship scoring and the single total comparator (Section 4.6).

Points table lives in constants.py (POINTS_TABLE).

The comparator (championship_comparator) is the ONE total order used by
every sort method and by top-k. If you change it, all three sorts and
top-k change together — that's the point.

Order (Section 4.6):
    1. higher total_points
    When points tie:
    2. higher race wins
    3. lower sum_of_finish_positions
    4. lower best_fastest_lap
    5. lower racer_id

Lower lap time is better -> "lower best_fastest_lap" in ascending order.
"""
from __future__ import annotations

from functools import cmp_to_key

from src.core.racer import ChampionshipEntry, RaceResult
from src.utils import constants as C


# ---------------------------------------------------------------------
# Comparator
# ---------------------------------------------------------------------
def championship_comparator(a: ChampionshipEntry,
                            b: ChampionshipEntry) -> int:
    """Returns negative if a ranks ahead of b, positive if behind, 0 if identical."""
    # 1. more total points
    if a.total_points != b.total_points:
        return -1 if a.total_points > b.total_points else 1

    # 2. more wins (first tie-breaker when points tie)
    if a.wins != b.wins:
        return -1 if a.wins > b.wins else 1

    # 3. lower sum of finishing positions
    if a.sum_of_finish_positions != b.sum_of_finish_positions:
        return -1 if a.sum_of_finish_positions < b.sum_of_finish_positions else 1

    # 4. lower best fastest-lap
    if a.best_fastest_lap != b.best_fastest_lap:
        return -1 if a.best_fastest_lap < b.best_fastest_lap else 1

    # 5. lower racer id
    if a.racer_id != b.racer_id:
        return -1 if a.racer_id < b.racer_id else 1

    return 0


# ---------------------------------------------------------------------
# Points
# ---------------------------------------------------------------------
def points_for_position(position: int) -> int:
    return C.POINTS_TABLE.get(position, 0)


def apply_race_results(entries: dict[int, ChampionshipEntry],
                       results: dict[int, RaceResult]) -> None:
    """Merge one race's results into the championship table."""
    for racer_id, result in results.items():
        entry = entries.get(racer_id)
        if entry is None:
            entry = ChampionshipEntry(racer_id=racer_id)
            entries[racer_id] = entry
        if result.points_awarded == 0 and result.finish_position > 0:
            result.points_awarded = points_for_position(result.finish_position)
        entry.apply_result(result)


def standings_sorted(entries: list[ChampionshipEntry]) -> list[ChampionshipEntry]:
    """Reference implementation using Python's sorted + comparator.
    All three sort methods must return this same order."""
    return sorted(entries, key=cmp_to_key(championship_comparator))