// Dedicated Applied Jobs page (/applied) for Job Seekers.

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext.jsx';
import { apiRequest } from '../services/apiClient.js';
import ReadAloudButton from '../components/ReadAloudButton.jsx';
import JobDetailsModal from '../components/JobDetailsModal.jsx';

const APPLIED_LABELS = {
  en: { title: 'Applied Jobs', count: 'applied', empty: "You haven't applied to any jobs yet.", browse: 'Browse Jobs', details: 'View Details', appliedOn: 'Applied on' },
  ta: { title: 'விண்ணப்பித்த வேலைகள்', count: 'விண்ணப்பித்தது', empty: 'நீங்கள் இன்னும் எந்த வேலைக்கும் விண்ணப்பிக்கவில்லை.', browse: 'வேலைகளைப் பார்', details: 'விவரம்', appliedOn: 'விண்ணப்பித்த தேதி' },
  hi: { title: 'आवेदित नौकरियाँ', count: 'आवेदन किए', empty: 'आपने अभी तक किसी नौकरी के लिए आवेदन नहीं किया है।', browse: 'नौकरियाँ देखें', details: 'विवरण देखें', appliedOn: 'आवेदन तिथि' },
  bn: { title: 'আবেদিত চাকরি', count: 'আবেদিত', empty: 'আপনি এখনো কোনো চাকরিতে আবেদন করেননি।', browse: 'চাকরি দেখুন', details: 'বিস্তারিত', appliedOn: 'আবেদনের তারিখ' },
  te: { title: 'దరఖాస్తు చేసిన ఉద్యోగాలు', count: 'దరఖాస్తులు', empty: 'మీరు ఇంకా ఏ ఉద్యోగానికి దరఖాస్తు చేయలేదు.', browse: 'ఉద్యోగాలు చూడండి', details: 'వివరాలు', appliedOn: 'దరఖాస్తు తేదీ' },
  kn: { title: 'ಅರ್ಜಿ ಸಲ್ಲಿಸಿದ ಉದ್ಯೋಗಗಳು', count: 'ಅರ್ಜಿಗಳು', empty: 'ನೀವು ಇನ್ನೂ ಯಾವುದೇ ಉದ್ಯೋಗಕ್ಕೆ ಅರ್ಜಿ ಸಲ್ಲಿಸಿಲ್ಲ.', browse: 'ಉದ್ಯೋಗಗಳನ್ನು ನೋಡಿ', details: 'ವಿವರಗಳು', appliedOn: 'ಅರ್ಜಿ ದಿನಾಂಕ' },
  ml: { title: 'അപേക്ഷിച്ച ജോലികൾ', count: 'അപേക്ഷിച്ചു', empty: 'നിങ്ങൾ ഇതുവരെ ഒരു ജോലിക്കും അപേക്ഷിച്ചിട്ടില്ല.', browse: 'ജോലികൾ കാണുക', details: 'വിശദാംശങ്ങൾ', appliedOn: 'അപേക്ഷിച്ച തീയതി' },
  mr: { title: 'अर्ज केलेल्या नोकऱ्या', count: 'अर्ज केले', empty: 'तुम्ही अजून कोणत्याही नोकरीसाठी अर्ज केलेला नाही.', browse: 'नोकऱ्या पहा', details: 'तपशील', appliedOn: 'अर्ज दिनांक' },
  gu: { title: 'અરજી કરેલ નોકરીઓ', count: 'અરજી કરેલ', empty: 'તમે હજી સુધી કોઈ નોકરી માટે અરજી કરી નથી.', browse: 'નોકરીઓ જુઓ', details: 'વિગતો', appliedOn: 'અરજી તારીખ' },
  pa: { title: 'ਅਰਜ਼ੀ ਦਿੱਤੀਆਂ ਨੌਕਰੀਆਂ', count: 'ਅਰਜ਼ੀ ਦਿੱਤੀ', empty: 'ਤੁਸੀਂ ਅਜੇ ਤੱਕ ਕਿਸੇ ਨੌਕਰੀ ਲਈ ਅਰਜ਼ੀ ਨਹੀਂ ਦਿੱਤੀ।', browse: 'ਨੌਕਰੀਆਂ ਦੇਖੋ', details: 'ਵੇਰਵੇ', appliedOn: 'ਅਰਜ਼ੀ ਦੀ ਮਿਤੀ' },
  as: { title: 'আবেদন কৰা চাকৰিসমূহ', count: 'আবেদন কৰা', empty: 'আপুনি এতিয়ালৈকে কোনো চাকৰিৰ বাবে আবেদন কৰা নাই।', browse: 'চাকৰি চাওক', details: 'বিৱৰণ', appliedOn: 'আবেদনৰ তাৰিখ' },
  or: { title: 'ଆବେଦନ କରିଥିବା ଚାକିରି', count: 'ଆବେଦନ', empty: 'ଆପଣ ଏପର୍ଯ୍ୟନ୍ତ କୌଣସି ଚାକିରି ପାଇଁ ଆବେଦନ କରିନାହାନ୍ତି।', browse: 'ଚାକିରି ଦେଖନ୍ତୁ', details: 'ବିବରଣୀ', appliedOn: 'ଆବେଦନ ତାରିଖ' },
  ur: { title: 'درخواست شدہ نوکریاں', count: 'درخواستیں', empty: 'آپ نے ابھی تک کسی نوکری کے لیے درخواست نہیں دی ہے۔', browse: 'نوکریاں دیکھیں', details: 'تفصیلات', appliedOn: 'درخواست کی تاریخ' },
  ne: { title: 'आवेदन गरिएका जागिरहरू', count: 'आवेदन गरियो', empty: 'तपाईंले अहिलेसम्म कुनै जागिरमा आवेदन दिनुभएको छैन।', browse: 'जागिर हेर्नुहोस्', details: 'विवरण', appliedOn: 'आवेदन मिति' },
  mai: { title: 'आवेदित नोकरी', count: 'आवेदन भेल', empty: 'अहाँ एखन तक कोनो नोकरी लेल आवेदन नहि कएलहुँ अछि।', browse: 'नोकरी देखू', details: 'विवरण', appliedOn: 'आवेदन तिथि' },
  kok: { title: 'अर्ज केल्ल्यो नोकऱ्यो', count: 'अर्ज केला', empty: 'तुमकां अजून खंयचेय नोकरी खातीर अर्ज करूं ना.', browse: 'नोकऱ्यो पळयात', details: 'तपशील', appliedOn: 'अर्ज तारीख' },
  doi: { title: 'अर्जी दित्ती नौकरियां', count: 'अर्जी दित्ती', empty: 'तुसें अजें तक्क कुसै नौकरी लेई अर्जी नेईं दित्ती ऐ।', browse: 'नौकरियां दिक्खो', details: 'विवरण', appliedOn: 'अर्जी दी तरीक' },
  brx: { title: 'आरज खालामनाय साख्रिफोर', count: 'आरज', empty: 'नोंथाङा दासिम जेबो साख्रिनि थाखाय आरज खालामाखै।', browse: 'साख्रिफोर नाय', details: 'मोनथिनो', appliedOn: 'आरजनि अक्ट’' },
  ks: { title: 'درخواست کٔرمتۍ نوکرِیہِ', count: 'درخواست', empty: 'تُہہِ چُھنہٕ ونہِ کُنہِ نوکریہِ خٲطرٕ درخواست دِژمٕژ۔', browse: 'نوکرِیہِ وُچھِو', details: 'تفصیل', appliedOn: 'درخواست تاریخ' },
  mni: { title: 'এপ্লাই তৌরবা থবকশিং', count: 'এপ্লাই তৌরে', empty: 'নহাক্না হৌজিকফাওবা থবক অমত্তদা এপ্লাই তৌদ্রি।', browse: 'থবক য়েংউ', details: 'অকুপ্পা মরোল', appliedOn: 'এপ্লাই তৌখিবা তাং' },
  sa: { title: 'आवेदिताः उद्योगाः', count: 'आवेदितम्', empty: 'भवता अद्यापि कस्मैचित् उद्योगाय आवेदनं न कृतम्।', browse: 'उद्योगान् पश्यतु', details: 'विवरणम्', appliedOn: 'आवेदनतिथिः' },
  sat: { title: 'ᱟᱨᱫᱟᱥ ᱟᱠᱟᱱ ᱠᱟᱹᱢᱤ ᱠᱚ', count: 'ᱟᱨᱫᱟᱥ', empty: 'ᱟᱢ ᱱᱤᱛ ᱦᱟᱹᱵᱤᱡ ᱚᱠᱟ ᱠᱟᱹᱢᱤ ᱨᱮᱦᱚᱸ ᱵᱟᱢ ᱟᱨᱫᱟᱥ ᱟᱠᱟᱫᱟ।', browse: 'ᱠᱟᱹᱢᱤ ᱧᱮᱞ ᱢᱮ', details: 'ᱵᱤᱥᱛᱟᱨ', appliedOn: 'ᱟᱨᱫᱟᱥ ᱢᱟᱹᱦᱤᱛ' },
  sd: { title: 'درخواست ڏنل نوڪريون', count: 'درخواستون', empty: 'توهان اڃا تائين ڪنهن به نوڪري لاءِ درخواست ناهي ڏني.', browse: 'نوڪريون ڏسو', details: 'تفصيل', appliedOn: 'درخواست جي تاريخ' },
};

const STATUS_STYLE = {
  applied: { label: 'Applied', cls: 'bg-success-subtle text-success border border-success-subtle' },
  under_review: { label: 'Under Review', cls: 'bg-warning-subtle text-warning-emphasis border border-warning-subtle' },
  shortlisted: { label: 'Shortlisted', cls: 'bg-info-subtle text-info-emphasis border border-info-subtle' },
  selected: { label: 'Hired', cls: 'bg-success text-white' },
  hired: { label: 'Hired', cls: 'bg-success text-white' },
  rejected: { label: 'Rejected', cls: 'bg-danger-subtle text-danger border border-danger-subtle' },
};

function getCategoryEmoji(cat = '') {
  const c = String(cat).toLowerCase();
  if (c.includes('agri') || c.includes('farm') || c.includes('tractor')) return '🌾';
  if (c.includes('hotel') || c.includes('cook') || c.includes('cater')) return '🍲';
  if (c.includes('house') || c.includes('clean')) return '🧹';
  if (c.includes('factory')) return '🏭';
  if (c.includes('construct') || c.includes('mason')) return '🧱';
  if (c.includes('driv') || c.includes('deliver')) return '🚚';
  if (c.includes('tailor')) return '🧵';
  if (c.includes('retail') || c.includes('sales')) return '🏪';
  if (c.includes('office') || c.includes('admin')) return '🗂️';
  if (c.includes('it') || c.includes('software')) return '💻';
  if (c.includes('health')) return '🏥';
  return '💼';
}

function AppliedJobsPage() {
  const { i18n } = useTranslation();
  const { user } = useAuth();
  const langCode = (i18n.language || 'en').split('-')[0];
  const txt = APPLIED_LABELS[langCode] || APPLIED_LABELS.en;

  const [applications, setApplications] = useState([]);
  const [status, setStatus] = useState('loading');
  const [selectedJob, setSelectedJob] = useState(null);

  useEffect(() => {
    document.title = `${txt.title} - GramJob`;
  }, [txt.title]);

  useEffect(() => {
    let active = true;
    async function load() {
      setStatus('loading');
      try {
        const data = await apiRequest('/api/applications/me');
        if (!active) return;
        setApplications(Array.isArray(data?.applications) ? data.applications : []);
        setStatus('ready');
      } catch {
        if (!user?.id) {
          if (active) {
            setApplications([]);
            setStatus('ready');
          }
          return;
        }
        try {
          const fallback = await apiRequest(
            `/api/applications/candidate/${encodeURIComponent(user.id)}`
          );
          if (!active) return;
          setApplications(Array.isArray(fallback?.applications) ? fallback.applications : []);
          setStatus('ready');
        } catch {
          if (!active) return;
          setApplications([]);
          setStatus('ready');
        }
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [user]);

  return (
    <div className="container">
      {/* Compact top header strip */}
      <section className="gj-section-box p-3 mb-3" style={{ backgroundColor: '#FFFDF7' }}>
        <div className="d-flex flex-wrap align-items-center justify-content-between gap-2">
          <div className="d-flex align-items-center gap-2">
            <h1 className="h5 fw-bold mb-0 d-flex align-items-center gap-2">
              <i className="bi bi-check-circle-fill text-success" aria-hidden="true" />
              <span>{txt.title}</span>
            </h1>
            <span
              className="badge rounded-pill px-2 py-1 fw-semibold"
              style={{ backgroundColor: '#DCFCE7', color: '#15803D', fontSize: '0.78rem' }}
            >
              {applications.length} {txt.count}
            </span>
          </div>
          <ReadAloudButton
            text={`${txt.title}. ${applications.length} ${txt.count}.`}
            variant="outline-primary"
          />
        </div>
      </section>

      {status === 'loading' ? (
        <div className="gj-section-box p-4 text-center text-secondary small">
          Loading applied jobs...
        </div>
      ) : applications.length === 0 ? (
        <div className="gj-section-box p-5 text-center rounded-4" style={{ backgroundColor: '#FFFDF7' }}>
          <div style={{ fontSize: '2.5rem' }} aria-hidden="true">📋</div>
          <p className="fw-semibold text-dark mt-2 mb-3">{txt.empty}</p>
          <Link
            to="/jobs"
            className="btn rounded-3 px-4 py-2 fw-semibold text-white border-0"
            style={{ backgroundColor: '#16A34A' }}
          >
            <i className="bi bi-briefcase-fill me-2" aria-hidden="true" />
            {txt.browse}
          </Link>
        </div>
      ) : (
        <div className="row g-3">
          {applications.map((app, index) => {
            const title = app.job_title || app.title || 'Job Vacancy';
            const company = app.company_name || app.company || 'Local Employer';
            const loc = [app.village || app.town, app.district, app.state].filter(Boolean).join(', ') || app.location || '-';
            const pay = app.salary ? `₹${app.salary}` : '';
            const statusKey = String(app.status || 'applied').toLowerCase();
            const badge = STATUS_STYLE[statusKey] || STATUS_STYLE.applied;
            const dateStr = app.applied_at || app.created_at || '';

            return (
              <div key={app.id || `${app.job_id}-${index}`} className="col-12 col-md-6">
                <article className="card h-100 rounded-4 border bg-white shadow-sm">
                  <div className="card-body p-3 d-flex flex-column gap-2">
                    <div className="d-flex align-items-start gap-2">
                      <div
                        className="rounded-3 d-flex align-items-center justify-content-center flex-shrink-0"
                        style={{ width: 42, height: 42, backgroundColor: '#F0FDF4', fontSize: '1.35rem' }}
                        aria-hidden="true"
                      >
                        {getCategoryEmoji(`${app.category || ''} ${title}`)}
                      </div>
                      <div className="flex-grow-1" style={{ minWidth: 0 }}>
                        <h2 className="h6 fw-bold mb-0 text-dark text-truncate">{title}</h2>
                        <div className="small text-secondary text-truncate">
                          <i className="bi bi-building me-1" aria-hidden="true" />
                          {company}
                        </div>
                      </div>
                      <span className={`badge rounded-pill px-2 py-1 flex-shrink-0 text-nowrap ${badge.cls}`}>
                        {badge.label}
                      </span>
                    </div>

                    <div className="d-flex flex-wrap align-items-center gap-3 small text-secondary py-1">
                      <span>
                        <i className="bi bi-geo-alt-fill text-success me-1" aria-hidden="true" />
                        {loc}
                      </span>
                      {pay && (
                        <span>
                          <i className="bi bi-cash-coin text-success me-1" aria-hidden="true" />
                          {pay}
                        </span>
                      )}
                      {dateStr && (
                        <span>
                          <i className="bi bi-calendar-check text-success me-1" aria-hidden="true" />
                          {txt.appliedOn}: {String(dateStr).slice(0, 10)}
                        </span>
                      )}
                    </div>

                    <div className="mt-auto d-flex gap-2 pt-1">
                      <button
                        type="button"
                        className="btn btn-sm btn-outline-secondary rounded-3 px-3 py-2 fw-semibold"
                        onClick={() =>
                          setSelectedJob({
                            id: app.job_id || app.id,
                            title: { en: title },
                            company: { en: company },
                            location: { en: loc },
                            salaryAmount: Number(app.salary) || 0,
                            workTime: { en: app.work_time || app.job_type || 'Full time' },
                            description: { en: app.description || 'Applied job details.' },
                            skills: { en: Array.isArray(app.skills) ? app.skills : [] },
                            matchPercentage: app.match_score || 85,
                          })
                        }
                      >
                        <i className="bi bi-eye-fill me-1" aria-hidden="true" />
                        {txt.details}
                      </button>
                    </div>
                  </div>
                </article>
              </div>
            );
          })}
        </div>
      )}

      <JobDetailsModal job={selectedJob} onClose={() => setSelectedJob(null)} />
    </div>
  );
}

export default AppliedJobsPage;
