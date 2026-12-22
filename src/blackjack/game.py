"""Rules of a blackjack round: betting, the player's turn, the dealer and payouts."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum

from blackjack.bots import BOTS
from blackjack.cards import Card
from blackjack.errors import InvalidAction, InvalidBet
from blackjack.hand import Hand

START_CHIPS = 1000
MIN_BET = 10
DEALER_STANDS_ON = 17


class Phase(StrEnum):
    BETTING = "betting"
    PLAYER_TURN = "player_turn"
    GAME_OVER = "game_over"


class Action(StrEnum):
    BET = "bet"
    HIT = "hit"
    STAND = "stand"
    DOUBLE = "double"


@dataclass
class Seat:
    name: str
    chips: int = START_CHIPS
    bet: int = 0
    hand: Hand = field(default_factory=Hand)
    result: str = ""

    def place(self, amount: int) -> None:
        """Move chips to the table. Chips can never become negative."""
        if not 0 < amount <= self.chips:
            raise InvalidBet(f"Not enough chips: you have {self.chips}.")
        self.chips -= amount
        self.bet += amount


@dataclass
class Game:
    """The state changes only through bet(), hit(), stand() and double()."""

    player: Seat
    bots: list[Seat] = field(default_factory=lambda: [Seat(bot.name) for bot in BOTS])
    dealer: Hand = field(default_factory=Hand)
    deck: list[Card] = field(default_factory=list)
    phase: Phase = Phase.BETTING
    round_no: int = 0
    version: int = 0

    def allowed_actions(self) -> tuple[Action, ...]:
        if self.phase is Phase.BETTING:
            return (Action.BET,)
        if self.phase is Phase.GAME_OVER:
            return ()
        if len(self.player.hand) == 2 and self.player.chips >= self.player.bet:
            return (Action.HIT, Action.STAND, Action.DOUBLE)
        return (Action.HIT, Action.STAND)

    def bet(self, amount: int, deck: list[Card]) -> None:
        """Take the bets and deal two cards to everybody from the given shuffled deck."""
        self._require(Action.BET)
        if amount < MIN_BET:
            raise InvalidBet(f"The minimum bet is {MIN_BET}.")
        for seat in self._seats():
            seat.bet, seat.hand, seat.result = 0, Hand(), ""
        self.player.place(amount)
        for seat, bot in zip(self.bots, BOTS, strict=True):
            if seat.chips >= MIN_BET:
                seat.place(min(bot.bet, seat.chips))
        self.deck = deck
        self.dealer = Hand()
        self.round_no += 1
        self.phase = Phase.PLAYER_TURN
        for _ in range(2):
            for seat in self._seats():
                if seat.bet:
                    seat.hand.add(self._draw())
            self.dealer.add(self._draw())
        # A blackjack on either side leaves the player nothing to decide.
        if self.player.hand.is_blackjack or self.dealer.is_blackjack:
            self._finish_round()

    def hit(self) -> None:
        self._require(Action.HIT)
        self.player.hand.add(self._draw())
        if self.player.hand.value >= 21:
            self._finish_round()

    def stand(self) -> None:
        self._require(Action.STAND)
        self._finish_round()

    def double(self) -> None:
        """Double the bet, take exactly one card and end the turn."""
        self._require(Action.DOUBLE)
        self.player.place(self.player.bet)
        self.player.hand.add(self._draw())
        self._finish_round()

    def _require(self, action: Action) -> None:
        if action in self.allowed_actions():
            return
        if self.phase is Phase.GAME_OVER:
            raise InvalidAction("The game is over. Start a new game.")
        allowed = ", ".join(self.allowed_actions())
        raise InvalidAction(f"You cannot {action} now. Allowed: {allowed}.")

    def _seats(self) -> Iterator[Seat]:
        """The player first, then the bots. Includes seats that sit out."""
        yield self.player
        yield from self.bots

    def _draw(self) -> Card:
        return self.deck.pop()

    def _play_bots(self) -> None:
        for seat, bot in zip(self.bots, BOTS, strict=True):
            if not seat.bet or seat.hand.is_blackjack:
                continue
            if bot.wants_double(seat.hand) and seat.chips >= seat.bet:
                seat.place(seat.bet)
                seat.hand.add(self._draw())
                continue
            while bot.wants_card(seat.hand):
                seat.hand.add(self._draw())

    def _finish_round(self) -> None:
        playing = [seat for seat in self._seats() if seat.bet]
        if not self.dealer.is_blackjack:
            self._play_bots()
            # The dealer draws only if some result still depends on the dealer's total.
            if any(not s.hand.is_bust and not s.hand.is_blackjack for s in playing):
                while self.dealer.value < DEALER_STANDS_ON:
                    self.dealer.add(self._draw())
        for seat in playing:
            self._settle(seat)
        self.phase = Phase.GAME_OVER if self.player.chips < MIN_BET else Phase.BETTING

    def _settle(self, seat: Seat) -> None:
        """Pay the seat. Its bet was already taken from the chips."""
        hand, dealer, bet = seat.hand, self.dealer, seat.bet
        if hand.is_blackjack and not dealer.is_blackjack:
            seat.result, paid = "blackjack", bet + bet * 3 // 2
        elif hand.is_bust or (dealer.is_blackjack and not hand.is_blackjack):
            seat.result, paid = "lose", 0
        elif dealer.is_bust or hand.value > dealer.value:
            seat.result, paid = "win", bet * 2
        elif hand.value == dealer.value:
            seat.result, paid = "push", bet
        else:
            seat.result, paid = "lose", 0
        seat.chips += paid
