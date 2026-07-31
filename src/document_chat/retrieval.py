"""Conversational RAG service for document-based Q&A.

Provides ConversationalRAG which accepts a ModelLoader via constructor
for dependency injection and testability.
"""

import os
from operator import itemgetter
from typing import Any, Dict, List, Optional

from langchain_community.vectorstores import FAISS
from langchain_core.messages import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from exception.custom_exception import DocumentPortalException
from model.models import PromptType
from prompt.prompt_library import PROMPT_REGISTRY
from utils.model_loader import ModelLoader


class ConversationalRAG:
    """RAG-based conversational pipeline for document Q&A.

    Args:
        session_id: Session identifier for tracking conversations.
        model_loader: ModelLoader instance providing LLM and embedding access.
        retriever: Optional pre-built retriever. If provided, chain is built immediately.
        logger: Optional structlog logger instance.
    """

    def __init__(
        self,
        session_id: Optional[str],
        model_loader: ModelLoader,
        retriever: Any = None,
        logger: Any = None,
    ):
        self.log = logger
        self.session_id = session_id
        self.model_loader = model_loader

        try:
            self.llm = model_loader.load_llm()
            self.contextualize_prompt: ChatPromptTemplate = PROMPT_REGISTRY[
                PromptType.CONTEXTUALIZE_QUESTION.value
            ]
            self.qa_prompt: ChatPromptTemplate = PROMPT_REGISTRY[
                PromptType.CONTEXT_QA.value
            ]
            self.retriever = retriever
            self.chain = None

            if self.retriever is not None:
                self._build_lcel_chain()

        except Exception as e:
            self._log_error("Failed to initialize Conversational RAG", error=str(e))
            raise DocumentPortalException(
                "Initialization error in ConversationalRAG", cause=e
            ) from e

    def _log_info(self, msg: str, **kwargs: Any) -> None:
        if self.log:
            self.log.info(msg, **kwargs)

    def _log_error(self, msg: str, **kwargs: Any) -> None:
        if self.log:
            self.log.error(msg, **kwargs)

    def load_retriever_from_faiss(
        self,
        index_path: str,
        k: int = 5,
        index_name: str = "index",
        search_type: str = "similarity",
        search_kwargs: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Load FAISS vectorstore from disk and build retriever + LCEL chain.

        Args:
            index_path: Path to the FAISS index directory.
            k: Number of documents to retrieve.
            index_name: Name of the FAISS index file.
            search_type: Type of search (similarity, mmr, etc.).
            search_kwargs: Additional search parameters.

        Returns:
            The configured retriever instance.

        Raises:
            DocumentPortalException: If loading fails.
        """
        try:
            if not os.path.isdir(index_path):
                raise FileNotFoundError(f"FAISS index directory not found: {index_path}")

            embeddings = self.model_loader.load_embedding_model()
            vectorstore = FAISS.load_local(
                index_path,
                embeddings,
                index_name=index_name,
                allow_dangerous_deserialization=True,
            )

            if search_kwargs is None:
                search_kwargs = {"k": k}

            self.retriever = vectorstore.as_retriever(
                search_type=search_type, search_kwargs=search_kwargs
            )
            self._build_lcel_chain()
            self._log_info(
                "FAISS retriever loaded",
                index_path=index_path,
                k=k,
                session_id=self.session_id,
            )
            return self.retriever

        except Exception as e:
            self._log_error("Failed to load retriever from FAISS", error=str(e))
            raise DocumentPortalException(
                "Retriever loading error in ConversationalRAG", cause=e
            ) from e

    def invoke(self, user_input: str, chat_history: Optional[List[BaseMessage]] = None) -> str:
        """Invoke the LCEL RAG pipeline with a user question.

        Args:
            user_input: The user's question.
            chat_history: Optional list of previous chat messages for context.

        Returns:
            The generated answer string.

        Raises:
            DocumentPortalException: If the chain is not initialized or invocation fails.
        """
        try:
            if self.chain is None:
                raise DocumentPortalException(
                    "RAG chain not initialized. Call load_retriever_from_faiss() before invoke()."
                )

            chat_history = chat_history or []
            payload = {"input": user_input, "chat_history": chat_history}
            answer = self.chain.invoke(payload)

            if not answer:
                self._log_info("No answer generated", user_input=user_input)
                return "No answer generated."

            self._log_info(
                "Chain invoked successfully",
                session_id=self.session_id,
                answer_preview=answer[:150],
            )
            return answer

        except DocumentPortalException:
            raise
        except Exception as e:
            self._log_error("Failed to invoke Conversational RAG", error=str(e))
            raise DocumentPortalException(
                "Invocation error in ConversationalRAG", cause=e
            ) from e

    @staticmethod
    def _format_docs(docs: List[Any]) -> str:
        return "\n\n".join(doc.page_content for doc in docs)

    def _build_lcel_chain(self) -> None:
        """Build the LCEL chain for question rewriting, retrieval, and answering."""
        try:
            question_rewriter = (
                {"input": itemgetter("input"), "chat_history": itemgetter("chat_history")}
                | self.contextualize_prompt
                | self.llm
                | StrOutputParser()
            )

            retrieve_docs = question_rewriter | self.retriever | self._format_docs

            self.chain = (
                {
                    "context": retrieve_docs,
                    "input": itemgetter("input"),
                    "chat_history": itemgetter("chat_history"),
                }
                | self.qa_prompt
                | self.llm
                | StrOutputParser()
            )

        except Exception as e:
            self._log_error("Failed to build LCEL chain", error=str(e))
            raise DocumentPortalException(
                "LCEL chain building error in ConversationalRAG", cause=e
            ) from e
