import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError, ServiceUnavailableError
from app.core.logging import get_logger
from app.core.security import AuthenticatedUser
from app.models.assistant import AIConversation, AIMessage
from app.models.user_profile import UserProfile
from app.rag.llm import StructuredLLMOutput, generate_structured_rag_answer
from app.rag.retriever import RetrievedChunk, retrieve_relevant_chunks
from app.repositories.base import UserOwnedRepository
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantConversationDetailResponse,
    AssistantConversationSummary,
    AssistantMessagePayload,
    SourceCitation,
)
from app.services.farm_memory_service import build_authorized_farm_memory
from app.services.localization_service import localize_texts

logger = get_logger(__name__)

SERIOUS_PROBLEM_KEYWORDS = (
    "disease",
    "rot",
    "wilt",
    "blast",
    "koleroga",
    "yellow leaf",
    "borer",
    "pest",
    "infestation",
    "fungus",
    "fungal",
    "dying",
    "pesticide",
    "dosage",
    "spray",
)


def _apply_safety_guardrails(
    question: str,
    llm_output: StructuredLLMOutput,
    context_gaps: List[str],
    language: str,
    settings: Optional[Settings] = None,
) -> StructuredLLMOutput:
    """Enforce deterministic AI safety notices, uncertainty flags, and expert warnings."""
    warnings = list(llm_output.warnings)
    q_lower = question.lower()
    is_serious_topic = any(kw in q_lower for kw in SERIOUS_PROBLEM_KEYWORDS)

    consult_expert = llm_output.consult_expert_recommended or is_serious_topic
    if is_serious_topic:
        if language == "kn":
            expert_msg = "ಗಂಭೀರ ಬೆಳೆ ರೋಗ/ಕೀಟ ಸಮಸ್ಯೆಗಳಿಗೆ ಹತ್ತಿರದ ಕರ್ನಾಟಕ KVK ಅಥವಾ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದ (RSK) ಕೃಷಿ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ. ಅನುಮೋದಿತ ಪ್ರಮಾಣದ ಬಗ್ಗೆ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ."
        else:
            base_expert_msg = "Consult your nearest Krishi Vigyan Kendra (KVK) or agricultural extension specialist before applying chemical pesticides or fungicides."
            expert_msg = (
                localize_texts([base_expert_msg], language, settings)[0]
                if language != "en" and settings is not None
                else base_expert_msg
            )
        if expert_msg not in warnings:
            warnings.append(expert_msg)

    uncertainty_parts = [llm_output.uncertainty.strip()] if llm_output.uncertainty.strip() else []
    gap_notes = {
        "no_registered_farms": "No farm parcels are registered yet, so guidance is general rather than plot-specific.",
        "no_soil_records": "No Soil Health Card / soil test records are saved; nutrient guidance cannot be calibrated to your soil.",
        "weather_unavailable": "Live weather forecast data is currently unavailable; verify local rainfall before spraying or fertilizing.",
        "market_prices_unavailable": "Live APMC market prices are currently unavailable; check official Agmarknet/e-NAM portals for today's rates.",
    }
    gap_messages = [gap_notes[g] for g in context_gaps if g in gap_notes]
    if gap_messages and language != "en" and settings is not None:
        gap_messages = localize_texts(gap_messages, language, settings)
    for note in gap_messages:
        if note and note not in uncertainty_parts:
            uncertainty_parts.append(note)

    default_edu = (
        "General agricultural guidance is based on ICAR/agricultural university publications; "
        "farm-specific notes reflect only your saved AGRONEX records."
    )
    if not llm_output.educational_vs_specific_note.strip() and language != "en" and settings is not None:
        default_edu = localize_texts([default_edu], language, settings)[0]
    edu_note = llm_output.educational_vs_specific_note.strip() or default_edu

    return StructuredLLMOutput(
        answer=llm_output.answer,
        recommendations=llm_output.recommendations,
        warnings=warnings,
        uncertainty=" ".join(uncertainty_parts),
        educational_vs_specific_note=edu_note,
        consult_expert_recommended=consult_expert,
    )


def _ensure_profile_row(current_user: AuthenticatedUser, db: Session, language: str) -> uuid.UUID:
    user_uuid = uuid.UUID(current_user.user_id)
    if db.get(UserProfile, user_uuid) is None:
        fallback_name = (current_user.email.split("@")[0] if current_user.email else "Farmer")
        db.add(
            UserProfile(
                id=user_uuid,
                full_name=fallback_name,
                email=current_user.email,
                preferred_language=language,
                onboarding_completed=False,
            )
        )
        db.flush()
    return user_uuid


def _serialize_message(msg: AIMessage) -> AssistantMessagePayload:
    meta: Dict[str, Any] = msg.citations if isinstance(msg.citations, dict) else {}
    raw_sources = meta.get("sources", [])
    return AssistantMessagePayload(
        id=msg.id,
        conversation_id=msg.conversation_id,
        sender_role=msg.sender_role,
        content=msg.content,
        recommendations=meta.get("recommendations", []),
        warnings=meta.get("warnings", []),
        uncertainty=meta.get("uncertainty", ""),
        educational_vs_specific_note=meta.get("educational_vs_specific_note", ""),
        consult_expert_recommended=bool(meta.get("consult_expert_recommended", False)),
        sources=[SourceCitation(**s) for s in raw_sources],
        model_name=msg.model_name,
        created_at=msg.created_at,
    )


def chat_with_assistant(
    current_user: AuthenticatedUser,
    payload: AssistantChatRequest,
    db: Session,
    settings: Settings,
) -> AssistantChatResponse:
    """Process a farmer's question through Farm Memory + RAG retrieval + safety-guarded LLM."""
    user_uuid = _ensure_profile_row(current_user, db, payload.language)
    conv_repo = UserOwnedRepository(AIConversation, db)

    existing_conv: Optional[AIConversation] = None
    history_rows: List[Dict[str, str]] = []
    if payload.conversation_id is not None:
        existing_conv = conv_repo.get_owned_or_raise(payload.conversation_id, user_uuid)
        prior_msgs = list(
            db.scalars(
                select(AIMessage)
                .where(
                    AIMessage.conversation_id == existing_conv.id,
                    AIMessage.user_id == user_uuid,
                )
                .order_by(AIMessage.created_at.asc())
            ).all()
        )
        history_rows = [
            {"sender_role": m.sender_role, "content": m.content} for m in prior_msgs
        ]

    farm_memory = build_authorized_farm_memory(
        user_uuid=user_uuid,
        db=db,
        settings=settings,
        farm_id=payload.farm_id,
    )
    try:
        retrieved: List[RetrievedChunk] = retrieve_relevant_chunks(
            query=payload.message,
            db=db,
            settings=settings,
            crop_hints=farm_memory.get("crop_hints", []),
            top_k=4,
        )
    except AppError:
        raise
    except Exception as exc:
        logger.warning("RAG knowledge retrieval failed: %s", exc.__class__.__name__)
        raise ServiceUnavailableError(
            message="AI Assistant could not retrieve agricultural knowledge sources right now. Please try again.",
            code="ai_rag_retrieval_error",
        ) from exc

    raw_llm = generate_structured_rag_answer(
        question=payload.message,
        farm_memory=farm_memory,
        retrieved_chunks=retrieved,
        history=history_rows,
        language=payload.language,
        settings=settings,
    )
    safe_llm = _apply_safety_guardrails(
        question=payload.message,
        llm_output=raw_llm,
        context_gaps=farm_memory.get("context_gaps", []),
        language=payload.language,
        settings=settings,
    )

    if existing_conv is None:
        title_snippet = payload.message[:58].strip()
        if len(payload.message) > 58:
            title_snippet += "..."
        existing_conv = AIConversation(
            user_id=user_uuid,
            farm_id=payload.farm_id,
            title=title_snippet,
            language=payload.language,
        )
        db.add(existing_conv)
        db.flush()
    elif existing_conv.language != payload.language:
        existing_conv.language = payload.language

    user_msg = AIMessage(
        user_id=user_uuid,
        conversation_id=existing_conv.id,
        sender_role="user",
        content=payload.message,
    )
    sources_dicts = [
        {
            "source_document": c.source_document,
            "source_title": c.source_title,
            "authority": c.authority,
            "crop_topic": c.crop_topic,
            "region": c.region,
            "topic": c.topic,
            "publication_date": c.publication_date,
            "source_url": c.source_url,
            "score": c.score,
            "retrieval_mode": c.retrieval_mode,
        }
        for c in retrieved
    ]
    assistant_msg = AIMessage(
        user_id=user_uuid,
        conversation_id=existing_conv.id,
        sender_role="assistant",
        content=safe_llm.answer,
        model_name=settings.LLM_MODEL,
        citations={
            "sources": sources_dicts,
            "recommendations": safe_llm.recommendations,
            "warnings": safe_llm.warnings,
            "uncertainty": safe_llm.uncertainty,
            "educational_vs_specific_note": safe_llm.educational_vs_specific_note,
            "consult_expert_recommended": safe_llm.consult_expert_recommended,
        },
    )
    db.add_all([user_msg, assistant_msg])
    db.commit()
    db.refresh(existing_conv)
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return AssistantChatResponse(
        conversation_id=existing_conv.id,
        title=existing_conv.title,
        language=existing_conv.language,
        user_message_id=user_msg.id,
        message=_serialize_message(assistant_msg),
        context_gaps=farm_memory.get("context_gaps", []),
    )


def list_conversations_for_user(
    current_user: AuthenticatedUser,
    db: Session,
    include_archived: bool = False,
    offset: int = 0,
    limit: int = 30,
) -> List[AssistantConversationSummary]:
    """List conversations belonging strictly to the authenticated farmer."""
    user_uuid = uuid.UUID(current_user.user_id)
    stmt = select(AIConversation).where(AIConversation.user_id == user_uuid)
    if not include_archived:
        stmt = stmt.where(AIConversation.is_archived == False)  # noqa: E712
    stmt = stmt.order_by(AIConversation.updated_at.desc()).offset(offset).limit(limit)
    rows = list(db.scalars(stmt).all())
    return [AssistantConversationSummary.model_validate(row) for row in rows]


def get_conversation_detail_for_user(
    conversation_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> AssistantConversationDetailResponse:
    """Return full message thread for a farmer-owned conversation."""
    user_uuid = uuid.UUID(current_user.user_id)
    conv = UserOwnedRepository(AIConversation, db).get_owned_or_raise(conversation_id, user_uuid)
    msgs = list(
        db.scalars(
            select(AIMessage)
            .where(
                AIMessage.conversation_id == conv.id,
                AIMessage.user_id == user_uuid,
            )
            .order_by(AIMessage.created_at.asc())
        ).all()
    )
    return AssistantConversationDetailResponse(
        conversation=AssistantConversationSummary.model_validate(conv),
        messages=[_serialize_message(m) for m in msgs],
    )


def delete_conversation_for_user(
    conversation_id: uuid.UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> None:
    """Delete a conversation after verifying farmer ownership."""
    UserOwnedRepository(AIConversation, db).delete_for_user(
        conversation_id, uuid.UUID(current_user.user_id)
    )
