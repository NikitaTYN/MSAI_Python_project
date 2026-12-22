"""Workflows shared by every interface."""

import logging
import re
from collections.abc import Callable
from datetime import UTC, datetime
from random import Random

from blackjack.cards import shuffled_deck
from blackjack.errors import InvalidAction, InvalidBet, InvalidLogin, StaleAction, UnknownPlayer
from blackjack.game import Action, Game, Phase, Seat
from blackjack.storage import Repository, Transaction, Turn

log = logging.getLogger(__name__)

LOGIN_PATTERN = re.compile(r"[a-z0-9_]{3,32}")
MAX_HISTORY = 1000


def normalize_login(login: str) -> str:
    value = login.strip().lower()
    if not LOGIN_PATTERN.fullmatch(value):
        raise InvalidLogin("A login is 3-32 characters: latin letters, digits or _.")
    return value


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _describe(action: Action, game: Game) -> str:
    """One history line: what the player did and what came of it."""
    player = game.player
    done = f"{action} {player.bet}" if action in (Action.BET, Action.DOUBLE) else str(action)
    text = f"{done}: {player.hand} = {player.hand.value}"
    if game.phase is Phase.PLAYER_TURN:
        return f"{text}, dealer shows {game.dealer[0]}"
    return f"{text}, dealer {game.dealer.value}, {player.result}, chips {player.chips}"


class GameService:
    def __init__(
        self,
        repo: Repository,
        rng: Random,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._repo = repo
        self._rng = rng
        self._clock = clock

    def new(self, login: str, expected_version: int | None = None) -> Game:
        """Start over with fresh chips. History is kept."""
        login = normalize_login(login)
        with self._repo.transaction() as tx:
            old = tx.load(login)
            if expected_version is not None:
                self._check_version(old, expected_version)
            # Otherwise a player could cancel a losing bet by starting over.
            if old and old.phase is Phase.PLAYER_TURN:
                raise InvalidAction("Finish the current round before starting a new game.")
            game = Game(Seat(login))
            if old:
                game.round_no, game.version = old.round_no, old.version + 1
            tx.save(game)
            tx.add_turn(login, Turn(self._clock(), game.round_no, "new game"))
        log.info("new game login=%s", login)
        return game

    def status(self, login: str) -> Game:
        login = normalize_login(login)
        with self._repo.transaction() as tx:
            return self._load(tx, login)

    def act(
        self,
        login: str,
        action: Action,
        amount: int | None = None,
        expected_version: int | None = None,
    ) -> Game:
        """Apply one action. `expected_version` rejects a button from an outdated screen."""
        login = normalize_login(login)
        with self._repo.transaction() as tx:
            game = self._load(tx, login)
            if expected_version is not None:
                self._check_version(game, expected_version)
            self._apply(game, action, amount)
            game.version += 1
            tx.save(game)
            tx.add_turn(login, Turn(self._clock(), game.round_no, _describe(action, game)))
        log.info("action login=%s action=%s round=%s", login, action, game.round_no)
        return game

    def history(self, login: str, limit: int = 20) -> list[Turn]:
        login = normalize_login(login)
        if not 1 <= limit <= MAX_HISTORY:
            raise InvalidAction(f"The history limit must be from 1 to {MAX_HISTORY}.")
        with self._repo.transaction() as tx:
            self._load(tx, login)
            return tx.history(login, limit)

    def link_telegram(self, telegram_id: int, login: str) -> str:
        login = normalize_login(login)
        with self._repo.transaction() as tx:
            tx.link(telegram_id, login)
        log.info("telegram user linked login=%s", login)
        return login

    def telegram_login(self, telegram_id: int) -> str:
        with self._repo.transaction() as tx:
            login = tx.linked_login(telegram_id)
        if login is None:
            raise UnknownPlayer("Log in first: /login your_name")
        return login

    def _apply(self, game: Game, action: Action, amount: int | None) -> None:
        if action is Action.BET:
            if amount is None:
                raise InvalidBet("Give the amount to bet.")
            game.bet(amount, shuffled_deck(self._rng))
            return
        if amount is not None:
            raise InvalidBet("An amount is only used with bet.")
        moves = {Action.HIT: game.hit, Action.STAND: game.stand, Action.DOUBLE: game.double}
        moves[action]()

    @staticmethod
    def _check_version(game: Game | None, expected: int) -> None:
        if game is None or game.version != expected:
            raise StaleAction("This screen is outdated. Use the latest one.")

    @staticmethod
    def _load(tx: Transaction, login: str) -> Game:
        game = tx.load(login)
        if game is None:
            raise UnknownPlayer(f"No game for '{login}'. Start a new game first.")
        return game
