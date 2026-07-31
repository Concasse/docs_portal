"""Unit tests for utils/config_loader.py."""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

import utils.config_loader as cfg_module
from utils.config_loader import get_config, load_config, validate_env_vars


class TestLoadConfig:
    def setup_method(self):
        cfg_module._config = None

    def test_load_config_returns_dict(self, temp_dir):
        config_file = temp_dir / "config.yaml"
        config_file.write_text("llm:\n  provider: groq\n")
        result = load_config(str(config_file))
        assert isinstance(result, dict)
        assert result["llm"]["provider"] == "groq"

    def test_load_config_singleton_same_instance(self, temp_dir):
        config_file = temp_dir / "config.yaml"
        config_file.write_text("key: value\n")
        c1 = load_config(str(config_file))
        c2 = load_config(str(config_file))
        assert id(c1) == id(c2)

    def test_load_config_missing_file_raises(self):
        with pytest.raises(FileNotFoundError, match="Config file not found"):
            load_config("/nonexistent/path/config.yaml")

    def test_load_config_invalid_yaml_raises(self, temp_dir):
        config_file = temp_dir / "bad.yaml"
        config_file.write_text("invalid: yaml: [unclosed")
        with pytest.raises(Exception):
            load_config(str(config_file))


class TestGetConfig:
    def setup_method(self):
        cfg_module._config = None

    def test_get_config_raises_before_load(self):
        with pytest.raises(RuntimeError, match="Configuration not loaded"):
            get_config()

    def test_get_config_returns_loaded_config(self, temp_dir):
        config_file = temp_dir / "config.yaml"
        config_file.write_text("test: true\n")
        load_config(str(config_file))
        result = get_config()
        assert result["test"] is True


class TestValidateEnvVars:
    def test_validate_passes_with_all_vars_set(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            validate_env_vars()

    def test_validate_raises_with_missing_vars(self):
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("GROQ_API_KEY", None)
            with pytest.raises(EnvironmentError, match="GROQ_API_KEY"):
                validate_env_vars()
