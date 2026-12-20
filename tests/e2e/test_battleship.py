import random

import pytest
from battleship.pages.game_page import GamePage
from battleship.board import Board, Cell, CellState, placements, split_into_ships


@pytest.mark.e2e
def test_game_search_starts(driver, settings):
    page = GamePage(driver, settings.base_url)
    page.open()
    page.choose_random_rival()

    clicks = random.randint(1, 15)

    page.place_ships_randomly(clicks)
    page.start_game()

    assert page.notification() != "init", "the game did not start after clicking 'Play'"


def test_board():
    ships = split_into_ships([Cell(0, 0), Cell(0, 1), Cell(1, 2), Cell(5, 5)])
    assert sorted(len(ship) for ship in ships) == [1, 1, 2]

    assert len(placements(1)) == 100
    assert len(placements(4)) == 2 * 10 * 7
    assert all(len(p.cells) == 4 for p in placements(4))