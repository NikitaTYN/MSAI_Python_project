import pytest

from blackjack.cards import Card
from blackjack.errors import InvalidAction, InvalidBet
from blackjack.game import Action, Game, Phase, Seat


def deck(*draws: str) -> list[Card]:
    """A deck that is drawn in exactly the given order."""
    return [Card(rank, "♠") for rank in reversed(draws)]


def deal(
    player: str,
    dealer: str,
    rest: str = "",
    bet: int = 100,
    chips: int = 1000,
    cautious: str = "10 9",
    aggressive: str = "10 9",
) -> Game:
    """Start a round with chosen cards. `rest` holds the cards drawn after the deal."""
    hands = [hand.split() for hand in (player, cautious, aggressive, dealer)]
    order = [hand[i] for i in range(2) for hand in hands]
    game = Game(Seat("nik", chips))
    game.bet(bet, deck(*order, *rest.split()))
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


def test_dealer_does_not_draw_when_every_hand_is_bust() -> None:
    game = deal("10 6", "10 2", cautious="10 4", aggressive="10 6", rest="K K K")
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


def test_bots_follow_their_strategies() -> None:
    game = deal("10 9", "10 8", cautious="10 5", aggressive="10 5", rest="3")
    game.stand()
    cautious, aggressive = game.bots
    assert (cautious.hand.value, aggressive.hand.value) == (15, 18)


def test_aggressive_bot_doubles_on_eleven() -> None:
    game = deal("10 9", "10 8", aggressive="5 6", rest="9")
    game.stand()
    assert (game.bots[1].bet, len(game.bots[1].hand)) == (100, 3)


def test_bot_without_chips_sits_out() -> None:
    game = Game(Seat("nik"))
    game.bots[0].chips = 5
    game.bet(10, deck("10", "10", "10", "9", "9", "8"))
    assert (game.bots[0].bet, len(game.bots[0].hand)) == (0, 0)
