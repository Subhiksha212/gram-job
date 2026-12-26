// Bilingual Role Selection page (/register) matching the cream-and-green theme of /login.

import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { getSpeechLang } from '../data/translations.js';
import villageHeroImg from '../assets/gramjob-village-hero.jpg';
import './RegisterPage.css';

function RegisterPage() {
  const { t, i18n } = useTranslation();
  const [isSpeaking, setIsSpeaking] = useState(false);

  const activeLang = i18n.resolvedLanguage || i18n.language || 'en';
  const en = i18n.getFixedT('en');
  const isBilingual = activeLang !== 'en';
  const speechLang = getSpeechLang(activeLang);

  useEffect(() => {
    document.title = `${en('register.hubTitle')} - ${en('brand.name')}`;
  }, [en]);

  const stopSpeech = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
  }, []);

  useEffect(() => {
    return () => stopSpeech();
  }, [stopSpeech]);

  const handleAudioGuide = () => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    if (isSpeaking) {
      stopSpeech();
      return;
    }

    const parts = [
      t('register.hubTitle'),
      t('register.hubSubtitle'),
      t('register.jobSeekerOptionTitle'),
      t('register.employerOptionTitle'),
    ];
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(parts.join('. '));
    utterance.lang = speechLang;
    utterance.rate = 0.92;
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);
    setIsSpeaking(true);
    window.speechSynthesis.speak(utterance);
  };

  const biInline = (key) => {
    const enVal = en(key);
    if (!isBilingual) return enVal;
    const localVal = t(key);
    if (!localVal || localVal === enVal) return enVal;
    return `${enVal} / ${localVal}`;
  };

  const registerOptions = [
    {
      role: 'jobseeker',
      icon: 'bi-person-badge-fill',
      badgeClass: 'gjr-badge-jobseeker',
      badgeKey: 'roles.jobseeker',
      titleKey: 'register.jobSeekerOptionTitle',
      descKey: 'register.jobSeekerOptionDesc',
      to: '/register/job-seeker',
    },
    {
      role: 'employer',
      icon: 'bi-shop',
      badgeClass: 'gjr-badge-employer',
      badgeKey: 'roles.employer',
      titleKey: 'register.employerOptionTitle',
      descKey: 'register.employerOptionDesc',
      to: '/register/employer',
    },
  ];

  return (
    <div className="gjr-page">
      <div className="gjr-container">
        {/* Hero Headline & Village Illustration */}
        <section className="gjr-hero">
          <h2 className="gjr-hero-title">
            Register to find local jobs near your village.
          </h2>
          {activeLang === 'ta' && (
            <p className="gjr-hero-title-regional">
              உங்கள் கிராமத்திற்கு அருகிலுள்ள வேலைகளைக் கண்டறிய பதிவு செய்யவும்.
            </p>
          )}
          {activeLang === 'hi' && (
            <p className="gjr-hero-title-regional">
              अपने गाँव के पास स्थानीय नौकरियाँ खोजने के लिए पंजीकरण करें।
            </p>
          )}
          <p className="gjr-hero-features">
            Free registration • Hyper-local matching • SMS &amp; Voice alerts
          </p>
          {activeLang === 'ta' && (
            <p className="gjr-hero-features-regional">
              இலவச பதிவு • கிராம அளவிலான வேலைகள் • குரல் &amp; எஸ்.எம்.எஸ் அறிவிப்புகள்
            </p>
          )}
          {activeLang === 'hi' && (
            <p className="gjr-hero-features-regional">
              निःशुल्क पंजीकरण • स्थानीय मिलान • एसएमएस और वॉयस अलर्ट
            </p>
          )}
          <div className="gjr-hero-img-wrap">
            <img
              src={villageHeroImg}
              alt="Village workers and Common Service Centre illustration"
              className="gjr-hero-img"
            />
          </div>
        </section>

        {/* Top Header Banner Card */}
        <section className="gjr-banner">
          <div className="gjr-banner-content">
            <h1 className="gjr-heading">
              <i className="bi bi-person-plus-fill gjr-heading-icon" aria-hidden="true" />
              <span>{en('register.hubTitle')}</span>
            </h1>
            {isBilingual && t('register.hubTitle') !== en('register.hubTitle') && (
              <p className="gjr-heading-regional">{t('register.hubTitle')}</p>
            )}
            <p className="gjr-subtitle">{en('register.hubSubtitle')}</p>
            {isBilingual && t('register.hubSubtitle') !== en('register.hubSubtitle') && (
              <p className="gjr-subtitle-regional">{t('register.hubSubtitle')}</p>
            )}
          </div>

          <button
            type="button"
            onClick={handleAudioGuide}
            className={`gjr-audio-btn ${isSpeaking ? 'speaking' : ''}`}
          >
            <i
              className={`bi ${isSpeaking ? 'bi-stop-circle-fill' : 'bi-volume-up-fill'}`}
              aria-hidden="true"
            />
            <span>
              {isSpeaking ? 'Stop Audio' : 'Audio Guide'}
            </span>
          </button>
        </section>

        {/* Two Equal-Height Role Cards */}
        <div className="gjr-grid">
          {registerOptions.map((item) => (
            <div key={item.role} className="gjr-card">
              <span className={`gjr-badge ${item.badgeClass}`}>
                <i className={`bi ${item.icon}`} aria-hidden="true" />
                <span>{biInline(item.badgeKey)}</span>
              </span>

              <h2 className="gjr-card-title">{en(item.titleKey)}</h2>
              {isBilingual && t(item.titleKey) !== en(item.titleKey) && (
                <p className="gjr-card-title-regional">{t(item.titleKey)}</p>
              )}

              <p className="gjr-card-desc">{en(item.descKey)}</p>
              {isBilingual && t(item.descKey) !== en(item.descKey) && (
                <p className="gjr-card-desc-regional">{t(item.descKey)}</p>
              )}

              <div className="mt-auto">
                <Link to={item.to} className="gjr-cta-btn">
                  <i className={`bi ${item.icon}`} aria-hidden="true" />
                  <span>{biInline(item.titleKey)}</span>
                </Link>
              </div>
            </div>
          ))}
        </div>

        {/* Link back to Login */}
        <div className="gjr-footer-link">
          <p className="small text-secondary mb-1">
            {biInline('auth.alreadyAccountPrompt')}
          </p>
          <Link to="/login" className="gjr-login-link">
            <i className="bi bi-box-arrow-in-right me-1" aria-hidden="true" />
            <span>{biInline('auth.goToLogin')}</span>
          </Link>
        </div>
      </div>
    </div>
  );
}

export default RegisterPage;
