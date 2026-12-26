// Home page: shows a warm welcome message, speech buttons, location search, and local jobs.

import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useLocationSearch } from '../context/LocationContext';
import { formatNumber } from '../utils/formatters';
import SpeechBar from '../components/SpeechBar';
import LocationFinder from '../components/LocationFinder';
import JobListSection from '../components/JobListSection';
import villageHeroImg from '../assets/gramjob-village-hero.jpg';

function HomePage() {
  const { t, i18n } = useTranslation();
  const { totalJobCount } = useLocationSearch();

  useEffect(() => {
    document.title = t('home.pageTitle');
  }, [t]);

  const welcomeSpeechText = t('home.welcomeSpeechText', {
    count: formatNumber(totalJobCount, i18n.language),
  });

  return (
    <div className="container">
      {/* Warm pan-India welcome hero with illustration and speech controls */}
      <section className="gj-section-box p-4 p-md-5 mb-4">
        <div className="row align-items-center g-4">
          <div className="col-lg-7">
            <span
              className="badge border-0 px-3 py-2 fs-6 mb-3 d-inline-flex align-items-center gap-2 rounded-pill"
              style={{ backgroundColor: '#dcfce7', color: '#166534' }}
            >
              <i className="bi bi-sun-fill" aria-hidden="true" />
              <span>{t('home.welcomeBadge')}</span>
            </span>

            <h1 className="display-6 fw-bold mb-3">{t('home.welcomeHeading')}</h1>
            <p className="fs-5 gj-text-muted mb-4">{t('home.welcomeText')}</p>
            <SpeechBar speechText={welcomeSpeechText} />
          </div>

          <div className="col-lg-5">
            <div
              className="overflow-hidden border"
              style={{
                borderRadius: '20px',
                borderColor: '#e7e5da',
                boxShadow: '0 10px 26px rgba(20, 83, 45, 0.08)',
              }}
            >
              <img
                src={villageHeroImg}
                alt="Indian rural workers alongside a village Common Service Centre kiosk"
                className="img-fluid d-block w-100"
              />
            </div>
          </div>
        </div>
      </section>

      <LocationFinder />
      <JobListSection />

      <div className="text-center mt-5">
        <Link to="/jobs" className="btn btn-outline-primary gj-btn px-4">
          <i className="bi bi-briefcase-fill" aria-hidden="true" />
          <span>{t('home.seeAllJobs')}</span>
        </Link>
      </div>
    </div>
  );
}

export default HomePage;
