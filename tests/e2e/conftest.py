import logging
import random
from datetime import datetime

import pytest

from battleship.config import Settings
from battleship.driver import create_driver


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings.from_env()


log = logging.getLogger(__name__)


@pytest.fixture
def rng(settings):
    seed = settings.seed if settings.seed is not None else random.randrange(1_000_000)
    log.info("Random seed: %d", seed)
    return random.Random(seed)


@pytest.fixture
def driver(settings, request):
    driver = create_driver(settings)
    yield driver
    report = getattr(request.node, "rep_call", None)
    if report is not None and report.failed:
        save_screenshot(driver, settings.artifacts_dir, request.node.name)
    driver.quit()


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item):
    report = yield
    setattr(item, f"rep_{report.when}", report)
    return report


def save_screenshot(driver, folder, name):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}-{datetime.now():%Y%m%d-%H%M%S}.png"
    driver.save_screenshot(str(path))
    log.info("Screenshot saved to %s", path)
