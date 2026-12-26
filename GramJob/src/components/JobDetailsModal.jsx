// Simple popup modal showing full details of the selected mock job.

import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { getLocalizedField } from '../data/jobs';
import {
  formatCurrency,
  formatDistance,
  formatNumber,
} from '../utils/formatters';
import ReadAloudButton from './ReadAloudButton';

function JobDetailsModal({ job, onClose }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;

  // Close the modal when pressing the Escape key
  useEffect(() => {
    if (!job) return undefined;

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        onClose();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [job, onClose]);

  if (!job) {
    return null;
  }

  const title = getLocalizedField(job.title, language);
  const company = getLocalizedField(job.company, language);
  const formattedSalary = `${formatCurrency(job.salaryAmount, language)} ${t(
    'jobCard.perMonth'
  )}`;
  const location = getLocalizedField(job.location, language);
  const workTime = getLocalizedField(job.workTime, language);
  const description = getLocalizedField(job.description, language);
  const skills = getLocalizedField(job.skills, language);
  const formattedMatch = formatNumber(job.matchPercentage, language);
  const hasDistance = Number.isFinite(job.distanceKm);
  const formattedDistance = hasDistance
    ? formatDistance(job.distanceKm, language)
    : '';

  const fullSpeechText = `${title}. ${company}. ${t(
    'jobCard.salary'
  )}: ${formattedSalary}. ${t('jobCard.location')}: ${location}. ${t(
    'jobCard.workTime'
  )}: ${workTime}. ${description}`;

  return (
    <>
      {/* Backdrop behind the modal */}
      <div
        className="modal-backdrop fade show"
        onClick={onClose}
        aria-hidden="true"
      />

      <div
        className="modal fade show d-block"
        tabIndex="-1"
        role="dialog"
        aria-modal="true"
        aria-labelledby="jobDetailsModalTitle"
        onClick={onClose}
      >
        <div
          className="modal-dialog modal-dialog-centered modal-dialog-scrollable"
          style={{ maxWidth: '520px' }}
          onClick={(event) => event.stopPropagation()}
        >
          <div className="modal-content gj-modal-content">
            <div className="modal-header bg-light border-bottom px-3 py-2 gap-2 align-items-start">
              <div>
                <h2 id="jobDetailsModalTitle" className="modal-title h5 fw-bold mb-0">
                  {title}
                </h2>
                <p className="mb-0 small gj-text-muted fw-semibold">{company}</p>
              </div>
              <button
                type="button"
                className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center justify-content-center flex-shrink-0 ms-auto"
                onClick={onClose}
                aria-label={t('jobCard.closeDetails')}
              >
                <i className="bi bi-x-lg" aria-hidden="true" />
              </button>
            </div>

            <div className="modal-body p-3">
              <div className="row g-2 mb-3">
                <div className="col-sm-6">
                  <div className="p-2 rounded bg-light border">
                    <div className="gj-text-muted small mb-0">
                      <i className="bi bi-cash-coin me-1 text-primary" aria-hidden="true" />
                      {t('jobCard.salary')}
                    </div>
                    <div className="fw-bold small">{formattedSalary}</div>
                  </div>
                </div>

                <div className="col-sm-6">
                  <div className="p-2 rounded bg-light border">
                    <div className="gj-text-muted small mb-0">
                      <i className="bi bi-geo-alt-fill me-1 text-primary" aria-hidden="true" />
                      {t('jobCard.location')}
                    </div>
                    <div className="fw-bold small">{location}</div>
                  </div>
                </div>

                <div className="col-sm-6">
                  <div className="p-2 rounded bg-light border">
                    <div className="gj-text-muted small mb-0">
                      <i className="bi bi-clock-fill me-1 text-primary" aria-hidden="true" />
                      {t('jobCard.workTime')}
                    </div>
                    <div className="fw-semibold small">{workTime}</div>
                  </div>
                </div>

                <div className="col-sm-6">
                  <div className="p-2 rounded bg-light border">
                    <div className="gj-text-muted small mb-0">
                      <i className="bi bi-check-circle-fill me-1 text-primary" aria-hidden="true" />
                      {t('jobCard.matchLabel')}
                    </div>
                    <div className="fw-bold small text-primary">
                      {t('jobCard.match', { percent: formattedMatch })}
                    </div>
                  </div>
                </div>

                {hasDistance && (
                  <div className="col-12">
                    <div className="p-2 rounded bg-light border">
                      <div className="gj-text-muted small mb-0">
                        <i
                          className="bi bi-signpost-split-fill me-1 text-primary"
                          aria-hidden="true"
                        />
                        {t('jobCard.distanceLabel')}
                      </div>
                      <div className="fw-bold small">
                        {t('location.distanceAway', {
                          distance: formattedDistance,
                        })}
                      </div>
                    </div>
                  </div>
                )}
              </div>

              <div className="mb-3">
                <h3 className="h5 fw-bold mb-2">{t('jobCard.aboutWork')}</h3>
                <p className="fs-5 mb-0">{description}</p>
              </div>

              <div className="mb-4">
                <h3 className="h5 fw-bold mb-2">{t('jobCard.skills')}</h3>
                <div className="d-flex flex-wrap gap-2">
                  {Array.isArray(skills) &&
                    skills.map((skill) => (
                      <span key={skill} className="gj-skill-badge">
                        {skill}
                      </span>
                    ))}
                </div>
              </div>

              <div className="gj-notice-box p-3 d-flex align-items-start gap-2 mb-0">
                <i className="bi bi-info-circle-fill fs-5 text-primary mt-1" aria-hidden="true" />
                <span>{t('jobCard.howToApplyNote')}</span>
              </div>
            </div>

            <div className="modal-footer bg-light border-top px-3 py-2 d-flex flex-wrap gap-2 justify-content-start">
              <ReadAloudButton
                text={fullSpeechText}
                variant="outline-primary"
                className="flex-grow-1 flex-sm-grow-0"
              />
            </div>
          </div>
        </div>
      </div>
    </>
  );
}

export default JobDetailsModal;
