import random

import pytest
from battleship.pages.game_page import GamePage


@pytest.mark.e2e
def test_game_search_starts(driver, settings):
    page = GamePage(driver, settings.base_url)
    page.open()
    page.choose_random_rival()

    clicks = random.randint(1, 15)

    page.place_ships_randomly(clicks)
    page.start_game()

    assert page.notification() != "init", "the game did not start after clicking 'Play'"


