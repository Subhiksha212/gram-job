// Friendly Not Found page for unknown routes.

import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

function ComingSoonPage() {
  const { t } = useTranslation();

  useEffect(() => {
    document.title = t('comingSoon.pageTitle');
  }, [t]);

  return (
    <div className="container">
      <div className="row justify-content-center">
        <div className="col-12 col-md-8 col-lg-6">
          <div className="card gj-card p-4 p-md-5 text-center">
            <div className="mb-3">
              <span className="d-inline-flex align-items-center justify-content-center bg-light border rounded text-primary p-4">
                <i className="bi bi-compass fs-1" aria-hidden="true" />
              </span>
            </div>

            <h1 className="h2 fw-bold mb-3">{t('comingSoon.notFoundTitle')}</h1>
            <p className="fs-5 gj-text-muted mb-4">{t('comingSoon.notFoundText')}</p>

            <div>
              <Link to="/" className="btn btn-primary gj-btn">
                <i className="bi bi-house-door-fill" aria-hidden="true" />
                <span>{t('comingSoon.goHome')}</span>
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ComingSoonPage;
