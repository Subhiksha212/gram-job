// Displays one local job card with localized numbers, distance badge, and buttons.

import { useTranslation } from 'react-i18next';
import { getLocalizedField } from '../data/jobs';
import {
  formatCurrency,
  formatDistance,
  formatNumber,
} from '../utils/formatters';
import ReadAloudButton from './ReadAloudButton';

const APPLY_LABELS = {
  en: { apply: 'Apply', applied: 'Applied' },
  ta: { apply: 'விண்ணப்பி', applied: 'விண்ணப்பிக்கப்பட்டது' },
  hi: { apply: 'आवेदन करें', applied: 'आवेदन किया' },
  bn: { apply: 'আবেদন করুন', applied: 'আবেদিত' },
  te: { apply: 'దరఖాస్తు', applied: 'దరఖాస్తు చేశారు' },
  kn: { apply: 'ಅರ್ಜಿ ಸಲ್ಲಿಸಿ', applied: 'ಅರ್ಜಿ ಸಲ್ಲಿಸಲಾಗಿದೆ' },
  ml: { apply: 'അപേക്ഷിക്കുക', applied: 'അപേക്ഷിച്ചു' },
  mr: { apply: 'अर्ज करा', applied: 'अर्ज केला' },
  gu: { apply: 'અરજી કરો', applied: 'અરજી કરેલ' },
  pa: { apply: 'ਅਰਜ਼ੀ ਦਿਓ', applied: 'ਅਰਜ਼ੀ ਦਿੱਤੀ' },
  as: { apply: 'আবেদন কৰক', applied: 'আবেদন কৰা হ’ল' },
  or: { apply: 'ଆବେଦନ କରନ୍ତୁ', applied: 'ଆବେଦନ ହେଲା' },
  ur: { apply: 'درخواست دیں', applied: 'درخواست دی گئی' },
  ne: { apply: 'आवेदन दिनुहोस्', applied: 'आवेदन गरियो' },
  mai: { apply: 'आवेदन करू', applied: 'आवेदन भेल' },
  kok: { apply: 'अर्ज करात', applied: 'अर्ज केला' },
  doi: { apply: 'आवेदन करो', applied: 'आवेदन कीता' },
  brx: { apply: 'आरज खालाम', applied: 'आरज खालामबाय' },
  ks: { apply: 'درخواست دِیو', applied: 'درخواست دِژ' },
  mni: { apply: 'এপ্লাই তৌ', applied: 'এপ্লাই তৌরে' },
  sa: { apply: 'आवेदनं करोतु', applied: 'आवेदितम्' },
  sat: { apply: 'ᱟᱨᱫᱟᱥ', applied: 'ᱟᱨᱫᱟᱥ ᱮᱱᱟ' },
  sd: { apply: 'درخواست ڏيو', applied: 'درخواست ڏني وئي' },
};

function getCategoryEmoji(title = '') {
  const c = String(title).toLowerCase();
  if (c.includes('agri') || c.includes('farm') || c.includes('tractor')) return '🌾';
  if (c.includes('hotel') || c.includes('cook') || c.includes('cater') || c.includes('kitchen')) return '🍲';
  if (c.includes('house') || c.includes('clean') || c.includes('domestic')) return '🧹';
  if (c.includes('factory') || c.includes('manufact')) return '🏭';
  if (c.includes('construct') || c.includes('mason')) return '🧱';
  if (c.includes('driv') || c.includes('deliver') || c.includes('rider')) return '🚚';
  if (c.includes('tailor') || c.includes('stitch')) return '🧵';
  if (c.includes('retail') || c.includes('sales') || c.includes('shop')) return '🏪';
  if (c.includes('office') || c.includes('admin')) return '🗂️';
  if (c.includes('it') || c.includes('software')) return '💻';
  if (c.includes('health') || c.includes('care')) return '🏥';
  return '💼';
}

function JobCard({ job, onViewDetails, onApply, isApplied = false, isApplying = false }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const activeCode = (language || 'en').split('-')[0];
  const applyTxt = APPLY_LABELS[activeCode] || APPLY_LABELS.en;

  const title = getLocalizedField(job.title, language);
  const company = getLocalizedField(job.company, language);
  const location = getLocalizedField(job.location, language);
  const skills = getLocalizedField(job.skills, language);

  const formattedSalary = `${formatCurrency(job.salaryAmount, language)} ${t(
    'jobCard.perMonth'
  )}`;
  const formattedMatch = formatNumber(job.matchPercentage, language);
  const hasDistance = Number.isFinite(job.distanceKm);
  const formattedDistance = hasDistance
    ? formatDistance(job.distanceKm, language)
    : '';

  // Sentence used when the user taps the Listen button on this card
  const jobSpeechText = t('jobCard.readJobTemplate', {
    title,
    company,
    salary: formattedSalary,
    location,
    skills: Array.isArray(skills) ? skills.join(', ') : skills,
    percent: formattedMatch,
  });

  return (
    <article className="card gj-card h-100 rounded-4 border bg-white shadow-sm">
      <div className="card-body p-3 d-flex flex-column gap-2">
        {/* Top row: Category icon, title + employer, and % Match badge */}
        <div className="d-flex align-items-start gap-2">
          <div
            className="rounded-3 d-flex align-items-center justify-content-center flex-shrink-0"
            style={{ width: 42, height: 42, backgroundColor: '#F0FDF4', fontSize: '1.35rem' }}
            aria-hidden="true"
          >
            {getCategoryEmoji(title)}
          </div>
          <div className="flex-grow-1" style={{ minWidth: 0 }}>
            <h3 className="h6 fw-bold mb-0 text-dark text-truncate" title={title}>{title}</h3>
            <div className="small text-secondary text-truncate" title={company}>
              <i className="bi bi-building me-1" aria-hidden="true" />
              {company}
            </div>
          </div>
          <span
            className="badge rounded-pill flex-shrink-0 px-2 py-1 fw-semibold text-nowrap"
            style={{ backgroundColor: '#DCFCE7', color: '#15803D', fontSize: '0.75rem' }}
          >
            {t('jobCard.match', { percent: formattedMatch })}
          </span>
        </div>

        {/* Inline meta row: Location, pay, and distance */}
        <div className="d-flex flex-wrap align-items-center gap-2 small text-secondary py-1">
          <span>
            <i className="bi bi-geo-alt-fill text-success me-1" aria-hidden="true" />
            {location}
          </span>
          <span>
            <i className="bi bi-cash-coin text-success me-1" aria-hidden="true" />
            {formattedSalary}
          </span>
          {hasDistance && (
            <span>
              <i className="bi bi-signpost-split-fill text-success me-1" aria-hidden="true" />
              {t('location.distanceAway', { distance: formattedDistance })}
            </span>
          )}
        </div>

        {/* Bottom row: Outlined Details + solid green Apply + compact Listen */}
        <div className="mt-auto d-flex align-items-center gap-2 pt-1">
          <button
            type="button"
            onClick={() => onViewDetails(job)}
            className="btn btn-sm btn-outline-secondary flex-grow-1 d-inline-flex align-items-center justify-content-center gap-1 py-2 fw-semibold rounded-3"
          >
            <i className="bi bi-eye-fill" aria-hidden="true" />
            <span>{t('jobCard.viewDetails')}</span>
          </button>

          {isApplied ? (
            <button
              type="button"
              disabled
              className="btn btn-sm flex-grow-1 d-inline-flex align-items-center justify-content-center gap-1 py-2 fw-semibold rounded-3 border border-success-subtle text-success bg-success-subtle"
            >
              <i className="bi bi-check-lg" aria-hidden="true" />
              <span>{applyTxt.applied}</span>
            </button>
          ) : (
            <button
              type="button"
              disabled={isApplying}
              onClick={() => onApply && onApply(job)}
              className="btn btn-sm flex-grow-1 d-inline-flex align-items-center justify-content-center gap-1 py-2 fw-semibold rounded-3 text-white border-0"
              style={{ backgroundColor: '#16A34A' }}
            >
              <i className="bi bi-send-fill" aria-hidden="true" />
              <span>{applyTxt.apply}</span>
            </button>
          )}

          <button
            type="button"
            className="btn btn-sm btn-outline-secondary rounded-3 py-2 px-2 flex-shrink-0"
            aria-label={t('speech.listenJob')}
            title={t('speech.listenJob')}
            onClick={() => {
              if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
                window.speechSynthesis.cancel();
                const u = new SpeechSynthesisUtterance(jobSpeechText);
                window.speechSynthesis.speak(u);
              }
            }}
          >
            <i className="bi bi-volume-up-fill" aria-hidden="true" />
          </button>
        </div>
      </div>
    </article>
  );
}

export default JobCard;
