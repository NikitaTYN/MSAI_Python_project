"""Text shown by the interfaces. No rules live here."""

from blackjack.game import MIN_BET, Game, Phase, Seat
from blackjack.storage import Turn


def _seat_line(seat: Seat) -> str:
    if not seat.hand:
        return f"{seat.name}: chips {seat.chips}"
    result = f", {seat.result}" if seat.result else ""
    return (
        f"{seat.name}: {' '.join(map(str, seat.hand))} = {seat.hand.value} "
        f"(bet {seat.bet}, chips {seat.chips}{result})"
    )


def render(game: Game) -> str:
    lines = [f"Round {game.round_no}"]
    if game.dealer:
        # The dealer's second card stays hidden until the player has finished.
        if game.phase is Phase.PLAYER_TURN:
            dealer = f"{game.dealer[0]} ??"
        else:
            dealer = f"{' '.join(map(str, game.dealer))} = {game.dealer.value}"
        lines.append(f"Dealer: {dealer}")
    lines += [_seat_line(seat) for seat in (game.player, *game.bots)]
    if game.phase is Phase.GAME_OVER:
        lines.append("Game over: not enough chips. Start a new game.")
    elif game.phase is Phase.BETTING:
        lines.append(f"Place a bet ({MIN_BET}-{game.player.chips}).")
    else:
        lines.append("Your turn: " + ", ".join(game.allowed_actions()))
    return "\n".join(lines)


def render_history(turns: list[Turn]) -> str:
    return "\n".join(
        f"{turn.at:%Y-%m-%d %H:%M} UTC, round {turn.round_no}: {turn.text}" for turn in turns
    )
