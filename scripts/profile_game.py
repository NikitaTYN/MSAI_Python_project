"""Profile many rounds played through the service on SQLite.

Usage: uv run python scripts/profile_game.py [rounds]
"""

import cProfile
import pstats
import sys
import tempfile
import time
from pathlib import Path
from random import Random

from blackjack.game import Action, Phase
from blackjack.service import GameService
from blackjack.storage import SqliteRepository


def simulate(service: GameService, rounds: int) -> None:
    service.new("profile")
    for _ in range(rounds):
        game = service.act("profile", Action.BET, 10)
        while game.phase is Phase.PLAYER_TURN:
            action = Action.HIT if game.player.hand.value < 17 else Action.STAND
            game = service.act("profile", action)
        if game.phase is Phase.GAME_OVER:
            service.new("profile")
    service.history("profile")


def main() -> None:
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    with tempfile.TemporaryDirectory() as directory:
        service = GameService(SqliteRepository(Path(directory) / "profile.db"), Random(1))
        profiler = cProfile.Profile()
        started = time.perf_counter()
        profiler.runcall(simulate, service, rounds)
        print(f"{rounds} rounds in {time.perf_counter() - started:.2f} s")
        pstats.Stats(profiler).sort_stats("tottime").print_stats(8)


if __name__ == "__main__":
    main()
