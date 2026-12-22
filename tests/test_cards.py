from random import Random

import pytest

from blackjack.cards import Card, shuffled_deck


def test_deck_has_52_different_cards() -> None:
    assert len(set(shuffled_deck(Random(1)))) == 52


def test_same_seed_gives_same_order() -> None:
    assert shuffled_deck(Random(7)) == shuffled_deck(Random(7))


def test_unknown_card_is_rejected() -> None:
    with pytest.raises(ValueError):
        Card("1", "♠")
