// Collapsible slide-over sidebar drawer for logged-in Employers.

import { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

const EMP_SIDEBAR_LABELS = {
  en: { menu: 'Employer Menu', dashboard: 'Dashboard', post: 'Post a Job', vacancies: 'My Vacancies', apps: 'Applications Received', profile: 'Profile' },
  ta: { menu: 'நிறுவன பட்டியல்', dashboard: 'முகப்பு', post: 'வேலை பதிவு', vacancies: 'என் வேலைகள்', apps: 'வந்த விண்ணப்பங்கள்', profile: 'சுயவிவரம்' },
  hi: { menu: 'नियोक्ता मेनू', dashboard: 'डैशबोर्ड', post: 'नौकरी पोस्ट करें', vacancies: 'मेरी रिक्तियां', apps: 'प्राप्त आवेदन', profile: 'प्रोफ़ाइल' },
  bn: { menu: 'নিয়োগকর্তা মেনু', dashboard: 'ড্যাশবোর্ড', post: 'চাকরি পোস্ট করুন', vacancies: 'আমার পদসমূহ', apps: 'প্রাপ্ত আবেদন', profile: 'প্রোফাইল' },
  te: { menu: 'యజమాని మెనూ', dashboard: 'డాష్‌బోర్డ్', post: 'ఉద్యోగం పోస్ట్ చేయండి', vacancies: 'నా ఖాళీలు', apps: 'అందిన దరఖాస్తులు', profile: 'ప్రొఫైల్' },
  kn: { menu: 'ಉದ್ಯೋಗದಾತ ಮೆನು', dashboard: 'ಡ್ಯಾಶ್‌ಬೋರ್ಡ್', post: 'ಉದ್ಯೋಗ ಪೋಸ್ಟ್ ಮಾಡಿ', vacancies: 'ನನ್ನ ಖಾಲಿ ಹುದ್ದೆಗಳು', apps: 'ಬಂದ ಅರ್ಜಿಗಳು', profile: 'ಪ್ರೊಫೈಲ್' },
  ml: { menu: 'തൊഴിലുടമ മെനു', dashboard: 'ഡാഷ്‌ബോർഡ്', post: 'ജോലി പോസ്റ്റ് ചെയ്യുക', vacancies: 'എന്റെ ഒഴിവുകൾ', apps: 'ലഭിച്ച അപേക്ഷകൾ', profile: 'പ്രൊഫൈൽ' },
  mr: { menu: 'नियोक्ता मेनू', dashboard: 'डॅशबोर्ड', post: 'नोकरी पोस्ट करा', vacancies: 'माझ्या रिक्त जागा', apps: 'प्राप्त अर्ज', profile: 'प्रोफाइल' },
  gu: { menu: 'નોકરીદાતા મેનૂ', dashboard: 'ડેશબોર્ડ', post: 'નોકરી પોસ્ટ કરો', vacancies: 'મારી ખાલી જગ્યાઓ', apps: 'મળેલ અરજીઓ', profile: 'પ્રોફાઇલ' },
  pa: { menu: 'ਰੁਜ਼ਗਾਰਦਾਤਾ ਮੀਨੂ', dashboard: 'ਡੈਸ਼ਬੋਰਡ', post: 'ਨੌਕਰੀ ਪੋਸਟ ਕਰੋ', vacancies: 'ਮੇਰੀਆਂ ਅਸਾਮੀਆਂ', apps: 'ਪ੍ਰਾਪਤ ਅਰਜ਼ੀਆਂ', profile: 'ਪ੍ਰੋਫਾਈਲ' },
  as: { menu: 'নিয়োগকৰ্তা মেনু', dashboard: 'ডেছব’ৰ্ড', post: 'চাকৰি পোষ্ট কৰক', vacancies: 'মোৰ পদসমূহ', apps: 'প্ৰাপ্ত আবেদন', profile: 'প্ৰফাইল' },
  or: { menu: 'ନିଯୁକ୍ତିଦାତା ମେନୁ', dashboard: 'ଡ୍ୟାଶବୋର୍ଡ', post: 'ଚାକିରି ପୋଷ୍ଟ କରନ୍ତୁ', vacancies: 'ମୋ ପଦବୀ', apps: 'ପ୍ରାପ୍ତ ଆବେଦନ', profile: 'ପ୍ରୋଫାଇଲ୍' },
  ur: { menu: 'آجر مینو', dashboard: 'ڈیش بورڈ', post: 'نوکری پوسٹ کریں', vacancies: 'میری آسامیاں', apps: 'موصولہ درخواستیں', profile: 'پروفائل' },
  ne: { menu: 'रोजगारदाता मेनु', dashboard: 'ड्यासबोर्ड', post: 'जागिर पोस्ट गर्नुहोस्', vacancies: 'मेरा रिक्त पद', apps: 'प्राप्त आवेदन', profile: 'प्रोफाइल' },
  mai: { menu: 'नियोक्ता मेनू', dashboard: 'डैशबोर्ड', post: 'नोकरी पोस्ट करू', vacancies: 'हमर रिक्ति', apps: 'प्राप्त आवेदन', profile: 'प्रोफाइल' },
  kok: { menu: 'मालक मेनू', dashboard: 'डॅशबोर्ड', post: 'नोकरी पोस्ट करात', vacancies: 'म्हज्यो रिकाम्यो सुवातो', apps: 'आयिल्ले अर्ज', profile: 'प्रोफायल' },
  doi: { menu: 'नियोक्ता मेनू', dashboard: 'डैशबोर्ड', post: 'नौकरी पोस्ट करो', vacancies: 'मेरियां रिक्तियां', apps: 'मिले आवेदन', profile: 'प्रोफाइल' },
  brx: { menu: 'मालिक मेनु', dashboard: 'डेसबर्ड', post: 'साख्रि पस्ट खालाम', vacancies: 'आंनि साख्रिफोर', apps: 'मोननाय आरज', profile: 'प्रोफाइल' },
  ks: { menu: 'آجر مینو', dashboard: 'ڈیش بورڈ', post: 'نوکری پوسٹ کٔرِو', vacancies: 'میٲن آسامِیہِ', apps: 'درخواست', profile: 'پروفائل' },
  mni: { menu: 'এম্প্লয়ার মেনু', dashboard: 'দেসবোর্দ', post: 'থবক পোস্ত তৌ', vacancies: 'ঐগী থবকশিং', apps: 'ফংলবা এপ্লিকেসন', profile: 'প্রোফাইল' },
  sa: { menu: 'नियोक्तृसूची', dashboard: 'नियन्त्रणफलकम्', post: 'उद्योगं प्रकाशयतु', vacancies: 'मम रिक्तानि', apps: 'प्राप्त-आवेदनानि', profile: 'परिचयः' },
  sat: { menu: 'ᱢᱟᱹᱞᱤᱠ ᱢᱮᱱᱩ', dashboard: 'ᱰᱮᱥᱵᱚᱨᱰ', post: 'ᱠᱟᱹᱢᱤ ᱯᱚᱥᱴ', vacancies: 'ᱤᱧᱟᱜ ᱠᱟᱹᱢᱤ', apps: 'ᱧᱟᱢ ᱟᱨᱫᱟᱥ', profile: 'ᱯᱨᱚᱯᱷᱟᱭᱤᱞ' },
  sd: { menu: 'مالڪ مينيو', dashboard: 'ڊيش بورڊ', post: 'نوڪري پوسٽ ڪريو', vacancies: 'منهنجون خالي جايون', apps: 'مليل درخواستون', profile: 'پروفائيل' },
};

function EmployerSidebar({ isOpen, onClose, onLogout }) {
  const { t, i18n } = useTranslation();
  const { pathname, search } = useLocation();
  const activeCode = (i18n.language || 'en').split('-')[0];
  const txt = EMP_SIDEBAR_LABELS[activeCode] || EMP_SIDEBAR_LABELS.en;
  const tab = new URLSearchParams(search).get('tab') || 'home';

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
      to: '/dashboard/employer',
      label: txt.dashboard,
      icon: 'bi-speedometer2',
      active: pathname === '/dashboard/employer' && tab === 'home',
    },
    {
      to: '/dashboard/employer?tab=post',
      label: txt.post,
      icon: 'bi-plus-circle-fill',
      active: pathname === '/dashboard/employer' && tab === 'post',
    },
    {
      to: '/dashboard/employer?tab=vacancies',
      label: txt.vacancies,
      icon: 'bi-briefcase-fill',
      active: pathname === '/dashboard/employer' && tab === 'vacancies',
    },
    {
      to: '/dashboard/employer?tab=applications',
      label: txt.apps,
      icon: 'bi-people-fill',
      active: pathname === '/dashboard/employer' && tab === 'applications',
    },
    {
      to: '/dashboard/employer?tab=profile',
      label: txt.profile,
      icon: 'bi-building-fill',
      active: pathname === '/dashboard/employer' && tab === 'profile',
    },
  ];

  return (
    <>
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

export default EmployerSidebar;
