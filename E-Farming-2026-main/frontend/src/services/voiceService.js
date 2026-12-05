import { apiClient } from "./apiClient";

export async function fetchSupportedLanguages() {
  const response = await apiClient.get("/voice/languages");
  return response.data;
}

export async function transcribeSpeechAudio(audioBlob, language = "en") {
  const formData = new FormData();
  const ext = audioBlob.type?.includes("wav")
    ? "wav"
    : audioBlob.type?.includes("ogg")
    ? "ogg"
    : audioBlob.type?.includes("mp4")
    ? "m4a"
    : "webm";
  formData.append("audio", audioBlob, `farmer-voice.${ext}`);
  formData.append("language", language);

  const response = await apiClient.post("/voice/stt", formData, {
    timeout: 45000,
  });
  return response.data;
}

export async function synthesizeSpeechAudio(text, language = "en") {
  try {
    const response = await apiClient.post(
      "/voice/tts",
      { text, language },
      { responseType: "blob", timeout: 45000 },
    );
    return response.data;
  } catch (err) {
    // When responseType is 'blob', Axios wraps JSON error payloads inside a Blob
    if (err?.response?.data instanceof Blob) {
      try {
        const raw = await err.response.data.text();
        const parsed = JSON.parse(raw);
        if (parsed?.error?.message) {
          throw new Error(parsed.error.message);
        }
      } catch {
        // fall through to normalized error
      }
    }
    throw err;
  }
}

export async function translateAdvisories(texts, language = "en") {
  const response = await apiClient.post(
    "/voice/translate",
    { texts, language },
    { timeout: 30000 },
  );
  return response.data;
}
