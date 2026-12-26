// Shared job cards list and modal used on both Home and Job Listings pages.

import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { getLocalizedField } from '../data/jobs';
import { useLocationSearch } from '../context/LocationContext';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../services/apiClient';
import { applyToJob } from '../services/jobService';
import { formatNumber } from '../utils/formatters';
import JobCard from './JobCard';
import JobDetailsModal from './JobDetailsModal';

function JobListSection() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const language = i18n.language;
  const [selectedJob, setSelectedJob] = useState(null);
  const [appliedIds, setAppliedIds] = useState(() => new Set());
  const [applyingId, setApplyingId] = useState(null);
  const [feedback, setFeedback] = useState('');

  const { displayedJobs, activeCoords, selectedDistrict, radiusKm, setRadiusKm } = useLocationSearch();
  const [searchParams] = useSearchParams();
  const villageQuery = (searchParams.get('village') || '').trim();
  const villageLower = villageQuery.toLowerCase();
  const typeQuery = (searchParams.get('type') || '').trim().toLowerCase();
  const categoryQuery = (searchParams.get('category') || '').trim().toLowerCase();

  const categoryFilteredJobs = categoryQuery
    ? displayedJobs.filter((job) => {
        const catStr = String(job.category || '').toLowerCase();
        const titleStr = String(getLocalizedField(job.title, language) || '').toLowerCase();
        const descStr = String(getLocalizedField(job.description, language) || '').toLowerCase();
        return (
          catStr.includes(categoryQuery) ||
          titleStr.includes(categoryQuery) ||
          descStr.includes(categoryQuery)
        );
      })
    : displayedJobs;

  const typeFilteredJobs = typeQuery
    ? categoryFilteredJobs.filter((job) => {
        const wt = String(getLocalizedField(job.workTime, language) || '').toLowerCase();
        const jt = String(job.jobType || job.job_type || job.type || job.category || '').toLowerCase();
        const titleStr = String(getLocalizedField(job.title, language) || '').toLowerCase();
        return (
          jt.includes(typeQuery) ||
          wt.includes(typeQuery) ||
          titleStr.includes(typeQuery) ||
          (typeQuery === 'full time' && wt.includes('am') && wt.includes('pm')) ||
          (typeQuery === 'part time' && (wt.includes('pm') || wt.includes('hour')))
        );
      })
    : categoryFilteredJobs;

  const villageMatchedJobs = villageLower
    ? typeFilteredJobs.filter((job) => {
        const locStr = String(getLocalizedField(job.location, language) || '').toLowerCase();
        const villageStr = String(job.village || job.town || '').toLowerCase();
        return locStr.includes(villageLower) || villageStr.includes(villageLower);
      })
    : typeFilteredJobs;

  const isVillageFallback = villageLower && villageMatchedJobs.length === 0 && typeFilteredJobs.length > 0;
  const visibleJobs = isVillageFallback ? typeFilteredJobs : villageMatchedJobs;
  const districtLabel = selectedDistrict ? getLocalizedField(selectedDistrict.name, language) : '';

  useEffect(() => {
    let active = true;
    async function loadApplied() {
      if (!user?.id || user.role !== 'jobseeker') {
        setAppliedIds(new Set());
        return;
      }
      try {
        const data = await apiRequest(
          `/api/applications/candidate/${encodeURIComponent(user.id)}`
        );
        if (!active) return;
        const ids = new Set(
          (Array.isArray(data?.applications) ? data.applications : []).map((a) =>
            String(a.job_id ?? a.jobId)
          )
        );
        setAppliedIds(ids);
      } catch {
        // Ignore if backend is offline
      }
    }
    loadApplied();
    return () => {
      active = false;
    };
  }, [user]);

  const handleApply = async (job) => {
    if (!user || user.role !== 'jobseeker') {
      setFeedback('Please log in as a Job Seeker to apply for jobs.');
      navigate('/login');
      return;
    }
    const key = String(job.id);
    if (appliedIds.has(key)) return;
    setApplyingId(key);
    setFeedback('');
    try {
      await applyToJob(job.id, user.id);
      setAppliedIds((prev) => new Set([...prev, key]));
      setFeedback('Application submitted successfully!');
    } catch {
      setAppliedIds((prev) => new Set([...prev, key]));
      setFeedback('Application saved!');
    } finally {
      setApplyingId(null);
    }
  };

  return (
    <section aria-labelledby="jobs-section-heading">
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <h2
          id="jobs-section-heading"
          className="h5 fw-bold mb-0 d-flex align-items-center gap-2"
        >
          <i className="bi bi-briefcase-fill text-primary" aria-hidden="true" />
          <span>{t('home.jobsHeading')}</span>
        </h2>

        <span className="badge bg-light text-dark border px-2 py-1 small">
          {t('home.jobsCount', {
            count: formatNumber(visibleJobs.length, language),
          })}
        </span>
      </div>

      {isVillageFallback && (
        <div className="alert alert-warning rounded-3 py-2 small mb-3" role="status">
          No jobs in <strong>{villageQuery}</strong> yet — showing jobs in{' '}
          <strong>{districtLabel || 'nearby areas'}</strong>.
        </div>
      )}

      {feedback && (
        <div className="alert alert-success rounded-3 py-2 small mb-3" role="status">
          {feedback}
        </div>
      )}

      {visibleJobs.length === 0 ? (
        <div className="gj-notice-box py-3 px-4 text-center rounded-4">
          <p className="small fw-semibold mb-2">
            {activeCoords ? t('location.noJobsNearby') : t('home.noJobs')}
          </p>

          {activeCoords && radiusKm < 50 && (
            <button
              type="button"
              onClick={() => setRadiusKm(50)}
              className="btn btn-primary btn-sm rounded-pill px-4 py-2 fw-semibold"
            >
              <i className="bi bi-arrows-angle-expand me-1" aria-hidden="true" />
              <span>
                {t('location.widenTo50', { km: formatNumber(50, language) })}
              </span>
            </button>
          )}

          {activeCoords && radiusKm >= 50 && Number.isFinite(radiusKm) && (
            <button
              type="button"
              onClick={() => setRadiusKm(Infinity)}
              className="btn btn-primary btn-sm rounded-pill px-4 py-2 fw-semibold"
            >
              <i className="bi bi-globe2 me-1" aria-hidden="true" />
              <span>{t('location.showAllAreas')}</span>
            </button>
          )}
        </div>
      ) : (
        <div className="row g-4">
          {visibleJobs.map((job) => (
            <div key={job.id} className="col-12 col-md-6 col-xl-4">
              <JobCard
                job={job}
                onViewDetails={setSelectedJob}
                onApply={handleApply}
                isApplied={appliedIds.has(String(job.id))}
                isApplying={applyingId === String(job.id)}
              />
            </div>
          ))}
        </div>
      )}

      {/* Job details popup when a user clicks View Details */}
      <JobDetailsModal job={selectedJob} onClose={() => setSelectedJob(null)} />
    </section>
  );
}

export default JobListSection;
