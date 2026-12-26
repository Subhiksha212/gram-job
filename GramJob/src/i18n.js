// Translation setup using i18next for 10 Indian languages.
// Built so more of India's 22 scheduled languages (e.g., Odia, Assamese, Urdu)
// can be added cleanly later, including right-to-left (RTL) languages.

import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import { loadLanguageFont } from './utils/fontLoader.js';

import taTranslation from './locales/ta/translation.json' with { type: 'json' };
import enTranslation from './locales/en/translation.json' with { type: 'json' };
import hiTranslation from './locales/hi/translation.json' with { type: 'json' };
import teTranslation from './locales/te/translation.json' with { type: 'json' };
import knTranslation from './locales/kn/translation.json' with { type: 'json' };
import mlTranslation from './locales/ml/translation.json' with { type: 'json' };
import mrTranslation from './locales/mr/translation.json' with { type: 'json' };
import bnTranslation from './locales/bn/translation.json' with { type: 'json' };
import guTranslation from './locales/gu/translation.json' with { type: 'json' };
import paTranslation from './locales/pa/translation.json' with { type: 'json' };

// Ordered list of languages shown in the navbar language switcher.
// Each name is shown in its own script.
// To add Odia ('or'), Assamese ('as'), or Urdu ('ur' with dir: 'rtl'):
// 1. Add src/locales/<code>/translation.json
// 2. Import it and add it to `resources` below
// 3. Add an entry here (use dir: 'rtl' for right-to-left languages such as Urdu)
export const SUPPORTED_LANGUAGES = [
  { code: 'ta', nativeLabel: 'தமிழ்', speechLang: 'ta-IN', fontKey: 'tamil', fontFamily: 'Noto Sans Tamil', dir: 'ltr' },
  { code: 'en', nativeLabel: 'English', speechLang: 'en-IN', fontKey: 'system', fontFamily: '', dir: 'ltr' },
  { code: 'hi', nativeLabel: 'हिन्दी', speechLang: 'hi-IN', fontKey: 'devanagari', fontFamily: 'Noto Sans Devanagari', dir: 'ltr' },
  { code: 'te', nativeLabel: 'తెలుగు', speechLang: 'te-IN', fontKey: 'telugu', fontFamily: 'Noto Sans Telugu', dir: 'ltr' },
  { code: 'kn', nativeLabel: 'ಕನ್ನಡ', speechLang: 'kn-IN', fontKey: 'kannada', fontFamily: 'Noto Sans Kannada', dir: 'ltr' },
  { code: 'ml', nativeLabel: 'മലയാളം', speechLang: 'ml-IN', fontKey: 'malayalam', fontFamily: 'Noto Sans Malayalam', dir: 'ltr' },
  { code: 'mr', nativeLabel: 'मराठी', speechLang: 'mr-IN', fontKey: 'devanagari', fontFamily: 'Noto Sans Devanagari', dir: 'ltr' },
  { code: 'bn', nativeLabel: 'বাংলা', speechLang: 'bn-IN', fontKey: 'bengali', fontFamily: 'Noto Sans Bengali', dir: 'ltr' },
  { code: 'gu', nativeLabel: 'ગુજરાતી', speechLang: 'gu-IN', fontKey: 'gujarati', fontFamily: 'Noto Sans Gujarati', dir: 'ltr' },
  { code: 'pa', nativeLabel: 'ਪੰਜਾਬੀ', speechLang: 'pa-IN', fontKey: 'gurmukhi', fontFamily: 'Noto Sans Gurmukhi', dir: 'ltr' },
];

const STORAGE_KEY = 'gramjob_language';

export function getLanguageConfig(languageCode) {
  return (
    SUPPORTED_LANGUAGES.find((lang) => lang.code === languageCode) ||
    SUPPORTED_LANGUAGES.find((lang) => lang.code === 'en')
  );
}

// Read the user's saved language choice if available.
function getSavedLanguage() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    const isSupported = SUPPORTED_LANGUAGES.some((lang) => lang.code === saved);
    return isSupported ? saved : 'en';
  } catch {
    return 'en';
  }
}

const resources = {
  ta: { translation: taTranslation },
  en: { translation: enTranslation },
  hi: { translation: hiTranslation },
  te: { translation: teTranslation },
  kn: { translation: knTranslation },
  ml: { translation: mlTranslation },
  mr: { translation: mrTranslation },
  bn: { translation: bnTranslation },
  gu: { translation: guTranslation },
  pa: { translation: paTranslation },
};

const initialLanguage = getSavedLanguage();

i18n.use(initReactI18next).init({
  resources,
  lng: initialLanguage,
  fallbackLng: 'en',
  // Fall back to English and log missing translation keys in the developer console
  saveMissing: true,
  missingKeyHandler: (languages, _namespace, key) => {
    console.warn(
      `[GramJob i18n] Missing translation key "${key}" for language(s): ${languages.join(', ')}`
    );
  },
  interpolation: {
    escapeValue: false,
  },
});

// Keep HTML lang, text direction (LTR/RTL), font, and localStorage in sync.
function syncDocumentLanguage(languageCode) {
  const config = getLanguageConfig(languageCode);

  if (typeof document !== 'undefined') {
    document.documentElement.lang = config.code;
    document.documentElement.dir = config.dir || 'ltr';
  }

  loadLanguageFont(config);

  try {
    localStorage.setItem(STORAGE_KEY, config.code);
  } catch {
    // Ignore storage errors in private browsing modes
  }
}

syncDocumentLanguage(initialLanguage);

i18n.on('languageChanged', (newLanguage) => {
  syncDocumentLanguage(newLanguage);
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
});

// Helper to find the speech synthesis language code (e.g., 'ta-IN', 'hi-IN', 'en-IN')
export function getSpeechLang(languageCode) {
  return getLanguageConfig(languageCode).speechLang || 'en-IN';
}

export default i18n;
