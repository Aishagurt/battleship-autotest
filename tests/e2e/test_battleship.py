import pytest
from battleship.pages.game_page import GamePage
import random

from battleship.board import FLEET, CellState, diagonal_neighbors, neighbors
from battleship.simulator import SimulatedGame
from battleship.strategy import ProbabilityStrategy


@pytest.mark.e2e
def test_battleship_win() -> None:
    rng = random.Random(42)
    strategy = ProbabilityStrategy(rng)
    for _ in range(30):
        game = SimulatedGame(rng=rng)
        while not game.is_over:
            board = game.board
            cell = strategy.next_shot(board, FLEET).cell

            assert board[cell] is CellState.UNKNOWN, f"{cell} was already shot"
            assert all(board[c] is not CellState.SUNK for c in neighbors(cell)), f"{cell} touches a sunk ship"
            assert all(board[c] is not CellState.HIT for c in diagonal_neighbors(cell)), f"{cell} is diagonal to a hit"
            game.shoot(cell)