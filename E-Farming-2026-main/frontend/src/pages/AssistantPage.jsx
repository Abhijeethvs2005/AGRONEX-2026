import { motion } from "framer-motion";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  Info,
  Languages,
  Loader2,
  MessageSquarePlus,
  Send,
  ShieldAlert,
  Sparkles,
  Trash2,
  User,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { SpeakButton } from "../components/SpeakButton";
import { StatusBadge } from "../components/StatusBadge";
import { VoiceInputButton } from "../components/VoiceInputButton";
import { SUPPORTED_LANGUAGES } from "../config/karnatakaOptions";
import { useLanguage } from "../context/LanguageContext";
import {
  deleteConversation,
  getConversationDetail,
  listConversations,
  sendAssistantMessage,
} from "../services/assistantService";
import { listFarms } from "../services/farmService";
import { stopAllAudio } from "../utils/audioPlayerManager";

const SUGGESTED_QUESTIONS = {
  en: [
    "Which ICAR/UAS varieties are recommended for my registered crops in Karnataka?",
    "How should I interpret my soil health and organic carbon before sowing?",
    "What drainage and monsoon precautions apply to arecanut and black pepper?",
    "How can I track farm expenses and improve profitability per acre?",
  ],
  hi: [
    "मेरी फसलों के लिए कौन सी उन्नत किस्में और बुवाई का समय उपयुक्त है?",
    "बुवाई से पहले मिट्टी की जांच और जैविक कार्बन को कैसे सुधारें?",
    "अधिक बारिश में खेत की जल निकासी और फसल सुरक्षा के क्या उपाय हैं?",
  ],
  kn: [
    "ಕರ್ನಾಟಕದಲ್ಲಿ ಅಡಿಕೆ ಮತ್ತು ಭತ್ತಕ್ಕೆ ಶಿಫಾರಸು ಮಾಡಲಾದ ತಳಿಗಳು ಯಾವುವು?",
    "ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಮತ್ತು ಸಾವಯವ ಇಂಗಾಲವನ್ನು ಹೇಗೆ ಸುಧಾರಿಸುವುದು?",
    "ಮಳೆಗಾಲದಲ್ಲಿ ಅಡಿಕೆ ಮತ್ತು ಕಾಳುಮೆಣಸಿನ ತೋಟದಲ್ಲಿ ಯಾವ ಮುನ್ನೆಚ್ಚರಿಕೆ ತೆಗೆದುಕೊಳ್ಳಬೇಕು?",
  ],
};

function TypingIndicator() {
  return (
    <div className="flex items-start gap-3">
      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-forest-900 text-agri-400">
        <Bot className="h-4 w-4" />
      </span>
      <div className="rounded-2xl border border-border-subtle bg-white px-4 py-3 shadow-xs">
        <div className="flex items-center gap-1.5">
          {[0, 1, 2].map((dot) => (
            <motion.span
              key={dot}
              animate={{ opacity: [0.3, 1, 0.3], y: [0, -3, 0] }}
              transition={{
                duration: 0.9,
                repeat: Infinity,
                delay: dot * 0.18,
              }}
              className="h-2 w-2 rounded-full bg-agri-600"
            />
          ))}
          <span className="ml-2 text-xs text-slate-500">
            Retrieving farm memory &amp; ICAR knowledge...
          </span>
        </div>
      </div>
    </div>
  );
}

export function AssistantPage() {
  const { language: globalLanguage, setLanguage: setGlobalLanguage, t } = useLanguage();
  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState("");
  const [language, setLanguage] = useState(globalLanguage || "en");
  const [input, setInput] = useState("");

  const [loadingHistory, setLoadingHistory] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [voiceNote, setVoiceNote] = useState("");
  const [voiceStatus, setVoiceStatus] = useState("");

  const bottomRef = useRef(null);

  useEffect(() => {
    if (!activeConversationId && globalLanguage) {
      setLanguage(globalLanguage);
    }
  }, [globalLanguage, activeConversationId]);

  useEffect(() => {
    return () => stopAllAudio();
  }, []);

  const loadSidebarData = useCallback(async () => {
    setLoadingHistory(true);
    try {
      const [convRes, farmRes] = await Promise.all([
        listConversations(),
        listFarms(),
      ]);
      setConversations(convRes.items || []);
      setFarms(farmRes.items || []);
    } catch (err) {
      setError(err?.message || "Unable to load assistant history.");
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  useEffect(() => {
    loadSidebarData();
  }, [loadSidebarData]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const selectConversation = async (convId) => {
    stopAllAudio();
    setError("");
    setVoiceNote("");
    setVoiceStatus("");
    setActiveConversationId(convId);
    try {
      const detail = await getConversationDetail(convId);
      setMessages(detail.messages || []);
      if (detail.conversation?.language) {
        setLanguage(detail.conversation.language);
      }
    } catch (err) {
      setError(err?.message || "Unable to load conversation.");
    }
  };

  const startNewConversation = () => {
    stopAllAudio();
    setActiveConversationId(null);
    setMessages([]);
    setError("");
    setVoiceNote("");
    setVoiceStatus("");
    setLanguage(globalLanguage || "en");
  };

  const handleDeleteConversation = async (convId) => {
    if (!convId) return;
    try {
      await deleteConversation(convId);
      if (activeConversationId === convId) {
        startNewConversation();
      }
      await loadSidebarData();
    } catch (err) {
      setError(err?.message || "Unable to clear conversation.");
    }
  };

  const submitQuestion = async (textOverride) => {
    const trimmed = (textOverride ?? input).trim();
    if (trimmed.length < 2 || sending) return;

    setError("");
    const optimisticUserMsg = {
      id: `temp-${Date.now()}`,
      sender_role: "user",
      content: trimmed,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUserMsg]);
    if (!textOverride) setInput("");
    setSending(true);

    try {
      const res = await sendAssistantMessage({
        conversation_id: activeConversationId,
        farm_id: selectedFarmId || null,
        message: trimmed,
        language,
      });

      setActiveConversationId(res.conversation_id);
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticUserMsg.id),
        { ...optimisticUserMsg, id: res.user_message_id },
        res.message,
      ]);
      await loadSidebarData();
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUserMsg.id));
      if (!textOverride) setInput(trimmed);
      setError(err?.message || "AI Assistant could not respond.");
    } finally {
      setSending(false);
    }
  };

  const handleVoiceTranscript = (transcript) => {
    setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
  };

  const suggestions = SUGGESTED_QUESTIONS[language] || SUGGESTED_QUESTIONS.en;

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Left: Conversation History Sidebar */}
      <aside className="flex flex-col rounded-2xl border border-border-subtle bg-white p-4 shadow-[var(--shadow-card)] lg:col-span-4 xl:col-span-3">
        <button
          type="button"
          onClick={startNewConversation}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-forest-800"
        >
          <MessageSquarePlus className="h-4 w-4" />
          <span>{t("assistant.newConversation")}</span>
        </button>

        <div className="mt-4 flex items-center justify-between border-b border-border-subtle pb-2">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
            {t("assistant.history")} ({conversations.length})
          </span>
          {activeConversationId && (
            <button
              type="button"
              onClick={() => handleDeleteConversation(activeConversationId)}
              className="inline-flex items-center gap-1 text-[11px] font-semibold text-rose-600 hover:underline"
            >
              <Trash2 className="h-3 w-3" />
              <span>Clear Active</span>
            </button>
          )}
        </div>

        <div className="mt-3 flex-1 space-y-1.5 overflow-y-auto max-h-[420px]">
          {loadingHistory ? (
            <p className="py-4 text-center text-xs text-slate-400">
              Loading conversations...
            </p>
          ) : conversations.length === 0 ? (
            <p className="py-6 text-center text-xs text-slate-500">
              No saved conversations yet. Ask your first question!
            </p>
          ) : (
            conversations.map((conv) => (
              <div
                key={conv.id}
                className={`group flex items-center justify-between gap-2 rounded-xl px-3 py-2 text-xs transition ${
                  activeConversationId === conv.id
                    ? "bg-agri-50 font-semibold text-forest-950 ring-1 ring-agri-200"
                    : "text-slate-700 hover:bg-surface-canvas"
                }`}
              >
                <button
                  type="button"
                  onClick={() => selectConversation(conv.id)}
                  className="min-w-0 flex-1 truncate text-left"
                >
                  {conv.title}
                </button>
                <button
                  type="button"
                  onClick={() => handleDeleteConversation(conv.id)}
                  title="Delete conversation"
                  className="opacity-60 hover:text-rose-600 group-hover:opacity-100"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Right: Chat Workspace */}
      <section className="flex min-h-[620px] flex-col rounded-2xl border border-border-subtle bg-white shadow-[var(--shadow-card)] lg:col-span-8 xl:col-span-9">
        {/* Chat Controls Header */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-agri-50 text-agri-700">
              <Sparkles className="h-4 w-4" />
            </span>
            <div>
              <h2 className="font-display text-sm font-bold text-forest-950">
                {t("assistant.title")}
              </h2>
              <p className="text-[11px] text-slate-500">
                {t("assistant.subtitle")}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filter farm context"
              value={selectedFarmId}
              onChange={(e) => setSelectedFarmId(e.target.value)}
              className="rounded-lg border border-border-subtle bg-surface-canvas px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-agri-600"
            >
              <option value="">{t("assistant.allFarms")}</option>
              {farms.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.name}
                </option>
              ))}
            </select>

            <div className="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-surface-canvas px-2 py-1 text-xs">
              <Languages className="h-3.5 w-3.5 text-agri-700" />
              <select
                aria-label="Assistant language"
                value={language}
                onChange={(e) => {
                  const nextLang = e.target.value;
                  setLanguage(nextLang);
                  setGlobalLanguage(nextLang);
                }}
                className="bg-transparent font-semibold text-forest-950 outline-none"
              >
                {SUPPORTED_LANGUAGES.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Messages Scroll Area */}
        <div className="flex-1 space-y-5 overflow-y-auto bg-surface-canvas/60 p-5">
          {messages.length === 0 && !sending && (
            <div className="mx-auto max-w-2xl py-6 text-center">
              <Bot className="mx-auto h-10 w-10 text-agri-600" />
              <h3 className="mt-3 font-display text-lg font-bold text-forest-950">
                {t("assistant.emptyTitle")}
              </h3>
              <p className="mt-1 text-xs text-slate-600">
                {t("assistant.emptySubtitle")}
              </p>

              <div className="mt-6 grid gap-2.5 text-left sm:grid-cols-2">
                {suggestions.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => submitQuestion(q)}
                    className="rounded-xl border border-border-subtle bg-white p-3 text-xs font-medium text-forest-950 shadow-xs transition hover:border-agri-500 hover:bg-agri-50/40"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg) => {
            const isUser = msg.sender_role === "user";
            return (
              <div
                key={msg.id}
                className={`flex items-start gap-3 ${isUser ? "justify-end" : ""}`}
              >
                {!isUser && (
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-forest-900 text-agri-400">
                    <Bot className="h-4 w-4" />
                  </span>
                )}

                <div
                  className={`max-w-3xl rounded-2xl px-4 py-3.5 text-sm shadow-xs ${
                    isUser
                      ? "bg-forest-900 text-white"
                      : "border border-border-subtle bg-white text-slate-900"
                  }`}
                >
                  <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>

                  {!isUser && (
                    <div className="mt-3 space-y-2.5">
                      {msg.recommendations?.length > 0 && (
                        <div className="rounded-xl bg-agri-50 p-3 text-xs text-forest-950">
                          <p className="font-bold text-agri-700">
                            Recommendations
                          </p>
                          <ul className="mt-1.5 list-disc space-y-1 pl-4">
                            {msg.recommendations.map((rec, i) => (
                              <li key={i}>{rec}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {msg.warnings?.length > 0 && (
                        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-900">
                          <p className="inline-flex items-center gap-1.5 font-bold">
                            <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />
                            <span>Warnings &amp; Safety</span>
                          </p>
                          <ul className="mt-1.5 list-disc space-y-1 pl-4">
                            {msg.warnings.map((w, i) => (
                              <li key={i}>{w}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {msg.uncertainty && (
                        <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-950">
                          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                          <span>
                            <strong>Uncertainty &amp; Missing Data:</strong>{" "}
                            {msg.uncertainty}
                          </span>
                        </div>
                      )}

                      {msg.educational_vs_specific_note && (
                        <p className="text-[11px] text-slate-500">
                          {msg.educational_vs_specific_note}
                        </p>
                      )}

                      {msg.sources?.length > 0 && (
                        <div className="border-t border-border-subtle pt-2.5">
                          <p className="mb-1.5 inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                            <BookOpen className="h-3 w-3" />
                            <span>{t("assistant.sources")}</span>
                          </p>
                          <div className="flex flex-wrap gap-1.5">
                            {msg.sources.map((src, idx) => (
                              <StatusBadge
                                key={`${src.source_document}-${idx}`}
                                label={`${src.source_title} (${src.authority})`}
                                tone="success"
                              />
                            ))}
                          </div>
                        </div>
                      )}

                      <div className="border-t border-border-subtle pt-2.5">
                        <SpeakButton
                          language={language}
                          text={[
                            msg.content,
                            msg.recommendations?.length
                              ? `${t("assistant.recommendations")}: ${msg.recommendations.join(". ")}`
                              : "",
                          ]
                            .filter(Boolean)
                            .join("\n")}
                        />
                      </div>
                    </div>
                  )}
                </div>

                {isUser && (
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-agri-100 text-forest-900">
                    <User className="h-4 w-4" />
                  </span>
                )}
              </div>
            );
          })}

          {sending && <TypingIndicator />}
          <div ref={bottomRef} />
        </div>

        {/* Voice Status / Error Notice */}
        {voiceStatus && !error && !voiceNote && (
          <div className="border-t border-border-subtle bg-agri-50 px-5 py-2 text-xs font-medium text-forest-950 flex items-center gap-2">
            <Info className="h-4 w-4 shrink-0 text-agri-700" />
            <span>{voiceStatus}</span>
          </div>
        )}

        {(error || voiceNote) && (
          <div className="border-t border-border-subtle bg-rose-50 px-5 py-2.5 text-xs text-rose-800 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 shrink-0 text-rose-600" />
            <span>{error || voiceNote}</span>
          </div>
        )}

        {/* Composer */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitQuestion();
          }}
          className="flex items-end gap-2.5 border-t border-border-subtle bg-white p-4"
        >
          <VoiceInputButton
            language={language}
            disabled={sending}
            onTranscript={handleVoiceTranscript}
            onStatusChange={setVoiceStatus}
            onError={setVoiceNote}
          />

          <textarea
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submitQuestion();
              }
            }}
            placeholder={t("assistant.placeholder")}
            className="max-h-32 flex-1 resize-none rounded-xl border border-border-subtle bg-surface-canvas px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-agri-600 focus:bg-white"
          />

          <button
            type="submit"
            disabled={sending || input.trim().length < 2}
            className="inline-flex h-11 items-center gap-1.5 rounded-xl bg-forest-900 px-4 text-xs font-semibold text-white transition hover:bg-forest-800 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {sending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
            <span className="hidden sm:inline">{t("common.send")}</span>
          </button>
        </form>
      </section>
    </div>
  );
}
