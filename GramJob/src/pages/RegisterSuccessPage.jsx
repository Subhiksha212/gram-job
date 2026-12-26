// Registration Success page shown after mock Job Seeker or Employer registration.

import { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import RoleBadge, { ROLE_META } from '../components/RoleBadge.jsx';

function RegisterSuccessPage() {
  const { t } = useTranslation();
  const location = useLocation();
  const state = location.state || {};
  const role = state.role || 'jobseeker';
  const loginTarget = ROLE_META[role]?.loginPath || '/login';

  useEffect(() => {
    document.title = `${t('register.successTitle')} - ${t('brand.name')}`;
  }, [t]);

  return (
    <div className="container">
      <div className="row justify-content-center">
        <div className="col-12 col-md-8 col-lg-6">
          <div className="card gj-card p-4 p-md-5 text-center">
            <div className="mb-3">
              <span className="d-inline-flex align-items-center justify-content-center bg-light border rounded text-primary p-4">
                <i className="bi bi-check-circle-fill fs-1" aria-hidden="true" />
              </span>
            </div>

            <div className="mb-3">
              <RoleBadge role={role} />
            </div>

            <h1 className="h2 fw-bold mb-3">{t('register.successTitle')}</h1>
            <p className="fs-5 gj-text-muted mb-4">{t('register.successMessage')}</p>

            {state.name && (
              <div className="gj-section-box p-3 mb-4">
                <div className="small gj-text-muted">{t('register.successUserLabel')}</div>
                <div className="fw-bold">{state.name}</div>
                {state.mobile && <div className="gj-text-muted">{state.mobile}</div>}
              </div>
            )}

            <div className="d-grid gap-2">
              <Link to={loginTarget} className="btn btn-primary gj-btn">
                <i className="bi bi-box-arrow-in-right" aria-hidden="true" />
                <span>{t('auth.goToLogin')}</span>
              </Link>

              <Link to="/" className="btn btn-outline-secondary gj-btn">
                <i className="bi bi-house-door-fill" aria-hidden="true" />
                <span>{t('nav.home')}</span>
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default RegisterSuccessPage;
