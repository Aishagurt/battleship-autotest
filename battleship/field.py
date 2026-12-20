from battleship.board import (
    Board,
    CellState,
    Placement,
    diagonal_neighbors,
    neighbors,
    split_into_ships,
)

class Field:
    def __init__(self, board: Board) -> None:
        self.unknown = board.cells(CellState.UNKNOWN)
        self.hits = board.cells(CellState.HIT)
        sunk = board.cells(CellState.SUNK)

        self.blocked = board.cells(CellState.MISS) | sunk
        for cell in sunk:
            self.blocked.update(neighbors(cell))
        for cell in self.hits:
            self.blocked.update(diagonal_neighbors(cell))

        self.wounded = [ship for ship in split_into_ships(self.hits)]

    def is_free(self, placement: Placement) -> bool:
        if placement.cells & self.blocked or placement.area & self.hits:
            return False
        return True