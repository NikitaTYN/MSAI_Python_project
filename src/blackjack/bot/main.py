"""Bot entry point. It uses long polling, so no public server is needed."""

import asyncio
import logging
import sys
from random import Random

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramAPIError
from aiogram.utils.token import TokenValidationError

from blackjack.bot.handlers import build_router
from blackjack.config import Config, setup_logging
from blackjack.errors import BlackjackError
from blackjack.service import GameService
from blackjack.storage import SqliteRepository

log = logging.getLogger(__name__)

HTTP_TIMEOUT_SECONDS = 30


async def serve(token: str, service: GameService) -> None:
    dispatcher = Dispatcher()
    dispatcher.include_router(build_router(service))
    async with Bot(token, session=AiohttpSession(timeout=HTTP_TIMEOUT_SECONDS)) as bot:
        await bot.get_me()  # fail at once on a wrong token
        log.info("bot started")
        print("Bot is running. Press Ctrl+C to stop.", flush=True)
        await dispatcher.start_polling(bot)


def main() -> int:
    try:
        config = Config.from_env()
        setup_logging(config)
        if not config.telegram_token:
            raise BlackjackError("Set TELEGRAM_BOT_TOKEN (see .env.example).")
        service = GameService(SqliteRepository(config.db_path), Random())
        asyncio.run(serve(config.telegram_token, service))
    except (BlackjackError, TokenValidationError, TelegramAPIError) as error:
        log.error("bot stopped: %s", type(error).__name__)
        print(f"error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0
    return 0
