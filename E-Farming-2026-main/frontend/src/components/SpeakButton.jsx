import { Loader2, Pause, Play, RotateCcw, Volume2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { useLanguage } from "../context/LanguageContext";
import { synthesizeSpeechAudio } from "../services/voiceService";
import { clearActiveAudio, registerActiveAudio } from "../utils/audioPlayerManager";

/**
 * Accessible speaker/listen control with Play, Pause, Resume, Replay, and loading/error states.
 * Uses backend /api/v1/voice/tts first and falls back to browser speechSynthesis only if needed.
 */
export function SpeakButton({ text, language, compact = false }) {
  const { language: ctxLanguage, languageMeta, t } = useLanguage();
  const activeLang = language || ctxLanguage;

  const [state, setState] = useState("idle"); // idle | loading | playing | paused | ended
  const [error, setError] = useState("");
  const [usingBrowserFallback, setUsingBrowserFallback] = useState(false);

  const audioRef = useRef(null);
  const objectUrlRef = useRef(null);
  const cachedKeyRef = useRef("");

  const stopPlayback = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    if (usingBrowserFallback && typeof window !== "undefined" && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    setState("idle");
  }, [usingBrowserFallback]);

  useEffect(() => {
    return () => {
      clearActiveAudio(stopPlayback);
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
      if (objectUrlRef.current) {
        URL.revokeObjectURL(objectUrlRef.current);
        objectUrlRef.current = null;
      }
    };
  }, [stopPlayback]);

  // Reset cached audio if text or language changes
  useEffect(() => {
    const key = `${activeLang}:${text}`;
    if (cachedKeyRef.current && cachedKeyRef.current !== key) {
      stopPlayback();
      if (objectUrlRef.current) {
        URL.revokeObjectURL(objectUrlRef.current);
        objectUrlRef.current = null;
      }
      audioRef.current = null;
      cachedKeyRef.current = "";
    }
  }, [activeLang, text, stopPlayback]);

  const tryBrowserSpeechFallback = (cleanText) => {
    if (typeof window === "undefined" || !window.speechSynthesis) return false;
    const targetBcp = (languageMeta?.bcp47 || "en-IN").toLowerCase();
    const voices = window.speechSynthesis.getVoices() || [];
    const matchingVoice = voices.find((v) =>
      v.lang?.toLowerCase().startsWith(activeLang),
    );
    if (!matchingVoice && activeLang !== "en") {
      return false;
    }
    const utter = new SpeechSynthesisUtterance(cleanText);
    utter.lang = targetBcp;
    if (matchingVoice) utter.voice = matchingVoice;
    utter.onend = () => {
      setState("ended");
      clearActiveAudio(stopPlayback);
    };
    utter.onerror = () => {
      setState("idle");
      setError(t("voice.ttsFailed"));
    };
    setUsingBrowserFallback(true);
    registerActiveAudio(stopPlayback);
    setState("playing");
    window.speechSynthesis.speak(utter);
    return true;
  };

  const handlePlayOrToggle = async () => {
    const cleanText = (text || "").trim();
    if (!cleanText) return;
    setError("");

    if (state === "playing") {
      if (usingBrowserFallback && window.speechSynthesis) {
        window.speechSynthesis.pause();
      } else if (audioRef.current) {
        audioRef.current.pause();
      }
      setState("paused");
      return;
    }

    if (state === "paused") {
      registerActiveAudio(stopPlayback);
      if (usingBrowserFallback && window.speechSynthesis) {
        window.speechSynthesis.resume();
      } else if (audioRef.current) {
        await audioRef.current.play();
      }
      setState("playing");
      return;
    }

    if (audioRef.current && cachedKeyRef.current === `${activeLang}:${cleanText}`) {
      registerActiveAudio(stopPlayback);
      audioRef.current.currentTime = 0;
      await audioRef.current.play();
      setState("playing");
      return;
    }

    setState("loading");
    setUsingBrowserFallback(false);
    try {
      const audioBlob = await synthesizeSpeechAudio(cleanText, activeLang);
      if (objectUrlRef.current) {
        URL.revokeObjectURL(objectUrlRef.current);
      }
      const url = URL.createObjectURL(audioBlob);
      objectUrlRef.current = url;
      const audio = new Audio(url);
      audio.onended = () => {
        setState("ended");
        clearActiveAudio(stopPlayback);
      };
      audio.onerror = () => {
        setState("idle");
        setError(t("voice.ttsFailed"));
        clearActiveAudio(stopPlayback);
      };
      audioRef.current = audio;
      cachedKeyRef.current = `${activeLang}:${cleanText}`;
      registerActiveAudio(stopPlayback);
      await audio.play();
      setState("playing");
    } catch (err) {
      if (!tryBrowserSpeechFallback(cleanText)) {
        setState("idle");
        setError(err?.message || t("voice.ttsFailed"));
      }
    }
  };

  const handleReplay = async () => {
    setError("");
    if (audioRef.current) {
      registerActiveAudio(stopPlayback);
      audioRef.current.currentTime = 0;
      await audioRef.current.play();
      setState("playing");
    } else {
      await handlePlayOrToggle();
    }
  };

  return (
    <div className="flex flex-wrap items-center gap-2">
      <button
        type="button"
        onClick={handlePlayOrToggle}
        disabled={state === "loading" || !text?.trim()}
        className={`inline-flex items-center gap-1.5 rounded-xl border border-agri-600/30 bg-agri-50 font-semibold text-forest-950 transition hover:bg-agri-100 disabled:cursor-not-allowed disabled:opacity-60 ${
          compact ? "px-2.5 py-1.5 text-[11px]" : "px-3.5 py-2 text-xs"
        }`}
      >
        {state === "loading" ? (
          <>
            <Loader2 className="h-3.5 w-3.5 animate-spin text-agri-700" />
            <span>{t("voice.generatingAudio")}</span>
          </>
        ) : state === "playing" ? (
          <>
            <Pause className="h-3.5 w-3.5 text-agri-700" />
            <span>{t("voice.pause")}</span>
          </>
        ) : state === "paused" ? (
          <>
            <Play className="h-3.5 w-3.5 text-agri-700" />
            <span>{t("voice.resume")}</span>
          </>
        ) : (
          <>
            <Volume2 className="h-3.5 w-3.5 text-agri-700" />
            <span>{t("voice.listen")}</span>
          </>
        )}
      </button>

      {(state === "playing" || state === "paused" || state === "ended") &&
        !usingBrowserFallback && (
          <button
            type="button"
            onClick={handleReplay}
            className={`inline-flex items-center gap-1 rounded-xl border border-border-subtle bg-white font-semibold text-slate-700 transition hover:bg-surface-canvas ${
              compact ? "px-2 py-1.5 text-[11px]" : "px-3 py-2 text-xs"
            }`}
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span>{t("voice.replay")}</span>
          </button>
        )}

      {error && <span className="text-[11px] font-medium text-rose-700">{error}</span>}
    </div>
  );
}
