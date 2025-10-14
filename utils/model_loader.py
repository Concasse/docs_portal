import os
import boto3
import sys
from dotenv import load_dotenv
from utils.config_loader import load_config
from botocore.client import Config
from langchain_aws import ChatBedrockConverse, BedrockEmbeddings
from langchain_groq import ChatGroq
from logger.custom_logger import CustomLogger
from exception.custom_exception import DocumentPortalException
from langchain_google_genai import GoogleGenerativeAIEmbeddings

log = CustomLogger().get_logger(__name__)


class ModelLoader:
    """
    A utility class to load models and LLM Models.
    """

    def __init__(self):
        load_dotenv()
        self._validate_env()
        self.config = load_config()
        log.info("Config loaded successfully", config_keys=list(self.config.keys()))
        self.aws_client = self._build_bedrock_client()

    def _build_bedrock_client(self):
        region = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-east-1"
        access_key = os.getenv("AWS_ACCESS_KEY_ID") or os.getenv("AWS_ACCESS_KEY")
        secret_key = os.getenv("AWS_SECRET_ACCESS_KEY") or os.getenv("AWS_SECRET_KEY")

        # If explicit keys are present, pass them; else let boto3 use its chain
        if access_key and secret_key:
            log.info("Using explicit AWS credentials from environment")
            return boto3.client(
                service_name="bedrock-runtime",
                region_name=region,
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                config=Config(connect_timeout=120, read_timeout=120, retries={"max_attempts": 3}),
            )
        else:
            log.info("Using default AWS credential provider chain (env, profile, role)")
            # You can also respect AWS_PROFILE automatically with Session()
            session = boto3.Session(region_name=region)
            return session.client(
                service_name="bedrock-runtime",
                config=Config(connect_timeout=120, read_timeout=120, retries={"max_attempts": 3}),
            )
    
    def _validate_env(self):
        """
        Validate necessary environment variables.
        Ensure API keys exist.
        """
        required_vars = ["GROQ_API_KEY"]
        self.api_keys = {key: os.getenv(key) for key in required_vars}
        missing = [k for k, v in self.api_keys.items() if not v]

        if missing:
            log.error("Missing environment variables", missing_vars=missing)
            raise DocumentPortalException("Missing environment variables", sys)
        log.info("Environment variables validated", available_keys=[k for k in self.api_keys if self.api_keys[k]])

    def load_llm(self):
        """
        Load LLM dynamically based on provider in config
        """
        
        llm_block = self.config['llm']
        log.info("Loading LLM...")

        provider_key = os.getenv("LLM_PROVIDER", "aws") #default groq

        if provider_key not in llm_block:
            log.error("Provider not found in config", provider=provider_key)
            raise ValueError(f"Provider '{provider_key}' not found in config")
        
        llm_config = llm_block[provider_key]
        provider = llm_config.get("provider")
        model_name = llm_config.get("model_name")
        temperature = llm_config.get("temperature", 0.0)
        max_tokens = llm_config.get("max_output_tokens", 2048)

        log.info("Loading LLM", provider=provider, model_name=model_name,
                 temperature=temperature, max_tokens=max_tokens)
        
        if provider=="groq":
            llm = ChatGroq(
                model=model_name,
                api_key=self.api_keys["GROQ_API_KEY"],
                temperature=temperature,
            )
            return llm

        elif provider=="aws":
            llm = ChatBedrockConverse(
                model=model_name,
                client=self.aws_client,
                temperature=temperature,
            )
            return llm
        
        else:
            log.error("Unsupported LLM provider", provider=provider)
            raise ValueError(f"Unsupported LLM provider: {provider}")

    def load_embedding_model(self):
        """
        Load and return embedding model.
        """
        try:
            log.info("Loading embedding model...")
            model_name = self.config['embedding_model']['model_name']
            # return BedrockEmbeddings(model_id=model_name, client=self.aws_client)
            return GoogleGenerativeAIEmbeddings(model=model_name)
        except Exception as e:
            log.error("Error loading embedding model", error=str(e))
            raise DocumentPortalException("Failed to loading embedding model", sys)

if __name__ == "__main__":
    loader = ModelLoader()

    # Test embedding model loading
    embedding_model = loader.load_embedding_model()
    print(f"Embedding model loaded: {embedding_model}")

    # Test LLM loading
    llm = loader.load_llm()
    print(f"LLM loaded: {llm}")

    # Test the Modelloader
    response = llm.invoke("Hello, how are you?")
    print(f"LLM response: {response}")