// Reusable "Use my location" button with privacy consent and full GPS status handling.
// Used on Home, Job Listings, and Job Seeker Registration pages.

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  findNearestDistrict,
  requestBrowserLocation,
} from '../services/location.js';
import { getLocalizedField } from '../data/jobs.js';

function GpsLocationPrompt({ onLocationFound, onNotNow, hideFoundSummary = false }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;

  // step: 'idle' | 'consent' | 'loading' | 'done'
  const [step, setStep] = useState('idle');
  // statusType: '' | 'found' | 'denied' | 'unavailable' | 'timeout' | 'notNow'
  const [statusType, setStatusType] = useState('');
  const [nearestArea, setNearestArea] = useState(null);

  const handleTapUseLocation = () => {
    setStep('consent');
  };

  const handleAllow = async () => {
    setStep('loading');
    const result = await requestBrowserLocation();

    if (!result.ok) {
      setStatusType(result.reason || 'unavailable');
      setNearestArea(null);
      setStep('done');
      return;
    }

    const nearest = findNearestDistrict(result.coords.lat, result.coords.lng);
    setNearestArea(nearest);
    setStatusType('found');
    setStep('done');

    if (onLocationFound) {
      onLocationFound({ coords: result.coords, nearest });
    }
  };

  const handleNotNow = () => {
    setStatusType('notNow');
    setStep('done');
    if (onNotNow) {
      onNotNow();
    }
  };

  const renderStatusMessage = () => {
    if (step !== 'done' || !statusType) return null;

    if (statusType === 'found') {
      if (hideFoundSummary) return null;
      const districtName = nearestArea
        ? getLocalizedField(nearestArea.district.name, language)
        : '';
      const stateName = nearestArea
        ? getLocalizedField(nearestArea.state.name, language)
        : '';

      return (
        <div className="gj-notice-box p-3 mt-3" role="status">
          <div className="fw-bold d-flex align-items-start gap-2 text-primary">
            <i className="bi bi-check-circle-fill mt-1 flex-shrink-0" aria-hidden="true" />
            <span className="gj-break-word">{t('location.gpsFound')}</span>
          </div>
          {nearestArea && (
            <div className="mt-1 fw-semibold gj-break-word">
              {t('location.gpsNearestDistrict', {
                district: districtName,
                state: stateName,
              })}
            </div>
          )}
        </div>
      );
    }

    const keyByStatus = {
      denied: 'location.gpsDenied',
      unavailable: 'location.gpsUnavailable',
      timeout: 'location.gpsTimeout',
      notNow: 'location.backupNotNow',
    };

    const messageKey = keyByStatus[statusType] || 'location.gpsUnavailable';

    return (
      <div className="gj-notice-box p-3 mt-3" role="status">
        <div className="d-flex align-items-start gap-2 fw-semibold">
          <i className="bi bi-info-circle-fill text-primary mt-1 flex-shrink-0" aria-hidden="true" />
          <span className="gj-break-word">{t(messageKey)}</span>
        </div>
      </div>
    );
  };

  return (
    <div>
      <button
        type="button"
        onClick={handleTapUseLocation}
        className="btn btn-primary gj-btn"
      >
        <i className="bi bi-geo-alt-fill" aria-hidden="true" />
        <span>{t('location.useMyLocation')}</span>
      </button>

      {/* Clear privacy explanation shown before asking the browser */}
      {step === 'consent' && (
        <div
          className="gj-notice-box p-4 mt-3"
          role="region"
          aria-labelledby="gps-consent-title"
        >
          <h3
            id="gps-consent-title"
            className="h5 fw-bold mb-2 d-flex align-items-start gap-2"
          >
            <i className="bi bi-shield-check text-primary mt-1 flex-shrink-0" aria-hidden="true" />
            <span className="gj-break-word">{t('location.permissionTitle')}</span>
          </h3>
          <p className="mb-3 gj-break-word">{t('location.permissionMessage')}</p>

          <div className="d-flex flex-column flex-sm-row gap-2">
            <button
              type="button"
              onClick={handleAllow}
              className="btn btn-primary gj-btn"
            >
              <i className="bi bi-check-circle-fill" aria-hidden="true" />
              <span>{t('location.allowButton')}</span>
            </button>

            <button
              type="button"
              onClick={handleNotNow}
              className="btn btn-outline-secondary gj-btn"
            >
              <i className="bi bi-x-circle" aria-hidden="true" />
              <span>{t('location.notNowButton')}</span>
            </button>
          </div>
        </div>
      )}

      {step === 'loading' && (
        <div
          className="gj-notice-box p-3 mt-3 d-flex align-items-center gap-2"
          role="status"
        >
          <span className="spinner-border spinner-border-sm text-primary" aria-hidden="true" />
          <span className="fw-semibold">{t('location.findingLocation')}</span>
        </div>
      )}

      {renderStatusMessage()}
    </div>
  );
}

export default GpsLocationPrompt;
