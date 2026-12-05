import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { SUPPORTED_LANGUAGES } from "../config/karnatakaOptions";
import { translateKey } from "../i18n/translations";
import { useAuth } from "./AuthContext";

const STORAGE_KEY = "agronex_preferred_language";
const VALID_CODES = new Set(SUPPORTED_LANGUAGES.map((l) => l.value));

function readStoredLang() {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    return saved && VALID_CODES.has(saved) ? saved : "en";
  } catch {
    return "en";
  }
}

const LanguageContext = createContext(undefined);

export function LanguageProvider({ children }) {
  const { profile, isAuthenticated, saveProfile } = useAuth();
  const [language, setLanguageState] = useState(() => readStoredLang());
  const [savingLanguage, setSavingLanguage] = useState(false);

  // Restore farmer's saved Supabase profile language on login/profile load
  useEffect(() => {
    const profLang = profile?.preferred_language;
    if (profLang && VALID_CODES.has(profLang)) {
      setLanguageState(profLang);
      try {
        window.localStorage.setItem(STORAGE_KEY, profLang);
      } catch {
        // ignore storage errors
      }
    }
  }, [profile?.preferred_language]);

  useEffect(() => {
    if (typeof document !== "undefined") {
      document.documentElement.lang = language;
    }
  }, [language]);

  const setLanguage = useCallback(
    async (nextCode, { persistToProfile = true } = {}) => {
      const normalized = VALID_CODES.has(nextCode) ? nextCode : "en";
      setLanguageState(normalized);
      try {
        window.localStorage.setItem(STORAGE_KEY, normalized);
      } catch {
        // ignore storage errors
      }

      if (
        persistToProfile &&
        isAuthenticated &&
        profile &&
        profile.district &&
        profile.village &&
        profile.preferred_language !== normalized
      ) {
        setSavingLanguage(true);
        try {
          await saveProfile({
            full_name: profile.full_name,
            phone: profile.phone || null,
            preferred_language: normalized,
            state: profile.state || "Karnataka",
            district: profile.district,
            taluk: profile.taluk || null,
            village: profile.village,
            agro_climatic_zone: profile.agro_climatic_zone || null,
            farming_experience_years: profile.farming_experience_years ?? 0,
            farmer_category: profile.farmer_category || null,
          });
        } catch {
          // Keep active UI language even if profile sync fails temporarily
        } finally {
          setSavingLanguage(false);
        }
      }
    },
    [isAuthenticated, profile, saveProfile],
  );

  const t = useCallback(
    (key, fallback) => translateKey(language, key, fallback),
    [language],
  );

  const languageMeta =
    SUPPORTED_LANGUAGES.find((item) => item.value === language) ||
    SUPPORTED_LANGUAGES[0];

  return (
    <LanguageContext.Provider
      value={{
        language,
        languageMeta,
        supportedLanguages: SUPPORTED_LANGUAGES,
        setLanguage,
        savingLanguage,
        t,
      }}
    >
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  if (!ctx) {
    throw new Error("useLanguage must be used within a LanguageProvider");
  }
  return ctx;
}
