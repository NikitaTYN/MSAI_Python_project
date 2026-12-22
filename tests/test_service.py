from random import Random

import pytest

from blackjack.errors import InvalidAction, InvalidBet, InvalidLogin, StaleAction, UnknownPlayer
from blackjack.game import Action, Phase
from blackjack.service import GameService
from blackjack.storage import MemoryRepository


@pytest.fixture
def service() -> GameService:
    return GameService(MemoryRepository(), Random(1))


def test_login_is_case_insensitive(service: GameService) -> None:
    service.new("Nik")
    assert service.status(" NIK ").player.name == "nik"


@pytest.mark.parametrize("login", ["", "ab", "no spaces", "x" * 33])
def test_bad_login(service: GameService, login: str) -> None:
    with pytest.raises(InvalidLogin):
        service.new(login)


def test_unknown_player(service: GameService) -> None:
    with pytest.raises(UnknownPlayer):
        service.status("ghost")
    with pytest.raises(UnknownPlayer):
        service.history("ghost")


def test_turns_are_recorded(service: GameService) -> None:
    service.new("nik")
    service.act("nik", Action.BET, 100)
    first, second = service.history("nik")
    assert first.text == "new game"
    assert second.text.startswith("bet 100: ")


@pytest.mark.parametrize("limit", [0, -1, 1001, 10**20])
def test_bad_history_limit(service: GameService, limit: int) -> None:
    service.new("nik")
    with pytest.raises(InvalidAction):
        service.history("nik", limit)


def test_same_seed_gives_same_game() -> None:
    games = []
    for _ in range(2):
        service = GameService(MemoryRepository(), Random(5))
        service.new("nik")
        games.append(service.act("nik", Action.BET, 100))
    assert games[0] == games[1]


def test_rejected_bet_is_not_saved(service: GameService) -> None:
    before = service.new("nik")
    with pytest.raises(InvalidBet):
        service.act("nik", Action.BET, 5000)
    assert service.status("nik") == before
    assert len(service.history("nik")) == 1


def test_amount_belongs_only_to_bet(service: GameService) -> None:
    service.new("nik")
    with pytest.raises(InvalidBet):
        service.act("nik", Action.BET)
    with pytest.raises(InvalidBet):
        service.act("nik", Action.HIT, 10)


def test_outdated_screen_is_rejected(service: GameService) -> None:
    game = service.new("nik")
    service.act("nik", Action.BET, 10, expected_version=game.version)
    with pytest.raises(StaleAction):
        service.act("nik", Action.BET, 10, expected_version=game.version)


def test_new_game_cannot_cancel_a_running_round(service: GameService) -> None:
    service.new("nik")
    game = service.act("nik", Action.BET, 10)
    assert game.phase is Phase.PLAYER_TURN  # holds for seed 1
    with pytest.raises(InvalidAction):
        service.new("nik")


def test_history_shows_cards(service: GameService) -> None:
    """Regression: history printed the Hand object's address instead of its cards."""
    service.new("nik")
    game = service.act("nik", Action.BET, 100)
    cards = " ".join(map(str, game.player.hand))
    assert f": {cards} = " in service.history("nik")[-1].text
