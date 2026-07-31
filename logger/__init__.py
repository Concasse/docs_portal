"""Logger module with single-initialization pattern.

Call configure_logging() once at application startup, then use get_logger(name)
to obtain bound structlog loggers throughout the application.
"""

import logging
import os
from datetime import datetime

import structlog

_configured = False


def configure_logging(log_dir: str = "logs", level: int = logging.INFO) -> None:
    """Configure structlog processors and stdlib handlers exactly once.

    This function is idempotent — calling it multiple times has no effect
    after the first successful call.

    Args:
        log_dir: Directory for log files. Created if it doesn't exist.
        level: Minimum log level for both file and console handlers.
    """
    global _configured
    if _configured:
        return

    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(level)
    file_handler.setFormatter(logging.Formatter("%(message)s"))

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(logging.Formatter("%(message)s"))

    logging.basicConfig(
        level=level,
        format="%(message)s",
        handlers=[file_handler, console_handler],
    )

    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    _configured = True


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger with module context.

    Args:
        name: Module name (typically __name__) bound as the 'module' context field.

    Returns:
        A structlog BoundLogger instance.

    Raises:
        RuntimeError: If configure_logging() has not been called yet.
    """
    if not _configured:
        raise RuntimeError("Logger not configured. Call configure_logging() at startup.")
    return structlog.get_logger(module=name)
