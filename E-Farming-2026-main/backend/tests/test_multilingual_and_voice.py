import base64
import io
import json
import time
import uuid
import wave

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.languages import SUPPORTED_LANGUAGE_CODES
from app.core.rate_limit import rate_limiter
from app.database.session import get_db
from app.main import app
from app.models import Base, UserProfile
from app.services.voice_service import split_tts_chunks

client = TestClient(app)

JWT_SECRET = "test-supabase-jwt-secret-at-least-32-bytes"
SUPABASE_URL = "https://voice-test.supabase.co"


def _make_token(user_id: str, email: str) -> str:
    return jwt.encode(
        {
            "sub": user_id,
            "email": email,
            "role": "authenticated",
            "aud": "authenticated",
            "iss": f"{SUPABASE_URL}/auth/v1",
            "exp": int(time.time()) + 600,
        },
        JWT_SECRET,
        algorithm="HS256",
    )


def _make_sample_wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(b"\x00\x00" * 1200)
    return buf.getvalue()


@pytest.fixture()
def voice_env():
    rate_limiter.clear()
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    farmer_id = "cccccccc-3333-3333-3333-333333333333"
    settings = Settings(
        _env_file=None,
        SUPABASE_URL=SUPABASE_URL,
        SUPABASE_JWT_SECRET=JWT_SECRET,
        SUPABASE_JWT_AUDIENCE="authenticated",
        LLM_PROVIDER="gemini",
        LLM_MODEL="gemini-3.5-flash-lite",
        LLM_API_KEY="test-voice-secret-key",
        VOICE_PROVIDER="gemini",
        VOICE_STT_MODEL="gemini-3.5-flash-lite",
        VOICE_TTS_MODEL="gemini-3.8-flash-lite-tts",
    )

    with TestingSession() as db:
        db.add(
            UserProfile(
                id=uuid.UUID(farmer_id),
                full_name="Ramesh Naik",
                email="ramesh@india.example",
                preferred_language="hi",
                state="Karnataka",
                district="Belagavi",
                village="Gokak",
                farming_experience_years=12,
                onboarding_completed=True,
            )
        )
        db.commit()

    def _get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        yield {
            "headers": {"Authorization": f"Bearer {_make_token(farmer_id, 'ramesh@india.example')}"}
        }
    finally:
        rate_limiter.clear()
        app.dependency_overrides.clear()
        engine.dispose()


def test_supported_12_languages_and_profile_persistence(voice_env) -> None:
    """Verify 12 native-script languages and persistence of preferred_language in farmer profile."""
    lang_res = client.get("/api/v1/voice/languages")
    assert lang_res.status_code == 200
    langs = lang_res.json()["languages"]
    assert [l["code"] for l in langs] == list(SUPPORTED_LANGUAGE_CODES)
    assert len(langs) == 12
    assert any(l["code"] == "hi" and l["native_name"] == "हिन्दी" for l in langs)
    assert any(l["code"] == "as" and l["native_name"] == "অসমীয়া" for l in langs)

    headers = voice_env["headers"]
    for code in ("te", "ta", "ml", "mr", "gu", "bn", "pa", "or", "as", "kn", "hi", "en"):
        upd = client.put(
            "/api/v1/profile",
            headers=headers,
            json={
                "full_name": "Ramesh Naik",
                "preferred_language": code,
                "state": "Karnataka",
                "district": "Belagavi",
                "village": "Gokak",
                "farming_experience_years": 12,
            },
        )
        assert upd.status_code == 200
        assert upd.json()["preferred_language"] == code

        me = client.get("/api/v1/profile", headers=headers)
        assert me.status_code == 200
        assert me.json()["preferred_language"] == code


def test_multilingual_assistant_prompt_and_localization(voice_env, monkeypatch) -> None:
    """Verify assistant enforces target language in Gemini instructions and localizes advisories."""
    headers = voice_env["headers"]
    captured_bodies = []
    req = httpx.Request("POST", "https://generativelanguage.googleapis.com/v1beta/models/x:generateContent")

    def fake_post(url, headers=None, json=None, timeout=None):
        captured_bodies.append(json)
        sys_txt = json["systemInstruction"]["parts"][0]["text"]
        if "agricultural translator" in sys_txt:
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": '{"translations": ["अभी कोई खेत दर्ज नहीं है।", "संदर्भ नोट।"]}'
                                    }
                                ]
                            }
                        }
                    ]
                },
                request=req,
            )
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": '{"answer": "रागी के लिए लाल दोमट मिट्टी अच्छी होती है।", "recommendations": ["जून-जुलाई में बुवाई करें"], "warnings": [], "uncertainty": "", "educational_vs_specific_note": "सामान्य कृषि जानकारी", "consult_expert_recommended": false}'
                                }
                            ]
                        }
                    }
                ]
            },
            request=req,
        )

    monkeypatch.setattr(httpx, "post", fake_post)

    res = client.post(
        "/api/v1/assistant/chat",
        headers=headers,
        json={"message": "रागी की खेती कैसे करें?", "language": "hi"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["language"] == "hi"
    assert "रागी" in body["message"]["content"]
    assert any("Hindi" in b["systemInstruction"]["parts"][0]["text"] for b in captured_bodies)

    # Also test /crops/catalog?language=hi
    cat = client.get("/api/v1/crops/catalog?language=hi")
    assert cat.status_code == 200


def test_voice_stt_and_tts_chunking_and_errors(voice_env, monkeypatch) -> None:
    """Verify STT transcription, multi-chunk WAV TTS synthesis, and safe error handling."""
    headers = voice_env["headers"]
    sample_wav = _make_sample_wav()
    b64_wav = base64.b64encode(sample_wav).decode("ascii")
    req = httpx.Request("POST", "https://generativelanguage.googleapis.com/v1beta/models/x:generateContent")

    # 1. TTS splits long text properly and merges into valid WAV bytes
    long_text = ("रागी की बुवाई जून में करें। " * 35).strip()
    chunks = split_tts_chunks(long_text)
    assert len(chunks) >= 2

    tts_calls = {"count": 0}

    def fake_tts_post(*args, **kwargs):
        tts_calls["count"] += 1
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [{"inlineData": {"mimeType": "audio/wav", "data": b64_wav}}]
                        }
                    }
                ]
            },
            request=req,
        )

    monkeypatch.setattr(httpx, "post", fake_tts_post)
    tts_res = client.post(
        "/api/v1/voice/tts",
        headers=headers,
        json={"text": long_text, "language": "hi"},
    )
    assert tts_res.status_code == 200
    assert tts_res.headers["content-type"] == "audio/wav"
    assert tts_res.headers["x-language-code"] == "hi"
    assert tts_res.content[:4] == b"RIFF"
    assert tts_calls["count"] == len(chunks)

    # 2. STT returns transcript for supported audio upload
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **kw: httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "रागी की बुवाई कब करें?"}]}}]},
            request=req,
        ),
    )
    stt_res = client.post(
        "/api/v1/voice/stt",
        headers=headers,
        data={"language": "hi"},
        files={"audio": ("voice.wav", sample_wav, "audio/wav")},
    )
    assert stt_res.status_code == 200
    assert stt_res.json()["transcript"] == "रागी की बुवाई कब करें?"
    assert stt_res.json()["language"] == "hi"

    # 3. Invalid audio format -> 422 validation error
    bad_fmt = client.post(
        "/api/v1/voice/stt",
        headers=headers,
        data={"language": "hi"},
        files={"audio": ("bad.txt", b"hello", "text/plain")},
    )
    assert bad_fmt.status_code == 422

    # 4. Timeout on STT -> 503 voice_timeout without leaking API key
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: (_ for _ in ()).throw(httpx.ReadTimeout("timeout")))
    timeout_res = client.post(
        "/api/v1/voice/stt",
        headers=headers,
        data={"language": "kn"},
        files={"audio": ("voice.wav", sample_wav, "audio/wav")},
    )
    assert timeout_res.status_code == 503
    assert timeout_res.json()["error"]["code"] == "voice_timeout"
    assert "test-voice-secret-key" not in timeout_res.text
