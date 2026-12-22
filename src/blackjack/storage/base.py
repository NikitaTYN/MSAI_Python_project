"""What the application needs from storage."""

from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from blackjack.game import Game


@dataclass(frozen=True)
class Turn:
    """One line of a player's history."""

    at: datetime
    round_no: int
    text: str


class Transaction(Protocol):
    def load(self, login: str) -> Game | None: ...

    def save(self, game: Game) -> None:
        """Store the game under the player's name."""
        ...

    def add_turn(self, login: str, turn: Turn) -> None: ...

    def history(self, login: str, limit: int) -> list[Turn]:
        """The latest `limit` turns, oldest first. The limit must be positive."""
        ...

    def linked_login(self, telegram_id: int) -> str | None: ...

    def link(self, telegram_id: int, login: str) -> None: ...


class Repository(Protocol):
    def transaction(self) -> AbstractContextManager[Transaction]:
        """All reads and writes inside the block succeed or fail together."""
        ...
