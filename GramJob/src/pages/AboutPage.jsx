// About Us page: explains GramJob in simple words for villagers, employers, and e-Sevai staff.

import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SpeechBar from '../components/SpeechBar';

function AboutPage() {
  const { t } = useTranslation();

  useEffect(() => {
    document.title = t('about.pageTitle');
  }, [t]);

  const audienceCards = [
    {
      key: 'villagers',
      icon: 'bi-people-fill',
      titleKey: 'about.villagersTitle',
      textKey: 'about.villagersText',
    },
    {
      key: 'employers',
      icon: 'bi-shop',
      titleKey: 'about.employersTitle',
      textKey: 'about.employersText',
    },
    {
      key: 'esevai',
      icon: 'bi-pc-display',
      titleKey: 'about.esevaiTitle',
      textKey: 'about.esevaiText',
    },
  ];

  return (
    <div className="container">
      {/* Main introduction section */}
      <section className="gj-section-box p-4 p-md-5 mb-5">
        <div className="row align-items-center g-4">
          <div className="col-lg-7">
            <h1 className="display-6 fw-bold mb-3 d-flex align-items-center gap-2">
              <i className="bi bi-info-circle-fill text-primary" aria-hidden="true" />
              <span>{t('about.heading')}</span>
            </h1>
            <p className="fs-5 mb-0">{t('about.intro')}</p>
          </div>

          <div className="col-lg-5">
            <SpeechBar speechText={t('about.aboutSpeechText')} />
          </div>
        </div>
      </section>

      {/* Who GramJob helps */}
      <section aria-labelledby="who-heading" className="mb-5">
        <h2 id="who-heading" className="h3 fw-bold mb-4">
          {t('about.whoHeading')}
        </h2>

        <div className="row g-4">
          {audienceCards.map((card) => (
            <div key={card.key} className="col-12 col-lg-4">
              <div className="card gj-card h-100 p-4">
                <div className="mb-3">
                  <span className="d-inline-flex align-items-center justify-content-center bg-light border rounded text-primary p-3">
                    <i className={`bi ${card.icon} fs-2`} aria-hidden="true" />
                  </span>
                </div>
                <h3 className="gj-card-title fw-bold mb-2">{t(card.titleKey)}</h3>
                <p className="gj-text-muted mb-0">{t(card.textKey)}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Simple button to return to local jobs */}
      <div className="text-center">
        <Link to="/" className="btn btn-primary gj-btn px-4">
          <i className="bi bi-briefcase-fill" aria-hidden="true" />
          <span>{t('about.backToJobs')}</span>
        </Link>
      </div>
    </div>
  );
}

export default AboutPage;
