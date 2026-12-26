// Global top navigation bar matching the redesigned pan-India Login page.
// Includes GramJob badge + subtitle, all 23 Indian languages, and Voice Guide toggle.

import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { LANGUAGES, getSpeechLang, getTranslation } from '../data/translations.js';
import { SUPPORTED_LANGUAGES } from '../i18n.js';
import { DASHBOARD_ROUTE_BY_ROLE, useAuth } from '../context/AuthContext.jsx';
import JobSeekerSidebar from './JobSeekerSidebar.jsx';
import EmployerSidebar from './EmployerSidebar.jsx';

const NAVBAR_LANGUAGES = LANGUAGES.filter((l) =>
  SUPPORTED_LANGUAGES.some((s) => s.code === l.code)
);

const NAV_LABELS = {
  en: { apps: 'My Applications', jobs: 'Job Listings', applied: 'Applied', profile: 'Profile', voiceOn: 'Voice ON', voiceOff: 'Voice OFF' },
  ta: { apps: 'விண்ணப்பங்கள்', jobs: 'வேலைகள்', applied: 'விண்ணப்பித்தவை', profile: 'சுயவிவரம்', voiceOn: 'குரல் ON', voiceOff: 'குரல் OFF' },
  hi: { apps: 'मेरे आवेदन', jobs: 'नौकरियाँ', applied: 'आवेदित', profile: 'प्रोफ़ाइल', voiceOn: 'आवाज़ ON', voiceOff: 'आवाज़ OFF' },
  bn: { apps: 'আমার আবেদন', jobs: 'চাকরির তালিকা', applied: 'আবেদিত', profile: 'প্রোফাইল', voiceOn: 'ভয়েস ON', voiceOff: 'ভয়েস OFF' },
  te: { apps: 'నా దరఖాస్తులు', jobs: 'ఉద్యోగాలు', applied: 'దరఖాస్తు చేసినవి', profile: 'ప్రొఫైల్', voiceOn: 'వాయిస్ ON', voiceOff: 'వాయిస్ OFF' },
  kn: { apps: 'ನನ್ನ ಅರ್ಜಿಗಳು', jobs: 'ಉದ್ಯೋಗಗಳು', applied: 'ಅರ್ಜಿ ಸಲ್ಲಿಸಿದವು', profile: 'ಪ್ರೊಫೈಲ್', voiceOn: 'ಧ್ವನಿ ON', voiceOff: 'ಧ್ವನಿ OFF' },
  ml: { apps: 'എന്റെ അപേക്ഷകൾ', jobs: 'ജോലികൾ', applied: 'അപേക്ഷിച്ചവ', profile: 'പ്രൊഫൈൽ', voiceOn: 'ശബ്ദം ON', voiceOff: 'ശബ്ദം OFF' },
  mr: { apps: 'माझे अर्ज', jobs: 'नोकऱ्या', applied: 'अर्ज केले', profile: 'प्रोफाइल', voiceOn: 'आवाज ON', voiceOff: 'आवाज OFF' },
  gu: { apps: 'મારી અરજીઓ', jobs: 'નોકરીઓ', applied: 'અરજી કરેલ', profile: 'પ્રોફાઇલ', voiceOn: 'વૉઇસ ON', voiceOff: 'વૉઇસ OFF' },
  pa: { apps: 'ਮੇਰੀਆਂ ਅਰਜ਼ੀਆਂ', jobs: 'ਨੌਕਰੀਆਂ', applied: 'ਅਰਜ਼ੀ ਦਿੱਤੀ', profile: 'ਪ੍ਰੋਫਾਈਲ', voiceOn: 'ਆਵਾਜ਼ ON', voiceOff: 'ਆਵਾਜ਼ OFF' },
  as: { apps: 'মোৰ আবেদন', jobs: 'চাকৰিৰ তালিকা', applied: 'আবেদন কৰা', profile: 'প্ৰফাইল', voiceOn: 'ভইচ ON', voiceOff: 'ভইচ OFF' },
  or: { apps: 'ମୋ ଆବେଦନ', jobs: 'ଚାକିରି ତାଲିକା', applied: 'ଆବେଦିତ', profile: 'ପ୍ରୋଫାଇଲ୍', voiceOn: 'ଭଏସ୍ ON', voiceOff: 'ଭଏସ୍ OFF' },
  ur: { apps: 'میری درخواستیں', jobs: 'نوکریاں', applied: 'درخواست شدہ', profile: 'پروفائل', voiceOn: 'آواز ON', voiceOff: 'آواز OFF' },
  ne: { apps: 'मेरो आवेदन', jobs: 'जागिरहरू', applied: 'आवेदित', profile: 'प्रोफाइल', voiceOn: 'आवाज ON', voiceOff: 'आवाज OFF' },
  mai: { apps: 'हमर आवेदन', jobs: 'नोकरी सभ', applied: 'आवेदित', profile: 'प्रोफाइल', voiceOn: 'आवाज ON', voiceOff: 'आवाज OFF' },
  kok: { apps: 'म्हजे अर्ज', jobs: 'नोकऱ्यो', applied: 'अर्ज केले', profile: 'प्रोफायल', voiceOn: 'आवाज ON', voiceOff: 'आवाज OFF' },
  doi: { apps: 'मेरे आवेदन', jobs: 'नौकरियां', applied: 'आवेदित', profile: 'प्रोफाइल', voiceOn: 'आवाज ON', voiceOff: 'आवाज OFF' },
  brx: { apps: 'आंनि आरज', jobs: 'साख्रिफोर', applied: 'आरज', profile: 'प्रोफाइल', voiceOn: 'गारां ON', voiceOff: 'गारां OFF' },
  ks: { apps: 'میٲن درخواست', jobs: 'نوکرِیہِ', applied: 'درخواست', profile: 'پروفائل', voiceOn: 'آواز ON', voiceOff: 'آواز OFF' },
  mni: { apps: 'ঐগী এপ্লিকেসন', jobs: 'থবকশিং', applied: 'এপ্লাই তৌরে', profile: 'প্রোফাইল', voiceOn: 'খোঞ্জেল ON', voiceOff: 'খোঞ্জেল OFF' },
  sa: { apps: 'मम आवेदनम्', jobs: 'उद्योगाः', applied: 'आवेदितम्', profile: 'परिचयः', voiceOn: 'स्वरः ON', voiceOff: 'स्वरः OFF' },
  sat: { apps: 'ᱤᱧᱟᱜ ᱟᱨᱫᱟᱥ', jobs: 'ᱠᱟᱹᱢᱤ ᱠᱚ', applied: 'ᱟᱨᱫᱟᱥ', profile: 'ᱯᱨᱚᱯᱷᱟᱭᱤᱞ', voiceOn: 'ᱟᱲᱟᱝ ON', voiceOff: 'ᱟᱲᱟᱝ OFF' },
  sd: { apps: 'منهنجيون درخواستون', jobs: 'نوڪريون', applied: 'درخواست ڏنل', profile: 'پروفائيل', voiceOn: 'آواز ON', voiceOff: 'آواز OFF' },
};

function Navbar() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { pathname, search } = useLocation();
  const isProfileTab = search.includes('tab=profile');
  const { user, logout } = useAuth();
  const minimal =
    pathname === '/register' ||
    pathname === '/register/job-seeker' ||
    pathname === '/register/employer';

  const isEmployerMode =
    user?.role === 'employer' ||
    pathname.startsWith('/dashboard/employer') ||
    pathname.startsWith('/employer');
  const isJobSeekerMode = user?.role === 'jobseeker' && !isEmployerMode;

  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [isLangOpen, setIsLangOpen] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const langMenuRef = useRef(null);

  const activeCode = (i18n.language || 'en').split('-')[0];
  const navTxt = NAV_LABELS[activeCode] || NAV_LABELS.en;
  const currentLanguage =
    LANGUAGES.find((l) => l.code === activeCode) || LANGUAGES[0];
  const loginDict = getTranslation(currentLanguage.code);

  useEffect(() => {
    if (!isLangOpen) return undefined;

    const handleClickOutside = (event) => {
      if (langMenuRef.current && !langMenuRef.current.contains(event.target)) {
        setIsLangOpen(false);
      }
    };

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setIsLangOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [isLangOpen]);

  useEffect(() => {
    return () => {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const handleLanguageChange = (languageCode) => {
    i18n.changeLanguage(languageCode);
    setIsLangOpen(false);
  };

  const handleToggleVoice = () => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    if (voiceEnabled) {
      window.speechSynthesis.cancel();
      setVoiceEnabled(false);
      return;
    }
    setVoiceEnabled(true);
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(
      `${loginDict.brandName}. ${loginDict.brandSubtitle}.`
    );
    utterance.lang = getSpeechLang(currentLanguage.code);
    utterance.rate = 0.94;
    window.speechSynthesis.speak(utterance);
  };

  const closeMenu = () => {
    setIsMenuOpen(false);
  };

  const handleLogout = () => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    logout();
    closeMenu();
    navigate('/login');
  };

  const dashboardPath = user ? DASHBOARD_ROUTE_BY_ROLE[user.role] || '/' : '/login';

  return (
    <header>
      <nav
        className="navbar navbar-expand-xl gj-navbar py-2"
        aria-label={t('brand.name')}
      >
        <div className="container-xxl px-3 px-xl-4 gap-2">
          {(isJobSeekerMode || isEmployerMode) && (
            <button
              type="button"
              onClick={() => setIsSidebarOpen((prev) => !prev)}
              className="btn btn-outline-secondary gj-lang-btn d-inline-flex align-items-center justify-content-center flex-shrink-0"
              style={{ width: 38, height: 38, padding: 0 }}
              aria-label="Open navigation menu"
              aria-expanded={isSidebarOpen}
            >
              <i className="bi bi-list fs-5" aria-hidden="true" />
            </button>
          )}
          <NavLink
            to="/"
            onClick={closeMenu}
            className="navbar-brand d-flex align-items-center gap-2 text-decoration-none me-2"
          >
            <span className="gj-brand-badge" aria-hidden="true">
              <i className="bi bi-briefcase-fill" />
            </span>
            <span>
              <span className="gj-brand-title d-block">{t('brand.name')}</span>
              <span className="gj-brand-sub d-block">
                Smart Village Employment Platform
              </span>
            </span>
          </NavLink>

          <div className="d-flex align-items-center gap-2 order-xl-3 ms-auto ms-xl-2 flex-nowrap flex-shrink-0">
            {/* Voice Guide toggle */}
            <button
              type="button"
              onClick={handleToggleVoice}
              className={`gj-voice-toggle ${voiceEnabled ? 'active' : ''}`}
              aria-pressed={voiceEnabled}
            >
              <i
                className={`bi ${
                  voiceEnabled ? 'bi-volume-up-fill' : 'bi-volume-mute-fill'
                }`}
                aria-hidden="true"
              />
              <span className="d-none d-md-inline">
                {voiceEnabled ? navTxt.voiceOn : navTxt.voiceOff}
              </span>
            </button>

            {/* All 23 Indian languages switcher */}
            <div className="dropdown" ref={langMenuRef}>
              <button
                type="button"
                className="btn btn-outline-primary gj-lang-btn dropdown-toggle d-inline-flex align-items-center gap-1"
                onClick={() => setIsLangOpen((prev) => !prev)}
                aria-expanded={isLangOpen}
                aria-haspopup="listbox"
                aria-label={t('nav.languageSwitchLabel')}
              >
                <i className="bi bi-translate" aria-hidden="true" />
                <span className="text-truncate" style={{ maxWidth: '125px' }}>
                  {currentLanguage.label}
                </span>
              </button>

              {isLangOpen && (
                <ul
                  className="dropdown-menu dropdown-menu-end gj-lang-menu show p-1"
                  role="listbox"
                  aria-label={t('nav.languageSwitchLabel')}
                >
                  {LANGUAGES.map((lang) => {
                    const isActive = currentLanguage.code === lang.code;
                    return (
                      <li key={lang.code} role="none">
                        <button
                          type="button"
                          role="option"
                          aria-selected={isActive}
                          onClick={() => handleLanguageChange(lang.code)}
                          className={`dropdown-item gj-lang-option rounded ${
                            isActive ? 'active' : ''
                          }`}
                        >
                          <span>{lang.label}</span>
                          {isActive && (
                            <i className="bi bi-check-lg" aria-hidden="true" />
                          )}
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>

            {minimal ? (
              <NavLink
                to="/login"
                onClick={closeMenu}
                className="gjl-register-nav-btn"
              >
                <i className="bi bi-box-arrow-in-right" aria-hidden="true" />
                <span>{t('nav.login')}</span>
              </NavLink>
            ) : (
              <>
                {user && !isJobSeekerMode && !isEmployerMode && (
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="btn btn-outline-secondary gj-lang-btn d-none d-xl-inline-flex align-items-center gap-1"
                  >
                    <i className="bi bi-box-arrow-right" aria-hidden="true" />
                    <span>{t('auth.logout')}</span>
                  </button>
                )}
                <button
                  type="button"
                  className="btn btn-outline-secondary gj-lang-btn d-xl-none d-inline-flex align-items-center gap-1"
                  onClick={() => setIsMenuOpen((prev) => !prev)}
                  aria-expanded={isMenuOpen}
                  aria-controls="gramjobMainNav"
                >
                  <i
                    className={`bi ${isMenuOpen ? 'bi-x-lg' : 'bi-list'}`}
                    aria-hidden="true"
                  />
                  <span>{t('nav.menu')}</span>
                </button>
              </>
            )}
          </div>

          {!minimal && (
          <div
            id="gramjobMainNav"
            className={`collapse navbar-collapse order-xl-2 mt-3 mt-xl-0 ${
              isMenuOpen ? 'show' : ''
            }`}
          >
            <ul className="navbar-nav ms-xl-2 me-auto gap-1 gap-xxl-2">
              {!isJobSeekerMode && !isEmployerMode && (
                <li className="nav-item">
                  <NavLink
                    to="/"
                    end
                    onClick={closeMenu}
                    className={({ isActive }) =>
                      `nav-link gj-nav-link ${isActive ? 'active' : ''}`
                    }
                  >
                    <i className="bi bi-house-door-fill" aria-hidden="true" />
                    <span>{t('nav.home')}</span>
                  </NavLink>
                </li>
              )}

              {isJobSeekerMode || isEmployerMode ? null : (
                <>
                  <li className="nav-item">
                    <NavLink
                      to="/jobs"
                      onClick={closeMenu}
                      className={({ isActive }) =>
                        `nav-link gj-nav-link text-nowrap ${isActive ? 'active' : ''}`
                      }
                    >
                      <i className="bi bi-briefcase-fill" aria-hidden="true" />
                      <span>{navTxt.jobs}</span>
                    </NavLink>
                  </li>
                  <li className="nav-item">
                    <NavLink
                      to="/applied"
                      onClick={closeMenu}
                      className={({ isActive }) =>
                        `nav-link gj-nav-link text-nowrap ${isActive ? 'active' : ''}`
                      }
                    >
                      <i className="bi bi-check-circle-fill" aria-hidden="true" />
                      <span>{navTxt.applied}</span>
                    </NavLink>
                  </li>
                  <li className="nav-item">
                    <NavLink
                      to="/about"
                      onClick={closeMenu}
                      className={({ isActive }) =>
                        `nav-link gj-nav-link ${isActive ? 'active' : ''}`
                      }
                    >
                      <i className="bi bi-info-circle-fill" aria-hidden="true" />
                      <span>{t('nav.about')}</span>
                    </NavLink>
                  </li>
                </>
              )}

              {user ? (
                <>
                  {!isJobSeekerMode && !isEmployerMode && (
                    <li className="nav-item">
                      <NavLink
                        to={dashboardPath}
                        onClick={closeMenu}
                        className={({ isActive }) =>
                          `nav-link gj-nav-link ${isActive ? 'active' : ''}`
                        }
                      >
                        <i className="bi bi-speedometer2" aria-hidden="true" />
                        <span>{t('nav.dashboard')}</span>
                      </NavLink>
                    </li>
                  )}
                  <li className="nav-item d-xl-none">
                    <button
                      type="button"
                      onClick={handleLogout}
                      className="nav-link gj-nav-link border-0 bg-transparent text-start"
                    >
                      <i className="bi bi-box-arrow-right" aria-hidden="true" />
                      <span>{t('auth.logout')}</span>
                    </button>
                  </li>
                </>
              ) : (
                <>
                  <li className="nav-item">
                    <NavLink
                      to="/login"
                      onClick={closeMenu}
                      className={({ isActive }) =>
                        `nav-link gj-nav-link ${isActive ? 'active' : ''}`
                      }
                    >
                      <i className="bi bi-box-arrow-in-right" aria-hidden="true" />
                      <span>{t('nav.login')}</span>
                    </NavLink>
                  </li>

                  <li className="nav-item">
                    <NavLink
                      to="/register"
                      onClick={closeMenu}
                      className={({ isActive }) =>
                        `nav-link gj-nav-link ${isActive ? 'active' : ''}`
                      }
                    >
                      <i className="bi bi-person-plus-fill" aria-hidden="true" />
                      <span>{t('nav.register')}</span>
                    </NavLink>
                  </li>
                </>
              )}
            </ul>
          </div>
          )}
        </div>
      </nav>
      {isJobSeekerMode && (
        <JobSeekerSidebar
          isOpen={isSidebarOpen}
          onClose={() => setIsSidebarOpen(false)}
          onLogout={handleLogout}
        />
      )}
      {isEmployerMode && (
        <EmployerSidebar
          isOpen={isSidebarOpen}
          onClose={() => setIsSidebarOpen(false)}
          onLogout={handleLogout}
        />
      )}
    </header>
  );
}

export default Navbar;
