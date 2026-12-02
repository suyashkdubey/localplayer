import logging
from logging.handlers import RotatingFileHandler

from rich.logging import RichHandler

from localplayer.core.paths import get_logs_dir

_LOGGER_NAME = "localplayer"
_LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_MAX_LOG_BYTES = 2_000_000
_BACKUP_COUNT = 3


def console_logger(verbose: bool = False) -> logging.Handler:
    """Create the human-readable console handler."""
    handler = RichHandler(
        show_path=False,
        show_time=False,
        show_level=False,
        markup=False,
    )
    handler.setLevel(logging.DEBUG if verbose else logging.WARNING)
    handler.setFormatter(logging.Formatter("%(message)s"))
    return handler


def file_logger(verbose: bool = False) -> RotatingFileHandler:
    """Create the rotating application log handler."""
    handler = RotatingFileHandler(
        filename=get_logs_dir() / "log.log",
        maxBytes=_MAX_LOG_BYTES,
        backupCount=_BACKUP_COUNT,
        encoding="utf-8",
    )
    handler.setLevel(logging.DEBUG if verbose else logging.INFO)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT))
    return handler


def setup_logger(
    console_logger_verbose: bool = False,
    file_logger_verbose: bool = False,
) -> logging.Logger:
    """Configure application-wide logging without duplicating handlers."""
    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

    logger.addHandler(console_logger(verbose=console_logger_verbose))
    logger.addHandler(file_logger(verbose=file_logger_verbose))
    return logger
