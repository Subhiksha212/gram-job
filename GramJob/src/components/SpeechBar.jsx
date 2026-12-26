// Combines the Read Aloud (speaker) and Speak (microphone) buttons in one clean bar.

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import ReadAloudButton from './ReadAloudButton';
import VoiceInputButton from './VoiceInputButton';

function SpeechBar({ speechText }) {
  const { t } = useTranslation();
  const [showVoiceNotice, setShowVoiceNotice] = useState(false);

  return (
    <div>
      <div className="d-flex flex-column flex-sm-row gap-3">
        <ReadAloudButton
          text={speechText}
          variant="primary"
          className="flex-sm-fill"
        />

        <VoiceInputButton
          isActive={showVoiceNotice}
          onPress={() => setShowVoiceNotice((prev) => !prev)}
          className="flex-sm-fill"
        />
      </div>

      {/* Friendly placeholder message when the microphone button is tapped */}
      {showVoiceNotice && (
        <div className="gj-notice-box mt-3 mb-0 p-3" role="status">
          <div className="d-flex flex-column flex-sm-row align-items-sm-center justify-content-between gap-3">
            <div className="d-flex align-items-start gap-2">
              <i className="bi bi-mic-fill fs-4 text-primary mt-1" aria-hidden="true" />
              <div>
                <div className="fw-bold">{t('speech.voiceSoonTitle')}</div>
                <div>{t('speech.voiceSoonMessage')}</div>
              </div>
            </div>

            <button
              type="button"
              className="btn btn-outline-secondary gj-btn flex-shrink-0"
              onClick={() => setShowVoiceNotice(false)}
            >
              <i className="bi bi-x-lg" aria-hidden="true" />
              <span>{t('speech.dismiss')}</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default SpeechBar;
