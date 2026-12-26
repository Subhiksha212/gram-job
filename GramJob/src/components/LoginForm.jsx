// Shared login form component used by Job Seeker, Employer, and Admin login pages.

import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { DASHBOARD_ROUTE_BY_ROLE, useAuth } from '../context/AuthContext.jsx';
import { getLoginErrors } from '../utils/validation.js';
import mockUsers from '../data/users.js';
import PasswordInput from './PasswordInput.jsx';
import RoleBadge, { ROLE_META } from './RoleBadge.jsx';

function LoginForm({ role }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { login } = useAuth();

  const [mobile, setMobile] = useState('');
  const [password, setPassword] = useState('');
  const [touched, setTouched] = useState({ mobile: false, password: false });
  const [authErrorKey, setAuthErrorKey] = useState('');
  const [showForgotMessage, setShowForgotMessage] = useState(false);

  const isUnified = !role;
  const meta = role ? ROLE_META[role] || ROLE_META.jobseeker : null;
  const demoAccount = role ? mockUsers.find((u) => u.role === role) : null;

  const errors = getLoginErrors({ mobile, password });
  const isFormValid = Object.keys(errors).length === 0;

  const mobileError = touched.mobile && errors.mobile ? t(errors.mobile) : '';
  const passwordError =
    touched.password && errors.password ? 'Enter a 4-digit numeric PIN.' : '';

  const handleSubmit = async (event) => {
    event.preventDefault();
    setTouched({ mobile: true, password: true });
    setAuthErrorKey('');

    if (!isFormValid) return;

    const payload = role ? { role, mobile, password } : { mobile, password };
    const result = await login(payload);
    if (!result.ok) {
      setAuthErrorKey(result.errorKey || 'auth.invalidCredentials');
      return;
    }

    const detectedRole = result.user?.role || role || 'jobseeker';
    navigate(
      detectedRole === 'jobseeker'
        ? '/'
        : DASHBOARD_ROUTE_BY_ROLE[detectedRole] || '/'
    );
  };

  return (
    <div className="container">
      <div className="row justify-content-center">
        <div className="col-12 col-md-8 col-lg-6">
          <div className="card gj-card p-4 p-md-5">
            {meta && (
              <div className="mb-3">
                <RoleBadge role={role} />
              </div>
            )}

            <h1 className="h2 fw-bold mb-2">
              {isUnified ? t('auth.loginHubTitle') : t(meta.loginTitleKey)}
            </h1>
            <p className="gj-text-muted mb-4">
              {isUnified
                ? 'Enter your registered mobile number and 4-digit PIN.'
                : t(meta.descKey)}
            </p>

            {/* Wrong login details error alert */}
            {authErrorKey && (
              <div className="alert alert-danger d-flex align-items-start gap-2" role="alert">
                <i className="bi bi-exclamation-triangle-fill fs-5 mt-1" aria-hidden="true" />
                <span className="fw-semibold">{t(authErrorKey)}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} noValidate>
              <div className="mb-3">
                <label htmlFor="gj-login-mobile" className="form-label fw-bold">
                  {t('auth.mobileLabel')}
                </label>
                <input
                  id="gj-login-mobile"
                  type="tel"
                  inputMode="numeric"
                  maxLength={10}
                  className={`form-control gj-input ${mobileError ? 'is-invalid' : ''}`}
                  placeholder={t('auth.mobilePlaceholder')}
                  value={mobile}
                  onChange={(event) => {
                    const digitsOnly = event.target.value.replace(/\D/g, '');
                    setMobile(digitsOnly);
                    setTouched((prev) => ({ ...prev, mobile: true }));
                    setAuthErrorKey('');
                  }}
                  onBlur={() => setTouched((prev) => ({ ...prev, mobile: true }))}
                  aria-invalid={Boolean(mobileError)}
                  aria-describedby={mobileError ? 'gj-login-mobile-error' : undefined}
                />
                {mobileError && (
                  <div
                    id="gj-login-mobile-error"
                    className="text-danger fw-semibold small mt-2"
                    role="alert"
                  >
                    <i className="bi bi-exclamation-circle-fill me-1" aria-hidden="true" />
                    <span>{mobileError}</span>
                  </div>
                )}
              </div>

              <div className="mb-3">
                <PasswordInput
                  id="gj-login-password"
                  label="4-Digit PIN"
                  placeholder="Enter 4-digit PIN"
                  inputMode="numeric"
                  maxLength={4}
                  pattern="\d{4}"
                  value={password}
                  onChange={(event) => {
                    const digitsOnly = event.target.value.replace(/\D/g, '').slice(0, 4);
                    setPassword(digitsOnly);
                    setTouched((prev) => ({ ...prev, password: true }));
                    setAuthErrorKey('');
                  }}
                  onBlur={() =>
                    setTouched((prev) => ({ ...prev, password: true }))
                  }
                  error={passwordError}
                />
              </div>

              <div className="mb-4">
                <button
                  type="button"
                  onClick={() => setShowForgotMessage((prev) => !prev)}
                  className="btn btn-link p-0 fw-semibold text-decoration-underline d-inline-flex align-items-center gap-1"
                >
                  <i className="bi bi-question-circle" aria-hidden="true" />
                  <span>{t('auth.forgotPasswordLink')}</span>
                </button>

                {showForgotMessage && (
                  <div className="gj-notice-box p-3 mt-2" role="status">
                    <i className="bi bi-info-circle-fill text-primary me-2" aria-hidden="true" />
                    <span>{t('auth.forgotPasswordMessage')}</span>
                  </div>
                )}
              </div>

              <button
                type="submit"
                disabled={!isFormValid}
                className="btn btn-primary gj-btn w-100"
              >
                <i className="bi bi-box-arrow-in-right" aria-hidden="true" />
                <span>{t('auth.loginButton')}</span>
              </button>
            </form>

            {/* Sample demo account details for easy testing */}
            {isUnified ? (
              <div className="gj-section-box p-3 mt-4 small">
                <div className="fw-bold mb-1">{t('auth.demoHintTitle')} (4-Digit PIN: 1234):</div>
                <div>Job Seeker: <strong>9876543210</strong></div>
                <div>Employer: <strong>9876543211</strong></div>
                <div>Admin / e-Sevai: <strong>9876543212</strong></div>
              </div>
            ) : (
              demoAccount && (
                <div className="gj-section-box p-3 mt-4 small">
                  <div className="fw-bold mb-1">{t('auth.demoHintTitle')}:</div>
                  <div>
                    {t('auth.demoMobile')}: <strong>{demoAccount.mobile}</strong> |{' '}
                    4-Digit PIN: <strong>{demoAccount.password}</strong>
                  </div>
                </div>
              )
            )}

            <div className="d-flex flex-column flex-sm-row gap-2 justify-content-between align-items-sm-center mt-4 pt-3 border-top">
              {isUnified ? (
                <span className="gj-text-muted small">{t('auth.noAccountPrompt')}</span>
              ) : (
                <Link to="/login" className="btn btn-outline-secondary gj-btn">
                  <i className="bi bi-arrow-left" aria-hidden="true" />
                  <span>{t('auth.backToLoginChoice')}</span>
                </Link>
              )}

              <Link to="/register" className="btn btn-outline-primary gj-btn">
                <i className="bi bi-person-plus-fill" aria-hidden="true" />
                <span>{t('auth.goToRegister')}</span>
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default LoginForm;
