// Job Listings page: lets users browse all jobs and filter by nearby distance.

import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import SpeechBar from '../components/SpeechBar';
import LocationFinder from '../components/LocationFinder';
import JobListSection from '../components/JobListSection';

function JobsPage() {
  const { t } = useTranslation();

  useEffect(() => {
    document.title = t('jobsPage.pageTitle');
  }, [t]);

  return (
    <div className="container">
      {/* Unified compact header & single-line filter card */}
      <section className="gj-section-box p-3 mb-3">
        <div className="d-flex flex-wrap align-items-center justify-content-between gap-2">
          <h1 className="h5 fw-bold mb-0 d-flex align-items-center gap-2">
            <i className="bi bi-briefcase-fill text-success" aria-hidden="true" />
            <span>{t('jobsPage.heading')}</span>
          </h1>
          <div className="flex-shrink-0">
            <SpeechBar speechText={t('jobsPage.speechText')} />
          </div>
        </div>

        <div className="border-top pt-3 mt-3">
          <LocationFinder embedded />
        </div>
      </section>

      <JobListSection />
    </div>
  );
}

export default JobsPage;
