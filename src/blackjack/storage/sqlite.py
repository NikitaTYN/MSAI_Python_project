"""SQLite storage."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path

from blackjack.errors import StorageError
from blackjack.game import Game
from blackjack.storage import codec
from blackjack.storage.base import Transaction, Turn

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (login TEXT PRIMARY KEY, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS turns (
    id INTEGER PRIMARY KEY,
    login TEXT NOT NULL,
    at TEXT NOT NULL,
    round_no INTEGER NOT NULL,
    text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS turns_by_login ON turns (login, id);
CREATE TABLE IF NOT EXISTS links (telegram_id INTEGER PRIMARY KEY, login TEXT NOT NULL);
"""


class _SqliteTransaction:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def load(self, login: str) -> Game | None:
        row = self._db.execute("SELECT state FROM games WHERE login = ?", (login,)).fetchone()
        return codec.loads(row[0]) if row else None

    def save(self, game: Game) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO games (login, state) VALUES (?, ?)",
            (game.player.name, codec.dumps(game)),
        )

    def add_turn(self, login: str, turn: Turn) -> None:
        self._db.execute(
            "INSERT INTO turns (login, at, round_no, text) VALUES (?, ?, ?, ?)",
            (login, turn.at.isoformat(), turn.round_no, turn.text),
        )

    def history(self, login: str, limit: int) -> list[Turn]:
        rows = self._db.execute(
            "SELECT at, round_no, text FROM turns WHERE login = ? ORDER BY id DESC LIMIT ?",
            (login, limit),
        ).fetchall()
        return [
            Turn(datetime.fromisoformat(at), round_no, text)
            for at, round_no, text in reversed(rows)
        ]

    def linked_login(self, telegram_id: int) -> str | None:
        row = self._db.execute(
            "SELECT login FROM links WHERE telegram_id = ?", (telegram_id,)
        ).fetchone()
        return str(row[0]) if row else None

    def link(self, telegram_id: int, login: str) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO links (telegram_id, login) VALUES (?, ?)", (telegram_id, login)
        )


class SqliteRepository:
    def __init__(self, path: Path) -> None:
        self._path = path
        with self._connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection, always close it and report failures as StorageError."""
        try:
            with closing(sqlite3.connect(self._path, timeout=5, isolation_level=None)) as db:
                yield db
        except sqlite3.Error as error:
            raise StorageError(f"Storage is unavailable ({self._path}): {error}") from error

    @contextmanager
    def transaction(self) -> Iterator[Transaction]:
        with self._connect() as db:
            # IMMEDIATE takes the write lock first, so two programs cannot overwrite each other.
            db.execute("BEGIN IMMEDIATE")
            try:
                yield _SqliteTransaction(db)
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("COMMIT")
