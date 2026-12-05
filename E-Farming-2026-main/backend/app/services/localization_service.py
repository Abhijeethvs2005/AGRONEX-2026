import json
import threading
import time
from typing import Dict, List, Sequence

import httpx

from app.core.config import Settings
from app.core.languages import get_language_spec, normalize_language_code
from app.core.logging import get_logger
from app.rag.llm import GEMINI_API_BASE, _extract_response_text

logger = get_logger(__name__)

_CACHE_LOCK = threading.Lock()
_TRANSLATION_CACHE: Dict[str, str] = {}
_MAX_CACHE_SIZE = 1000
_TRANSIENT_STATUS_CODES = {502, 503, 504}


def _cache_key(lang: str, text: str) -> str:
    return f"{lang}:{text}"


def localize_texts(
    texts: Sequence[str],
    target_language: str | None,
    settings: Settings,
) -> List[str]:
    """Translate short agricultural advisories into the farmer's selected language via Gemini.

    Returns original texts immediately for English or when LLM_API_KEY is unset/unavailable.
    """
    lang_code = normalize_language_code(target_language, default="en")
    if lang_code == "en" or not texts:
        return list(texts)

    results = list(texts)
    missing_indices: List[int] = []
    missing_texts: List[str] = []

    with _CACHE_LOCK:
        for idx, item in enumerate(results):
            clean = (item or "").strip()
            if not clean:
                continue
            cached = _TRANSLATION_CACHE.get(_cache_key(lang_code, clean))
            if cached is not None:
                results[idx] = cached
            else:
                missing_indices.append(idx)
                missing_texts.append(clean)

    if not missing_texts or not settings.LLM_API_KEY:
        return results

    lang_spec = get_language_spec(lang_code)
    model = (settings.LLM_MODEL or "gemini-3.5-flash-lite").strip()
    if model.startswith("models/"):
        model = model[len("models/") :]
    url = f"{GEMINI_API_BASE}/{model}:generateContent"

    system_prompt = (
        f"You are an agricultural translator for Indian farmers. Translate each item in the JSON array "
        f"into simple, natural, everyday {lang_spec.english_name} ({lang_spec.native_name}, {lang_spec.script_name} script). "
        "Keep numbers, units, crop names, and safety warnings accurate. Never invent new advice or facts. "
        'Return valid JSON object: {"translations": ["..."]} with the exact same length and order.'
    )

    try:
        request_body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": json.dumps(missing_texts, ensure_ascii=False)}],
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
                "responseSchema": {
                    "type": "OBJECT",
                    "properties": {
                        "translations": {
                            "type": "ARRAY",
                            "items": {"type": "STRING"},
                        }
                    },
                    "required": ["translations"],
                },
            },
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": settings.LLM_API_KEY,
        }
        response: httpx.Response | None = None
        for attempt in range(2):
            response = httpx.post(
                url,
                headers=headers,
                json=request_body,
                timeout=25.0,
            )
            if response.status_code in _TRANSIENT_STATUS_CODES and attempt == 0:
                time.sleep(0.6)
                continue
            break

        assert response is not None
        response.raise_for_status()
        raw_text = _extract_response_text(response.json())
        parsed = json.loads(raw_text)
        translated = parsed.get("translations") if isinstance(parsed, dict) else None
        if isinstance(translated, list) and len(translated) == len(missing_texts):
            with _CACHE_LOCK:
                if len(_TRANSLATION_CACHE) > _MAX_CACHE_SIZE:
                    _TRANSLATION_CACHE.clear()
                for orig_idx, orig_text, tr_text in zip(missing_indices, missing_texts, translated):
                    tr_clean = str(tr_text or "").strip()
                    if tr_clean:
                        results[orig_idx] = tr_clean
                        _TRANSLATION_CACHE[_cache_key(lang_code, orig_text)] = tr_clean
    except httpx.HTTPStatusError as exc:
        logger.warning("Advisory localization HTTP %s fallback", exc.response.status_code)
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("Advisory localization fallback (%s)", exc.__class__.__name__)

    return results
