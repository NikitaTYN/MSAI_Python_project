"""Conversion between a Game and JSON."""

import json
from typing import Any

from blackjack.cards import Card
from blackjack.game import Game, Phase, Seat
from blackjack.hand import Hand


def _cards(cards: Hand | list[Card]) -> list[str]:
    return [str(card) for card in cards]


def _dump_seat(seat: Seat) -> dict[str, Any]:
    return {
        "name": seat.name,
        "chips": seat.chips,
        "bet": seat.bet,
        "hand": _cards(seat.hand),
        "result": seat.result,
    }


def _load_seat(data: dict[str, Any]) -> Seat:
    hand = Hand(map(Card.parse, data["hand"]))
    return Seat(data["name"], data["chips"], data["bet"], hand, data["result"])


def dumps(game: Game) -> str:
    return json.dumps(
        {
            "player": _dump_seat(game.player),
            "bots": [_dump_seat(bot) for bot in game.bots],
            "dealer": _cards(game.dealer),
            "deck": _cards(game.deck),
            "phase": game.phase,
            "round_no": game.round_no,
            "version": game.version,
        }
    )


def loads(text: str) -> Game:
    data = json.loads(text)
    return Game(
        player=_load_seat(data["player"]),
        bots=[_load_seat(bot) for bot in data["bots"]],
        dealer=Hand(map(Card.parse, data["dealer"])),
        deck=[Card.parse(card) for card in data["deck"]],
        phase=Phase(data["phase"]),
        round_no=data["round_no"],
        version=data["version"],
    )
