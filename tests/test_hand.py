import pytest

from blackjack.cards import Card
from blackjack.hand import Hand


def hand(*ranks: str) -> Hand:
    return Hand(Card(rank, "♠") for rank in ranks)


@pytest.mark.parametrize(
    ("ranks", "value"),
    [
        (("2", "3"), 5),
        (("K", "Q"), 20),
        (("A", "6"), 17),
        (("A", "6", "9"), 16),
        (("A", "A"), 12),
        (("A", "A", "9"), 21),
        (("K", "Q", "2"), 22),
    ],
)
def test_value(ranks: tuple[str, ...], value: int) -> None:
    assert hand(*ranks).value == value


def test_blackjack_needs_exactly_two_cards() -> None:
    assert hand("A", "K").is_blackjack
    assert not hand("7", "7", "7").is_blackjack


def test_hands_do_not_share_cards() -> None:
    first, second = Hand(), Hand()
    first.add(Card("A", "♠"))
    assert len(second) == 0
