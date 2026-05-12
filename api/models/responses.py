"""Pydantic response models for the Document Portal API."""

from typing import List, Optional

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Standardized error response envelope."""

    success: bool = Field(default=False, example=False)
    error_type: str = Field(..., example="DocumentPortalException")
    detail: str = Field(..., example="Failed to process document")
    error_code: str = Field(default="INTERNAL_ERROR", example="ANALYSIS_FAILED")
    timestamp: str = Field(..., example="2024-01-15T10:30:00+00:00")


class AnalyzeResponse(BaseModel):
    """Response model for document analysis endpoint."""

    summary: List[str] = Field(..., example=["Document discusses quarterly results"])
    title: str = Field(..., example="Q4 Financial Report")
    author: str = Field(..., example="John Doe")
    date_created: str = Field(..., example="2024-01-01")
    last_modified_date: str = Field(..., example="2024-01-10")
    publisher: str = Field(..., example="Acme Corp")
    language: str = Field(..., example="English")
    page_count: int | str = Field(..., example=12)
    sentiment_tone: str = Field(..., example="Neutral")


class CompareChange(BaseModel):
    """A single page-level change in document comparison."""

    page: str = Field(..., example="1")
    changes: str = Field(..., example="Header text modified")


class CompareResponse(BaseModel):
    """Response model for document comparison endpoint."""

    rows: List[CompareChange] = Field(
        ..., example=[{"page": "1", "changes": "Title updated"}]
    )
    session_id: str = Field(..., example="session_20240115_103000_abc12345")


class ChatIndexResponse(BaseModel):
    """Response model for chat index build endpoint."""

    session_id: str = Field(..., example="session_20240115_103000_abc12345")
    k: int = Field(..., example=5)
    use_session_dirs: bool = Field(..., example=True)


class ChatQueryResponse(BaseModel):
    """Response model for chat query endpoint."""

    answer: str = Field(
        ..., example="The document states that revenue increased by 15%."
    )
    session_id: Optional[str] = Field(
        None, example="session_20240115_103000_abc12345"
    )
    k: int = Field(..., example=5)
    engine: str = Field(default="LCEL-RAG", example="LCEL-RAG")


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""

    status: str = Field(..., example="ok")
    service: str = Field(..., example="document-portal")
