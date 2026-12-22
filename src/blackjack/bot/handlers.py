"""Telegram commands and buttons. They only call the service and format replies."""

import logging
from collections.abc import Callable

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from blackjack.errors import BlackjackError, InvalidAction
from blackjack.game import MIN_BET, Action, Game, Phase
from blackjack.service import GameService
from blackjack.views import render, render_history

log = logging.getLogger(__name__)

BET_BUTTONS = (10, 50, 100)
MESSAGE_LIMIT = 4000

HELP = """Blackjack with two bots.
/login name - choose your player (the same login as in the CLI)
/new - start a new game
/status - show the table
/bet amount, /hit, /stand, /double - play
/history [count] - recent turns"""


def keyboard(game: Game) -> InlineKeyboardMarkup:
    """Buttons for the allowed actions. Each one remembers the version it was made for."""

    def button(text: str, data: str) -> InlineKeyboardButton:
        return InlineKeyboardButton(text=text, callback_data=f"{data}:{game.version}")

    if game.phase is Phase.GAME_OVER:
        row = [button("New game", "new:0")]
    elif game.phase is Phase.BETTING:
        amounts = [a for a in BET_BUTTONS if a <= game.player.chips]
        row = [button(f"Bet {a}", f"bet:{a}") for a in amounts]
        if game.player.chips >= MIN_BET:
            row.append(button("All in", f"bet:{game.player.chips}"))
    else:
        row = [button(a.capitalize(), f"{a}:0") for a in game.allowed_actions()]
    return InlineKeyboardMarkup(inline_keyboard=[row])


def _number(text: str) -> int:
    if not (text.isdecimal() and len(text) <= 9):
        raise InvalidAction("Give a positive whole number, for example /bet 50.")
    return int(text)


def build_router(service: GameService) -> Router:
    router = Router()
    # In a group another person could press the buttons, so only private chats are served.
    router.message.filter(F.chat.type == "private")

    async def show(message: Message, operation: Callable[[], Game]) -> None:
        try:
            game = operation()
        except BlackjackError as error:
            log.info("request rejected: %s", error)
            await message.answer(str(error))
            return
        await message.answer(render(game), reply_markup=keyboard(game))

    def login_of(message: Message) -> str:
        assert message.from_user is not None
        return service.telegram_login(message.from_user.id)

    @router.message(Command("start", "help"))
    async def on_help(message: Message) -> None:
        await message.answer(HELP)

    @router.message(Command("login"))
    async def on_login(message: Message, command: CommandObject) -> None:
        assert message.from_user is not None
        try:
            login = service.link_telegram(message.from_user.id, command.args or "")
        except BlackjackError as error:
            await message.answer(str(error))
            return
        await message.answer(f"You are '{login}'. Use /status to continue or /new to start.")

    @router.message(Command("new"))
    async def on_new(message: Message) -> None:
        await show(message, lambda: service.new(login_of(message)))

    @router.message(Command("status"))
    async def on_status(message: Message) -> None:
        await show(message, lambda: service.status(login_of(message)))

    @router.message(Command(*Action))
    async def on_action(message: Message, command: CommandObject) -> None:
        def operation() -> Game:
            action = Action(command.command)
            amount = _number(command.args or "") if action is Action.BET else None
            return service.act(login_of(message), action, amount)

        await show(message, operation)

    @router.message(Command("history"))
    async def on_history(message: Message, command: CommandObject) -> None:
        try:
            limit = _number(command.args) if command.args else 20
            text = render_history(service.history(login_of(message), limit))
        except BlackjackError as error:
            await message.answer(str(error))
            return
        # Telegram limits the message length, so keep the newest part.
        await message.answer(text[-MESSAGE_LIMIT:])

    @router.callback_query()
    async def on_button(callback: CallbackQuery) -> None:
        try:
            name, amount, version = (callback.data or "").split(":")
            login = service.telegram_login(callback.from_user.id)
            if name == "new":
                game = service.new(login, int(version))
            else:
                action = Action(name)
                bet = int(amount) if action is Action.BET else None
                game = service.act(login, action, bet, int(version))
        except ValueError:
            await callback.answer("Unknown button.", show_alert=True)
            return
        except BlackjackError as error:
            log.info("button rejected: %s", error)
            await callback.answer(str(error), show_alert=True)
            return
        await callback.answer()
        if isinstance(callback.message, Message):
            await callback.message.answer(render(game), reply_markup=keyboard(game))

    return router
