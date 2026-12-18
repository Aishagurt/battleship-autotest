from contextlib import suppress

from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

TIMEOUT = 30
Locator = tuple[str, str]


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
    NOTIFICATION: Locator = (By.CSS_SELECTOR, ".notification:not(.none)")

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

    def start_game(self):
        self._click(self.PLAY)

    def notification(self):
        classes = self.driver.find_element(*self.NOTIFICATION).get_attribute("class") or ""
        name = next((c for c in classes.split() if c.startswith("notification__")), "")
        return name.removeprefix("notification__")

    def _wait_until_loaded(self):
        self._wait.until(
            lambda driver: len(driver.find_elements(*self.RIVAL_CELLS)) == 100,
            f"game fields did not appear in {TIMEOUT:.0f} s",
        )
        self._wait.until(EC.element_to_be_clickable(self.PLAY), "'Play' button is not clickable")

    def _click(self, locator: Locator):
        element = self._wait.until(EC.element_to_be_clickable(locator), f"{locator[1]} is not clickable")
        element.click()

