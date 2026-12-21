from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _seconds(name, default):
    value = os.getenv(name)
    return float(value) if value else default


@dataclass(frozen=True)
class Settings:
    base_url: str = "https://battleship-game.org/ru"
    browser: str = "chrome"
    browser_args: tuple[str, ...] = ()
    headless: bool = False
    ui_timeout: float = 15
    connect_timeout: float = 30  # подключение к серверу
    rival_timeout: float = 300  # ожидание соперника
    move_timeout: float = 180  # ожидание хода соперника
    shot_timeout: float = 15  # ожидание ответа на наш выстрел
    seed: int | None = None
    artifacts_dir: Path = Path("artifacts")

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            base_url=os.getenv("BASE_URL", cls.base_url),
            browser=os.getenv("BROWSER", cls.browser).lower(),
            browser_args=tuple(os.getenv("BROWSER_ARGS", "").split()),
            ui_timeout=_seconds("BS_UI_TIMEOUT", cls.ui_timeout),
            connect_timeout=_seconds("BS_CONNECT_TIMEOUT", cls.connect_timeout),
            rival_timeout=_seconds("BS_RIVAL_TIMEOUT", cls.rival_timeout),
            move_timeout=_seconds("BS_MOVE_TIMEOUT", cls.move_timeout),
            shot_timeout=_seconds("BS_SHOT_TIMEOUT", cls.shot_timeout),
            artifacts_dir=Path(os.getenv("BS_ARTIFACTS_DIR", str(cls.artifacts_dir))),
        )
