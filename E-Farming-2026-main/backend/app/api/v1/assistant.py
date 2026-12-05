from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limit
from app.core.security import AuthenticatedUser, get_current_user
from app.database.session import get_db
from app.rag.retriever import retrieve_relevant_chunks
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantConversationDetailResponse,
    AssistantConversationListResponse,
    KnowledgeSearchResponse,
    SourceCitation,
)
from app.schemas.common import ErrorResponse
from app.services.assistant_service import (
    chat_with_assistant,
    delete_conversation_for_user,
    get_conversation_detail_for_user,
    list_conversations_for_user,
)

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post(
    "/chat",
    response_model=AssistantChatResponse,
    dependencies=[Depends(rate_limit("assistant_chat", max_requests=30, window_seconds=60))],
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Chat with RAG Farming Assistant",
)
def post_assistant_chat(
    payload: AssistantChatRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AssistantChatResponse:
    """Answer a farmer's question using authorized farm memory + verified agricultural KB."""
    return chat_with_assistant(
        current_user=current_user,
        payload=payload,
        db=db,
        settings=settings,
    )


@router.get(
    "/conversations",
    response_model=AssistantConversationListResponse,
    responses={401: {"model": ErrorResponse}},
    summary="List AI Assistant Conversations",
)
def list_conversations(
    include_archived: bool = Query(default=False),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssistantConversationListResponse:
    """Return AI conversations owned by the authenticated farmer."""
    items = list_conversations_for_user(
        current_user=current_user,
        db=db,
        include_archived=include_archived,
        offset=offset,
        limit=limit,
    )
    return AssistantConversationListResponse(items=items, total=len(items))


@router.get(
    "/conversations/{conversation_id}",
    response_model=AssistantConversationDetailResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
    summary="Get Conversation History",
)
def get_conversation_detail(
    conversation_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssistantConversationDetailResponse:
    """Fetch full message history for a farmer-owned conversation."""
    return get_conversation_detail_for_user(
        conversation_id=conversation_id,
        current_user=current_user,
        db=db,
    )


@router.get(
    "/knowledge",
    response_model=KnowledgeSearchResponse,
    summary="Search Organized Agricultural Knowledge Base",
)
def search_knowledge_base(
    q: str = Query(default=""),
    crop: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    topic: Optional[str] = Query(default=None),
    source: Optional[str] = Query(default=None),
    publication_date: Optional[str] = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> KnowledgeSearchResponse:
    """Retrieve verified ICAR/KVK/LRI knowledge chunks filtered by crop, region, topic, source, and date."""
    chunks = retrieve_relevant_chunks(
        query=q,
        db=db,
        settings=settings,
        crop=crop,
        region=region,
        topic=topic,
        source=source,
        publication_date=publication_date,
        top_k=limit,
    )
    return KnowledgeSearchResponse(
        items=[
            SourceCitation(
                source_document=c.source_document,
                source_title=c.source_title,
                authority=c.authority,
                crop_topic=c.crop_topic,
                region=c.region,
                topic=c.topic,
                publication_date=c.publication_date,
                source_url=c.source_url,
                score=c.score,
                retrieval_mode=c.retrieval_mode,
            )
            for c in chunks
        ],
        passages=[c.content for c in chunks],
        total=len(chunks),
    )


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
    summary="Delete Conversation",
)
def delete_conversation(
    conversation_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a conversation thread owned by the authenticated farmer."""
    delete_conversation_for_user(
        conversation_id=conversation_id,
        current_user=current_user,
        db=db,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
