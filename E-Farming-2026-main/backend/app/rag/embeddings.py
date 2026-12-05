from typing import List, Optional

import httpx

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def generate_embedding(text: str, settings: Settings) -> Optional[List[float]]:
    """Generate a dense embedding vector using the configured backend-only LLM_API_KEY.

    Returns None when LLM_API_KEY is not configured so callers can fall back to
    lexical retrieval without fabricating vector embeddings.
    """
    if not settings.LLM_API_KEY:
        return None

    model = (settings.EMBEDDING_MODEL or "gemini-embedding-001").strip()
    if model.startswith("models/"):
        model = model[len("models/") :]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent"

    try:
        response = httpx.post(
            url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": settings.LLM_API_KEY,
            },
            json={
                "model": f"models/{model}",
                "content": {"parts": [{"text": text[:8000]}]},
                "outputDimensionality": 768,
            },
            timeout=15.0,
        )
        response.raise_for_status()
        values = response.json().get("embedding", {}).get("values")
        if isinstance(values, list) and values:
            return [float(v) for v in values]
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Embedding API call failed: %s", exc.__class__.__name__)
    return None
