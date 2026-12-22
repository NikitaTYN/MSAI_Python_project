"""Command line interface: blackjack game new|status|act|history."""

import argparse
import logging
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from random import Random

from blackjack.config import Config, setup_logging
from blackjack.errors import BlackjackError
from blackjack.game import Action
from blackjack.service import GameService
from blackjack.storage import SqliteRepository
from blackjack.views import render, render_history

log = logging.getLogger(__name__)

DEMO_LOGIN = "demo"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="blackjack", description="Blackjack with two bots.")
    parser.add_argument("--db", type=Path, help="database file (default: $BLACKJACK_DB)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="create the demonstration player 'demo'")
    game = commands.add_parser("game", help="play the game")
    game_commands = game.add_subparsers(dest="game_command", required=True)

    def add(name: str, text: str) -> argparse.ArgumentParser:
        sub = game_commands.add_parser(name, help=text, description=text)
        sub.add_argument("--login", required=True, help="player name")
        return sub

    add("new", "start a new game with fresh chips")
    add("status", "show the table")
    act = add("act", "bet, hit, stand or double")
    act.add_argument("action", type=Action, choices=list(Action), metavar="{bet,hit,stand,double}")
    act.add_argument("amount", type=int, nargs="?", help="chips, only for bet")
    history = add("history", "show recent turns")
    history.add_argument("--limit", type=int, default=20)
    return parser


def load_demo(service: GameService) -> str:
    """Play two rounds for the demonstration player."""
    service.new(DEMO_LOGIN)
    for _ in range(2):
        game = service.act(DEMO_LOGIN, Action.BET, 50)
        if Action.STAND in game.allowed_actions():
            game = service.act(DEMO_LOGIN, Action.STAND)
    return render(game)


def run(args: argparse.Namespace, config: Config) -> str:
    repo = SqliteRepository(config.db_path)
    if args.command == "demo":
        # A fixed seed gives the same cards on every machine.
        return load_demo(GameService(repo, Random(21)))
    service = GameService(repo, Random())
    if args.game_command == "new":
        return render(service.new(args.login))
    if args.game_command == "status":
        return render(service.status(args.login))
    if args.game_command == "act":
        return render(service.act(args.login, args.action, args.amount))
    return render_history(service.history(args.login, args.limit))


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = Config.from_env()
        if args.db:
            config = replace(config, db_path=args.db)
        setup_logging(config)
        print(run(args, config))
    except BlackjackError as error:
        log.warning("command failed: %s", error)
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0
