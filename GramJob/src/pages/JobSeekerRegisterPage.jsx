// Complete 5-Step Job Seeker Registration Wizard (/register/job-seeker).
// Covers all 28 requested questions + dual PINs (2-Picture Visual PIN + 4-Digit Numeric PIN),
// Read Aloud TTS, microphone STT, pan-India locations (all 38 TN districts), and QR Trust Card.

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
import { WIZARD_I18N, getWizardText } from '../data/wizardTranslations.js';
import { registerJobSeeker } from '../services/authService.js';
import villageHeroImg from '../assets/gramjob-register-hero.jpg';
import './LoginPage.css';
import './JobSeekerRegisterPage.css';

const MOBILE_REGEX = /^[6-9]\d{9}$/;
const PINCODE_REGEX = /^\d{6}$/;
const PIN_REGEX = /^\d{4}$/;

const TRAVEL_OPTIONS = [
  { id: 'within_village', en: 'Within my village', ta: 'என் கிராமத்திற்குள்' },
  { id: 'within_5_km', en: 'Within 5 km', ta: '5 கி.மீ.க்குள்' },
  { id: 'within_10_km', en: 'Within 10 km', ta: '10 கி.மீ.க்குள்' },
  { id: 'within_25_km', en: 'Within 25 km', ta: '25 கி.மீ.க்குள்' },
  { id: 'within_50_km', en: 'Within 50 km', ta: '50 கி.மீ.க்குள்' },
  { id: 'within_district', en: 'Anywhere in my district', ta: 'மாவட்டம் முழுவதும்' },
  { id: 'within_state', en: 'Anywhere in my state', ta: 'மாநிலம் முழுவதும்' },
  { id: 'anywhere_india', en: 'Anywhere in India', ta: 'இந்தியா முழுவதும்' },
];

const EDUCATION_LEVELS = [
  { id: 'none', en: 'No formal education', ta: 'பள்ளிப் படிப்பு இல்லை' },
  { id: 'primary', en: 'Primary school', ta: 'ஆரம்பக் கல்வி' },
  { id: 'secondary', en: 'Secondary school', ta: 'உயர்நிலைப் பள்ளி' },
  { id: 'higher_secondary', en: 'Higher secondary', ta: 'மேல்நிலைப் பள்ளி' },
  { id: 'iti', en: 'ITI', ta: 'ஐடிஐ' },
  { id: 'diploma', en: 'Diploma', ta: 'டிப்ளமோ' },
  { id: 'undergraduate', en: 'Undergraduate', ta: 'இளங்கலை' },
  { id: 'postgraduate', en: 'Postgraduate', ta: 'முதுகலை' },
  { id: 'other', en: 'Other', ta: 'மற்றவை' },
];

const SKILL_CARDS = [
  { id: 'farming', emoji: '🌾', bg: '#f0fdf4', en: 'Agriculture and farming', ta: 'விவசாயம்' },
  { id: 'cooking', emoji: '🍲', bg: '#fff1f2', en: 'Hotel and catering', ta: 'ஹோட்டல் / சமையல்' },
  { id: 'cleaning', emoji: '🧹', bg: '#ecfdf5', en: 'Household and domestic work', ta: 'வீட்டு வேலை' },
  { id: 'factory', emoji: '🏭', bg: '#f1f5f9', en: 'Factory and manufacturing', ta: 'தொழிற்சாலை' },
  { id: 'mason', emoji: '🧱', bg: '#fff7ed', en: 'Construction and daily wage', ta: 'கட்டுமானம் / தினக்கூலி' },
  { id: 'driving', emoji: '🚗', bg: '#eff6ff', en: 'Driving and delivery', ta: 'ஓட்டுநர் / டெலிவரி' },
  { id: 'tailoring', emoji: '🧵', bg: '#fdf2f8', en: 'Tailoring and handicrafts', ta: 'தையல் / கைவினை' },
  { id: 'shop', emoji: '🏪', bg: '#f5f3ff', en: 'Retail and sales', ta: 'கடை / விற்பனை' },
  { id: 'office', emoji: '🗂️', bg: '#fefce8', en: 'Office and administration', ta: 'அலுவலகம்' },
  { id: 'computer', emoji: '💻', bg: '#ecfeff', en: 'IT and software', ta: 'ஐடி / மென்பொருள்' },
  { id: 'healthcare', emoji: '🏥', bg: '#fef2f2', en: 'Healthcare support', ta: 'மருத்துவ உதவி' },
  { id: 'other', emoji: '🔧', bg: '#f8fafc', en: 'Other skills', ta: 'மற்ற திறன்கள்' },
];

const EXPERIENCE_YEARS = [
  { id: 'fresher', en: 'Fresher', ta: 'புதியவர்' },
  { id: 'less1', en: 'Less than 1 year', ta: '1 ஆண்டிற்குக் குறைவு' },
  { id: '1to2', en: '1–2 years', ta: '1–2 ஆண்டுகள்' },
  { id: '3to5', en: '3–5 years', ta: '3–5 ஆண்டுகள்' },
  { id: '5to10', en: '5–10 years', ta: '5–10 ஆண்டுகள்' },
  { id: '10plus', en: 'More than 10 years', ta: '10 ஆண்டுகளுக்கு மேல்' },
];

const JOB_CATEGORIES = [
  'Agriculture',
  'Hotel and catering',
  'Household work',
  'Factory work',
  'Construction',
  'Driving and delivery',
  'Tailoring',
  'Retail and sales',
  'Office work',
  'IT and software',
  'Healthcare support',
  'Government job guidance',
  'Other',
];

const EMPLOYMENT_TYPES = [
  { id: 'full_time', en: 'Full-time', ta: 'முழுநேரம்' },
  { id: 'part_time', en: 'Part-time', ta: 'பகுதிநேரம்' },
  { id: 'daily_wage', en: 'Daily wage', ta: 'தினக்கூலி' },
  { id: 'temporary', en: 'Temporary', ta: 'தற்காலிகம்' },
  { id: 'contract', en: 'Contract', ta: 'ஒப்பந்தம்' },
  { id: 'permanent', en: 'Permanent', ta: 'நிரந்தரம்' },
];

const START_OPTIONS = [
  { id: 'immediately', en: 'Immediately', ta: 'உடனே' },
  { id: 'within_week', en: 'Within one week', ta: '1 வாரத்திற்குள்' },
  { id: 'within_15_days', en: 'Within 15 days', ta: '15 நாட்களுக்குள்' },
  { id: 'within_month', en: 'Within one month', ta: '1 மாதத்திற்குள்' },
  { id: 'later', en: 'Later', ta: 'பின்னர்' },
];

const YES_NO_DEPENDS = [
  { id: 'yes', en: 'Yes', ta: 'ஆம்' },
  { id: 'no', en: 'No', ta: 'இல்லை' },
  { id: 'depends', en: 'Depends on the job', ta: 'வேலையைப் பொறுத்தது' },
];

const NOTIFY_CHANNELS = [
  { id: 'whatsapp', emoji: '💬', en: 'WhatsApp', ta: 'வாட்ஸ்அப்' },
  { id: 'sms', emoji: '📩', en: 'SMS', ta: 'குறுஞ்செய்தி (SMS)' },
  { id: 'phone_call', emoji: '📞', en: 'Phone call', ta: 'தொலைபேசி அழைப்பு' },
  { id: 'csc_centre', emoji: '🏢', en: 'CSC / Village Service Centre assistance', ta: 'CSC / கிராம சேவை மையம்' },
];

const STEP_META = [
  { n: 1, en: 'Personal Details', ta: 'தனிப்பட்ட விவரம்' },
  { n: 2, en: 'Location Details', ta: 'இருப்பிடம்' },
  { n: 3, en: 'Education & Skills', ta: 'கல்வி & திறன்கள்' },
  { n: 4, en: 'Job Preferences', ta: 'வேலை விருப்பம்' },
  { n: 5, en: 'Access & PIN', ta: 'அணுகல் & PIN' },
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

function haversineKm(lat1, lng1, lat2, lng2) {
  const R = 6371;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLng = ((lng2 - lng1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLng / 2) *
      Math.sin(dLng / 2);
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function getLocLabel(item, langCode) {
  if (!item?.name) return '';
  if (typeof item.name === 'string') return item.name;
  return item.name[langCode] || item.name.en || '';
}

function bi(obj, lang) {
  if (lang === 'en') return obj.en;
  const extra = obj[lang];
  return extra && extra !== obj.en ? `${obj.en} / ${extra}` : obj.en;
}

function QrTrustPattern({ seedText }) {
  const size = 11;
  const cells = [];
  let hash = 7;
  for (let i = 0; i < seedText.length; i += 1) {
    hash = (hash * 31 + seedText.charCodeAt(i)) % 100000;
  }
  for (let r = 0; r < size; r += 1) {
    for (let c = 0; c < size; c += 1) {
      const inCorner =
        (r < 3 && c < 3) || (r < 3 && c >= size - 3) || (r >= size - 3 && c < 3);
      const val = (hash + r * 17 + c * 29 + r * c * 7) % 3 !== 0;
      if (inCorner || val) {
        cells.push(
          <rect key={`${r}-${c}`} x={c * 8 + 4} y={r * 8 + 4} width="7" height="7" rx="1.2" fill="#14532d" />
        );
      }
    }
  }
  return (
    <svg width="92" height="92" viewBox="0 0 96 96" role="img" aria-label="Worker Trust QR" className="bg-white border rounded-3 p-1">
      {cells}
    </svg>
  );
}

function JobSeekerRegisterPage() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();

  const activeLang = (i18n.language || 'en').split('-')[0];
  const speechLang = getSpeechLang(activeLang);
  const en = getTranslation('en');
  const tDict = getTranslation(activeLang);
  const hasRegional = activeLang !== 'en' && tDict !== en;
  const wzEn = WIZARD_I18N.en;
  const wzLoc = getWizardText(activeLang);
  const wz = (key) => {
    if (activeLang === 'en' || !wzLoc[key] || wzLoc[key] === wzEn[key]) {
      return wzEn[key];
    }
    const cleanLocal = String(wzLoc[key]).replace(/^\d+\.\s*/, '');
    return (
      <>
        <span className="d-block">{wzEn[key]}</span>
        <span className="d-block fw-normal wz-sub" style={{ fontSize: '0.82em', lineHeight: 1.25 }}>
          {cleanLocal}
        </span>
      </>
    );
  };
  const wzStep = (idx) => {
    if (activeLang === 'en' || !wzLoc.steps?.[idx] || wzLoc.steps[idx] === wzEn.steps[idx]) {
      return wzEn.steps[idx];
    }
    return (
      <>
        <span className="d-block">{wzEn.steps[idx]}</span>
        <span className="d-block fw-normal opacity-75" style={{ fontSize: '0.82em', lineHeight: 1.2 }}>
          {wzLoc.steps[idx]}
        </span>
      </>
    );
  };

  const [step, setStep] = useState(1);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [listeningField, setListeningField] = useState('');
  const [geoMsg, setGeoMsg] = useState('');

  // Step 1 – Personal Details
  const [fullName, setFullName] = useState('');
  const [mobile, setMobile] = useState('');
  const [preferredLanguage, setPreferredLanguage] = useState(activeLang);
  const [dateOfBirth, setDateOfBirth] = useState('');
  const [age, setAge] = useState(25);
  const [gender, setGender] = useState(''); // Optional; never used in AI ranking

  // Step 2 – Location Details
  const [stateId, setStateId] = useState('');
  const [districtId, setDistrictId] = useState('');
  const [village, setVillage] = useState('');
  const [pincode, setPincode] = useState('');
  const [travelDistance, setTravelDistance] = useState('within_25_km');

  // Step 3 – Education & Skills
  const [education, setEducation] = useState('none');
  const [skills, setSkills] = useState([]);
  const [otherSkill, setOtherSkill] = useState('');
  const [hasExperience, setHasExperience] = useState(false);
  const [previousWork, setPreviousWork] = useState('');
  const [experience, setExperience] = useState('fresher');
  const [certificates, setCertificates] = useState('');

  // Step 4 – Job Preferences
  const [preferredCategories, setPreferredCategories] = useState([]);
  const [expectedSalary, setExpectedSalary] = useState('');
  const [payBasis, setPayBasis] = useState('daily');
  const [jobPreferences, setJobPreferences] = useState(['daily_wage']);
  const [startWhen, setStartWhen] = useState('immediately');
  const [relocate, setRelocate] = useState('no');
  const [crossDistrictOrState, setCrossDistrictOrState] = useState('no');

  // Step 5 – Accessibility, Notifications & Dual PIN
  const [prefersVoice, setPrefersVoice] = useState(false);
  const [wantsReadAloud, setWantsReadAloud] = useState(false);
  const [jobInfoLanguage, setJobInfoLanguage] = useState(activeLang);
  const [notificationChannels, setNotificationChannels] = useState(['sms']);
  const [byOperator, setByOperator] = useState(false);
  const [operatorId, setOperatorId] = useState('');
  const [notificationConsent, setNotificationConsent] = useState(false);
  const [selectedIcons, setSelectedIcons] = useState([]);
  const [numericPin, setNumericPin] = useState('');
  const [showPin, setShowPin] = useState(false);

  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [createdUser, setCreatedUser] = useState(null);
  const [countdown, setCountdown] = useState(6);

  useEffect(() => {
    document.title = 'Job Seeker Registration - GramJob';
  }, []);

  useEffect(() => {
    setPreferredLanguage(activeLang);
    setJobInfoLanguage(activeLang);
  }, [activeLang]);

  useEffect(() => {
    if (!createdUser) return undefined;
    if (countdown <= 0) {
      navigate('/jobs');
      return undefined;
    }
    const timer = setTimeout(() => setCountdown((c) => c - 1), 1000);
    return () => clearTimeout(timer);
  }, [createdUser, countdown, navigate]);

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

  const handleReadAloud = () => {
    if (isSpeaking) {
      stopSpeech();
      return;
    }
    const prompts = {
      1: 'Step 1: Personal details. Enter your full name, 10 digit mobile number, preferred language, age or date of birth, and optional gender.',
      2: 'Step 2: Location details. Select your state, district, village or town name, 6 digit pincode, and how far you can travel for work.',
      3: 'Step 3: Education and skills. Choose your highest education level, select all work skills you have, and tell us about your experience.',
      4: 'Step 4: Job preferences. Choose the type of job you want, expected salary, daily or monthly pay, employment type, start date, and relocation options.',
      5: 'Step 5: Accessibility, notifications, and security PIN. Choose voice and notification preferences, give consent, and set both your 2 picture PIN and 4 digit numeric PIN.',
    };
    speak(prompts[step]);
  };

  const listenVoice = (fieldName, setter) => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      speak('Voice typing is not supported in this browser.');
      return;
    }
    const rec = new SR();
    rec.lang = speechLang;
    rec.interimResults = false;
    setListeningField(fieldName);
    rec.onresult = (e) => {
      const txt = e.results?.[0]?.[0]?.transcript || '';
      if (txt) setter((prev) => (prev ? `${prev}, ${txt.trim()}` : txt.trim()));
    };
    rec.onerror = () => setListeningField('');
    rec.onend = () => setListeningField('');
    rec.start();
  };

  const selectedState = useMemo(
    () => locations.find((s) => s.id === stateId) || null,
    [stateId]
  );
  const districts = selectedState?.districts || [];

  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      setGeoMsg('Location is not supported in this browser.');
      return;
    }
    setGeoMsg('Detecting nearest district...');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        let bestS = null;
        let bestD = null;
        let bestKm = Infinity;
        for (const st of locations) {
          for (const d of st.districts || []) {
            const km = haversineKm(latitude, longitude, d.lat, d.lng);
            if (km < bestKm) {
              bestKm = km;
              bestS = st;
              bestD = d;
            }
          }
        }
        if (bestS && bestD) {
          setStateId(bestS.id);
          setDistrictId(bestD.id);
          setGeoMsg(`Detected: ${getLocLabel(bestD, activeLang)}, ${getLocLabel(bestS, activeLang)}`);
        }
      },
      () => setGeoMsg('Could not access GPS. Please select State & District manually.')
    );
  };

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

  const isWeakPin = (pin) =>
    PIN_REGEX.test(pin) &&
    (/^(\d)\1{3}$/.test(pin) || (mobile.length >= 4 && pin === mobile.slice(-4)));

  const validateStep = (s) => {
    const next = {};
    if (s === 1) {
      if (!fullName.trim()) next.fullName = 'Please enter your full name.';
      if (!MOBILE_REGEX.test(mobile)) next.mobile = 'Enter a valid 10-digit Indian mobile number.';
      if (!age || Number(age) < 16 || Number(age) > 80) next.age = 'Age must be between 16 and 80.';
    } else if (s === 2) {
      if (!stateId) next.stateId = 'Please select your state.';
      if (!districtId) next.districtId = 'Please select your district.';
      if (!village.trim()) next.village = 'Please enter your village, town, or city.';
      if (pincode && !PINCODE_REGEX.test(pincode)) next.pincode = 'PIN code must be 6 digits.';
    } else if (s === 3) {
      if (skills.length === 0 && !otherSkill.trim())
        next.skills = 'Select at least 1 skill or add another skill.';
    } else if (s === 5) {
      if (notificationChannels.length > 0 && !notificationConsent)
        next.consent = 'Please give consent to receive notifications on your chosen channels.';
      if (selectedIcons.length !== 2)
        next.picturePin = 'Please tap 2 pictures to create your Visual PIN.';
      if (!PIN_REGEX.test(numericPin))
        next.numericPin = 'Please enter a 4-digit numeric PIN.';
      else if (isWeakPin(numericPin))
        next.numericPin = 'Avoid repeating digits or the last 4 digits of your phone number.';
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
      setStep((s) => Math.min(5, s + 1));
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
    if (!validateStep(5)) return;

    const picturePin = selectedIcons
      .map((id) => PICTURE_ICONS.find((i) => i.id === id)?.code || '')
      .join('');

    setSubmitting(true);
    const result = await registerJobSeeker({
      fullName: fullName.trim(),
      age: Number(age),
      dateOfBirth,
      gender,
      village: village.trim(),
      stateId,
      districtId,
      pincode: pincode.trim(),
      travelDistance,
      mobile: mobile.trim(),
      password: numericPin,
      picturePin,
      education,
      skills,
      otherSkill: otherSkill.trim(),
      hasExperience,
      previousWork: hasExperience ? previousWork.trim() : '',
      experience: hasExperience ? experience : 'fresher',
      certificates: certificates.trim(),
      preferredCategories,
      expectedSalary: expectedSalary === '' ? null : Number(expectedSalary),
      payBasis,
      jobPreferences,
      startWhen,
      relocate,
      crossDistrictOrState,
      preferredLanguage,
      jobInfoLanguage,
      prefersVoice,
      wantsReadAloud,
      notificationChannels,
      notificationConsent,
      notificationConsentAt: notificationConsent ? new Date().toISOString() : '',
      byOperator,
      operatorId: byOperator ? operatorId.trim() : '',
    });
    setSubmitting(false);

    if (!result.ok) {
      setSubmitError(result.error || 'Could not save registration.');
      return;
    }

    stopSpeech();
    const dObj = districts.find((d) => d.id === districtId);
    setCreatedUser({
      id: result.user?.id || `GJ-${mobile.slice(-4)}`,
      fullName: fullName.trim(),
      mobile: mobile.trim(),
      village: village.trim(),
      district: dObj ? getLocLabel(dObj, activeLang) : districtId,
      state: selectedState ? getLocLabel(selectedState, activeLang) : stateId,
      skills,
      selectedIcons,
      byOperator,
    });
    speak('Registration successful! Your GramJob Trust Card is ready.');
  };

  if (createdUser) {
    return (
      <div className="container gjw-wrap">
        <div className="gjw-card text-center">
          <div className="mb-3">
            <span
              className="d-inline-flex align-items-center justify-content-center rounded-circle"
              style={{ width: 68, height: 68, backgroundColor: '#dcfce7', color: '#16a34a' }}
            >
              <i className="bi bi-check-lg fs-1 fw-bold" aria-hidden="true" />
            </span>
          </div>
          <h1 className="h2 fw-bold mb-2">Registration Successful!</h1>
          <p className="text-secondary mb-4">
            Your complete profile has been saved to SQLite. Redirecting to Jobs in{' '}
            <strong>{countdown}s</strong>...
          </p>

          <div className="gjw-trust-card mb-4">
            <div className="d-flex align-items-start justify-content-between gap-3">
              <div>
                <div className="small fw-bold" style={{ color: '#15803d' }}>
                  <i className="bi bi-shield-check me-1" aria-hidden="true" />
                  GramJob Worker Trust Card
                </div>
                <div className="h4 fw-bold mb-1 mt-1" style={{ color: '#14532d' }}>
                  {createdUser.fullName}
                </div>
                <div className="small text-secondary mb-1">+91 {createdUser.mobile}</div>
                <div className="small text-secondary mb-1">
                  {createdUser.village}, {createdUser.district}, {createdUser.state}
                </div>
                <div className="small fw-semibold" style={{ color: '#166534' }}>
                  ID: {createdUser.id}
                </div>
              </div>
              <QrTrustPattern seedText={`${createdUser.id}-${createdUser.mobile}`} />
            </div>
            <hr className="my-3" />
            <div className="small text-secondary">
              Both PINs set:{' '}
              {createdUser.selectedIcons
                .map((id) => PICTURE_ICONS.find((i) => i.id === id)?.emoji)
                .join(' + ')}{' '}
              or 4-Digit PIN (enter either to log in)
            </div>
          </div>

          <div className="d-flex flex-wrap justify-content-center gap-2">
            <Link to="/jobs" className="btn btn-primary gj-btn px-4">
              Browse Jobs
            </Link>
            <Link to="/dashboard/job-seeker" className="btn btn-outline-primary gj-btn px-4">
              My AI Matches
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="gjw-split-page">
      <main className="gjw-split-main">
        {/* Left Column: Pinned Village Hero Illustration */}
        <section className="gjw-split-left" aria-label="GramJob Registration Overview">
          <h2 className="gjw-hero-title">
            Register to find local jobs near your village.
          </h2>
          {activeLang !== 'en' && (
            <p className="gjw-hero-title-regional">
              {activeLang === 'ta'
                ? 'உங்கள் கிராமத்திற்கு அருகிலுள்ள வேலைகளைக் கண்டறிய பதிவு செய்யவும்.'
                : activeLang === 'hi'
                ? 'अपने गाँव के पास स्थानीय नौकरियाँ खोजने के लिए पंजीकरण करें।'
                : activeLang === 'gu'
                ? 'તમારા ગામની નજીક સ્થાનિક નોકરીઓ શોધવા માટે નોંધણી કરો.'
                : getTranslation(activeLang)?.heroHeadline || ''}
            </p>
          )}
          <p className="gjw-hero-features">
            Free registration • Hyper-local matching • SMS &amp; Voice alerts
          </p>
          <div className="gjw-hero-img-wrap">
            <img
              src={villageHeroImg}
              alt="Village workers and Common Service Centre illustration"
              className="gjw-hero-img"
            />
          </div>
        </section>

        {/* Right Column: Scrollable 5-Step Registration Card */}
        <section className="gjw-split-right">
          <div className="gjw-card">
        {/* Header + Single Read Aloud button */}
        <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
          <div>
            <h1 className="h3 fw-bold mb-1">{wz('pageTitle')}</h1>
            <p className="small text-secondary mb-0">
              Step {step} of 5: {wzStep(step - 1)}
            </p>
          </div>
          <button
            type="button"
            onClick={handleReadAloud}
            className={`gjw-read-btn ${isSpeaking ? 'speaking' : ''}`}
          >
            <i
              className={`bi ${isSpeaking ? 'bi-stop-circle-fill' : 'bi-volume-up-fill'}`}
              aria-hidden="true"
            />
            <span>{isSpeaking ? wz('stopAudio') : wz('readAloud')}</span>
          </button>
        </div>

        {/* 5-Step Progress Indicator */}
        <div className="gjw-stepper">
          {STEP_META.map((m, idx) => (
            <button
              key={m.n}
              type="button"
              onClick={() => m.n < step && setStep(m.n)}
              className={`gjw-step-pill ${
                step === m.n ? 'active' : step > m.n ? 'done' : ''
              }`}
              style={{ cursor: m.n < step ? 'pointer' : 'default' }}
            >
              <span className="gjw-step-num">{step > m.n ? '✓' : m.n}</span>
              <span className="gjw-step-label">{wzStep(idx)}</span>
            </button>
          ))}
        </div>
        <div className="gjw-progress-track">
          <div className="gjw-progress-fill" style={{ width: `${step * 20}%` }} />
        </div>

        {submitError && (
          <div className="alert alert-danger rounded-3 mb-3" role="alert">
            {submitError}
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate>
          {/* STEP 1 – Personal Details */}
          {step === 1 && (
            <div className="row g-3">
              <div className="col-12 col-md-6">
                <label className="form-label fw-bold" htmlFor="js-name">
                  {wz('q1')}
                </label>
                <div className="input-group">
                  <input
                    id="js-name"
                    type="text"
                    autoComplete="name"
                    className={`form-control gj-input ${errors.fullName ? 'is-invalid' : ''}`}
                    placeholder="Enter your full name"
                    value={fullName}
                    onChange={(e) => {
                      setFullName(e.target.value);
                      setErrors((p) => ({ ...p, fullName: '' }));
                    }}
                  />
                  <button
                    type="button"
                    className={`btn ${listeningField === 'fullName' ? 'btn-success' : 'btn-outline-secondary'}`}
                    onClick={() => listenVoice('fullName', setFullName)}
                    aria-label="Speak full name"
                  >
                    <i className={`bi ${listeningField === 'fullName' ? 'bi-mic-fill' : 'bi-mic'}`} />
                  </button>
                </div>
                {errors.fullName && <div className="text-danger small mt-1">{errors.fullName}</div>}
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold" htmlFor="js-mobile">
                  {wz('q2')}
                </label>
                <div className={`gjl-phone-wrap ${errors.mobile ? 'invalid' : MOBILE_REGEX.test(mobile) ? 'valid' : ''}`}>
                  <span className="gjl-phone-prefix">
                    <IndiaFlagIcon />
                    <span>+91</span>
                  </span>
                  <input
                    id="js-mobile"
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
                  {MOBILE_REGEX.test(mobile) && (
                    <i className="bi bi-check-circle-fill fs-5 ms-1" style={{ color: '#16a34a' }} />
                  )}
                </div>
                {errors.mobile && <div className="text-danger small mt-1">{errors.mobile}</div>}
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold" htmlFor="js-lang">
                  {wz('q3')}
                </label>
                <select
                  id="js-lang"
                  className="form-select gj-select"
                  value={preferredLanguage}
                  onChange={(e) => {
                    setPreferredLanguage(e.target.value);
                    i18n.changeLanguage(e.target.value);
                  }}
                >
                  {LANGUAGES.map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold" htmlFor="js-dob">
                  {wz('q4')}
                </label>
                <div className="d-flex gap-2 align-items-center">
                  <input
                    id="js-dob"
                    type="date"
                    className="form-control gj-input"
                    value={dateOfBirth}
                    onChange={(e) => {
                      setDateOfBirth(e.target.value);
                      if (e.target.value) {
                        const y = new Date(e.target.value).getFullYear();
                        const calc = new Date().getFullYear() - y;
                        if (calc >= 16 && calc <= 80) setAge(calc);
                      }
                    }}
                  />
                  <input
                    type="number"
                    min={16}
                    max={80}
                    aria-label="Age"
                    className="form-control gj-input text-center fw-bold"
                    style={{ maxWidth: '88px' }}
                    value={age}
                    onChange={(e) => setAge(e.target.value)}
                  />
                </div>
                {errors.age && <div className="text-danger small mt-1">{errors.age}</div>}
              </div>

              <div className="col-12">
                <label className="form-label fw-bold d-block">
                  {wz('q5')}
                </label>
                <div className="gjw-pill-group">
                  {[
                    { id: 'male', emoji: '👨', en: 'Male', hi: 'पुरुष', ta: 'ஆண்' },
                    { id: 'female', emoji: '👩', en: 'Female', hi: 'महिला', ta: 'பெண்' },
                    { id: 'other', emoji: '👤', en: 'Other', hi: 'अन्य', ta: 'பிற' },
                    { id: '', emoji: '', en: 'Prefer not to say', hi: 'बताना नहीं चाहते', ta: 'குறிப்பிட விரும்பவில்லை' },
                  ].map((g) => {
                    const local = activeLang !== 'en' && g[activeLang] ? ` / ${g[activeLang]}` : '';
                    return (
                      <button
                        key={g.id || 'none'}
                        type="button"
                        className={`gjw-pill-btn ${gender === g.id ? 'active' : ''}`}
                        onClick={() => setGender(g.id)}
                      >
                        {g.emoji ? `${g.emoji} ` : ''}
                        {g.en}
                        {local}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          {/* STEP 2 – Location Details */}
          {step === 2 && (
            <div className="row g-3">
              <div className="col-12 d-flex flex-wrap justify-content-between align-items-center gap-2">
                <span className="fw-bold">Hyper-Local Job Matching</span>
                <button
                  type="button"
                  className="btn btn-outline-primary btn-sm rounded-pill fw-bold px-3 py-2"
                  onClick={handleUseCurrentLocation}
                >
                  📍 {wz('useLocation')}
                </button>
              </div>
              {geoMsg && <div className="col-12 small fw-semibold text-success">{geoMsg}</div>}

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold" htmlFor="js-state">
                  {wz('q6')}
                </label>
                <select
                  id="js-state"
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
                    <option key={st.id} value={st.id}>
                      {getLocLabel(st, activeLang)}
                    </option>
                  ))}
                </select>
                {errors.stateId && <div className="text-danger small mt-1">{errors.stateId}</div>}
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold" htmlFor="js-district">
                  {wz('q7')}
                </label>
                <select
                  id="js-district"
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
                    <option key={d.id} value={d.id}>
                      {getLocLabel(d, activeLang)}
                    </option>
                  ))}
                </select>
                {errors.districtId && <div className="text-danger small mt-1">{errors.districtId}</div>}
              </div>

              <div className="col-12 col-md-7">
                <label className="form-label fw-bold" htmlFor="js-village">
                  {wz('q8')}
                </label>
                <input
                  id="js-village"
                  type="text"
                  className={`form-control gj-input ${errors.village ? 'is-invalid' : ''}`}
                  placeholder="Type your village, town, or city"
                  value={village}
                  onChange={(e) => {
                    setVillage(e.target.value);
                    setErrors((p) => ({ ...p, village: '' }));
                  }}
                />
                {errors.village && <div className="text-danger small mt-1">{errors.village}</div>}
              </div>

              <div className="col-12 col-md-5">
                <label className="form-label fw-bold" htmlFor="js-pincode">
                  {wz('q9')}
                </label>
                <input
                  id="js-pincode"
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

              <div className="col-12">
                <label className="form-label fw-bold d-block">
                  {wz('q10')}
                </label>
                <div className="gjw-pill-group">
                  {TRAVEL_OPTIONS.map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      className={`gjw-pill-btn ${travelDistance === opt.id ? 'active' : ''}`}
                      onClick={() => setTravelDistance(opt.id)}
                    >
                      {bi(opt, activeLang)}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* STEP 3 – Education & Skills */}
          {step === 3 && (
            <div>
              <div className="mb-4">
                <label className="form-label fw-bold d-block">
                  {wz('q11')}
                </label>
                <div className="gjw-pill-group">
                  {EDUCATION_LEVELS.map((ed) => (
                    <button
                      key={ed.id}
                      type="button"
                      className={`gjw-pill-btn ${education === ed.id ? 'active' : ''}`}
                      onClick={() => setEducation(ed.id)}
                    >
                      {bi(ed, activeLang)}
                    </button>
                  ))}
                </div>
              </div>

              <div className="mb-4">
                <label className="form-label fw-bold d-block">
                  {wz('q12')}
                </label>
                <div className="gjw-skill-grid mb-3">
                  {SKILL_CARDS.map((sk) => {
                    const sel = skills.includes(sk.id);
                    return (
                      <button
                        key={sk.id}
                        type="button"
                        className={`gjw-skill-card ${sel ? 'selected' : ''}`}
                        style={{ backgroundColor: sk.bg }}
                        onClick={() => {
                          toggleItem(skills, setSkills, sk.id);
                          setErrors((p) => ({ ...p, skills: '' }));
                        }}
                      >
                        {sel && <span className="gjw-skill-check">✓</span>}
                        <span className="gjw-skill-emoji">{sk.emoji}</span>
                        <span className="gjw-skill-label">{sk.en}</span>
                        {hasRegional && sk[activeLang] && (
                          <span className="gjw-skill-sub">{sk[activeLang]}</span>
                        )}
                      </button>
                    );
                  })}
                </div>
                <div className="input-group">
                  <input
                    type="text"
                    className="form-control gj-input"
                    placeholder="Add additional skills (text or voice)"
                    value={otherSkill}
                    onChange={(e) => setOtherSkill(e.target.value)}
                  />
                  <button
                    type="button"
                    className={`btn ${listeningField === 'otherSkill' ? 'btn-success' : 'btn-outline-secondary'}`}
                    onClick={() => listenVoice('otherSkill', setOtherSkill)}
                    aria-label="Speak additional skills"
                  >
                    <i className={`bi ${listeningField === 'otherSkill' ? 'bi-mic-fill' : 'bi-mic'}`} />
                  </button>
                </div>
                {errors.skills && <div className="text-danger small mt-1">{errors.skills}</div>}
              </div>

              <div className="row g-3">
                <div className="col-12">
                  <label className="form-label fw-bold d-block">
                    {wz('q13')}
                  </label>
                  <div className="gjw-pill-group">
                    <button
                      type="button"
                      className={`gjw-pill-btn ${hasExperience ? 'active' : ''}`}
                      onClick={() => setHasExperience(true)}
                    >
                      {wz('yes')}
                    </button>
                    <button
                      type="button"
                      className={`gjw-pill-btn ${!hasExperience ? 'active' : ''}`}
                      onClick={() => setHasExperience(false)}
                    >
                      {wz('no')}
                    </button>
                  </div>
                </div>

                {hasExperience && (
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold" htmlFor="js-prevwork">
                      {wz('q14')}
                    </label>
                    <div className="input-group">
                      <input
                        id="js-prevwork"
                        type="text"
                        className="form-control gj-input"
                        placeholder="e.g. Farm helper, Mason"
                        value={previousWork}
                        onChange={(e) => setPreviousWork(e.target.value)}
                      />
                      <button
                        type="button"
                        className="btn btn-outline-secondary"
                        onClick={() => listenVoice('previousWork', setPreviousWork)}
                        aria-label="Speak previous work"
                      >
                        <i className="bi bi-mic" />
                      </button>
                    </div>
                  </div>
                )}

                <div className="col-12">
                  <label className="form-label fw-bold d-block">
                    {wz('q15')}
                  </label>
                  <div className="gjw-pill-group">
                    {EXPERIENCE_YEARS.map((ex) => (
                      <button
                        key={ex.id}
                        type="button"
                        className={`gjw-pill-btn ${experience === ex.id ? 'active' : ''}`}
                        onClick={() => setExperience(ex.id)}
                      >
                        {bi(ex, activeLang)}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="col-12">
                  <label className="form-label fw-bold" htmlFor="js-certs">
                    {wz('q16')}
                  </label>
                  <input
                    id="js-certs"
                    type="text"
                    className="form-control gj-input"
                    placeholder="Optional (e.g. Driving license, ITI certificate)"
                    value={certificates}
                    onChange={(e) => setCertificates(e.target.value)}
                  />
                </div>
              </div>
            </div>
          )}

          {/* STEP 4 – Job Preferences */}
          {step === 4 && (
            <div className="row g-3">
              <div className="col-12">
                <label className="form-label fw-bold d-block">
                  {wz('q17')}
                </label>
                <div className="gjw-pill-group">
                  {JOB_CATEGORIES.map((cat) => (
                    <button
                      key={cat}
                      type="button"
                      className={`gjw-pill-btn ${preferredCategories.includes(cat) ? 'active' : ''}`}
                      onClick={() => toggleItem(preferredCategories, setPreferredCategories, cat)}
                    >
                      {cat}
                    </button>
                  ))}
                </div>
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold" htmlFor="js-sal">
                  {wz('q18')}
                </label>
                <input
                  id="js-sal"
                  type="number"
                  min={0}
                  className="form-control gj-input"
                  placeholder={payBasis === 'daily' ? 'e.g. 700 per day' : 'e.g. 15000 per month'}
                  value={expectedSalary}
                  onChange={(e) => setExpectedSalary(e.target.value)}
                />
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold d-block">
                  {wz('q19')}
                </label>
                <div className="gjw-pill-group">
                  <button
                    type="button"
                    className={`gjw-pill-btn ${payBasis === 'daily' ? 'active' : ''}`}
                    onClick={() => setPayBasis('daily')}
                  >
                    {wz('dailyWages')}
                  </button>
                  <button
                    type="button"
                    className={`gjw-pill-btn ${payBasis === 'monthly' ? 'active' : ''}`}
                    onClick={() => setPayBasis('monthly')}
                  >
                    {wz('monthlySalary')}
                  </button>
                </div>
              </div>

              <div className="col-12">
                <label className="form-label fw-bold d-block">
                  {wz('q20')}
                </label>
                <div className="gjw-pill-group">
                  {EMPLOYMENT_TYPES.map((em) => (
                    <button
                      key={em.id}
                      type="button"
                      className={`gjw-pill-btn ${jobPreferences.includes(em.id) ? 'active' : ''}`}
                      onClick={() => toggleItem(jobPreferences, setJobPreferences, em.id)}
                    >
                      {bi(em, activeLang)}
                    </button>
                  ))}
                </div>
              </div>

              <div className="col-12">
                <label className="form-label fw-bold d-block">
                  {wz('q21')}
                </label>
                <div className="gjw-pill-group">
                  {START_OPTIONS.map((st) => (
                    <button
                      key={st.id}
                      type="button"
                      className={`gjw-pill-btn ${startWhen === st.id ? 'active' : ''}`}
                      onClick={() => setStartWhen(st.id)}
                    >
                      {bi(st, activeLang)}
                    </button>
                  ))}
                </div>
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold d-block">
                  {wz('q22')}
                </label>
                <div className="gjw-pill-group">
                  {YES_NO_DEPENDS.map((o) => (
                    <button
                      key={o.id}
                      type="button"
                      className={`gjw-pill-btn ${relocate === o.id ? 'active' : ''}`}
                      onClick={() => setRelocate(o.id)}
                    >
                      {bi(o, activeLang)}
                    </button>
                  ))}
                </div>
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold d-block">
                  {wz('q23')}
                </label>
                <div className="gjw-pill-group">
                  {YES_NO_DEPENDS.map((o) => (
                    <button
                      key={o.id}
                      type="button"
                      className={`gjw-pill-btn ${crossDistrictOrState === o.id ? 'active' : ''}`}
                      onClick={() => setCrossDistrictOrState(o.id)}
                    >
                      {bi(o, activeLang)}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* STEP 5 – Accessibility, Notifications & Dual PIN */}
          {step === 5 && (
            <div className="row g-3">
              <div className="col-12 col-md-6">
                <label className="form-label fw-bold d-block">
                  {wz('q24')}
                </label>
                <div className="gjw-pill-group">
                  <button
                    type="button"
                    className={`gjw-pill-btn ${prefersVoice ? 'active' : ''}`}
                    onClick={() => setPrefersVoice(true)}
                  >
                    Yes
                  </button>
                  <button
                    type="button"
                    className={`gjw-pill-btn ${!prefersVoice ? 'active' : ''}`}
                    onClick={() => setPrefersVoice(false)}
                  >
                    No
                  </button>
                </div>
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold d-block">
                  {wz('q25')}
                </label>
                <div className="gjw-pill-group">
                  <button
                    type="button"
                    className={`gjw-pill-btn ${wantsReadAloud ? 'active' : ''}`}
                    onClick={() => setWantsReadAloud(true)}
                  >
                    Yes
                  </button>
                  <button
                    type="button"
                    className={`gjw-pill-btn ${!wantsReadAloud ? 'active' : ''}`}
                    onClick={() => setWantsReadAloud(false)}
                  >
                    No
                  </button>
                </div>
              </div>

              <div className="col-12 col-md-6">
                <label className="form-label fw-bold" htmlFor="js-joblang">
                  {wz('q26')}
                </label>
                <select
                  id="js-joblang"
                  className="form-select gj-select"
                  value={jobInfoLanguage}
                  onChange={(e) => setJobInfoLanguage(e.target.value)}
                >
                  {LANGUAGES.map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="col-12">
                <label className="form-label fw-bold d-block">
                  {wz('q27')}
                </label>
                <div className="gjw-pill-group">
                  {NOTIFY_CHANNELS.map((ch) => (
                    <button
                      key={ch.id}
                      type="button"
                      className={`gjw-pill-btn ${notificationChannels.includes(ch.id) ? 'active' : ''}`}
                      onClick={() => toggleItem(notificationChannels, setNotificationChannels, ch.id)}
                    >
                      <span>{ch.emoji}</span>
                      <span>{bi(ch, activeLang)}</span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="col-12">
                <label className="form-label fw-bold d-block">
                  {wz('q28')}
                </label>
                <div className="gjw-pill-group">
                  <button
                    type="button"
                    className={`gjw-pill-btn ${byOperator ? 'active' : ''}`}
                    onClick={() => setByOperator(true)}
                  >
                    Yes
                  </button>
                  <button
                    type="button"
                    className={`gjw-pill-btn ${!byOperator ? 'active' : ''}`}
                    onClick={() => setByOperator(false)}
                  >
                    No
                  </button>
                </div>
                {byOperator && (
                  <input
                    type="text"
                    className="form-control gj-input mt-2"
                    placeholder="Centre / Operator ID (optional)"
                    value={operatorId}
                    onChange={(e) => setOperatorId(e.target.value)}
                  />
                )}
              </div>

              <div className="col-12">
                <div className="form-check p-3 border rounded-3 bg-light">
                  <input
                    id="js-consent"
                    type="checkbox"
                    className="form-check-input"
                    checked={notificationConsent}
                    onChange={(e) => {
                      setNotificationConsent(e.target.checked);
                      setErrors((p) => ({ ...p, consent: '' }));
                    }}
                  />
                  <label htmlFor="js-consent" className="form-check-label fw-semibold ms-2">
                    I agree to receive job notifications through my selected channels (we never collect Aadhaar numbers).
                  </label>
                </div>
                {errors.consent && <div className="text-danger small mt-1">{errors.consent}</div>}
              </div>

              {/* Dual PIN Setup */}
              <div className="col-12">
                <div className="gj-section-box p-3">
                  <div className="fw-bold mb-1">Set Both Login Security Methods *</div>
                  <p className="small text-secondary mb-3">
                    Create both a <strong>2-Picture Visual PIN</strong> and a{' '}
                    <strong>4-Digit Numeric PIN</strong>. During login, entering{' '}
                    <strong>either one is enough</strong>.
                  </p>

                  <div className="bg-white border rounded-4 p-3 mb-3">
                    <div className="d-flex justify-content-between align-items-center mb-2">
                      <span className="fw-bold" style={{ color: '#14532d' }}>
                        1. 2-Picture Visual PIN <span className="gjl-easy-pill ms-1">Easy Mode</span>
                      </span>
                      {selectedIcons.length > 0 && (
                        <button
                          type="button"
                          className="btn btn-outline-secondary btn-sm rounded-3"
                          onClick={() => setSelectedIcons([])}
                        >
                          Clear ↺
                        </button>
                      )}
                    </div>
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
                    <label htmlFor="js-numpin" className="form-label fw-bold mb-2">
                      2. 4-Digit Numeric PIN
                    </label>
                    <div className="input-group">
                      <input
                        id="js-numpin"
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

          {/* Footer Navigation */}
          <div className="d-flex flex-wrap justify-content-between gap-2 mt-4 pt-3 border-top">
            {step === 1 ? (
              <Link to="/register" className="btn btn-outline-secondary gj-btn px-4">
                <i className="bi bi-arrow-left" aria-hidden="true" />
                <span>{wz('back')}</span>
              </Link>
            ) : (
              <button type="button" className="btn btn-outline-secondary gj-btn px-4" onClick={goBack}>
                <i className="bi bi-arrow-left" aria-hidden="true" />
                <span>{wz('back')}</span>
              </button>
            )}

            {step < 5 ? (
              <button type="button" className="btn btn-primary gj-btn px-4" onClick={goNext}>
                <span>{wz('continueBtn')} ➔</span>
              </button>
            ) : (
              <button type="submit" className="btn btn-primary gj-btn px-4" disabled={submitting}>
                <span>{submitting ? 'Saving...' : `${wz('finishBtn')} ✓`}</span>
              </button>
            )}
          </div>
        </form>
      </div>
        </section>
      </main>
    </div>
  );
}

export default JobSeekerRegisterPage;
