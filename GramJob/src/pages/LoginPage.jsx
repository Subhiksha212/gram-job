// Pan-India, state-agnostic, accessible 2-column Login Page for GramJob.
// Features warm cream design (#FFFDF7), earthy green CTAs (#16A34A), dynamic language switching,
// Voice Guide (window.speechSynthesis), 2-Picture PIN (Easy Mode) & 4-Digit PIN toggle.

import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { DASHBOARD_ROUTE_BY_ROLE, useAuth } from '../context/AuthContext.jsx';
import {
  LANGUAGES,
  PICTURE_ICONS,
  getSpeechLang,
  getTranslation,
} from '../data/translations.js';
import villageHeroImg from '../assets/gramjob-village-hero.jpg';
import './LoginPage.css';

const MOBILE_REGEX = /^[6-9]\d{9}$/;
const PIN_REGEX = /^\d{4}$/;

function LoginPage() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const { login } = useAuth();

  // Default to English (pan-India, state-agnostic)
  const [lang, setLang] = useState('en');
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);

  // Login form state
  const [mobile, setMobile] = useState('');
  const [pinMode, setPinMode] = useState('picture'); // 'picture' (default, Easy Mode) | 'numeric'
  const [selectedIcons, setSelectedIcons] = useState([]); // up to 2 icon ids
  const [numericPin, setNumericPin] = useState('');
  const [showNumericPin, setShowNumericPin] = useState(false);
  const [touched, setTouched] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [authError, setAuthError] = useState('');

  const en = getTranslation('en');
  const t = getTranslation(lang);
  const isEnglish = lang === 'en';
  const speechLang = getSpeechLang(lang);
  const activeLangMeta = LANGUAGES.find((l) => l.code === lang) || LANGUAGES[0];
  const hasRegionalTranslation = !isEnglish && t !== en;

  // Helper: always keeps English as the primary line and stacks the chosen language neatly below.
  const bi = (key) => {
    if (!hasRegionalTranslation || !t[key] || t[key] === en[key]) {
      return en[key];
    }
    return (
      <>
        <span className="d-block">{en[key]}</span>
        <span
          className="d-block fw-normal wz-sub"
          style={{ fontSize: '0.82em', lineHeight: 1.25 }}
        >
          {t[key]}
        </span>
      </>
    );
  };

  const biIcon = (id) => {
    if (!hasRegionalTranslation || !t.icons?.[id] || t.icons[id] === en.icons[id]) {
      return null;
    }
    return t.icons[id];
  };

  useEffect(() => {
    document.title = `${en.loginTitle} - ${en.brandName}`;
  }, [en.brandName, en.loginTitle]);

  const stopSpeech = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
  }, []);

  const speakText = useCallback(
    (text) => {
      if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = speechLang;
      utterance.rate = 0.92;
      utterance.onend = () => setIsSpeaking(false);
      utterance.onerror = () => setIsSpeaking(false);
      setIsSpeaking(true);
      window.speechSynthesis.speak(utterance);
    },
    [speechLang]
  );

  useEffect(() => {
    return () => stopSpeech();
  }, [stopSpeech]);

  const handleLanguageChange = (nextLang) => {
    stopSpeech();
    setLang(nextLang);
    if (i18n?.changeLanguage) {
      i18n.changeLanguage(nextLang);
    }
    setAuthError('');
  };

  const handleToggleVoiceGuide = () => {
    if (voiceEnabled) {
      stopSpeech();
      setVoiceEnabled(false);
    } else {
      setVoiceEnabled(true);
      speakText(t.audioGuideText);
    }
  };

  const handleAudioGuideClick = () => {
    if (isSpeaking) {
      stopSpeech();
    } else {
      speakText(t.audioGuideText);
    }
  };

  const handleIconClick = (iconObj) => {
    setAuthError('');
    setSelectedIcons((prev) => {
      if (prev.includes(iconObj.id)) {
        return prev.filter((id) => id !== iconObj.id);
      }
      if (prev.length >= 2) {
        return [prev[1], iconObj.id];
      }
      const next = [...prev, iconObj.id];
      if (voiceEnabled) {
        speakText(t.icons[iconObj.id] || iconObj.id);
      }
      return next;
    });
  };

  const isMobileValid = MOBILE_REGEX.test(mobile);
  const picturePinValue = selectedIcons
    .map((id) => PICTURE_ICONS.find((icon) => icon.id === id)?.code || '')
    .join('');
  const activePin = pinMode === 'picture' ? picturePinValue : numericPin;
  const isPinValid =
    pinMode === 'picture' ? selectedIcons.length === 2 : PIN_REGEX.test(numericPin);

  const mobileError = touched && !isMobileValid ? t.mobileError : '';
  const pinError =
    touched && !isPinValid
      ? pinMode === 'picture'
        ? t.picturePinError
        : t.numericPinError
      : '';

  const handleSubmit = async (event) => {
    event.preventDefault();
    setTouched(true);
    setAuthError('');

    if (!isMobileValid || !isPinValid) return;

    setSubmitting(true);
    const result = await login({ mobile, password: activePin });
    setSubmitting(false);

    if (!result.ok) {
      setAuthError(t.invalidCredentials);
      if (voiceEnabled) speakText(t.invalidCredentials);
      return;
    }

    stopSpeech();
    const detectedRole = result.user?.role || 'jobseeker';
    navigate(DASHBOARD_ROUTE_BY_ROLE[detectedRole] || '/dashboard/job-seeker');
  };

  return (
    <div className="gjl-page">
      {/* Top Navigation Bar */}
      <header className="gjl-navbar">
        <div className="container d-flex flex-wrap align-items-center justify-content-between gap-3">
          {/* Left: Brand */}
          <Link to="/login" className="gjl-brand">
            <span className="gjl-brand-icon" aria-hidden="true">
              <i className="bi bi-briefcase-fill" />
            </span>
            <span>
              <span className="gjl-brand-title d-block">{en.brandName}</span>
              <span className="gjl-brand-subtitle d-block">
                {bi('brandSubtitle', ' | ')}
              </span>
            </span>
          </Link>

          {/* Right: Language Switcher, Voice Guide Toggle, Register */}
          <div className="d-flex flex-wrap align-items-center gap-2">
            <label htmlFor="gjl-lang-switcher" className="visually-hidden">
              Language
            </label>
            <select
              id="gjl-lang-switcher"
              className="gjl-lang-select"
              value={lang}
              onChange={(e) => handleLanguageChange(e.target.value)}
            >
              {LANGUAGES.map((item) => (
                <option key={item.code} value={item.code}>
                  {item.label}
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={handleToggleVoiceGuide}
              className={`gjl-voice-btn ${voiceEnabled ? 'active' : ''}`}
              aria-pressed={voiceEnabled}
            >
              <i
                className={`bi ${
                  voiceEnabled ? 'bi-volume-up-fill' : 'bi-volume-mute-fill'
                }`}
                aria-hidden="true"
              />
              <span className="d-none d-sm-inline">
                {voiceEnabled ? en.voiceOn : en.voiceOff}
                {hasRegionalTranslation
                  ? ` (${activeLangMeta.code.toUpperCase()}/EN)`
                  : ''}
              </span>
            </button>

            <Link to="/register" className="gjl-register-nav-btn">
              <i className="bi bi-person-plus-fill" aria-hidden="true" />
              <span>{bi('navRegister')}</span>
            </Link>
          </div>
        </div>
      </header>

      {/* Main 2-Column Split Layout */}
      <main className="gjl-main">
        {/* Left Column: Pan-India Hero Illustration */}
        <section className="gjl-left-col">
          <div className="gjl-hero-badge">
            <i className="bi bi-geo-alt-fill" aria-hidden="true" />
            <span>{bi('heroBadge', ' · ')}</span>
          </div>

          <h1 className="gjl-hero-title mb-2">{en.heroHeadline}</h1>
          {hasRegionalTranslation && (
            <p className="gjl-hero-regional mb-3">{t.heroHeadline}</p>
          )}
          <p className="gjl-hero-subtitle">{en.heroSubtext}</p>

          <div className="gjl-hero-img-wrap">
            <img
              src={villageHeroImg}
              alt="Indian rural workers including a farmer, tailor, mason, and electrician beside a village Common Service Centre kiosk"
              className="gjl-hero-img"
            />
          </div>
        </section>

        {/* Right Column: Login Card */}
        <section className="gjl-right-col">
          <div className="gjl-card">
                <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
                  <div>
                    <h2 className="h4 fw-bold mb-0" style={{ color: '#14532d' }}>
                      {bi('loginTitle')}
                    </h2>
                    <div className="small text-secondary" style={{ fontSize: '0.8rem' }}>
                      Enter your phone number and 2-Picture PIN or 4-Digit PIN
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={handleAudioGuideClick}
                    className={`gjl-audio-btn ${isSpeaking ? 'speaking' : ''}`}
                  >
                    <i
                      className={`bi ${
                        isSpeaking ? 'bi-stop-circle-fill' : 'bi-volume-up-fill'
                      }`}
                      aria-hidden="true"
                    />
                    <span>
                      {isSpeaking ? bi('audioGuidePlaying') : en.audioGuide}
                    </span>
                  </button>
                </div>

                {authError && (
                  <div
                    className="alert alert-danger d-flex align-items-center gap-2 rounded-3 py-2 px-3"
                    role="alert"
                  >
                    <i className="bi bi-exclamation-triangle-fill" aria-hidden="true" />
                    <span className="fw-semibold">{bi('invalidCredentials')}</span>
                  </div>
                )}

                <form onSubmit={handleSubmit} noValidate>
                  {/* Mobile Number Input */}
                  <div className="mb-3">
                    <label htmlFor="gjl-mobile" className="form-label fw-bold mb-2">
                      {bi('mobileLabel')}
                    </label>
                    <div
                      className={`gjl-phone-wrap ${
                        mobileError ? 'invalid' : isMobileValid ? 'valid' : ''
                      }`}
                    >
                      <span className="gjl-phone-prefix" aria-hidden="true">
                        <svg
                          width="22"
                          height="15"
                          viewBox="0 0 22 15"
                          style={{ borderRadius: '2px', flexShrink: 0, border: '1px solid #e5e7eb' }}
                        >
                          <rect width="22" height="5" fill="#FF9933" />
                          <rect y="5" width="22" height="5" fill="#FFFFFF" />
                          <rect y="10" width="22" height="5" fill="#138808" />
                          <circle cx="11" cy="7.5" r="1.8" fill="none" stroke="#000080" strokeWidth="0.6" />
                        </svg>
                        <span>+91</span>
                      </span>
                      <input
                        id="gjl-mobile"
                        type="tel"
                        inputMode="numeric"
                        maxLength={10}
                        className="gjl-phone-input"
                        placeholder={en.mobilePlaceholder}
                        value={mobile}
                        onChange={(e) => {
                          setMobile(e.target.value.replace(/\D/g, '').slice(0, 10));
                          setAuthError('');
                        }}
                        onBlur={() => setTouched(true)}
                      />
                      {isMobileValid && (
                        <i
                          className="bi bi-check-circle-fill fs-4 ms-2"
                          style={{ color: '#16a34a' }}
                          title={en.mobileValid}
                          aria-label={en.mobileValid}
                        />
                      )}
                    </div>
                    {mobileError && (
                      <div className="text-danger fw-semibold small mt-2" role="alert">
                        {bi('mobileError')}
                      </div>
                    )}
                  </div>

                  {/* Segmented Toggle: 2-Picture PIN vs 4-Digit PIN */}
                  <div className="gjl-segmented mb-3" role="tablist" aria-label="PIN Mode">
                    <button
                      type="button"
                      role="tab"
                      aria-selected={pinMode === 'picture'}
                      className={`gjl-seg-btn ${pinMode === 'picture' ? 'active' : ''}`}
                      onClick={() => {
                        setPinMode('picture');
                        setAuthError('');
                      }}
                    >
                      <span>{en.tabPicturePin}</span>
                      <span className="gjl-easy-pill">
                        {hasRegionalTranslation ? t.easyModeTag : en.easyModeTag}
                      </span>
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={pinMode === 'numeric'}
                      className={`gjl-seg-btn ${pinMode === 'numeric' ? 'active' : ''}`}
                      onClick={() => {
                        setPinMode('numeric');
                        setAuthError('');
                      }}
                    >
                      <span>{bi('tabNumericPin')}</span>
                    </button>
                  </div>

                  {/* Picture PIN Mode (Default, Easy Mode) */}
                  {pinMode === 'picture' ? (
                    <div className="mb-3">
                      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
                        <span className="small fw-bold text-secondary">
                          {bi('tapTwoHint')}
                        </span>
                        {selectedIcons.length > 0 && (
                          <button
                            type="button"
                            className="btn btn-outline-secondary btn-sm rounded-3 fw-semibold"
                            onClick={() => setSelectedIcons([])}
                          >
                            {bi('clearSelection')} ↻
                          </button>
                        )}
                      </div>

                      <div className="gjl-slots mb-3">
                        {[0, 1].map((slotIdx) => {
                          const iconId = selectedIcons[slotIdx];
                          const iconObj = PICTURE_ICONS.find((i) => i.id === iconId);
                          const regionalLabel = iconObj ? biIcon(iconObj.id) : null;
                          return (
                            <div
                              key={slotIdx}
                              className={`gjl-slot ${iconObj ? 'filled' : ''}`}
                            >
                              <span className="gjl-slot-num">#{slotIdx + 1}</span>
                              {iconObj ? (
                                <>
                                  <span style={{ fontSize: '1.65rem' }}>{iconObj.emoji}</span>
                                  <span className="d-flex flex-column lh-sm text-start">
                                    <span>{en.icons[iconObj.id]}</span>
                                    {regionalLabel && (
                                      <span className="small fw-medium text-secondary">
                                        {regionalLabel}
                                      </span>
                                    )}
                                  </span>
                                  <i
                                    className="bi bi-check-circle-fill ms-auto"
                                    style={{ color: '#16a34a' }}
                                    aria-hidden="true"
                                  />
                                </>
                              ) : (
                                <span className="small">
                                  {slotIdx === 0 ? bi('slotFirst') : bi('slotSecond')}
                                </span>
                              )}
                            </div>
                          );
                        })}
                      </div>

                      <div className="gjl-icon-grid">
                        {PICTURE_ICONS.map((iconObj) => {
                          const selectedIndex = selectedIcons.indexOf(iconObj.id);
                          const isSelected = selectedIndex !== -1;
                          const regionalLabel = biIcon(iconObj.id);
                          return (
                            <button
                              key={iconObj.id}
                              type="button"
                              className={`gjl-icon-tile ${isSelected ? 'selected' : ''}`}
                              onClick={() => handleIconClick(iconObj)}
                              aria-pressed={isSelected}
                            >
                              {isSelected && (
                                <span className="gjl-icon-badge">
                                  #{selectedIndex + 1}
                                </span>
                              )}
                              <span className="gjl-icon-emoji" aria-hidden="true">
                                {iconObj.emoji}
                              </span>
                              <span className="gjl-icon-label">
                                {en.icons[iconObj.id]}
                              </span>
                              {regionalLabel && (
                                <span className="gjl-icon-sublabel">{regionalLabel}</span>
                              )}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  ) : (
                    /* Standard 4-Digit Numeric PIN Mode */
                    <div className="mb-3">
                      <label htmlFor="gjl-pin" className="form-label fw-bold mb-2">
                        {bi('numericPinLabel')}
                      </label>
                      <div className="input-group">
                        <input
                          id="gjl-pin"
                          type={showNumericPin ? 'text' : 'password'}
                          inputMode="numeric"
                          maxLength={4}
                          pattern="\d{4}"
                          className="form-control form-control-lg rounded-start-4 fw-bold"
                          style={{
                            border: '2px solid #d1d5db',
                            borderRight: 0,
                            letterSpacing: showNumericPin ? '0.2em' : '0.35em',
                          }}
                          placeholder={en.numericPinPlaceholder}
                          value={numericPin}
                          onChange={(e) => {
                            setNumericPin(e.target.value.replace(/\D/g, '').slice(0, 4));
                            setAuthError('');
                          }}
                          onBlur={() => setTouched(true)}
                        />
                        <button
                          type="button"
                          className="btn btn-outline-secondary rounded-end-4 fw-semibold px-3"
                          style={{ border: '2px solid #d1d5db', borderLeft: 0 }}
                          onClick={() => setShowNumericPin((prev) => !prev)}
                        >
                          <i
                            className={`bi ${
                              showNumericPin ? 'bi-eye-slash-fill' : 'bi-eye-fill'
                            } me-1`}
                            aria-hidden="true"
                          />
                          {showNumericPin ? en.hidePin : en.showPin}
                        </button>
                      </div>
                    </div>
                  )}

                  {pinError && (
                    <div className="text-danger fw-semibold small mb-3" role="alert">
                      {pinMode === 'picture' ? bi('picturePinError') : bi('numericPinError')}
                    </div>
                  )}

                  {/* Full-width Green Login CTA */}
                  <button
                    type="submit"
                    className="gjl-cta-btn"
                    disabled={submitting || !isMobileValid || !isPinValid}
                  >
                    <span>{submitting ? bi('loggingIn') : bi('loginButton')}</span>
                    {!submitting && <i className="bi bi-arrow-right" aria-hidden="true" />}
                  </button>
                </form>

                {/* Forgot PIN & Register links */}
                <div className="text-center mt-2">
                  <p className="small text-secondary mb-1">
                    <strong>{en.forgotPinPrefix}</strong> {en.forgotPinText}
                  </p>
                  <p className="small mb-0 fw-medium">
                    {en.noAccount}{' '}
                    <Link
                      to="/register"
                      className="fw-bold text-decoration-underline"
                      style={{ color: '#15803d' }}
                    >
                      {bi('registerNow')}
                    </Link>
                  </p>
                </div>
          </div>
        </section>
      </main>
    </div>
  );
}

export default LoginPage;
