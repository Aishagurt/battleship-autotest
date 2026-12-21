import pytest

from battleship.game import GameSession
from battleship.pages.game_page import GamePage


@pytest.mark.e2e
def test_battleship_win(driver, settings, rng):
    page = GamePage(driver, settings.base_url)

    result = GameSession(page, settings, rng).play()

    if not result.won:
        pytest.fail(f"Game is not won. {result}", pytrace=False)
