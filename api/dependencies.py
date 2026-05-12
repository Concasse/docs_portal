"""Dependency injection module for FastAPI application.

Provides shared resources (config, model loader, logger) via FastAPI's
Depends() mechanism for decoupled, testable route handlers.
"""

from typing import Any

from logger import get_logger
from utils.config_loader import get_config, load_config, validate_env_vars
from utils.model_loader import ModelLoader

_model_loader: ModelLoader | None = None


def initialize_dependencies() -> None:
    """Initialize all shared dependencies at application startup.

    Must be called once before any request is served. Validates that
    all resources are available and raises RuntimeError if any fail.

    Raises:
        RuntimeError: If any dependency fails to initialize.
    """
    global _model_loader

    try:
        validate_env_vars()
    except EnvironmentError as e:
        raise RuntimeError(f"Dependency initialization failed: {e}") from e

    config = load_config()
    log = get_logger("dependencies")
    log.info("Dependencies initializing", config_keys=list(config.keys()))

    try:
        _model_loader = ModelLoader(config=config, logger=log)
    except Exception as e:
        raise RuntimeError(f"ModelLoader initialization failed: {e}") from e

    log.info("All dependencies initialized successfully")


def get_app_config() -> dict[str, Any]:
    """FastAPI dependency that returns the application config singleton.

    Returns:
        The configuration dictionary.

    Raises:
        RuntimeError: If config has not been loaded.
    """
    return get_config()


def get_model_loader() -> ModelLoader:
    """FastAPI dependency that returns the shared ModelLoader instance.

    Returns:
        The initialized ModelLoader.

    Raises:
        RuntimeError: If dependencies have not been initialized.
    """
    if _model_loader is None:
        raise RuntimeError("Dependencies not initialized. Call initialize_dependencies() at startup.")
    return _model_loader


def get_logger_dep(name: str = "api") -> Any:
    """FastAPI dependency that returns a logger instance.

    Args:
        name: Logger name (module identifier).

    Returns:
        A bound structlog logger.
    """
    return get_logger(name)
