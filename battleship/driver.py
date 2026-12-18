from selenium import webdriver
from selenium.webdriver.remote.webdriver import WebDriver

from battleship.config import Settings

WIDTH, HEIGHT = 1400, 1000


def create_driver(settings: Settings) -> WebDriver:
    if settings.browser == "chrome":
        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_argument(f"--window-size={WIDTH},{HEIGHT}")
        for arg in settings.browser_args:
            chrome_options.add_argument(arg)
        chrome_options.page_load_strategy = "eager"
        return webdriver.Chrome(options=chrome_options)

    raise ValueError(f"Unsupported browser: {settings.browser}")
