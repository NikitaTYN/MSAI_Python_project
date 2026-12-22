"""A hand of cards and its blackjack value."""

from collections.abc import Iterable, Iterator

from blackjack.cards import Card

FACE_RANKS = {"J", "Q", "K"}


class Hand:
    """A mutable collection of cards. Every hand owns its own list."""

    def __init__(self, cards: Iterable[Card] = ()) -> None:
        self._cards = list(cards)

    def add(self, card: Card) -> None:
        self._cards.append(card)

    def __len__(self) -> int:
        return len(self._cards)

    def __iter__(self) -> Iterator[Card]:
        return iter(self._cards)

    def __getitem__(self, index: int) -> Card:
        return self._cards[index]

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Hand):
            return NotImplemented
        return self._cards == other._cards

    def __str__(self) -> str:
        return " ".join(map(str, self))

    @property
    def value(self) -> int:
        """Best total: one ace counts as 11 unless that would bust the hand. O(n)."""
        total = 0
        has_ace = False
        for card in self:
            if card.rank == "A":
                has_ace = True
                total += 1
            elif card.rank in FACE_RANKS:
                total += 10
            else:
                total += int(card.rank)
        return total + 10 if has_ace and total <= 11 else total

    @property
    def is_bust(self) -> bool:
        return self.value > 21

    @property
    def is_blackjack(self) -> bool:
        """21 with the first two cards."""
        return len(self) == 2 and self.value == 21
