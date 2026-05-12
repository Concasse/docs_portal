"""Configuration loader with singleton pattern.

Call load_config() once at application startup. Use get_config() everywhere
else to retrieve the same config instance without re-reading the file.
"""

import os
from pathlib import Path
from typing import Any

import yaml

_config: dict[str, Any] | None = None

REQUIRED_ENV_VARS: list[str] = [
    "GROQ_API_KEY",
]


def _project_root() -> Path:
    """Return the project root directory (parent of utils/)."""
    return Path(__file__).resolve().parents[1]


def load_config(config_path: str | None = None) -> dict[str, Any]:
    """Load YAML configuration file exactly once and store as singleton.

    Priority for config path resolution:
        1. Explicit config_path argument
        2. CONFIG_PATH environment variable
        3. <project_root>/config/config.yaml

    Args:
        config_path: Optional explicit path to the config file.

    Returns:
        Parsed configuration dictionary.

    Raises:
        FileNotFoundError: If the config file does not exist.
        yaml.YAMLError: If the config file contains invalid YAML.
    """
    global _config
    if _config is not None:
        return _config

    env_path = os.getenv("CONFIG_PATH")
    if config_path is None:
        config_path = env_path or str(_project_root() / "config" / "config.yaml")

    path = Path(config_path)
    if not path.is_absolute():
        path = _project_root() / path

    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            _config = yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Invalid YAML in config file {path}: {e}") from e

    return _config


def get_config() -> dict[str, Any]:
    """Return the singleton config instance.

    Returns:
        The configuration dictionary loaded by load_config().

    Raises:
        RuntimeError: If load_config() has not been called yet.
    """
    if _config is None:
        raise RuntimeError("Configuration not loaded. Call load_config() at startup.")
    return _config


def validate_env_vars() -> None:
    """Validate that all required environment variables are set.

    Raises:
        EnvironmentError: If any required variables are missing, listing all
            missing variable names in the error message.
    """
    missing = [var for var in REQUIRED_ENV_VARS if not os.getenv(var)]
    if missing:
        raise EnvironmentError(
            f"Missing required environment variables: {', '.join(missing)}"
        )
