from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limit
from app.core.security import AuthenticatedUser, get_current_user
from app.schemas.common import ErrorResponse
from app.schemas.voice import (
    AdvisoryTranslateRequest,
    AdvisoryTranslateResponse,
    SupportedLanguagesResponse,
    VoiceSTTResponse,
    VoiceTTSRequest,
)
from app.services.localization_service import localize_texts
from app.services.voice_service import (
    get_supported_languages_info,
    synthesize_speech,
    transcribe_audio,
)

router = APIRouter(prefix="/voice", tags=["voice"])


@router.get(
    "/languages",
    response_model=SupportedLanguagesResponse,
    summary="List Supported AGRONEX Languages & Voice Capabilities",
)
def list_supported_languages(
    settings: Settings = Depends(get_settings),
) -> SupportedLanguagesResponse:
    """Return the 12 supported languages with native script names and voice support metadata."""
    return get_supported_languages_info(settings=settings)


@router.post(
    "/stt",
    response_model=VoiceSTTResponse,
    dependencies=[Depends(rate_limit("voice_stt", max_requests=30, window_seconds=60))],
    responses={
        401: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Speech-to-Text Transcription",
)
async def speech_to_text(
    audio: UploadFile = File(...),
    language: Optional[str] = Form(default="en"),
    _current_user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> VoiceSTTResponse:
    """Transcribe recorded farmer audio in the selected language for review before sending."""
    raw_bytes = await audio.read()
    return await run_in_threadpool(
        transcribe_audio,
        audio_bytes=raw_bytes,
        mime_type=audio.content_type,
        filename=audio.filename,
        language=language,
        settings=settings,
    )


@router.post(
    "/tts",
    dependencies=[Depends(rate_limit("voice_tts", max_requests=30, window_seconds=60))],
    responses={
        401: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Text-to-Speech Synthesis",
)
def text_to_speech(
    payload: VoiceTTSRequest,
    _current_user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Synthesize AI farming advisory text into natural-sounding WAV speech."""
    wav_bytes, lang_code = synthesize_speech(
        text=payload.text,
        language=payload.language,
        settings=settings,
    )
    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={
            "X-Language-Code": lang_code,
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/translate",
    response_model=AdvisoryTranslateResponse,
    dependencies=[Depends(rate_limit("voice_translate", max_requests=40, window_seconds=60))],
    responses={401: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Translate Agricultural Advisories to Farmer Language",
)
def translate_advisories(
    payload: AdvisoryTranslateRequest,
    _current_user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> AdvisoryTranslateResponse:
    """Translate farming advisories into the farmer's selected language."""
    return AdvisoryTranslateResponse(
        language=payload.language,
        translations=localize_texts(payload.texts, payload.language, settings),
    )
