"""Playing cards and a shuffled 52-card deck."""

from dataclasses import dataclass
from random import Random

RANKS = ("2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A")
SUITS = ("♠", "♥", "♦", "♣")


@dataclass(frozen=True)
class Card:
    """Immutable value object: cards with the same rank and suit are equal."""

    rank: str
    suit: str

    def __post_init__(self) -> None:
        if self.rank not in RANKS or self.suit not in SUITS:
            raise ValueError(f"unknown card: {self.rank}{self.suit}")

    def __str__(self) -> str:
        return f"{self.rank}{self.suit}"

    @classmethod
    def parse(cls, text: str) -> "Card":
        """The reverse of str()."""
        return cls(text[:-1], text[-1])


def shuffled_deck(rng: Random) -> list[Card]:
    """Return a new deck. The random source is passed in, so a seed repeats the order."""
    deck = [Card(rank, suit) for suit in SUITS for rank in RANKS]
    rng.shuffle(deck)
    return deck
