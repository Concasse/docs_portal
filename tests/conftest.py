"""Shared test fixtures for the Document Portal test suite."""

import os
import tempfile
from pathlib import Path
from typing import Any, Dict
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def mock_config() -> Dict[str, Any]:
    """Provide a mock configuration dictionary."""
    return {
        "llm": {
            "groq": {
                "provider": "groq",
                "model_name": "test-model",
                "temperature": 0.0,
                "max_output_tokens": 1024,
            },
            "aws": {
                "provider": "aws",
                "model_name": "test-aws-model",
                "temperature": 0.0,
                "max_output_tokens": 2048,
            },
        },
        "embedding_model": {
            "provider": "google",
            "model_name": "models/text-embedding-004",
        },
        "retriever": {"top_k": 5},
        "faiss_db": {"collection_name": "test_collection"},
    }


@pytest.fixture
def mock_llm():
    """Provide a mock LLM that returns predictable responses."""
    llm = MagicMock()
    llm.invoke.return_value = MagicMock(content="Mock LLM response")
    return llm


@pytest.fixture
def mock_embeddings():
    """Provide a mock embeddings model."""
    emb = MagicMock()
    emb.embed_documents.return_value = [[0.1] * 768]
    emb.embed_query.return_value = [0.1] * 768
    return emb


@pytest.fixture
def mock_model_loader(mock_llm, mock_embeddings):
    """Provide a mock ModelLoader with mocked LLM and embeddings."""
    loader = MagicMock()
    loader.load_llm.return_value = mock_llm
    loader.load_embedding_model.return_value = mock_embeddings
    return loader


@pytest.fixture
def temp_dir():
    """Provide a temporary directory that is cleaned up after the test."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture(autouse=True)
def reset_config_singleton():
    """Reset the config singleton between tests."""
    import utils.config_loader as cfg_module
    original = cfg_module._config
    yield
    cfg_module._config = original


@pytest.fixture(autouse=True)
def reset_logger():
    """Reset the logger configured state between tests."""
    import logger as log_module
    original = log_module._configured
    yield
    log_module._configured = original


@pytest.fixture
def env_with_groq_key():
    """Set GROQ_API_KEY environment variable for tests."""
    with patch.dict(os.environ, {"GROQ_API_KEY": "test-key-123"}):
        yield
