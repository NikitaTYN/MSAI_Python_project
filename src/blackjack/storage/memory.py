"""In-memory storage for tests."""

from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy

from blackjack.game import Game
from blackjack.storage.base import Transaction, Turn


class MemoryRepository:
    """Keeps copies, so changing a loaded game does not change the stored one."""

    def __init__(self) -> None:
        self._games: dict[str, Game] = {}
        self._turns: dict[str, list[Turn]] = {}
        self._links: dict[int, str] = {}

    @contextmanager
    def transaction(self) -> Iterator[Transaction]:
        snapshot = deepcopy((self._games, self._turns, self._links))
        try:
            yield self
        except BaseException:
            self._games, self._turns, self._links = snapshot
            raise

    def load(self, login: str) -> Game | None:
        return deepcopy(self._games.get(login))

    def save(self, game: Game) -> None:
        self._games[game.player.name] = deepcopy(game)

    def add_turn(self, login: str, turn: Turn) -> None:
        self._turns.setdefault(login, []).append(turn)

    def history(self, login: str, limit: int) -> list[Turn]:
        return self._turns.get(login, [])[-limit:]

    def linked_login(self, telegram_id: int) -> str | None:
        return self._links.get(telegram_id)

    def link(self, telegram_id: int, login: str) -> None:
        self._links[telegram_id] = login
