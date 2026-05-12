"""Model loader utility for LLM and embedding model initialization.

Accepts configuration and logger via constructor parameters (dependency injection)
rather than loading them internally.
"""

import os
from typing import Any

import boto3
from botocore.client import Config
from langchain_aws import ChatBedrockConverse
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_groq import ChatGroq

from exception.custom_exception import DocumentPortalException


class ModelLoader:
    """Loads LLM and embedding models based on application configuration.

    Args:
        config: Application configuration dictionary (from config_loader).
        logger: Optional structlog logger instance. If None, logging is skipped.
    """

    def __init__(self, config: dict[str, Any], logger: Any = None):
        self.config = config
        self.log = logger
        self.aws_client = self._build_bedrock_client()

    def _log_info(self, msg: str, **kwargs: Any) -> None:
        if self.log:
            self.log.info(msg, **kwargs)

    def _log_error(self, msg: str, **kwargs: Any) -> None:
        if self.log:
            self.log.error(msg, **kwargs)

    def _build_bedrock_client(self) -> Any:
        """Build AWS Bedrock runtime client using environment credentials.

        Returns:
            A boto3 bedrock-runtime client.
        """
        region = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-east-1"
        access_key = os.getenv("AWS_ACCESS_KEY_ID") or os.getenv("AWS_ACCESS_KEY")
        secret_key = os.getenv("AWS_SECRET_ACCESS_KEY") or os.getenv("AWS_SECRET_KEY")

        boto_config = Config(connect_timeout=120, read_timeout=120, retries={"max_attempts": 3})

        if access_key and secret_key:
            self._log_info("Using explicit AWS credentials from environment")
            return boto3.client(
                service_name="bedrock-runtime",
                region_name=region,
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                config=boto_config,
            )
        else:
            self._log_info("Using default AWS credential provider chain")
            session = boto3.Session(region_name=region)
            return session.client(
                service_name="bedrock-runtime",
                config=boto_config,
            )

    def load_llm(self) -> Any:
        """Load LLM dynamically based on provider in config.

        Returns:
            A LangChain chat model instance (ChatGroq or ChatBedrockConverse).

        Raises:
            ValueError: If the provider is not found in config or is unsupported.
        """
        llm_block = self.config["llm"]
        provider_key = os.getenv("LLM_PROVIDER", "aws")

        if provider_key not in llm_block:
            self._log_error("Provider not found in config", provider=provider_key)
            raise ValueError(f"Provider '{provider_key}' not found in config")

        llm_config = llm_block[provider_key]
        provider = llm_config.get("provider")
        model_name = llm_config.get("model_name")
        temperature = llm_config.get("temperature", 0.0)
        max_tokens = llm_config.get("max_output_tokens", 2048)

        self._log_info(
            "Loading LLM",
            provider=provider,
            model_name=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        if provider == "groq":
            api_key = os.getenv("GROQ_API_KEY")
            return ChatGroq(
                model=model_name,
                api_key=api_key,
                temperature=temperature,
            )
        elif provider == "aws":
            return ChatBedrockConverse(
                model=model_name,
                client=self.aws_client,
                temperature=temperature,
            )
        else:
            self._log_error("Unsupported LLM provider", provider=provider)
            raise ValueError(f"Unsupported LLM provider: {provider}")

    def load_embedding_model(self) -> Any:
        """Load and return the embedding model from config.

        Returns:
            A LangChain embeddings model instance.

        Raises:
            DocumentPortalException: If the embedding model fails to load.
        """
        try:
            model_name = self.config["embedding_model"]["model_name"]
            self._log_info("Loading embedding model", model_name=model_name)
            return GoogleGenerativeAIEmbeddings(model=model_name)
        except Exception as e:
            self._log_error("Error loading embedding model", error=str(e))
            raise DocumentPortalException("Failed to load embedding model", cause=e) from e
