"""Settings read from environment variables."""

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from blackjack.errors import BlackjackError


@dataclass(frozen=True)
class Config:
    db_path: Path
    log_path: Path
    log_level: str
    telegram_token: str

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Config":
        env = os.environ if env is None else env
        level = env.get("BLACKJACK_LOG_LEVEL", "INFO").upper()
        if level not in logging.getLevelNamesMapping():
            raise BlackjackError(f"Unknown BLACKJACK_LOG_LEVEL: {level}")
        return cls(
            db_path=Path(env.get("BLACKJACK_DB", "blackjack.db")),
            log_path=Path(env.get("BLACKJACK_LOG_FILE", "blackjack.log")),
            log_level=level,
            telegram_token=env.get("TELEGRAM_BOT_TOKEN", ""),
        )


def setup_logging(config: Config) -> None:
    """Log to a file, so logs never mix with command output."""
    try:
        logging.basicConfig(
            filename=config.log_path,
            level=config.log_level,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
            encoding="utf-8",
        )
    except OSError as error:
        raise BlackjackError(f"Cannot open the log file {config.log_path}: {error}") from error
