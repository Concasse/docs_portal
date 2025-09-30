import sys
import os
from operator import itemgetter
from typing import List, Optional
from langchain_core.messages import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.vectorstores import FAISS

from utils.model_loader import ModelLoader
from exception.custom_exception import DocumentPortalException
from logger.custom_logger import CustomLogger
from prompt.prompt_library import PROMPT_REGISTRY
from model.models import PromptType
from typing import List, Optional, Dict, Any


class ConversationalRAG:
    def __init__(self, session_id: Optional[str], retriever=None):
        try:
            self.log = CustomLogger().get_logger(__name__)
            self.session_id = session_id

            # Load LLM and prompts once
            self.llm = self._load_llm()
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

            self.log.info("Conversational RAG initialized", session_id=self.session_id)

        except Exception as e:
            self.log.error("Failed to initialize Conversational RAG", error=str(e))
            raise DocumentPortalException("Initialization error in ConversationalRAG", sys)


    def load_retriever_from_faiss(self, index_path: str,
                                  k: int = 5,
                                  index_name: str = "index",
                                  search_type: str = "similarity",
                                  search_kwargs: Optional[Dict[str, Any]] = None):
        """
        Load FAISS vectorstore from disk and build retriever + LCEL chain.
        """

        try:
            if not os.path.isdir(index_path):
                raise FileNotFoundError(f"FAISS index directory not found: {index_path}")
            
            embeddings = ModelLoader().load_embedding_model()
            vectorstore = FAISS.load_local(
                index_path,
                embeddings,
                index_name=index_name,
                allow_dangerous_deserialization=True, # only if you trust the index
            )

            if search_kwargs is None:
                search_kwargs = {"k": k}

            self.retriever = vectorstore.as_retriever(search_type=search_type, 
                                                      search_kwargs=search_kwargs)
            
            self._build_lcel_chain()
            
            self.log.info(
                "FAISS retriever loaded successfully",
                index_path=index_path,
                index_name=index_name,
                k=k,
                session_id=self.session_id,
            )
            
            return self.retriever
        
        except Exception as e:
            self.log.error("Failed to load retriever from FAISS", error=str(e))
            raise DocumentPortalException("Retriever loading error in ConversationalRAG", sys)


    def invoke(self, user_input:str, chat_history: Optional[List[BaseMessage]] = None) -> str:
        """Invoke the LCEL pipeline."""
        try:
            if self.chain is None:
                raise DocumentPortalException(
                    "RAG chain not initialized. Call load_retriever_from_faiss() before invoke().", sys
                )
            
            chat_history = chat_history or []
            payload = {"input" : user_input,
                       "chat_history" : chat_history}
            answer = self.chain.invoke(payload)

            if not answer:
                self.log.warning("No answer generated", user_input=user_input, session_id=self.session_id)
                return "No answer generated."
            
            self.log.info("Chain invoked successfully",
                          session_id=self.session_id,
                          user_input=user_input,
                          answer_preview=answer[:150])
            return answer
        
        except Exception as e:
            self.log.error("Failed to invoke Conversational RAG", error=str(e))
            raise DocumentPortalException("Invocation error in ConversationalRAG", sys)
        
    def _load_llm(self):
        try:
            llm = ModelLoader().load_llm()
            if not llm:
                raise ValueError("LLM cannot be loaded")
            self.log.info("LLM loaded successfully", session_id=self.session_id)
            return llm

        except Exception as e:
            self.log.error("Failed to load LLM", error=str(e))
            raise DocumentPortalException("LLM loading error in ConversationalRAG", sys)
    
    @staticmethod
    def _format_docs(docs):
        return "\n\n".join(doc.page_content for doc in docs)

    def _build_lcel_chain(self):
        try:
            # 1. Rewrite question using chat history
            question_rewriter = (
                {"input": itemgetter("input"), "chat_history": itemgetter("chat_history")}
                | self.contextualize_prompt
                | self.llm
                | StrOutputParser()
            )


            # 2. Retrieve docs for rewritten question
            retrieve_docs = question_rewriter | self.retriever | self._format_docs
            
            # 3. Feed context + original input + chat history into answer promp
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

            self.log.info("LCEL chain built successfully", session_id=self.session_id)

        except Exception as e:
            self.log.error("Failed to build LCEL chain", error=str(e))
            raise DocumentPortalException("LCEL chain building error in ConversationalRAG", sys)