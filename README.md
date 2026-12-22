# Blackjack: user guide

Play blackjack against the dealer, with two computer players at your table. You can play in the
terminal or in Telegram. Your game is saved, so you can stop at any time and continue later, in
either place.

## 1. Install

Install [uv](https://docs.astral.sh/uv/), open a terminal in the project folder and run:

```bash
uv sync
```

## 2. Choose a login

Your login is your name in the game: 3-32 latin letters, digits or `_`. Capital letters don't
matter. The examples below use `nik`.

## 3. Play in the terminal

Start a game. You get 1000 chips.

```bash
uv run blackjack game new --login nik
```

Place a bet of at least 10. The cards are dealt.

```bash
uv run blackjack game act --login nik bet 50
```

Then choose what to do, using one of these:

```bash
uv run blackjack game act --login nik hit      # take a card
uv run blackjack game act --login nik stand    # keep your cards and finish
uv run blackjack game act --login nik double   # double the bet, take one last card
```

When the round ends, place the next bet. You can also look at the table or your past moves:

```bash
uv run blackjack game status --login nik
uv run blackjack game history --login nik --limit 10
```

To see a ready example, run `uv run blackjack demo`, then check the history of the login `demo`.

## 4. Play in Telegram

Set up the bot once:

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
2. Run `cp .env.example .env`.
3. Paste the token into `.env` after `TELEGRAM_BOT_TOKEN=`. Never put it in `.env.example`.

Every time you want to play:

1. Start the bot and keep the terminal open:

   ```bash
   uv run --env-file .env blackjack-bot
   ```

2. Open your bot in Telegram and press **Start**.
3. Send `/login nik`.
4. Send `/new` to start a new game, or `/status` to continue your saved one.
5. Play with the buttons under the messages.

| Command | What it does |
|---|---|
| `/bet 50` | place a bet |
| `/hit`, `/stand`, `/double` | make a move |
| `/status` | show the table |
| `/history 10` | show your last 10 moves |
| `/help` | show the list of commands |

Press `Ctrl+C` in the terminal to stop the bot.

## 5. Rules

- You start with 1000 chips and place a bet of at least 10 before the cards are dealt.
- A win pays 1:1, blackjack pays 3:2 (rounded down), and a tie returns your bet.
- **Hit** takes a card, **stand** ends your turn, and **double** (first two cards only) doubles the
  bet for exactly one more card.
- The dealer stands on 17. The game ends when you have fewer than 10 chips.
- The cautious bot bets 10 and stands on 15. The aggressive bot bets 50, doubles on 10 or 11 and
  stands on 18.
- Card values: 2-10 as printed, J, Q and K are 10, an ace is 11, or 1 if 11 would take you over 21.
- Go over 21 and you lose the bet.

## 6. If something goes wrong

| You see | What to do |
|---|---|
| The bot doesn't answer | check that `blackjack-bot` is running in the terminal |
| `Set TELEGRAM_BOT_TOKEN` or `Token is invalid` | check the token in `.env` and start with `--env-file .env` |
| `No game for 'nik'` | start one with `game new` or `/new` |
| `Finish the current round` | use hit, stand or double before starting a new game |
| `This screen is outdated` | use the buttons under the latest message |

## 7. Settings

| Variable | Default | Meaning |
|---|---|---|
| `BLACKJACK_DB` | `blackjack.db` | SQLite file shared by both interfaces |
| `BLACKJACK_LOG_FILE` | `blackjack.log` | log file |
| `BLACKJACK_LOG_LEVEL` | `INFO` | logging level |
| `TELEGRAM_BOT_TOKEN` | empty | only needed for the bot |

Paths are relative to the folder you start from. To use `.env` in the terminal game too, add
`--env-file .env` after `uv run`. `uv run blackjack --help` lists all commands. The exit code is
`0` on success, `1` when the game or storage rejects a request and `2` for wrong arguments.

# About the project

Information for developers and course reviewers.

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
I use inheritance only for exceptions and enums, because the bots and storages share an interface, not code.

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
