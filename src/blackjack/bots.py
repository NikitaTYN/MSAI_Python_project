"""Computer players. Any object that matches the Strategy protocol can take a seat."""

from typing import Protocol

from blackjack.hand import Hand


class Strategy(Protocol):
    name: str
    bet: int

    def wants_double(self, hand: Hand) -> bool: ...

    def wants_card(self, hand: Hand) -> bool: ...


class Cautious:
    """Bets little, never doubles, stands on 15 or more."""

    name = "Cautious bot"
    bet = 10

    def wants_double(self, hand: Hand) -> bool:
        return False

    def wants_card(self, hand: Hand) -> bool:
        return hand.value < 15


class Aggressive:
    """Bets big, doubles on 10 or 11, hits until 18."""

    name = "Aggressive bot"
    bet = 50

    def wants_double(self, hand: Hand) -> bool:
        return hand.value in (10, 11)

    def wants_card(self, hand: Hand) -> bool:
        return hand.value < 18


BOTS: tuple[Strategy, ...] = (Cautious(), Aggressive())
