import logging
import time
from collections import namedtuple
from enum import Enum

from battleship.board import FLEET, CellState, split_into_ships
from battleship.pages.game_page import Status
from battleship.strategy import ProbabilityStrategy

log = logging.getLogger(__name__)


class Outcome(Enum):
    WIN = "win"
    DEFEAT = "defeat"
    RIVAL_LEFT = "rival left"
    RIVAL_NOT_FOUND = "rival not found"
    CONNECTION_LOST = "connection lost"
    GAME_ERROR = "game error"
    NO_PROGRESS = "no progress"


ENDINGS = {
    Status.WIN: Outcome.WIN,
    Status.LOSE: Outcome.DEFEAT,
    Status.RIVAL_LEFT: Outcome.RIVAL_LEFT,
    Status.SERVER_ERROR: Outcome.CONNECTION_LOST,
    Status.GAME_ERROR: Outcome.GAME_ERROR,
}


class GameResult(namedtuple("GameResult", ["outcome", "reason", "shots", "hits", "ships_sunk", "seconds"])):
    @property
    def won(self):
        return self.outcome is Outcome.WIN

    def __str__(self):
        minutes, seconds = divmod(round(self.seconds), 60)
        return (
            f"{self.outcome.value.capitalize()}: {self.reason}. "
            f"Shots: {self.shots}, hits: {self.hits}/{sum(FLEET)}, "
            f"ships sunk: {self.ships_sunk}/{len(FLEET)}, time: {minutes}:{seconds:02d}"
        )


class GameStopped(Exception):
    def __init__(self, outcome, reason):
        super().__init__(reason)
        self.outcome = outcome
        self.reason = reason


class GameSession:
    MAX_IGNORED_CLICKS = 3

    def __init__(self, page, settings, rng):
        self._page = page
        self._settings = settings
        self._rng = rng
        self._strategy = ProbabilityStrategy(rng)
        self._shots = 0

    def play(self):
        started = time.monotonic()
        try:
            fleet = self._prepare()
            self._wait_for_rival()
            outcome, reason = self._play_moves(fleet)
        except GameStopped as stop:
            outcome, reason = stop.outcome, stop.reason

        board = self._page.snapshot().board
        sunk = board.cells(CellState.SUNK)
        result = GameResult(
            outcome=outcome,
            reason=reason,
            shots=self._shots,
            hits=len(sunk | board.cells(CellState.HIT)),
            ships_sunk=len(split_into_ships(sunk)),
            seconds=time.monotonic() - started,
        )
        log.info("Rival's field at the end:\n%s", board)
        log.info("%s", result)
        return result

    def _prepare(self):
        self._page.open()
        self._page.choose_random_rival()

        clicks = self._rng.randint(1, 15)
        log.info("Placing ships: clicking 'Randomly' %d time(s)", clicks)
        self._page.place_ships_randomly(clicks)

        fleet = self._page.own_fleet()
        if sorted(fleet) != sorted(FLEET):
            raise RuntimeError(f"Unexpected ships on our field: {fleet}")

        self._page.start_game()
        return fleet

    def _wait_for_rival(self):
        timeout = self._settings.connect_timeout
        connected = self._page.wait_for(lambda s: s.status is not Status.CONNECTING, timeout)
        if connected is None:
            raise GameStopped(Outcome.CONNECTION_LOST, f"could not connect to the game server in {timeout:.0f} s")
        self._stop_if_over(connected)

        log.info("Waiting for a rival...")
        timeout = self._settings.rival_timeout
        started = self._page.wait_for(lambda s: s.status.game_started, timeout)
        if started is None:
            raise GameStopped(Outcome.RIVAL_NOT_FOUND, f"nobody joined the game in {timeout:.0f} s")
        self._stop_if_over(started)
        log.info("Game started: %s", started.message)

    def _play_moves(self, fleet):
        ignored_clicks = 0
        while True:
            snapshot = self._page.wait_for(lambda s: s.our_turn, self._settings.move_timeout)
            if snapshot is None:
                last = self._page.snapshot()
                raise GameStopped(
                    Outcome.NO_PROGRESS,
                    f"nothing happened for {self._settings.move_timeout:.0f} s "
                    f"(last message: '{last.message}'), the rival is idle or the connection is lost",
                )
            if snapshot.status.is_final:
                return self._ending(snapshot)

            shot = self._strategy.next_shot(snapshot.board, fleet)
            self._page.shoot(shot.cell)
            answer = self._wait_for_answer(shot.cell)

            if answer is None:
                if self._page.snapshot().shot_in_flight:
                    raise GameStopped(
                        Outcome.CONNECTION_LOST,
                        f"the server did not answer the shot at {shot.cell} in {self._settings.shot_timeout:.0f} s",
                    )
                ignored_clicks += 1
                if ignored_clicks == self.MAX_IGNORED_CLICKS:
                    raise GameStopped(Outcome.GAME_ERROR, f"the page ignored {ignored_clicks} clicks on {shot.cell}")
                log.warning("Click on %s was not registered, trying again", shot.cell)
                continue

            ignored_clicks = 0
            self._shots += 1
            result = answer.board[shot.cell].name.lower()
            log.info("Shot %d at %s (%s, chance %.0f%%): %s", self._shots, shot.cell, shot.mode, shot.chance * 100, result)

    def _wait_for_answer(self, cell):
        return self._page.wait_for(lambda s: s.board[cell] is not CellState.UNKNOWN, self._settings.shot_timeout)

    def _stop_if_over(self, snapshot):
        if snapshot.status.is_final:
            raise GameStopped(*self._ending(snapshot))

    @staticmethod
    def _ending(snapshot):
        return ENDINGS[snapshot.status], f"site message: '{snapshot.message}'"
