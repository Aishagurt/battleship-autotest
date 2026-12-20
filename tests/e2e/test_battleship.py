import random

import pytest
from battleship.pages.game_page import GamePage
from battleship.board import CellState
from battleship.simulator import SimulatedGame


@pytest.mark.e2e
def test_game_search_starts(driver, settings):
    page = GamePage(driver, settings.base_url)
    page.open()
    page.choose_random_rival()

    clicks = random.randint(1, 15)

    page.place_ships_randomly(clicks)
    page.start_game()

    assert page.notification() != "init", "the game did not start after clicking 'Play'"


def test_ship_is_sunk_when_all_its_cells_are_hit() -> None:
    game = SimulatedGame(rng=random.Random(1))
    ship = max(game.ships, key=len)
    *first, last = sorted(ship)

    for cell in first:
        assert game.shoot(cell) is CellState.HIT
    assert game.shoot(last) is CellState.SUNK
    assert game.board.cells(CellState.SUNK) == set(ship)


def test_game_is_over_after_all_ships_are_sunk() -> None:
    game = SimulatedGame(rng=random.Random(2))
    for ship in game.ships:
        for cell in ship:
            game.shoot(cell)

    assert game.is_over
    assert game.shots == 20