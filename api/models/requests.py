"""Pydantic request models for the Document Portal API."""

from typing import Optional

from pydantic import BaseModel, Field


class ChatQueryRequest(BaseModel):
    """Request model for chat query endpoint."""

    question: str = Field(
        ..., min_length=1, example="What is the main topic?"
    )
    session_id: Optional[str] = Field(
        None, example="session_20240115_103000_abc12345"
    )
    use_session_dirs: bool = Field(default=True, example=True)
    k: int = Field(default=5, ge=1, le=20, example=5)
