// Speaker button that reads text aloud using the browser's built-in speech feature.

import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { getSpeechLang } from '../i18n';

function ReadAloudButton({
  text,
  label,
  variant = 'outline-primary',
  className = '',
}) {
  const { t, i18n } = useTranslation();
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [notSupported, setNotSupported] = useState(false);

  // Stop speech cleanly if this button leaves the screen
  useEffect(() => {
    return () => {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  // Reset speaking state when the language changes
  useEffect(() => {
    setIsSpeaking(false);
  }, [i18n.language]);

  const handleToggleSpeech = () => {
    // Check if the browser supports built-in speech
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      setNotSupported(true);
      return;
    }

    // If already reading aloud, stop reading
    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }

    // Cancel any earlier speech before starting a new one
    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    const speechLang = getSpeechLang(i18n.language);
    utterance.lang = speechLang;
    // Slightly slower pace so words are clear and easy to follow
    utterance.rate = 0.92;

    // Try to pick a matching voice for Tamil or English if installed on the device
    const voices = window.speechSynthesis.getVoices();
    const langPrefix = i18n.language.toLowerCase();
    const matchingVoice =
      voices.find((voice) => voice.lang.toLowerCase() === speechLang.toLowerCase()) ||
      voices.find((voice) => voice.lang.toLowerCase().startsWith(langPrefix));

    if (matchingVoice) {
      utterance.voice = matchingVoice;
    }

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    setIsSpeaking(true);
    window.speechSynthesis.speak(utterance);
  };

  const buttonLabel = isSpeaking
    ? t('speech.stopReading')
    : label || t('speech.readAloud');

  return (
    <div className={className}>
      <button
        type="button"
        onClick={handleToggleSpeech}
        className={`btn btn-${variant} gj-btn w-100`}
        aria-pressed={isSpeaking}
      >
        <i
          className={`bi ${isSpeaking ? 'bi-stop-circle-fill' : 'bi-volume-up-fill'}`}
          aria-hidden="true"
        />
        <span>{buttonLabel}</span>
      </button>

      {notSupported && (
        <div
          className="gj-notice-box p-3 mt-2 mb-0 d-flex flex-wrap align-items-center justify-content-between gap-2"
          role="alert"
        >
          <span>{t('speech.speechNotSupported')}</span>
          <button
            type="button"
            className="btn btn-outline-secondary gj-btn"
            onClick={() => setNotSupported(false)}
          >
            <i className="bi bi-x-lg" aria-hidden="true" />
            <span>{t('speech.dismiss')}</span>
          </button>
        </div>
      )}
    </div>
  );
}

export default ReadAloudButton;
