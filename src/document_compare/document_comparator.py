"""Document comparison service using LLM for structured diff analysis.

Provides DocumentComparatorLLM which accepts a ModelLoader via constructor
for dependency injection and testability.
"""

from typing import Any, List

import pandas as pd
from langchain.output_parsers import OutputFixingParser
from langchain_core.output_parsers import JsonOutputParser

from exception.custom_exception import DocumentPortalException
from model.models import PromptType, SummaryResponse
from prompt.prompt_library import PROMPT_REGISTRY
from utils.model_loader import ModelLoader


class DocumentComparatorLLM:
    """Compares documents using LLM and returns structured page-level differences.

    Args:
        model_loader: ModelLoader instance providing LLM access.
        logger: Optional structlog logger instance.
    """

    def __init__(self, model_loader: ModelLoader, logger: Any = None):
        self.log = logger
        self.llm = model_loader.load_llm()
        self.parser = JsonOutputParser(pydantic_object=SummaryResponse)
        self.fixing_parser = OutputFixingParser.from_llm(parser=self.parser, llm=self.llm)
        self.prompt = PROMPT_REGISTRY[PromptType.DOCUMENT_COMPARISON.value]
        self.chain = self.prompt | self.llm | self.parser

    def compare_documents(self, combined_docs: str) -> pd.DataFrame:
        """Compare two documents and return a structured comparison.

        Args:
            combined_docs: Combined text of reference and actual documents.

        Returns:
            DataFrame with page-level comparison results.

        Raises:
            DocumentPortalException: If comparison fails.
        """
        try:
            inputs = {
                "combined_docs": combined_docs,
                "format_instruction": self.parser.get_format_instructions(),
            }
            response = self.chain.invoke(inputs)
            return self._format_response(response)
        except Exception as e:
            if self.log:
                self.log.error("Error in comparing documents", error=str(e))
            raise DocumentPortalException(
                "An error occurred while comparing documents.", cause=e
            ) from e

    def _format_response(self, response_parsed: List[dict]) -> pd.DataFrame:
        """Format the LLM response into a DataFrame.

        Args:
            response_parsed: Parsed JSON response from the LLM chain.

        Returns:
            DataFrame representation of the comparison results.

        Raises:
            DocumentPortalException: If formatting fails.
        """
        try:
            return pd.DataFrame(response_parsed)
        except Exception as e:
            if self.log:
                self.log.error("Error formatting response into DataFrame", error=str(e))
            raise DocumentPortalException("Error formatting response", cause=e) from e
