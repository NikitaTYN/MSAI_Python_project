# Blackjack

Classic blackjack with two computer players at the table. You can play it in the terminal or in a
Telegram bot, and both use the same saved games.

## Setup

You need [uv](https://docs.astral.sh/uv/) and Python 3.12 or newer.

```bash
uv sync
cp .env.example .env      # for the bot, put your @BotFather token into TELEGRAM_BOT_TOKEN
uv run blackjack demo     # creates the player "demo" with two played rounds
```

| Variable | Default | Meaning |
|---|---|---|
| `BLACKJACK_DB` | `blackjack.db` | SQLite file shared by both interfaces |
| `BLACKJACK_LOG_FILE` | `blackjack.log` | log file |
| `BLACKJACK_LOG_LEVEL` | `INFO` | logging level |
| `TELEGRAM_BOT_TOKEN` | empty | only needed for the bot |

Paths are relative to the folder you start from, so run both interfaces from the project root.
To load `.env`, add `--env-file .env` after `uv run`.

## Rules

- You start with 1000 chips and place a bet of at least 10 before the cards are dealt.
- A win pays 1:1, blackjack pays 3:2 (rounded down), and a tie returns your bet.
- **Hit** takes a card, **stand** ends your turn, and **double** (first two cards only) doubles the
  bet for exactly one more card.
- The dealer stands on 17. The game ends when you have fewer than 10 chips.
- The cautious bot bets 10 and stands on 15. The aggressive bot bets 50, doubles on 10 or 11 and
  stands on 18.

## Command line

```bash
uv run blackjack game new --login nik
uv run blackjack game act --login nik bet 50
uv run blackjack game act --login nik hit
uv run blackjack game act --login nik stand
uv run blackjack game status --login nik
uv run blackjack game history --login nik --limit 10
uv run blackjack --help
```

The exit code is `0` on success, `1` when the game or storage rejects a request and `2` for wrong
arguments.

## Telegram bot

```bash
uv run --env-file .env blackjack-bot
```

In a private chat send `/login nik`, then `/new`, and play with the buttons. `/status`, `/bet 50`,
`/hit`, `/stand`, `/double` and `/history 10` also work. Using the same login as in the terminal
continues the same game.

## Checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

GitHub Actions runs them on every push and pull request. The tests need no network.

## Project structure

```
src/blackjack/
  cards.py hand.py game.py bots.py   the rules, with no input or output
  service.py                         actions shared by both interfaces
  storage/                           in-memory and SQLite storage
  cli.py  bot/  views.py             the two interfaces and their text
  config.py errors.py
tests/
scripts/profile_game.py
```

## Course topic map

`Card` is a frozen dataclass, a `Game` changes only through its actions so chips never go negative,
and each `Hand` keeps its own copy of the card list, so two hands never share one by reference.
`Strategy` and `Repository` are protocols, which lets me swap bots and storage (memory in tests,
SQLite in the app) without inheritance. The deck is a list with O(1) drawing, counting a hand is
O(n), history is read through an index, and I use `Hand.__iter__`, a generator for the seats and a
context manager for transactions where they keep the code short. A game is loaded, changed and saved
inside one transaction, so the terminal and the bot always see the same state. The project is a `uv`
package checked with strict mypy, ruff and pytest, with seeded randomness, a fake Telegram API in
tests and logs written to a file.

## A bug I found and fixed

After playing the demo, the history showed `<blackjack.hand.Hand object at 0x...>` instead of the
cards, because `Hand` had no `__str__`. The tests only checked how each history line started, so
they missed it. I added `__str__` and the regression test `test_history_shows_cards`.

## Limitations

- A login has no password, so anyone can play under any name.
- There is no split, insurance or surrender.
- The bot works only in private chats and only while it is running on your computer.
- Database calls block the bot briefly, which is fine for a few players but not for many.

## Third-party components

[aiogram](https://docs.aiogram.dev/) for Telegram, and pytest, ruff and mypy for development.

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
