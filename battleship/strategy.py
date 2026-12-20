from __future__ import annotations

import logging
import random
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from battleship.board import (
    Board,
    Cell,
    CellState,
    placements,
    split_into_ships,
)
from battleship.field import Field


@dataclass(frozen=True)
class Shot:
    cell: Cell
    mode: str  # "hunt", "target" или "fallback"
    chance: float


def ships_afloat(board: Board, fleet: Sequence[int]) -> list[int]:
    afloat = list(fleet)
    for ship in split_into_ships(board.cells(CellState.SUNK)):
        afloat.remove(len(ship))
    return afloat


class ProbabilityStrategy:
    def __init__(self, rng):
        self._rng = rng or random.Random()

    def next_shot(self, board, fleet):
        field = Field(board)
        afloat = ships_afloat(board, fleet)

        if field.wounded:
            target = max(field.wounded, key=len)
            shot = self._finish(field, afloat, target)
            if shot:
                return shot

        shot = self._hunt(field, afloat)
        if shot:
            return shot

        options = sorted(field.unknown - field.blocked) or sorted(field.unknown)
        if not options:
            raise ValueError("No cells left to shoot at")
        return Shot(self._rng.choice(options), "fallback", 0.0)

    def _hunt(self, field, afloat):
        chances = defaultdict(float)
        for length, count in Counter(afloat).items():
            fitting = [p for p in placements(length) if field.is_free(p)]
            for placement in fitting:
                for cell in placement.cells:
                    chances[cell] += count / len(fitting)
        return self._pick(chances, "hunt")

    def _pick(self, chances, mode):
        if not chances:
            return None
        best = max(chances.values())
        candidates = sorted(cell for cell, value in chances.items() if value >= best - 1e-9)
        cell = self._rng.choice(candidates)
        return Shot(cell, mode, min(chances[cell], 1.0))

    def _finish(self, field, afloat, target):
        votes: Counter[Cell] = Counter()
        total = 0
        for length, count in Counter(afloat).items():
            for placement in placements(length):
                if field.goes_through(placement, target):
                    total += count
                    for cell in placement.cells - field.hits:
                        votes[cell] += count
        return self._pick({cell: votes[cell] / total for cell in votes}, "target")
