from __future__ import annotations

import random
from battleship.board import FLEET, SIZE, Board, Cell, CellState, placements
from typing import Protocol
from battleship.strategy import Shot


def random_layout(fleet, rng):
    for _ in range(100):
        taken: set[Cell] = set()
        ships = []
        for length in sorted(fleet, reverse=True):
            options = [p for p in placements(length) if p.cells.isdisjoint(taken)]
            if not options:
                break
            placement = rng.choice(options)
            ships.append(placement.cells)
            taken |= placement.area
        else:
            return ships
    raise RuntimeError(f"Could not place the fleet {fleet}")


class SimulatedGame:
    def __init__(self, fleet = FLEET, rng = None):
        self.fleet = tuple(fleet)
        self.ships = random_layout(self.fleet, rng or random.Random())
        self.shots = 0
        self._ship_at = {cell: ship for ship in self.ships for cell in ship}
        self._rows = [[CellState.UNKNOWN] * SIZE for _ in range(SIZE)]
        self._hits = set()

    @property
    def board(self):
        return Board([row[:] for row in self._rows])

    @property
    def is_over(self):
        return len(self._hits) == sum(self.fleet)

    def shoot(self, cell):
        if self._rows[cell.row][cell.col] is not CellState.UNKNOWN:
            raise ValueError(f"{cell} has already been shot")
        self.shots += 1

        ship = self._ship_at.get(cell)
        if ship is None:
            self._rows[cell.row][cell.col] = CellState.MISS
            return CellState.MISS

        self._hits.add(cell)
        if ship <= self._hits:
            for part in ship:
                self._rows[part.row][part.col] = CellState.SUNK
            return CellState.SUNK
        self._rows[cell.row][cell.col] = CellState.HIT
        return CellState.HIT

class Strategy(Protocol):
    def next_shot(self, board: Board, fleet): ...

def play(strategy, rng, fleet=FLEET):
    game = SimulatedGame(fleet, rng)
    while not game.is_over:
        shot = strategy.next_shot(game.board, fleet)
        game.shoot(shot.cell)
    return game.shots