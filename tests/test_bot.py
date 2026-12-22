"""Handler tests: real updates go through aiogram, only the Telegram API is replaced."""

import asyncio
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from pathlib import Path
from random import Random
from typing import Any

import pytest
from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.methods import AnswerCallbackQuery, SendMessage, TelegramMethod
from aiogram.types import CallbackQuery, Chat, Message, Update, User

from blackjack.bot.handlers import build_router
from blackjack.cli import main
from blackjack.service import GameService
from blackjack.storage import SqliteRepository

USER = User(id=1, is_bot=False, first_name="Test")
CHAT = Chat(id=1, type="private")


class FakeTelegram(BaseSession):
    """Records what the bot would send instead of calling Telegram."""

    def __init__(self) -> None:
        super().__init__()
        self.sent: list[TelegramMethod[Any]] = []

    async def make_request(
        self, bot: Bot, method: TelegramMethod[Any], timeout: int | None = None
    ) -> Any:
        self.sent.append(method)
        return True

    async def stream_content(self, *args: Any, **kwargs: Any) -> AsyncGenerator[bytes, None]:
        yield b""

    async def close(self) -> None:
        pass


class Client:
    def __init__(self, db: Path) -> None:
        self.api = FakeTelegram()
        self.bot = Bot("123456:TEST", session=self.api)
        self.dispatcher = Dispatcher()
        self.dispatcher.include_router(build_router(GameService(SqliteRepository(db), Random(1))))

    def _feed(self, update: Update) -> list[TelegramMethod[Any]]:
        self.api.sent.clear()
        asyncio.run(self.dispatcher.feed_update(self.bot, update))
        return list(self.api.sent)

    def _message(self, text: str) -> Message:
        return Message(message_id=1, date=datetime.now(UTC), chat=CHAT, from_user=USER, text=text)

    def send(self, text: str) -> SendMessage:
        (reply,) = self._feed(Update(update_id=1, message=self._message(text)))
        assert isinstance(reply, SendMessage)
        return reply

    def press(self, data: str) -> list[TelegramMethod[Any]]:
        query = CallbackQuery(
            id="1", from_user=USER, chat_instance="1", data=data, message=self._message("x")
        )
        return self._feed(Update(update_id=2, callback_query=query))


def button(message: SendMessage, index: int = 0) -> str:
    markup: Any = message.reply_markup
    return str(markup.inline_keyboard[0][index].callback_data)


@pytest.fixture
def db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "shared.db"
    monkeypatch.setenv("BLACKJACK_DB", str(path))
    monkeypatch.setenv("BLACKJACK_LOG_FILE", str(tmp_path / "test.log"))
    return path


@pytest.fixture
def client(db: Path) -> Client:
    return Client(db)


def test_play_a_round_with_buttons(client: Client) -> None:
    client.send("/login nik")
    table = client.send("/new")
    assert "Place a bet" in table.text
    _, dealt = client.press(button(table))
    assert isinstance(dealt, SendMessage)
    assert "Your turn" in dealt.text  # holds for seed 1
    _, finished = client.press(button(dealt, 1))  # Stand
    assert isinstance(finished, SendMessage)
    assert "Place a bet" in finished.text
    assert "stand:" in client.send("/history").text


def test_old_button_is_rejected(client: Client) -> None:
    client.send("/login nik")
    old = button(client.send("/new"))
    client.press(old)
    (alert,) = client.press(old)
    assert isinstance(alert, AnswerCallbackQuery)
    assert "outdated" in str(alert.text)


@pytest.mark.parametrize("data", ["junk", "fly:0:0", "bet:x:0"])
def test_forged_button_is_rejected(client: Client, data: str) -> None:
    client.send("/login nik")
    client.send("/new")
    (alert,) = client.press(data)
    assert isinstance(alert, AnswerCallbackQuery)
    assert alert.text == "Unknown button."


@pytest.mark.parametrize(
    ("command", "reply"),
    [("/status", "Log in first"), ("/login !", "A login is")],
)
def test_errors_without_login(client: Client, command: str, reply: str) -> None:
    assert reply in client.send(command).text


@pytest.mark.parametrize(
    ("command", "reply"),
    [
        ("/bet lots", "positive whole number"),
        ("/bet 5000", "Not enough chips"),
        ("/hit", "cannot hit now"),
        ("/history 0", "from 1 to 1000"),
    ],
)
def test_invalid_commands(client: Client, command: str, reply: str) -> None:
    client.send("/login nik")
    client.send("/new")
    assert reply in client.send(command).text


def test_cli_and_bot_share_the_game(client: Client, capsys: pytest.CaptureFixture[str]) -> None:
    main(["game", "new", "--login", "nik"])
    main(["game", "act", "--login", "nik", "bet", "70"])
    client.send("/login NIK")
    assert "bet 70" in client.send("/history").text
    client.send("/login other")
    client.send("/new")
    assert main(["game", "status", "--login", "other"]) == 0
    assert "other: chips 1000" in capsys.readouterr().out
