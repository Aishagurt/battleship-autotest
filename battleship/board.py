from collections import namedtuple
from enum import Eёёnum, Enum
from functools import cache

SIZE = 10
COLUMNS = "ABCDEFGHIJ"
FLEET = (4, 3, 3, 2, 2, 2, 1, 1, 1, 1)

SIDES = [(-1, 0), (1, 0), (0, -1), (0, 1)]
DIAGONALS = [(-1, -1), (-1, 1), (1, -1), (1, 1)]

Placement = namedtuple("Placement", ["cells", "area"])


class Cell(namedtuple("Cell", ["row", "col"])):
    def __str__(self):
        return f"{COLUMNS[self.col]}{self.row + 1}"


class CellState(Enum):
    UNKNOWN = "."
    MISS = "o"
    HIT = "x"
    SUNK = "#"


def on_board(cell):
    return 0 <= cell.row < SIZE and 0 <= cell.col < SIZE


def shifted(cell, steps):
    cells = [Cell(cell.row + dr, cell.col + dc) for dr, dc in steps]
    return [c for c in cells if on_board(c)]


def neighbors(cell, diagonal=True):
    return shifted(cell, SIDES + DIAGONALS if diagonal else SIDES)


def diagonal_neighbors(cell):
    return shifted(cell, DIAGONALS)


def with_frame(cells):
    area = set(cells)
    for cell in cells:
        area.update(neighbors(cell))
    return frozenset(area)


@cache
def placements(length):
    directions = [(0, 1)] if length == 1 else [(0, 1), (1, 0)]
    result = []
    for row in range(SIZE):
        for col in range(SIZE):
            for dr, dc in directions:
                cells = frozenset(Cell(row + dr * i, col + dc * i) for i in range(length))
                if all(on_board(cell) for cell in cells):
                    result.append(Placement(cells, with_frame(cells)))
    return tuple(result)


def split_into_ships(cells):
    left = set(cells)
    ships = []
    while left:
        ship = set()
        queue = [left.pop()]
        while queue:
            cell = queue.pop()
            ship.add(cell)
            for near in neighbors(cell, diagonal=False):
                if near in left:
                    left.remove(near)
                    queue.append(near)
        ships.append(ship)
    return ships


class Board:
    def __init__(self, rows):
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

    def __getitem__(self, cell):
        return self._rows[cell.row][cell.col]

    def cells(self, state):
        result = set()
        for r, row in enumerate(self._rows):
            for c, value in enumerate(row):
                if value is state:
                    result.add(Cell(r, c))
        return result

    def __str__(self):
        lines = ["   " + " ".join(COLUMNS)]
        for number, row in enumerate(self._rows, start=1):
            lines.append(f"{number:>2} " + " ".join(state.value for state in row))
        return "\n".join(lines)