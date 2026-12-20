from collections import namedtuple
from contextlib import suppress
from enum import Enum

from bs4 import BeautifulSoup
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from battleship.board import Board, Cell, CellState, split_into_ships

TIMEOUT = 30
Locator = tuple[str, str]


class Status(Enum):
    PLACING_SHIPS = "init"
    CONNECTING = "connect-to-server"
    WAITING_FOR_RIVAL = "waiting-for-rival"
    STARTED_OUR_MOVE = "game-started-move-on"
    STARTED_RIVAL_MOVE = "game-started-move-off"
    OUR_MOVE = "move-on"
    RIVAL_MOVE = "move-off"
    RIVAL_LEFT = "rival-leave"
    WIN = "game-over-win"
    LOSE = "game-over-lose"
    SERVER_ERROR = "server-error"
    GAME_ERROR = "game-error"
    UNKNOWN = "unknown"

    @classmethod
    def _missing_(cls, value):
        return cls.UNKNOWN

    @property
    def is_final(self):
        return self in (Status.WIN, Status.LOSE, Status.RIVAL_LEFT, Status.SERVER_ERROR, Status.GAME_ERROR)

    @property
    def game_started(self):
        return self in (Status.STARTED_OUR_MOVE, Status.STARTED_RIVAL_MOVE, Status.OUR_MOVE, Status.RIVAL_MOVE)

    @property
    def our_move(self):
        return self in (Status.STARTED_OUR_MOVE, Status.OUR_MOVE)


def cell_state(classes):
    if "battlefield-cell__done" in classes:
        return CellState.SUNK
    if "battlefield-cell__hit" in classes:
        return CellState.HIT
    if "battlefield-cell__miss" in classes:
        return CellState.MISS
    return CellState.UNKNOWN


class Snapshot(namedtuple("Snapshot", ["board", "status", "message", "rival_field_locked", "shot_in_flight"])):
    @property
    def our_turn(self):
        return self.status.our_move and not self.rival_field_locked and not self.shot_in_flight


class GamePage:
    RANDOM_RIVAL: Locator = (
        By.CSS_SELECTOR,
        ".battlefield-start-choose_rival-variant-link:not(.battlefield-start-choose_rival-variant-link__connect)",
    )
    RANDOM_RIVAL_SELECTED: Locator = (
        By.CSS_SELECTOR,
        ".battlefield-start-choose_rival-variant__active "
        ".battlefield-start-choose_rival-variant-link"
        ":not(.battlefield-start-choose_rival-variant-link__connect)",
    )
    RANDOMLY: Locator = (By.CSS_SELECTOR, ".placeships-variant__randomly .placeships-variant-link")
    PLAY: Locator = (By.CSS_SELECTOR, ".battlefield-start-button")
    RIVAL_CELLS: Locator = (By.CSS_SELECTOR, ".battlefield__rival .battlefield-cell")
    RIVAL_CELL = ".battlefield__rival .battlefield-cell-content[data-y='{row}'][data-x='{col}']"

    def __init__(self, driver: WebDriver, url):
        self.driver = driver
        self._url = url
        self._wait = WebDriverWait(driver, TIMEOUT)

    def open(self):
        self.driver.get(self._url)
        self._wait_until_loaded()

    def choose_random_rival(self):
        old_page = self.driver.find_element(By.TAG_NAME, "html")
        self._click(self.RANDOM_RIVAL)
        with suppress(TimeoutException):
            WebDriverWait(self.driver, TIMEOUT).until(EC.staleness_of(old_page))
        self._wait_until_loaded()
        self._wait.until(
            EC.presence_of_element_located(self.RANDOM_RIVAL_SELECTED),
            "random rival is not selected",
        )

    def place_ships_randomly(self, clicks):
        for _ in range(clicks):
            self._click(self.RANDOMLY)

    def own_fleet(self):
        page = self._page()
        cells = [
            Cell(int(cell["data-y"]), int(cell["data-x"]))
            for cell in page.select(".battlefield__self .battlefield-cell__busy .battlefield-cell-content")
        ]
        return sorted((len(ship) for ship in split_into_ships(cells)), reverse=True)

    def start_game(self):
        self._click(self.PLAY)
        self._wait.until(
            lambda _: self.snapshot().status is not Status.PLACING_SHIPS,
            "nothing happened after clicking 'Play'",
        )

    def shoot(self, cell):
        self._click((By.CSS_SELECTOR, self.RIVAL_CELL.format(row=cell.row, col=cell.col)))

    def snapshot(self):
        page = self._page()

        field = page.select_one(".battlefield__rival")
        rows = []
        for row in field.select(".battlefield-row"):
            rows.append([cell_state(cell["class"]) for cell in row.select(".battlefield-cell")])

        note = page.select_one(".notification:not(.none)")
        status = ""
        message = ""
        if note:
            status = next((c for c in note["class"] if c.startswith("notification__")), "")
            message = note.get_text(" ", strip=True)

        return Snapshot(
            board=Board(rows),
            status=Status(status.removeprefix("notification__")),
            message=message,
            rival_field_locked="battlefield__wait" in field["class"],
            shot_in_flight="battlefield__processed" in field["class"],
        )

    def wait_for(self, condition, timeout):
        def check(_):
            snapshot = self.snapshot()
            return snapshot if snapshot.status.is_final or condition(snapshot) else False

        try:
            return WebDriverWait(self.driver, timeout, poll_frequency=0.3).until(check)
        except TimeoutException:
            return None

    def _page(self):
        return BeautifulSoup(self.driver.page_source, "html.parser")

    def _wait_until_loaded(self):
        self._wait.until(
            lambda driver: len(driver.find_elements(*self.RIVAL_CELLS)) == 100,
            f"game fields did not appear in {TIMEOUT:.0f} s",
        )
        self._wait.until(EC.element_to_be_clickable(self.PLAY), "'Play' button is not clickable")

    def _click(self, locator: Locator):
        element = self._wait.until(EC.element_to_be_clickable(locator), f"{locator[1]} is not clickable")
        element.click()
