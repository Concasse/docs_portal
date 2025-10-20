import sys
from dotenv import load_dotenv
import pandas as pd
from logger.custom_logger import CustomLogger
from exception.custom_exception import DocumentPortalException
from model.models import *
from prompt.prompt_library import PROMPT_REGISTRY
from utils.model_loader import ModelLoader
from langchain_core.output_parsers import JsonOutputParser
from langchain.output_parsers import OutputFixingParser


class DocumentComparatorLLM:
    def __init__(self):
        load_dotenv()
        self.log = CustomLogger().get_logger(__name__)
        self.loader = ModelLoader()
        self.llm = self.loader.load_llm()
        self.parser = JsonOutputParser(pydantic_object=SummaryResponse)
        self.fixing_parser = OutputFixingParser.from_llm(parser=self.parser, llm=self.llm)
        self.prompt = PROMPT_REGISTRY[PromptType.DOCUMENT_COMPARISON.value]
        self.chain = self.prompt | self.llm | self.parser
        self.fallback_chain = self.prompt | self.llm | self.fixing_parser
        self.log.info("DocumentComparatorLLM initialized", model=self.llm)


    def compare_documents(self, combined_docs: str) -> pd.DataFrame:
        """
        Compare two documents and returns a structured comparison.
        """
        try:
            inputs = {
                "combined_docs": combined_docs,
                "format_instruction": self.parser.get_format_instructions()
            }
            self.log.info("Invoking document comparison LLM chain", inputs=inputs)

            # Try primary chain first
            try:
                response = self.chain.invoke(inputs)
                self.log.info("Primary chain invoked successfully", response_preview=str(response)[:200])
                return self._format_response(response)
            except Exception as primary_error:
                self.log.warning(f"Primary chain failed: {primary_error}, trying fallback parser")

                # Try fallback chain with fixing parser
                try:
                    response = self.fallback_chain.invoke(inputs)
                    self.log.info("Fallback chain invoked successfully", response_preview=str(response)[:200])
                    return self._format_response(response)
                except Exception as fallback_error:
                    self.log.error(f"Both chains failed. Primary: {primary_error}, Fallback: {fallback_error}")

                    # Last resort: try to extract JSON manually
                    return self._manual_json_extraction(inputs)

        except Exception as e:
            self.log.error(f"Critical error in comparing documents: {e}")
            raise DocumentPortalException("An error occured while comparing documents.", sys)

    def _manual_json_extraction(self, inputs: dict) -> pd.DataFrame:
        """
        Last resort manual JSON extraction from LLM response
        """
        try:
            # Get raw LLM response
            raw_response = self.llm.invoke(self.prompt.format(**inputs))
            response_text = raw_response.content if hasattr(raw_response, 'content') else str(raw_response)

            self.log.info("Attempting manual JSON extraction", response_text=response_text[:500])

            # Try to find JSON array in the text
            import json
            import re

            # Look for JSON array pattern
            json_pattern = r'\[.*?\]'
            matches = re.findall(json_pattern, response_text, re.DOTALL)

            for match in matches:
                try:
                    parsed_json = json.loads(match)
                    self.log.info("Successfully extracted JSON manually", entries_count=len(parsed_json))
                    return self._format_response(parsed_json)
                except json.JSONDecodeError:
                    continue

            # If no valid JSON found, return default response
            self.log.warning("No valid JSON found, returning default response")
            return pd.DataFrame([{"Page": "Unknown", "changes": "Unable to process comparison results"}])

        except Exception as e:
            self.log.error(f"Manual JSON extraction failed: {e}")
            return pd.DataFrame([{"Page": "Error", "changes": f"Comparison processing failed: {str(e)}"}])
        

    def _format_response(self, response_parsed: List[dict]) -> pd.DataFrame:
        """
        Format the response from the LLM into a structured format.
        """
        try:
            df = pd.DataFrame(response_parsed)
            return df

        except Exception as e:
            self.log.error(f"Error formatting response into Dataframe: {e}")
            raise DocumentPortalException("Error formatting response", sys)