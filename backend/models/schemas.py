"""
models/schemas.py — Pydantic request and response models.

Used by Flask routes for input validation and response serialization.
Phase: Stub — full implementation in Phase 2
"""

from pydantic import BaseModel, Field
from typing import Optional


# =============================================================================
# Upload
# =============================================================================

class UploadResponse(BaseModel):
    status: str
    filename: str
    chunks_stored: int
    message: Optional[str] = None


# =============================================================================
# Chat
# =============================================================================

class ChatMessage(BaseModel):
    role: str = Field(..., pattern='^(user|assistant)$')
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list)


class SourceChunk(BaseModel):
    filename: str
    page: Optional[int] = None
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk] = Field(default_factory=list)


# =============================================================================
# Explain
# =============================================================================

class ExplainRequest(BaseModel):
    concept: str = Field(..., min_length=1, max_length=500)
    detail_level: str = Field(default='beginner', pattern='^(beginner|intermediate|advanced)$')


class ExplainResponse(BaseModel):
    explanation: str
    sources: list[SourceChunk] = Field(default_factory=list)


# =============================================================================
# Quiz
# =============================================================================

class QuizRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=500)
    num_questions: int = Field(default=5, ge=1, le=20)
    document_id: Optional[str] = None


class QuizOption(BaseModel):
    A: str
    B: str
    C: str
    D: str


class QuizQuestion(BaseModel):
    question: str
    options: QuizOption
    answer: str = Field(..., pattern='^[ABCD]$')
    explanation: str


class QuizResponse(BaseModel):
    topic: str
    questions: list[QuizQuestion]
