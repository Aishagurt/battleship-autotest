import pytest
from battleship.config import Settings
from battleship.driver import create_driver


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings.from_env()


@pytest.fixture
def driver(settings, request):
    driver = create_driver(settings)
    yield driver
    driver.quit()


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item):
    report = yield
    setattr(item, f"rep_{report.when}", report)
    return report