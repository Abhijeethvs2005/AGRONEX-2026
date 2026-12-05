import base64
import io
import re
import time
import wave
from typing import List, Tuple

import httpx

from app.core.config import Settings
from app.core.exceptions import AppError, ServiceUnavailableError
from app.core.languages import (
    get_language_spec,
    list_language_dicts,
    normalize_language_code,
)
from app.core.logging import get_logger
from app.rag.llm import GEMINI_API_BASE, _extract_gemini_error_info, _extract_response_text
from app.schemas.voice import (
    SupportedLanguageItem,
    SupportedLanguagesResponse,
    VoiceSTTResponse,
)

logger = get_logger(__name__)

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_AUDIO_MIME_TYPES = {
    "audio/webm",
    "audio/wav",
    "audio/wave",
    "audio/x-wav",
    "audio/mp3",
    "audio/mpeg",
    "audio/ogg",
    "audio/mp4",
    "audio/aac",
    "audio/flac",
}
_TTS_CHUNK_MAX_CHARS = 550
_TRANSIENT_STATUS_CODES = {502, 503, 504}


def get_supported_languages_info(settings: Settings) -> SupportedLanguagesResponse:
    """Return the 12 supported Indian/English languages and active backend voice provider."""
    return SupportedLanguagesResponse(
        default_language="en",
        voice_provider=(settings.VOICE_PROVIDER or "gemini").strip().lower(),
        languages=[SupportedLanguageItem(**item) for item in list_language_dicts()],
    )


def _normalize_audio_mime(raw_mime: str | None, filename: str | None) -> str:
    base = (raw_mime or "").split(";")[0].strip().lower()
    if base in ALLOWED_AUDIO_MIME_TYPES:
        return "audio/wav" if base in {"audio/wave", "audio/x-wav"} else base
    ext = (filename or "").lower().rsplit(".", 1)[-1] if filename and "." in filename else ""
    ext_map = {
        "webm": "audio/webm",
        "wav": "audio/wav",
        "mp3": "audio/mpeg",
        "ogg": "audio/ogg",
        "m4a": "audio/mp4",
        "mp4": "audio/mp4",
        "aac": "audio/aac",
        "flac": "audio/flac",
    }
    if ext in ext_map:
        return ext_map[ext]
    raise AppError(
        message="Unsupported audio format. Please record using WAV, WebM, MP3, OGG, or M4A.",
        status_code=422,
        code="validation_error",
    )


def _map_voice_http_error(exc: httpx.HTTPStatusError, action: str) -> AppError:
    status_code = exc.response.status_code
    info = _extract_gemini_error_info(exc.response)
    err_status = info["status"].upper()
    err_reason = info["reason"].upper()
    err_msg_lower = info["message"].lower()

    logger.warning(
        "Voice %s HTTP %s (status=%s, reason=%s)",
        action,
        status_code,
        info["status"] or "unknown",
        info["reason"] or "none",
    )

    if status_code in (401, 403) or err_reason == "API_KEY_INVALID" or "api key" in err_msg_lower:
        return ServiceUnavailableError(
            message="Voice service authentication failed. Verify backend API credentials.",
            code="voice_invalid_api_key",
        )
    if status_code == 404 or err_status == "NOT_FOUND":
        return ServiceUnavailableError(
            message="Configured voice model is unavailable. Check VOICE_STT_MODEL / VOICE_TTS_MODEL in backend/.env.",
            code="voice_unsupported_model",
        )
    if status_code == 429 or err_status == "RESOURCE_EXHAUSTED" or "quota" in err_msg_lower:
        return AppError(
            message="Voice service rate limit or quota exceeded. Please wait a moment and try again.",
            status_code=429,
            code="voice_quota_exceeded",
            headers={"Retry-After": "20"},
        )
    return ServiceUnavailableError(
        message="Voice service is temporarily unavailable. You can still type or use browser speech fallback.",
        code="voice_provider_unavailable",
    )


def _post_with_retry(url: str, headers: dict, body: dict, timeout: float) -> httpx.Response:
    response: httpx.Response | None = None
    for attempt in range(2):
        response = httpx.post(url, headers=headers, json=body, timeout=timeout)
        if response.status_code in _TRANSIENT_STATUS_CODES and attempt == 0:
            time.sleep(0.6)
            continue
        break
    assert response is not None
    return response


def transcribe_audio(
    audio_bytes: bytes,
    mime_type: str | None,
    filename: str | None,
    language: str | None,
    settings: Settings,
) -> VoiceSTTResponse:
    """Convert farmer speech audio into editable text in the selected language."""
    if not audio_bytes:
        raise AppError("Audio recording is empty.", status_code=422, code="validation_error")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise AppError("Audio recording exceeds 10 MB limit.", status_code=422, code="validation_error")

    clean_mime = _normalize_audio_mime(mime_type, filename)
    lang_spec = get_language_spec(normalize_language_code(language))
    provider = (settings.VOICE_PROVIDER or "gemini").strip().lower()

    if provider == "bhashini":
        if not settings.BHASHINI_API_KEY or not settings.BHASHINI_USER_ID:
            raise ServiceUnavailableError(
                message="Bhashini STT credentials are not configured in backend/.env.",
                code="voice_not_configured",
            )
    elif provider == "google_cloud":
        if not settings.GOOGLE_CLOUD_SPEECH_API_KEY:
            raise ServiceUnavailableError(
                message="Google Cloud Speech API key is not configured in backend/.env.",
                code="voice_not_configured",
            )
    elif provider != "gemini":
        raise ServiceUnavailableError(
            message=f"Unsupported VOICE_PROVIDER '{settings.VOICE_PROVIDER}'.",
            code="voice_provider_unsupported",
        )

    if not settings.LLM_API_KEY:
        raise ServiceUnavailableError(
            message="Voice recognition requires LLM_API_KEY configured in backend/.env.",
            code="voice_not_configured",
        )

    model = (settings.VOICE_STT_MODEL or settings.LLM_MODEL or "gemini-3.5-flash-lite").strip()
    if model.startswith("models/"):
        model = model[len("models/") :]
    url = f"{GEMINI_API_BASE}/{model}:generateContent"

    prompt = (
        f"Transcribe the farmer's spoken audio accurately in {lang_spec.english_name} "
        f"({lang_spec.native_name}, {lang_spec.script_name} script). "
        "Return ONLY the transcribed words with natural punctuation. "
        "Do not translate, summarize, or add commentary. "
        "If no intelligible speech is audible, return an empty string."
    )
    encoded_audio = base64.b64encode(audio_bytes).decode("ascii")

    try:
        response = _post_with_retry(
            url=url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": settings.LLM_API_KEY,
            },
            body={
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {"text": prompt},
                            {"inlineData": {"mimeType": clean_mime, "data": encoded_audio}},
                        ],
                    }
                ],
                "generationConfig": {"temperature": 0.0},
            },
            timeout=35.0,
        )
        response.raise_for_status()
        transcript = _extract_response_text(response.json()).strip().strip('"')
        if not transcript:
            raise AppError(
                message="No clear speech was detected. Please speak closer to the microphone and try again.",
                status_code=422,
                code="voice_no_speech_detected",
            )
        return VoiceSTTResponse(
            transcript=transcript,
            language=lang_spec.code,  # type: ignore[arg-type]
            provider="gemini",
            model=model,
        )
    except AppError:
        raise
    except httpx.HTTPStatusError as exc:
        raise _map_voice_http_error(exc, action="stt") from exc
    except httpx.TimeoutException as exc:
        raise ServiceUnavailableError(
            message="Speech recognition timed out. Please try a shorter recording.",
            code="voice_timeout",
        ) from exc
    except httpx.HTTPError as exc:
        raise ServiceUnavailableError(
            message="Could not reach the speech recognition service.",
            code="voice_provider_unavailable",
        ) from exc
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("STT response parsing failed: %s", exc.__class__.__name__)
        raise AppError(
            message="Could not understand the recorded audio. Please speak clearly and try again.",
            status_code=422,
            code="voice_no_speech_detected",
        ) from exc


def split_tts_chunks(text: str, max_chars: int = _TTS_CHUNK_MAX_CHARS) -> List[str]:
    """Split long AI responses cleanly along sentence/line boundaries for reliable TTS."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= max_chars:
        return [cleaned]

    sentences = re.split(r"(?<=[.!?।॥\n])\s+", cleaned)
    chunks: List[str] = []
    current = ""

    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if len(current) + len(sent) + 1 <= max_chars:
            current = f"{current} {sent}".strip()
        else:
            if current:
                chunks.append(current)
            if len(sent) <= max_chars:
                current = sent
            else:
                words = sent.split(" ")
                buf = ""
                for w in words:
                    if len(buf) + len(w) + 1 <= max_chars:
                        buf = f"{buf} {w}".strip()
                    else:
                        if buf:
                            chunks.append(buf)
                        buf = w
                current = buf

    if current:
        chunks.append(current)
    return chunks


def _pcm_to_wav(pcm_bytes: bytes, sample_rate: int = 24000, channels: int = 1, sampwidth: int = 2) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


def _merge_wav_segments(segments: List[Tuple[bytes, str]]) -> bytes:
    """Concatenate one or more WAV/L16 audio chunks into a single playable WAV byte stream."""
    if not segments:
        raise ValueError("No audio segments returned")

    frames_out: List[bytes] = []
    params: Tuple[int, int, int] = (1, 2, 24000)

    for raw_bytes, mime in segments:
        mime_lower = (mime or "").lower()
        if raw_bytes[:4] == b"RIFF":
            with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
                params = (wf.getnchannels(), wf.getsampwidth(), wf.getframerate())
                frames_out.append(wf.readframes(wf.getnframes()))
        elif "l16" in mime_lower or "pcm" in mime_lower:
            rate_match = re.search(r"rate=(\d+)", mime_lower)
            rate = int(rate_match.group(1)) if rate_match else 24000
            params = (1, 2, rate)
            frames_out.append(raw_bytes)
        else:
            return raw_bytes

    out_buf = io.BytesIO()
    with wave.open(out_buf, "wb") as wf:
        wf.setnchannels(params[0])
        wf.setsampwidth(params[1])
        wf.setframerate(params[2])
        for frame_chunk in frames_out:
            wf.writeframes(frame_chunk)
    return out_buf.getvalue()


def synthesize_speech(
    text: str,
    language: str | None,
    settings: Settings,
) -> Tuple[bytes, str]:
    """Convert AI advisory text into natural-sounding audio/wav in the selected language."""
    if not settings.LLM_API_KEY:
        raise ServiceUnavailableError(
            message="Text-to-speech requires LLM_API_KEY configured in backend/.env.",
            code="voice_not_configured",
        )

    lang_spec = get_language_spec(normalize_language_code(language))
    model = (settings.VOICE_TTS_MODEL or "gemini-3.8-flash-lite-tts").strip()
    if model.startswith("models/"):
        model = model[len("models/") :]
    url = f"{GEMINI_API_BASE}/{model}:generateContent"
    voice_name = (settings.VOICE_TTS_VOICE or "Kore").strip()

    chunks = split_tts_chunks(text)
    segments: List[Tuple[bytes, str]] = []

    try:
        for chunk in chunks:
            response = _post_with_retry(
                url=url,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": settings.LLM_API_KEY,
                },
                body={
                    "contents": [
                        {
                            "parts": [
                                {
                                    "text": (
                                        f"Read this {lang_spec.english_name} ({lang_spec.native_name}) "
                                        f"farming advisory clearly and naturally:\n{chunk}"
                                    )
                                }
                            ]
                        }
                    ],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {
                            "voiceConfig": {
                                "prebuiltVoiceConfig": {"voiceName": voice_name}
                            }
                        },
                    },
                },
                timeout=35.0,
            )
            response.raise_for_status()
            payload = response.json()
            parts = payload.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            inline = next(
                (p.get("inlineData") for p in parts if isinstance(p, dict) and p.get("inlineData")),
                None,
            )
            if not inline or not inline.get("data"):
                raise ValueError("Gemini TTS response missing inline audio data")
            audio_chunk = base64.b64decode(inline["data"])
            mime = str(inline.get("mimeType") or "audio/wav")
            segments.append((audio_chunk, mime))

        merged_wav = _merge_wav_segments(segments)
        return merged_wav, lang_spec.code
    except AppError:
        raise
    except httpx.HTTPStatusError as exc:
        raise _map_voice_http_error(exc, action="tts") from exc
    except httpx.TimeoutException as exc:
        raise ServiceUnavailableError(
            message="Audio generation timed out. Please try again.",
            code="voice_timeout",
        ) from exc
    except httpx.HTTPError as exc:
        raise ServiceUnavailableError(
            message="Could not reach the voice synthesis service.",
            code="voice_provider_unavailable",
        ) from exc
    except (ValueError, KeyError, IndexError, TypeError, wave.Error) as exc:
        logger.warning("TTS synthesis processing failed: %s", exc.__class__.__name__)
        raise ServiceUnavailableError(
            message="Failed to generate playable speech audio.",
            code="voice_synthesis_failed",
        ) from exc
