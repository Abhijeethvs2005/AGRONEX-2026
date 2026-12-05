import { Loader2, Mic, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useLanguage } from "../context/LanguageContext";
import { transcribeSpeechAudio } from "../services/voiceService";

/**
 * Accessible microphone button for rural smartphone & desktop users.
 * Records audio -> sends to backend /api/v1/voice/stt -> populates editable text for review.
 * Falls back to browser SpeechRecognition only when MediaRecorder or backend STT fails.
 */
export function VoiceInputButton({
  language,
  disabled = false,
  onTranscript,
  onStatusChange,
  onError,
}) {
  const { language: ctxLanguage, languageMeta, t } = useLanguage();
  const activeLang = language || ctxLanguage;

  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);

  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const recognitionRef = useRef(null);

  const cleanupStream = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  };

  useEffect(() => {
    return () => {
      cleanupStream();
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {
          // ignore
        }
      }
    };
  }, []);

  const tryBrowserSpeechFallback = () => {
    const SpeechRecognition =
      typeof window !== "undefined" &&
      (window.SpeechRecognition || window.webkitSpeechRecognition);
    if (!SpeechRecognition) return false;

    const recognition = new SpeechRecognition();
    recognition.lang = languageMeta?.bcp47 || "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || "";
      if (transcript.trim()) {
        onTranscript?.(transcript.trim());
        onStatusChange?.(t("voice.reviewHint"));
      }
    };
    recognition.onerror = () => {
      onError?.(t("voice.micDenied"));
      setRecording(false);
    };
    recognition.onend = () => {
      setRecording(false);
    };

    recognitionRef.current = recognition;
    setRecording(true);
    onError?.("");
    onStatusChange?.(t("voice.listening"));
    recognition.start();
    return true;
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
      setRecording(false);
      return;
    }
    if (recognitionRef.current) {
      recognitionRef.current.stop();
      setRecording(false);
    }
  };

  const startRecording = async () => {
    onError?.("");
    onStatusChange?.("");

    if (
      typeof navigator === "undefined" ||
      !navigator.mediaDevices?.getUserMedia ||
      typeof MediaRecorder === "undefined"
    ) {
      if (!tryBrowserSpeechFallback()) {
        onError?.(t("voice.micDenied"));
      }
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];

      const preferredMime = MediaRecorder.isTypeSupported("audio/webm")
        ? "audio/webm"
        : MediaRecorder.isTypeSupported("audio/mp4")
        ? "audio/mp4"
        : "";
      const recorder = preferredMime
        ? new MediaRecorder(stream, { mimeType: preferredMime })
        : new MediaRecorder(stream);

      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) {
          chunksRef.current.push(ev.data);
        }
      };

      recorder.onstop = async () => {
        cleanupStream();
        const blob = new Blob(chunksRef.current, {
          type: recorder.mimeType || "audio/webm",
        });
        chunksRef.current = [];
        if (blob.size < 100) {
          onError?.("Recording was too short. Tap Speak and talk clearly.");
          onStatusChange?.("");
          return;
        }

        setTranscribing(true);
        onStatusChange?.(t("voice.transcribing"));
        try {
          const res = await transcribeSpeechAudio(blob, activeLang);
          if (res?.transcript) {
            onTranscript?.(res.transcript);
            onStatusChange?.(t("voice.reviewHint"));
          } else {
            onError?.("No clear speech was detected. Please try again.");
            onStatusChange?.("");
          }
        } catch (err) {
          onError?.(
            err?.message ||
              "Speech recognition failed. You can edit or type your question directly.",
          );
          onStatusChange?.("");
        } finally {
          setTranscribing(false);
        }
      };

      mediaRecorderRef.current = recorder;
      recorder.start();
      setRecording(true);
      onStatusChange?.(t("voice.listening"));
    } catch {
      cleanupStream();
      if (!tryBrowserSpeechFallback()) {
        onError?.(t("voice.micDenied"));
      }
    }
  };

  return (
    <button
      type="button"
      disabled={disabled || transcribing}
      onClick={recording ? stopRecording : startRecording}
      title={recording ? t("voice.stop") : t("voice.speak")}
      aria-label={recording ? t("voice.stop") : t("voice.speak")}
      className={`inline-flex h-11 shrink-0 items-center gap-2 rounded-xl border px-3.5 text-xs font-bold transition focus:outline-none focus:ring-2 focus:ring-agri-500 disabled:cursor-not-allowed disabled:opacity-60 ${
        recording
          ? "border-rose-400 bg-rose-600 text-white shadow-sm animate-pulse"
          : transcribing
          ? "border-amber-300 bg-amber-50 text-amber-900"
          : "border-agri-600/30 bg-agri-50 text-forest-950 hover:bg-agri-100"
      }`}
    >
      {transcribing ? (
        <>
          <Loader2 className="h-4 w-4 animate-spin" />
          <span>{t("common.loading")}</span>
        </>
      ) : recording ? (
        <>
          <Square className="h-4 w-4 fill-current" />
          <span>{t("voice.stop")}</span>
        </>
      ) : (
        <>
          <Mic className="h-4 w-4 text-agri-700" />
          <span>{t("voice.speak")}</span>
        </>
      )}
    </button>
  );
}
