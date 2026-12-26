// Collapsible slide-over sidebar drawer for logged-in Job Seekers.

import { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

const SIDEBAR_LABELS = {
  en: { menu: 'Menu', apps: 'My Applications', jobs: 'Job Listings', applied: 'Applied', profile: 'Profile' },
  ta: { menu: 'பட்டியல்', apps: 'விண்ணப்பங்கள்', jobs: 'வேலைகள்', applied: 'விண்ணப்பித்தவை', profile: 'சுயவிவரம்' },
  hi: { menu: 'मेनू', apps: 'मेरे आवेदन', jobs: 'नौकरियाँ', applied: 'आवेदित', profile: 'प्रोफ़ाइल' },
  bn: { menu: 'মেনু', apps: 'আমার আবেদন', jobs: 'চাকরির তালিকা', applied: 'আবেদিত', profile: 'প্রোফাইল' },
  te: { menu: 'మెనూ', apps: 'నా దరఖాస్తులు', jobs: 'ఉద్యోగాలు', applied: 'దరఖాస్తు చేసినవి', profile: 'ప్రొఫైల్' },
  kn: { menu: 'ಮೆನು', apps: 'ನನ್ನ ಅರ್ಜಿಗಳು', jobs: 'ಉದ್ಯೋಗಗಳು', applied: 'ಅರ್ಜಿ ಸಲ್ಲಿಸಿದವು', profile: 'ಪ್ರೊಫೈಲ್' },
  ml: { menu: 'മെനു', apps: 'എന്റെ അപേക്ഷകൾ', jobs: 'ജോലികൾ', applied: 'അപേക്ഷിച്ചവ', profile: 'പ്രൊഫൈൽ' },
  mr: { menu: 'मेनू', apps: 'माझे अर्ज', jobs: 'नोकऱ्या', applied: 'अर्ज केले', profile: 'प्रोफाइल' },
  gu: { menu: 'મેનૂ', apps: 'મારી અરજીઓ', jobs: 'નોકરીઓ', applied: 'અરજી કરેલ', profile: 'પ્રોફાઇલ' },
  pa: { menu: 'ਮੀਨੂ', apps: 'ਮੇਰੀਆਂ ਅਰਜ਼ੀਆਂ', jobs: 'ਨੌਕਰੀਆਂ', applied: 'ਅਰਜ਼ੀ ਦਿੱਤੀ', profile: 'ਪ੍ਰੋਫਾਈਲ' },
  as: { menu: 'মেনু', apps: 'মোৰ আবেদন', jobs: 'চাকৰিৰ তালিকা', applied: 'আবেদন কৰা', profile: 'প্ৰফাইল' },
  or: { menu: 'ମେନୁ', apps: 'ମୋ ଆବେଦନ', jobs: 'ଚାକିରି ତାଲିକା', applied: 'ଆବେଦିତ', profile: 'ପ୍ରୋଫାଇଲ୍' },
  ur: { menu: 'مینو', apps: 'میری درخواستیں', jobs: 'نوکریاں', applied: 'درخواست شدہ', profile: 'پروفائل' },
  ne: { menu: 'मेनु', apps: 'मेरो आवेदन', jobs: 'जागिरहरू', applied: 'आवेदित', profile: 'प्रोफाइल' },
  mai: { menu: 'मेनू', apps: 'हमर आवेदन', jobs: 'नोकरी सभ', applied: 'आवेदित', profile: 'प्रोफाइल' },
  kok: { menu: 'मेनू', apps: 'म्हजे अर्ज', jobs: 'नोकऱ्यो', applied: 'अर्ज केले', profile: 'प्रोफायल' },
  doi: { menu: 'मेनू', apps: 'मेरे आवेदन', jobs: 'नौकरियां', applied: 'आवेदित', profile: 'प्रोफाइल' },
  brx: { menu: 'मेनु', apps: 'आंनि आरज', jobs: 'साख्रिफोर', applied: 'आरज', profile: 'प्रोफाइल' },
  ks: { menu: 'مینو', apps: 'میٲن درخواست', jobs: 'نوکرِیہِ', applied: 'درخواست', profile: 'پروفائل' },
  mni: { menu: 'মেনু', apps: 'ঐগী এপ্লিকেসন', jobs: 'থবকশিং', applied: 'এপ্লাই তৌরে', profile: 'প্রোফাইল' },
  sa: { menu: 'सूची', apps: 'मम आवेदनम्', jobs: 'उद्योगाः', applied: 'आवेदितम्', profile: 'परिचयः' },
  sat: { menu: 'ᱢᱮᱱᱩ', apps: 'ᱤᱧᱟᱜ ᱟᱨᱫᱟᱥ', jobs: 'ᱠᱟᱹᱢᱤ ᱠᱚ', applied: 'ᱟᱨᱫᱟᱥ', profile: 'ᱯᱨᱚᱯᱷᱟᱭᱤᱞ' },
  sd: { menu: 'مينيو', apps: 'منهنجيون درخواستون', jobs: 'نوڪريون', applied: 'درخواست ڏنل', profile: 'پروفائيل' },
};

function JobSeekerSidebar({ isOpen, onClose, onLogout }) {
  const { t, i18n } = useTranslation();
  const { pathname, search } = useLocation();
  const isProfileTab = search.includes('tab=profile');
  const activeCode = (i18n.language || 'en').split('-')[0];
  const txt = SIDEBAR_LABELS[activeCode] || SIDEBAR_LABELS.en;

  useEffect(() => {
    if (!isOpen) return undefined;
    const handleKey = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [isOpen, onClose]);

  const navItems = [
    {
      to: '/dashboard/job-seeker',
      label: txt.apps,
      icon: 'bi-file-earmark-check-fill',
      active: pathname === '/dashboard/job-seeker' && !isProfileTab,
    },
    {
      to: '/jobs',
      label: txt.jobs,
      icon: 'bi-briefcase-fill',
      active: pathname === '/jobs',
    },
    {
      to: '/applied',
      label: txt.applied,
      icon: 'bi-check-circle-fill',
      active: pathname === '/applied',
    },
    {
      to: '/dashboard/job-seeker?tab=profile',
      label: txt.profile,
      icon: 'bi-person-fill',
      active: pathname === '/dashboard/job-seeker' && isProfileTab,
    },
  ];

  return (
    <>
      {/* Semi-transparent backdrop */}
      {isOpen && (
        <div
          onClick={onClose}
          aria-hidden="true"
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.35)',
            zIndex: 1045,
          }}
        />
      )}

      {/* Slide-over drawer */}
      <aside
        aria-label={txt.menu}
        style={{
          position: 'fixed',
          top: 0,
          bottom: 0,
          left: 0,
          width: '264px',
          maxWidth: '85vw',
          backgroundColor: '#FFFDF7',
          borderRight: '1px solid #FDE68A',
          boxShadow: '0 10px 30px rgba(0, 0, 0, 0.14)',
          zIndex: 1050,
          transform: isOpen ? 'translateX(0)' : 'translateX(-100%)',
          transition: 'transform 200ms ease-in-out',
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <div className="d-flex align-items-center justify-content-between px-3 py-3 border-bottom">
          <div className="d-flex align-items-center gap-2">
            <span className="gj-brand-badge" aria-hidden="true">
              <i className="bi bi-briefcase-fill" />
            </span>
            <span className="fw-bold text-dark">GramJob</span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="btn btn-sm btn-outline-secondary rounded-3 d-inline-flex align-items-center justify-content-center"
            style={{ width: 32, height: 32 }}
            aria-label="Close menu"
          >
            <i className="bi bi-x-lg" aria-hidden="true" />
          </button>
        </div>

        <nav className="p-3 d-flex flex-column gap-2 flex-grow-1">
          {navItems.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              onClick={onClose}
              className="text-decoration-none d-flex align-items-center gap-3 px-3 py-2 fw-semibold"
              style={{
                borderRadius: '0.75rem',
                backgroundColor: item.active ? '#16A34A' : 'transparent',
                color: item.active ? '#FFFFFF' : '#1F2937',
                transition: 'background-color 150ms ease',
              }}
            >
              <i className={`bi ${item.icon}`} aria-hidden="true" />
              <span>{item.label}</span>
            </Link>
          ))}
        </nav>

        <div className="p-3 border-top">
          <button
            type="button"
            onClick={() => {
              onClose();
              onLogout?.();
            }}
            className="btn btn-outline-danger w-100 d-flex align-items-center justify-content-center gap-2 fw-semibold"
            style={{ borderRadius: '0.75rem' }}
          >
            <i className="bi bi-box-arrow-right" aria-hidden="true" />
            <span>{t('auth.logout', 'Log out')}</span>
          </button>
        </div>
      </aside>
    </>
  );
}

export default JobSeekerSidebar;
