import pytest

from blackjack.cards import Card
from blackjack.errors import InvalidAction, InvalidBet
from blackjack.game import Action, Game, Phase, Seat


def deck(*draws: str) -> list[Card]:
    """A deck that is drawn in exactly the given order."""
    return [Card(rank, "♠") for rank in reversed(draws)]


def deal(player: str, dealer: str, rest: str = "", bet: int = 100, chips: int = 1000) -> Game:
    first, second = player.split()
    up, hole = dealer.split()
    game = Game(Seat("nik", chips))
    game.bet(bet, deck(first, up, second, hole, *rest.split()))
    return game


@pytest.mark.parametrize(
    ("player", "dealer", "result", "chips"),
    [
        ("10 10", "10 8", "win", 1100),
        ("10 7", "10 8", "lose", 900),
        ("10 8", "10 8", "push", 1000),
    ],
)
def test_stand_payouts(player: str, dealer: str, result: str, chips: int) -> None:
    game = deal(player, dealer)
    game.stand()
    assert (game.player.result, game.player.chips) == (result, chips)
    assert game.phase is Phase.BETTING


@pytest.mark.parametrize(
    ("player", "dealer", "chips"),
    [("A K", "10 8", 1150), ("10 9", "A K", 900), ("A K", "A Q", 1000)],
)
def test_blackjack_ends_the_round_at_once(player: str, dealer: str, chips: int) -> None:
    game = deal(player, dealer)
    assert game.player.chips == chips
    assert game.phase is Phase.BETTING


def test_bust_loses_and_the_dealer_does_not_draw() -> None:
    game = deal("10 6", "10 2", rest="K")
    game.hit()
    assert (game.player.chips, len(game.dealer)) == (900, 2)


def test_dealer_draws_to_seventeen() -> None:
    game = deal("10 9", "10 2", rest="3 2")
    game.stand()
    assert game.dealer.value == 17


def test_dealer_stands_on_soft_seventeen() -> None:
    game = deal("10 9", "A 6")
    game.stand()
    assert len(game.dealer) == 2


def test_double_takes_one_card_and_doubles_the_bet() -> None:
    game = deal("5 6", "10 8", rest="K")
    game.double()
    assert (game.player.bet, len(game.player.hand), game.player.chips) == (200, 3, 1200)


def test_double_is_not_allowed_after_a_hit() -> None:
    game = deal("2 3", "10 8", rest="4")
    game.hit()
    with pytest.raises(InvalidAction):
        game.double()


def test_double_needs_enough_chips() -> None:
    assert Action.DOUBLE not in deal("5 6", "10 8", bet=600).allowed_actions()


@pytest.mark.parametrize("amount", [-50, 0, 9, 1001])
def test_bad_bet_changes_nothing(amount: int) -> None:
    game = Game(Seat("nik"))
    with pytest.raises(InvalidBet):
        game.bet(amount, deck())
    assert (game.player.chips, game.phase) == (1000, Phase.BETTING)


def test_cannot_act_before_betting() -> None:
    with pytest.raises(InvalidAction):
        Game(Seat("nik")).hit()


def test_cannot_bet_during_a_round() -> None:
    with pytest.raises(InvalidAction):
        deal("10 2", "10 8").bet(10, deck())


def test_losing_all_chips_ends_the_game() -> None:
    game = deal("10 7", "10 8", chips=100)
    game.stand()
    assert game.phase is Phase.GAME_OVER
    with pytest.raises(InvalidAction, match="over"):
        game.bet(10, deck())
