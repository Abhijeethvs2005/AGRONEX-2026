from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.core.languages import LanguageCode

AssistantLanguage = LanguageCode


class SourceCitation(BaseModel):
    """Verified agricultural knowledge source referenced in an assistant reply."""

    source_document: str
    source_title: str
    authority: str
    crop_topic: str
    region: str = "Karnataka"
    topic: str = "General Agronomy"
    publication_date: Optional[str] = None
    source_url: Optional[str] = None
    score: float
    retrieval_mode: str


class KnowledgeSearchResponse(BaseModel):
    """Filtered RAG knowledge passages retrieved by crop, region, topic, source, or publication date."""

    items: List[SourceCitation]
    passages: List[str]
    total: int


class AssistantChatRequest(BaseModel):
    """Request payload for sending a question to the RAG farming assistant."""

    conversation_id: Optional[UUID] = None
    farm_id: Optional[UUID] = None
    message: str = Field(..., min_length=2, max_length=2000)
    language: AssistantLanguage = "en"

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Question must contain at least 2 characters")
        return cleaned


class AssistantMessagePayload(BaseModel):
    """Structured AI response enforcing safety, citations, and uncertainty reporting."""

    id: UUID
    conversation_id: UUID
    sender_role: Literal["user", "assistant", "system"]
    content: str
    recommendations: List[str] = []
    warnings: List[str] = []
    uncertainty: str = ""
    educational_vs_specific_note: str = ""
    consult_expert_recommended: bool = False
    sources: List[SourceCitation] = []
    model_name: Optional[str] = None
    created_at: datetime


class AssistantChatResponse(BaseModel):
    """Response returned by POST /api/v1/assistant/chat."""

    conversation_id: UUID
    title: str
    language: AssistantLanguage
    user_message_id: UUID
    message: AssistantMessagePayload
    context_gaps: List[str] = []


class AssistantConversationSummary(BaseModel):
    """Conversation list item owned by the authenticated farmer."""

    id: UUID
    farm_id: Optional[UUID] = None
    title: str
    language: AssistantLanguage
    is_archived: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AssistantConversationListResponse(BaseModel):
    """List of farmer-owned AI conversations."""

    items: List[AssistantConversationSummary]
    total: int


class AssistantConversationDetailResponse(BaseModel):
    """Full conversation thread with structured assistant messages."""

    conversation: AssistantConversationSummary
    messages: List[AssistantMessagePayload]
