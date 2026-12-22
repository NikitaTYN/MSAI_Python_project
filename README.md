# Blackjack

Blackjack with two bot players, playable from a CLI and a Telegram bot.

## Development

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

## Profiling

```bash
uv run python scripts/profile_game.py 1000
```

Measured on an Intel i5-10310U, Python 3.12, SQLite on an NVMe ext4 disk: 1000 rounds (about
2400 saved actions) took **18.6 s**, roughly 19 ms per round or 8 ms per action. 13.1 s of the
18.0 s profiled were spent in `sqlite3.Connection.execute`. The same run with
`PRAGMA synchronous=OFF` took 2.9 s, so most of the time is waiting for the disk on commit.

Conclusion: not optimised. A few milliseconds per action is unnoticeable to a player, and turning
synchronisation off would risk losing data.
