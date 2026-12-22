from datetime import UTC, datetime
from pathlib import Path
from random import Random

import pytest

from blackjack.cards import shuffled_deck
from blackjack.errors import StorageError
from blackjack.game import Game, Seat
from blackjack.storage import MemoryRepository, Repository, SqliteRepository, Turn

NOW = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture(params=["memory", "sqlite"])
def repo(request: pytest.FixtureRequest, tmp_path: Path) -> Repository:
    if request.param == "memory":
        return MemoryRepository()
    return SqliteRepository(tmp_path / "test.db")


def test_game_is_restored_exactly(repo: Repository) -> None:
    game = Game(Seat("nik"))
    game.bet(100, shuffled_deck(Random(3)))
    with repo.transaction() as tx:
        tx.save(game)
    with repo.transaction() as tx:
        assert tx.load("nik") == game


def test_unknown_player_has_no_game(repo: Repository) -> None:
    with repo.transaction() as tx:
        assert tx.load("ghost") is None


def test_history_returns_latest_turns_oldest_first(repo: Repository) -> None:
    with repo.transaction() as tx:
        for number in range(5):
            tx.add_turn("nik", Turn(NOW, 1, str(number)))
        assert [turn.text for turn in tx.history("nik", 2)] == ["3", "4"]


def test_failed_transaction_saves_nothing(repo: Repository) -> None:
    with pytest.raises(RuntimeError), repo.transaction() as tx:
        tx.save(Game(Seat("nik")))
        raise RuntimeError
    with repo.transaction() as tx:
        assert tx.load("nik") is None


def test_unusable_database_is_a_clear_error(tmp_path: Path) -> None:
    with pytest.raises(StorageError):
        SqliteRepository(tmp_path)
