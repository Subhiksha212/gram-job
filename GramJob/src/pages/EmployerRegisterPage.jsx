// 4-Step Employer Registration Wizard (/register/employer).
// Matches the split-screen, stepper, Read Aloud TTS, microphone STT, pan-India locations,
// and dual PIN UX of JobSeekerRegisterPage.jsx while keeping all 16 employer questions.

import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import locations from '../data/locations.js';
import {
  LANGUAGES,
  PICTURE_ICONS,
  getSpeechLang,
  getTranslation,
} from '../data/translations.js';
import {
  EMPLOYER_WIZARD_I18N,
  getEmployerWizardText,
} from '../data/employerWizardTranslations.js';
import { registerEmployer } from '../services/authService.js';
import villageHeroImg from '../assets/gramjob-register-hero.jpg';
import './LoginPage.css';
import './JobSeekerRegisterPage.css';

const MOBILE_REGEX = /^[6-9]\d{9}$/;
const PINCODE_REGEX = /^\d{6}$/;
const PIN_REGEX = /^\d{4}$/;

const BUSINESS_CATEGORIES = [
  'Agriculture',
  'Hotel and catering',
  'Household services',
  'Factory and manufacturing',
  'Construction',
  'Transportation',
  'Retail and sales',
  'Healthcare',
  'IT and software',
  'Other',
];

const EMP_TYPES = [
  { id: 'full_time', label: 'Full-time' },
  { id: 'part_time', label: 'Part-time' },
  { id: 'daily_wage', label: 'Daily wage' },
  { id: 'temporary', label: 'Temporary' },
  { id: 'contract', label: 'Contract' },
  { id: 'permanent', label: 'Permanent' },
];

const HIRING_TIMELINES = [
  'Immediately',
  'Within 1 week',
  'Within 15 days',
  'Within 1 month',
  'Regularly / Ongoing',
];

const STEP_LABELS = [
  'Contact & Business',
  'Location',
  'Hiring Details',
  'Preferences & PIN',
];

function IndiaFlagIcon() {
  return (
    <svg width="22" height="15" viewBox="0 0 22 15" aria-hidden="true" style={{ borderRadius: '2px', flexShrink: 0, border: '1px solid #e5e7eb' }}>
      <rect width="22" height="5" fill="#FF9933" />
      <rect y="5" width="22" height="5" fill="#FFFFFF" />
      <rect y="10" width="22" height="5" fill="#138808" />
      <circle cx="11" cy="7.5" r="1.8" fill="none" stroke="#000080" strokeWidth="0.6" />
    </svg>
  );
}

function getLocLabel(item, langCode) {
  if (!item?.name) return '';
  if (typeof item.name === 'string') return item.name;
  return item.name[langCode] || item.name.en || '';
}

function BiLabel({ enText, localText, showLocal }) {
  return (
    <>
      <span className="d-block">{enText}</span>
      {showLocal && localText && localText !== enText && (
        <span className="d-block small fw-normal text-success mt-0" style={{ fontSize: '0.8rem' }}>
          {localText}
        </span>
      )}
    </>
  );
}

function EmployerRegisterPage() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const activeLang = (i18n.language || 'en').split('-')[0];
  const speechLang = getSpeechLang(activeLang);
  const en = getTranslation('en');
  const tDict = getTranslation(activeLang);
  const hasRegional = activeLang !== 'en' && tDict !== en;
  const ewEn = EMPLOYER_WIZARD_I18N.en;
  const ewLoc = getEmployerWizardText(activeLang);
  const showEwLocal = activeLang !== 'en' && ewLoc !== ewEn;

  const [step, setStep] = useState(1);
  const [isSpeaking, setIsSpeaking] = useState(false);

  // Step 1 – Contact & Business (Questions 1–4)
  const [contactPerson, setContactPerson] = useState(''); // 1
  const [mobile, setMobile] = useState(''); // 2
  const [companyName, setCompanyName] = useState(''); // 3
  const [businessCategory, setBusinessCategory] = useState(''); // 4

  // Step 2 – Location (Questions 5–6)
  const [village, setVillage] = useState(''); // 5
  const [stateId, setStateId] = useState(''); // 6a
  const [districtId, setDistrictId] = useState(''); // 6b
  const [pincode, setPincode] = useState('');

  // Step 3 – Hiring Details (Questions 7–14)
  const [workerTypes, setWorkerTypes] = useState(''); // 7
  const [requiredSkillsText, setRequiredSkillsText] = useState(''); // 8
  const [workerCount, setWorkerCount] = useState(''); // 9
  const [offeredWage, setOfferedWage] = useState(''); // 10
  const [employmentTypes, setEmploymentTypes] = useState(['full_time']); // 11
  const [workingHours, setWorkingHours] = useState(''); // 12
  const [hiringTimeline, setHiringTimeline] = useState('Immediately'); // 13
  const [requiredLanguages, setRequiredLanguages] = useState(['en']); // 14

  // Step 4 – Preferences & Dual PIN (Questions 15–16 + PINs)
  const [prefersVoicePosting, setPrefersVoicePosting] = useState(false); // 15
  const [autoRecommendCandidates, setAutoRecommendCandidates] = useState(true); // 16
  const [verificationNote, setVerificationNote] = useState('');
  const [selectedIcons, setSelectedIcons] = useState([]);
  const [numericPin, setNumericPin] = useState('');
  const [showPin, setShowPin] = useState(false);

  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');

  useEffect(() => {
    document.title = 'Employer Registration - GramJob';
  }, []);

  const stopSpeech = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
  }, []);

  const speak = useCallback(
    (text) => {
      if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = speechLang;
      u.rate = 0.94;
      u.onend = () => setIsSpeaking(false);
      u.onerror = () => setIsSpeaking(false);
      setIsSpeaking(true);
      window.speechSynthesis.speak(u);
    },
    [speechLang]
  );

  useEffect(() => () => stopSpeech(), [stopSpeech]);

  const selectedState = useMemo(
    () => locations.find((s) => s.id === stateId) || null,
    [stateId]
  );
  const districts = selectedState?.districts || [];

  const toggleItem = (list, setter, val) => {
    setter(list.includes(val) ? list.filter((x) => x !== val) : [...list, val]);
  };

  const handleIconClick = (iconObj) => {
    setErrors((p) => ({ ...p, picturePin: '' }));
    setSelectedIcons((prev) => {
      if (prev.includes(iconObj.id)) return prev.filter((id) => id !== iconObj.id);
      if (prev.length >= 2) return [prev[1], iconObj.id];
      return [...prev, iconObj.id];
    });
  };

  const listenVoice = (setter) => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      speak('Voice typing is not supported in this browser.');
      return;
    }
    const rec = new SR();
    rec.lang = speechLang;
    rec.interimResults = false;
    rec.onresult = (e) => {
      const txt = e.results?.[0]?.[0]?.transcript || '';
      if (txt) setter((prev) => (prev ? `${prev}, ${txt.trim()}` : txt.trim()));
    };
    rec.start();
  };

  const validateStep = (s) => {
    const next = {};
    if (s === 1) {
      if (!contactPerson.trim()) next.contactPerson = 'Enter your full name.';
      if (!MOBILE_REGEX.test(mobile)) next.mobile = 'Enter a valid 10-digit Indian mobile number.';
      if (!companyName.trim()) next.companyName = 'Enter your company or business name.';
      if (!businessCategory) next.businessCategory = 'Select your business category.';
    } else if (s === 2) {
      if (!village.trim()) next.village = 'Enter your business location.';
      if (!stateId) next.stateId = 'Select your state.';
      if (!districtId) next.districtId = 'Select your district.';
      if (pincode && !PINCODE_REGEX.test(pincode)) next.pincode = 'PIN code must be 6 digits.';
    } else if (s === 4) {
      if (selectedIcons.length !== 2) next.picturePin = 'Select 2 pictures for your Visual PIN.';
      if (!PIN_REGEX.test(numericPin)) next.numericPin = 'Enter a 4-digit numeric PIN.';
    }
    setErrors(next);
    if (Object.keys(next).length > 0) {
      speak('Please fill in the highlighted fields.');
      return false;
    }
    return true;
  };

  const goNext = () => {
    if (validateStep(step)) {
      stopSpeech();
      setStep((s) => Math.min(4, s + 1));
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const goBack = () => {
    stopSpeech();
    setStep((s) => Math.max(1, s - 1));
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitError('');
    if (!validateStep(4)) return;

    const picturePin = selectedIcons
      .map((id) => PICTURE_ICONS.find((i) => i.id === id)?.code || '')
      .join('');
    const reqSkills = requiredSkillsText
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    setSubmitting(true);
    const result = await registerEmployer({
      contactPerson: contactPerson.trim(),
      mobile: mobile.trim(),
      companyName: companyName.trim(),
      businessCategory,
      village: village.trim(),
      stateId,
      districtId,
      pincode: pincode.trim(),
      workerTypes: workerTypes.trim(),
      requiredSkills: reqSkills,
      workerCount: workerCount === '' ? null : Number(workerCount),
      offeredWage: offeredWage.trim(),
      employmentTypes,
      workingHours: workingHours.trim(),
      hiringTimeline,
      requiredLanguages,
      prefersVoicePosting,
      autoRecommendCandidates,
      verificationNote: verificationNote.trim(),
      password: numericPin,
      picturePin,
    });
    setSubmitting(false);

    if (!result.ok) {
      setSubmitError(result.error || 'Could not save employer registration.');
      return;
    }

    stopSpeech();
    navigate('/register/success', {
      state: {
        role: 'employer',
        name: companyName.trim(),
        mobile: mobile.trim(),
      },
    });
  };

  const stepAudioText = [
    'Step 1. Contact and Business Details. Enter your full name, 10 digit mobile number, business name, and business category.',
    'Step 2. Business Location. Enter your village or town, optional PIN code, state, and district.',
    'Step 3. Hiring Details. Add worker types, required skills, worker count, wage, working hours, employment type, hiring timeline, and languages.',
    'Step 4. Preferences and Login PIN. Choose your posting preferences, optional verification details, and set both your 2 picture PIN and 4 digit PIN.',
  ][step - 1];

  return (
    <div className="gjw-split-page">
      <main className="gjw-split-main">
        {/* Left Column: Pinned Village Hero Illustration */}
        <section className="gjw-split-left" aria-label="GramJob Employer Registration Overview">
          <span
            className="badge rounded-pill mb-2 px-3 py-2 fw-semibold"
            style={{ backgroundColor: '#dcfce7', color: '#166534', fontSize: '0.8rem' }}
          >
            {ewEn.badge}
            {showEwLocal && ` • ${ewLoc.badge}`}
          </span>
          <h2 className="gjw-hero-title">
            {ewEn.heroTitle}
          </h2>
          {showEwLocal && (
            <p className="gjw-hero-title-regional">
              {ewLoc.heroTitle}
            </p>
          )}
          <p className="gjw-hero-features">
            {ewEn.heroFeatures}
          </p>
          <div className="gjw-hero-img-wrap">
            <img
              src={villageHeroImg}
              alt="Village employer and local workers"
              className="gjw-hero-img"
            />
          </div>
        </section>

        {/* Right Column: Step-by-Step Employer Wizard Card */}
        <section className="gjw-split-right">
          <div className="gjw-card">
            <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
              <div>
                <h1 className="h3 fw-bold mb-0">
                  {ewEn.pageTitle}
                  {showEwLocal && (
                    <span className="d-block fs-6 fw-semibold text-success mt-1">{ewLoc.pageTitle}</span>
                  )}
                </h1>
                <p className="small text-secondary mb-0 mt-1">
                  Step {step} of 4 — {ewEn.steps[step - 1]}
                  {showEwLocal && ` (${ewLoc.steps[step - 1]})`}
                </p>
              </div>
              <button
                type="button"
                className={`gjw-read-btn ${isSpeaking ? 'speaking' : ''}`}
                onClick={() => (isSpeaking ? stopSpeech() : speak(stepAudioText))}
              >
                <i className={`bi ${isSpeaking ? 'bi-stop-circle-fill' : 'bi-volume-up-fill'}`} />
                <span>
                  {isSpeaking
                    ? `${ewEn.stopAudio}${showEwLocal ? ` / ${ewLoc.stopAudio}` : ''}`
                    : `${ewEn.readAloud}${showEwLocal ? ` / ${ewLoc.readAloud}` : ''}`}
                </span>
              </button>
            </div>

            {/* 4-Step Progress Bar */}
            <div className="d-flex align-items-center gap-2 mb-3" aria-label="Registration progress">
              {ewEn.steps.map((label, idx) => {
                const n = idx + 1;
                const active = n === step;
                const done = n < step;
                return (
                  <div key={label} className="flex-fill text-center">
                    <div
                      className="rounded-pill mb-1"
                      style={{
                        height: 6,
                        backgroundColor: active || done ? '#16a34a' : '#e5e7eb',
                        transition: 'background-color 0.2s ease',
                      }}
                    />
                    <span
                      className={`small d-block lh-sm ${active ? 'fw-bold text-success' : done ? 'text-dark' : 'text-secondary'}`}
                      style={{ fontSize: '0.72rem' }}
                    >
                      {n}. {label}
                      {showEwLocal && (
                        <span className="d-block opacity-75" style={{ fontSize: '0.68rem' }}>
                          {ewLoc.steps[idx]}
                        </span>
                      )}
                    </span>
                  </div>
                );
              })}
            </div>

            <div className="alert alert-warning rounded-4 small py-2 px-3 mb-3" role="status">
              <i className="bi bi-shield-exclamation me-2" aria-hidden="true" />
              <span>{ewEn.pendingNote}</span>
              {showEwLocal && (
                <span className="d-block mt-1 opacity-75">{ewLoc.pendingNote}</span>
              )}
            </div>

            {submitError && (
              <div className="alert alert-danger rounded-3 mb-3" role="alert">
                {submitError}
              </div>
            )}

            <form onSubmit={handleSubmit} noValidate>
              {/* STEP 1: Contact & Business */}
              {step === 1 && (
                <div className="row g-3">
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-name">
                      <BiLabel enText={ewEn.q1} localText={ewLoc.q1} showLocal={showEwLocal} />
                    </label>
                    <input
                      id="emp-name"
                      type="text"
                      className={`form-control gj-input ${errors.contactPerson ? 'is-invalid' : ''}`}
                      placeholder="Contact person name"
                      value={contactPerson}
                      onChange={(e) => {
                        setContactPerson(e.target.value);
                        setErrors((p) => ({ ...p, contactPerson: '' }));
                      }}
                    />
                    {errors.contactPerson && <div className="text-danger small mt-1">{errors.contactPerson}</div>}
                  </div>

                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-mobile">
                      <BiLabel enText={ewEn.q2} localText={ewLoc.q2} showLocal={showEwLocal} />
                    </label>
                    <div className={`gjl-phone-wrap ${errors.mobile ? 'invalid' : MOBILE_REGEX.test(mobile) ? 'valid' : ''}`}>
                      <span className="gjl-phone-prefix">
                        <IndiaFlagIcon />
                        <span>+91</span>
                      </span>
                      <input
                        id="emp-mobile"
                        type="tel"
                        inputMode="numeric"
                        maxLength={10}
                        className="gjl-phone-input"
                        placeholder="10-digit mobile number"
                        value={mobile}
                        onChange={(e) => {
                          setMobile(e.target.value.replace(/\D/g, '').slice(0, 10));
                          setErrors((p) => ({ ...p, mobile: '' }));
                        }}
                      />
                    </div>
                    {errors.mobile && <div className="text-danger small mt-1">{errors.mobile}</div>}
                  </div>

                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-company">
                      <BiLabel enText={ewEn.q3} localText={ewLoc.q3} showLocal={showEwLocal} />
                    </label>
                    <input
                      id="emp-company"
                      type="text"
                      className={`form-control gj-input ${errors.companyName ? 'is-invalid' : ''}`}
                      placeholder="e.g. Kaveri Farm Services"
                      value={companyName}
                      onChange={(e) => {
                        setCompanyName(e.target.value);
                        setErrors((p) => ({ ...p, companyName: '' }));
                      }}
                    />
                    {errors.companyName && <div className="text-danger small mt-1">{errors.companyName}</div>}
                  </div>

                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-cat">
                      <BiLabel enText={ewEn.q4} localText={ewLoc.q4} showLocal={showEwLocal} />
                    </label>
                    <select
                      id="emp-cat"
                      className={`form-select gj-select ${errors.businessCategory ? 'is-invalid' : ''}`}
                      value={businessCategory}
                      onChange={(e) => {
                        setBusinessCategory(e.target.value);
                        setErrors((p) => ({ ...p, businessCategory: '' }));
                      }}
                    >
                      <option value="">Select Business Category</option>
                      {BUSINESS_CATEGORIES.map((c) => (
                        <option key={c} value={c}>{c}</option>
                      ))}
                    </select>
                    {errors.businessCategory && <div className="text-danger small mt-1">{errors.businessCategory}</div>}
                  </div>
                </div>
              )}

              {/* STEP 2: Location */}
              {step === 2 && (
                <div className="row g-3">
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-village">
                      5. Where is your business located? *
                    </label>
                    <input
                      id="emp-village"
                      type="text"
                      className={`form-control gj-input ${errors.village ? 'is-invalid' : ''}`}
                      placeholder="Village, town, or area"
                      value={village}
                      onChange={(e) => {
                        setVillage(e.target.value);
                        setErrors((p) => ({ ...p, village: '' }));
                      }}
                    />
                    {errors.village && <div className="text-danger small mt-1">{errors.village}</div>}
                  </div>

                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-pin">
                      Business PIN code (Optional)
                    </label>
                    <input
                      id="emp-pin"
                      type="tel"
                      inputMode="numeric"
                      maxLength={6}
                      className={`form-control gj-input ${errors.pincode ? 'is-invalid' : ''}`}
                      placeholder="6-digit PIN code"
                      value={pincode}
                      onChange={(e) => {
                        setPincode(e.target.value.replace(/\D/g, '').slice(0, 6));
                        setErrors((p) => ({ ...p, pincode: '' }));
                      }}
                    />
                    {errors.pincode && <div className="text-danger small mt-1">{errors.pincode}</div>}
                  </div>

                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-state">
                      6a. Which state? *
                    </label>
                    <select
                      id="emp-state"
                      className={`form-select gj-select ${errors.stateId ? 'is-invalid' : ''}`}
                      value={stateId}
                      onChange={(e) => {
                        setStateId(e.target.value);
                        setDistrictId('');
                        setErrors((p) => ({ ...p, stateId: '', districtId: '' }));
                      }}
                    >
                      <option value="">Select State / UT</option>
                      {locations.map((st) => (
                        <option key={st.id} value={st.id}>{getLocLabel(st, activeLang)}</option>
                      ))}
                    </select>
                    {errors.stateId && <div className="text-danger small mt-1">{errors.stateId}</div>}
                  </div>

                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-dist">
                      6b. Which district? *
                    </label>
                    <select
                      id="emp-dist"
                      className={`form-select gj-select ${errors.districtId ? 'is-invalid' : ''}`}
                      value={districtId}
                      disabled={!stateId}
                      onChange={(e) => {
                        setDistrictId(e.target.value);
                        setErrors((p) => ({ ...p, districtId: '' }));
                      }}
                    >
                      <option value="">{stateId ? 'Select District' : 'Select State first'}</option>
                      {districts.map((d) => (
                        <option key={d.id} value={d.id}>{getLocLabel(d, activeLang)}</option>
                      ))}
                    </select>
                    {errors.districtId && <div className="text-danger small mt-1">{errors.districtId}</div>}
                  </div>
                </div>
              )}

              {/* STEP 3: Hiring Details */}
              {step === 3 && (
                <div className="row g-3">
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-wtypes">
                      7. What types of workers do you regularly hire?
                    </label>
                    <div className="input-group">
                      <input
                        id="emp-wtypes"
                        type="text"
                        className="form-control gj-input"
                        placeholder="e.g. Farm helpers, Tractor drivers"
                        value={workerTypes}
                        onChange={(e) => setWorkerTypes(e.target.value)}
                      />
                      <button type="button" className="btn btn-outline-secondary" onClick={() => listenVoice(setWorkerTypes)}>
                        <i className="bi bi-mic" />
                      </button>
                    </div>
                  </div>

                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-skills">
                      8. What skills do you require? (comma-separated)
                    </label>
                    <div className="input-group">
                      <input
                        id="emp-skills"
                        type="text"
                        className="form-control gj-input"
                        placeholder="e.g. harvesting, driving, cooking"
                        value={requiredSkillsText}
                        onChange={(e) => setRequiredSkillsText(e.target.value)}
                      />
                      <button type="button" className="btn btn-outline-secondary" onClick={() => listenVoice(setRequiredSkillsText)}>
                        <i className="bi bi-mic" />
                      </button>
                    </div>
                  </div>

                  <div className="col-12 col-md-4">
                    <label className="form-label fw-bold" htmlFor="emp-count">
                      9. How many workers do you need?
                    </label>
                    <input
                      id="emp-count"
                      type="number"
                      min={1}
                      className="form-control gj-input"
                      placeholder="e.g. 5"
                      value={workerCount}
                      onChange={(e) => setWorkerCount(e.target.value)}
                    />
                  </div>

                  <div className="col-12 col-md-4">
                    <label className="form-label fw-bold" htmlFor="emp-wage">
                      10. Salary or daily wage offered?
                    </label>
                    <input
                      id="emp-wage"
                      type="text"
                      className="form-control gj-input"
                      placeholder="e.g. ₹700/day or ₹15,000/mo"
                      value={offeredWage}
                      onChange={(e) => setOfferedWage(e.target.value)}
                    />
                  </div>

                  <div className="col-12 col-md-4">
                    <label className="form-label fw-bold" htmlFor="emp-hours">
                      12. Working hours?
                    </label>
                    <input
                      id="emp-hours"
                      type="text"
                      className="form-control gj-input"
                      placeholder="e.g. 8 AM - 5 PM"
                      value={workingHours}
                      onChange={(e) => setWorkingHours(e.target.value)}
                    />
                  </div>

                  <div className="col-12">
                    <label className="form-label fw-bold d-block">
                      11. What type of employment do you provide?
                    </label>
                    <div className="gjw-pill-group">
                      {EMP_TYPES.map((em) => (
                        <button
                          key={em.id}
                          type="button"
                          className={`gjw-pill-btn ${employmentTypes.includes(em.id) ? 'active' : ''}`}
                          onClick={() => toggleItem(employmentTypes, setEmploymentTypes, em.id)}
                        >
                          {em.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="emp-when">
                      13. When do you need workers?
                    </label>
                    <select
                      id="emp-when"
                      className="form-select gj-select"
                      value={hiringTimeline}
                      onChange={(e) => setHiringTimeline(e.target.value)}
                    >
                      {HIRING_TIMELINES.map((h) => (
                        <option key={h} value={h}>{h}</option>
                      ))}
                    </select>
                  </div>

                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold d-block">
                      14. Languages workers should understand
                    </label>
                    <div className="d-flex flex-wrap gap-1">
                      {LANGUAGES.map((l) => (
                        <button
                          key={l.code}
                          type="button"
                          className={`btn btn-sm rounded-pill ${requiredLanguages.includes(l.code) ? 'btn-primary' : 'btn-outline-secondary'}`}
                          onClick={() => toggleItem(requiredLanguages, setRequiredLanguages, l.code)}
                        >
                          {l.label.split(' ')[0]}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* STEP 4: Preferences & Dual PIN */}
              {step === 4 && (
                <div className="row g-3">
                  <div className="col-12 col-md-6">
                    <div className="form-check form-switch p-3 border rounded-3 bg-light">
                      <input
                        id="emp-voice"
                        type="checkbox"
                        className="form-check-input ms-0 me-2"
                        checked={prefersVoicePosting}
                        onChange={(e) => setPrefersVoicePosting(e.target.checked)}
                      />
                      <label htmlFor="emp-voice" className="form-check-label fw-semibold">
                        15. Prefer posting vacancies by speaking instead of typing?
                      </label>
                    </div>
                  </div>

                  <div className="col-12 col-md-6">
                    <div className="form-check form-switch p-3 border rounded-3 bg-light">
                      <input
                        id="emp-auto"
                        type="checkbox"
                        className="form-check-input ms-0 me-2"
                        checked={autoRecommendCandidates}
                        onChange={(e) => setAutoRecommendCandidates(e.target.checked)}
                      />
                      <label htmlFor="emp-auto" className="form-check-label fw-semibold">
                        16. Let GramJob recommend suitable candidates automatically?
                      </label>
                    </div>
                  </div>

                  <div className="col-12">
                    <label className="form-label fw-bold" htmlFor="emp-verify">
                      Separate Verification Details (Optional — e.g. shop license/GST/local reference)
                    </label>
                    <input
                      id="emp-verify"
                      type="text"
                      className="form-control gj-input"
                      placeholder="Never share Aadhaar numbers"
                      value={verificationNote}
                      onChange={(e) => setVerificationNote(e.target.value)}
                    />
                  </div>

                  {/* Dual PIN */}
                  <div className="col-12">
                    <div className="gj-section-box p-3">
                      <div className="fw-bold mb-1">Set Both Login Security Methods *</div>
                      <p className="small text-secondary mb-3">
                        Set both a <strong>2-Picture Visual PIN</strong> and a <strong>4-Digit Numeric PIN</strong>. During login, entering either one is enough.
                      </p>
                      <div className="bg-white border rounded-4 p-3 mb-3">
                        <div className="gjl-slots mb-3">
                          {[0, 1].map((idx) => {
                            const iconObj = PICTURE_ICONS.find((i) => i.id === selectedIcons[idx]);
                            return (
                              <div key={idx} className={`gjl-slot ${iconObj ? 'filled' : ''}`}>
                                <span className="gjl-slot-num">#{idx + 1}</span>
                                {iconObj ? (
                                  <>
                                    <span style={{ fontSize: '1.5rem' }}>{iconObj.emoji}</span>
                                    <span>{en.icons[iconObj.id]}</span>
                                  </>
                                ) : (
                                  <span className="small">Slot #{idx + 1}</span>
                                )}
                              </div>
                            );
                          })}
                        </div>
                        <div className="gjl-icon-grid">
                          {PICTURE_ICONS.map((iconObj) => {
                            const idx = selectedIcons.indexOf(iconObj.id);
                            return (
                              <button
                                key={iconObj.id}
                                type="button"
                                className={`gjl-icon-tile ${idx !== -1 ? 'selected' : ''}`}
                                onClick={() => handleIconClick(iconObj)}
                              >
                                {idx !== -1 && <span className="gjl-icon-badge">#{idx + 1}</span>}
                                <span className="gjl-icon-emoji">{iconObj.emoji}</span>
                                <span className="gjl-icon-label">{en.icons[iconObj.id]}</span>
                                {hasRegional && tDict.icons?.[iconObj.id] && (
                                  <span className="gjl-icon-sublabel">{tDict.icons[iconObj.id]}</span>
                                )}
                              </button>
                            );
                          })}
                        </div>
                        {errors.picturePin && <div className="text-danger small mt-2">{errors.picturePin}</div>}
                      </div>

                      <div className="bg-white border rounded-4 p-3">
                        <label htmlFor="emp-numpin" className="form-label fw-bold mb-2">
                          2. 4-Digit Numeric PIN
                        </label>
                        <div className="input-group">
                          <input
                            id="emp-numpin"
                            type={showPin ? 'text' : 'password'}
                            inputMode="numeric"
                            maxLength={4}
                            className={`form-control form-control-lg rounded-start-4 fw-bold ${errors.numericPin ? 'is-invalid' : ''}`}
                            placeholder="Enter 4-digit PIN"
                            value={numericPin}
                            onChange={(e) => {
                              setNumericPin(e.target.value.replace(/\D/g, '').slice(0, 4));
                              setErrors((p) => ({ ...p, numericPin: '' }));
                            }}
                          />
                          <button
                            type="button"
                            className="btn btn-outline-secondary rounded-end-4 fw-semibold px-3"
                            onClick={() => setShowPin((p) => !p)}
                          >
                            {showPin ? 'Hide' : 'Show'}
                          </button>
                        </div>
                        {errors.numericPin && <div className="text-danger small mt-2">{errors.numericPin}</div>}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Navigation Buttons */}
              <div className="d-flex flex-wrap justify-content-between gap-2 mt-4 pt-3 border-top">
                {step === 1 ? (
                  <Link to="/register" className="btn btn-outline-secondary gj-btn px-4">
                    <i className="bi bi-arrow-left" aria-hidden="true" />
                    <span>
                      {ewEn.back}
                      {showEwLocal ? ` / ${ewLoc.back}` : ''}
                    </span>
                  </Link>
                ) : (
                  <button type="button" className="btn btn-outline-secondary gj-btn px-4" onClick={goBack}>
                    <i className="bi bi-arrow-left" aria-hidden="true" />
                    <span>
                      {ewEn.previous}
                      {showEwLocal ? ` / ${ewLoc.previous}` : ''}
                    </span>
                  </button>
                )}

                {step < 4 ? (
                  <button type="button" className="btn btn-primary gj-btn px-4" onClick={goNext}>
                    <span>
                      {ewEn.next}: {ewEn.steps[step]}
                      {showEwLocal ? ` / ${ewLoc.next}` : ''}
                    </span>
                    <i className="bi bi-arrow-right" aria-hidden="true" />
                  </button>
                ) : (
                  <button type="submit" className="btn btn-primary gj-btn px-4" disabled={submitting}>
                    <span>
                      {submitting
                        ? 'Saving...'
                        : `${ewEn.finish}${showEwLocal ? ` / ${ewLoc.finish}` : ''}`}
                    </span>
                  </button>
                )}
              </div>

              <div className="text-center small text-secondary mt-3">
                {ewEn.alreadyRegistered}{' '}
                <Link to="/login" className="fw-semibold text-success text-decoration-none">
                  {ewEn.loginHere}
                </Link>
                {showEwLocal && (
                  <span className="ms-2 opacity-75">
                    ({ewLoc.alreadyRegistered}{' '}
                    <Link to="/login" className="fw-semibold text-success text-decoration-none">
                      {ewLoc.loginHere}
                    </Link>
                    )
                  </span>
                )}
              </div>
            </form>
          </div>
        </section>
      </main>
    </div>
  );
}

export default EmployerRegisterPage;
