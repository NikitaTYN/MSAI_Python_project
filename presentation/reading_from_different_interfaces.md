# Reading from different interfaces

Use two terminals, both in the project folder, with Telegram open next to them.

## Before you start

Run the bot in terminal 1 and leave it running:

```bash
uv run --env-file .env blackjack-bot
```

## CLI demo (terminal 2)

1. **Create data.** Start a game and bet. Don't finish the round yet.

   ```bash
   uv run blackjack game new --login show
   uv run blackjack game act --login show bet 50
   ```

2. **Show an error.** Betting again during a round is refused:

   ```bash
   uv run blackjack game act --login show bet 50
   ```

## Telegram demo

3. **Read it in the other interface.** Send `/login show`, then `/status`. Point out that the cards match the terminal.
4. **Survive a restart.** In terminal 1, press `Ctrl+C`, start the bot again with the same command, and send `/status`. The same cards are there.
5. **Finish the round** with the **Stand** button.
6. **Show the other direction.** In terminal 2:

   ```bash
   uv run blackjack game history --login show
   ```

   The move you made in Telegram appears in the terminal.

## Run the checks (terminal 2)

```bash
uv run ruff check . && uv run mypy && uv run pytest
```

You should see "All checks passed!", "Success" and "80 passed".

## Tips

- If your bet ends the round at once (someone has blackjack), just bet again.
- `new` is refused if the `show` round is still unfinished from a rehearsal. Finish it with `stand`, or use another login.
- Rehearse the whole sequence once.
