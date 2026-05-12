"""Document analysis service using LLM for metadata extraction.

Provides DocumentAnalyzer which accepts a ModelLoader via constructor
for dependency injection and testability.
"""

from typing import Any

from langchain.output_parsers import OutputFixingParser
from langchain_core.output_parsers import JsonOutputParser

from exception.custom_exception import DocumentPortalException
from model.models import Metadata
from prompt.prompt_library import PROMPT_REGISTRY
from utils.model_loader import ModelLoader


class DocumentAnalyzer:
    """Analyzes documents using LLM to extract structured metadata.

    Args:
        model_loader: ModelLoader instance providing LLM access.
        logger: Optional structlog logger instance.
    """

    def __init__(self, model_loader: ModelLoader, logger: Any = None):
        self.log = logger
        try:
            self.llm = model_loader.load_llm()
            self.parser = JsonOutputParser(pydantic_object=Metadata)
            self.fixing_parser = OutputFixingParser.from_llm(parser=self.parser, llm=self.llm)
            self.prompt = PROMPT_REGISTRY["document_analysis"]
        except Exception as e:
            if self.log:
                self.log.error("Error initializing DocumentAnalyzer", error=str(e))
            raise DocumentPortalException("Error in DocumentAnalyzer initialization", cause=e) from e

    def analyze_document(self, document_text: str) -> dict:
        """Analyze document text and return structured metadata.

        Args:
            document_text: Full text content of the document to analyze.

        Returns:
            Dictionary containing extracted metadata fields.

        Raises:
            DocumentPortalException: If metadata extraction fails.
        """
        try:
            chain = self.prompt | self.llm | self.fixing_parser
            response = chain.invoke({
                "format_instructions": self.parser.get_format_instructions(),
                "document_text": document_text,
            })
            if self.log:
                self.log.info("Metadata extraction successful", keys=list(response.keys()))
            return response
        except Exception as e:
            if self.log:
                self.log.error("Metadata analysis failed", error=str(e))
            raise DocumentPortalException("Metadata extraction failed", cause=e) from e
