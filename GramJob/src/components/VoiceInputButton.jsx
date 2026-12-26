// Microphone button placeholder for future voice search/input.

import { useTranslation } from 'react-i18next';

function VoiceInputButton({ onPress, isActive = false, className = '' }) {
  const { t } = useTranslation();

  return (
    <button
      type="button"
      onClick={onPress}
      className={`btn ${isActive ? 'btn-primary' : 'btn-outline-secondary'} gj-btn ${className}`}
      aria-pressed={isActive}
    >
      <i className="bi bi-mic-fill" aria-hidden="true" />
      <span>{t('speech.voiceButton')}</span>
    </button>
  );
}

export default VoiceInputButton;
