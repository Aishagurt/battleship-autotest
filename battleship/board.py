from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from functools import cache
from typing import NamedTuple

SIZE = 10
COLUMNS = "ABCDEFGHIJ"
FLEET = (4, 3, 3, 2, 2, 2, 1, 1, 1, 1)


class Cell(NamedTuple):
    row: int
    col: int

    def __str__(self) -> str:
        return f"{COLUMNS[self.col]}{self.row + 1}"


class CellState(Enum):
    UNKNOWN = "."
    MISS = "o"
    HIT = "x"
    SUNK = "#"


def on_board(cell: Cell):
    return 0 <= cell.row < SIZE and 0 <= cell.col < SIZE


def neighbors(cell: Cell, diagonal: bool = True):
    steps = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if diagonal:
        steps += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    around = (Cell(cell.row + dr, cell.col + dc) for dr, dc in steps)
    return [c for c in around if on_board(c)]


def diagonal_neighbors(cell: Cell):
    around = (Cell(cell.row + dr, cell.col + dc) for dr in (-1, 1) for dc in (-1, 1))
    return [c for c in around if on_board(c)]


@dataclass(frozen=True)
class Placement:
    cells: FrozenSet[Cell]
    area: FrozenSet[Cell]  # все клетки вокруг корабля


@cache
def placements(length):
    ships = set()
    for row in range(SIZE):
        for col in range(SIZE):
            for d_row, d_col in ((0, 1), (1, 0)):
                ship = frozenset(Cell(row + d_row * i, col + d_col * i) for i in range(length))
                if all(on_board(cell) for cell in ship):
                    ships.add(ship)
    return tuple(Placement(ship, ship.union(*(neighbors(cell) for cell in ship))) for ship in sorted(ships, key=sorted))


def split_into_ships(cells):
    left = set(cells)
    ships = []
    while left:
        ship = {left.pop()}
        queue = list(ship)
        while queue:
            for near in neighbors(queue.pop(), diagonal=False):
                if near in left:
                    left.remove(near)
                    ship.add(near)
                    queue.append(near)
        ships.append(ship)
    return ships


class Board:
    def __init__(self, rows: list[list[CellState]]) -> None:
        if len(rows) != SIZE or any(len(row) != SIZE for row in rows):
            raise ValueError(f"Board must be {SIZE}x{SIZE}")
        self._rows = rows

    @classmethod
    def empty(cls):
        return cls([[CellState.UNKNOWN] * SIZE for _ in range(SIZE)])

    @classmethod
    def from_text(cls, text):
        rows = [line.split() for line in text.strip().splitlines()]
        return cls([[CellState(symbol) for symbol in row] for row in rows])

    def __getitem__(self, cell: Cell) -> CellState:
        return self._rows[cell.row][cell.col]

    def cells(self, state: CellState):
        return {Cell(r, c) for r, row in enumerate(self._rows) for c, value in enumerate(row) if value is state}

    def __str__(self) -> str:
        lines = ["   " + " ".join(COLUMNS)]
        for number, row in enumerate(self._rows, start=1):
            lines.append(f"{number:>2} " + " ".join(state.value for state in row))
        return "\n".join(lines)