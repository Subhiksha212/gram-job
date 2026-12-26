// Protected Admin / e-Sevai Dashboard page connected to live backend stats.

import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext.jsx';
import { fetchAdminStats, getJobs } from '../services/jobService.js';
import { getAllMockUsers } from '../services/authService.js';
import statesAndDistricts from '../data/locations.js';
import { formatNumber } from '../utils/formatters.js';
import RoleBadge from '../components/RoleBadge.jsx';

function AdminDashboardPage() {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  const [liveStats, setLiveStats] = useState(null);

  useEffect(() => {
    document.title = `${t('dashboard.adminTitle')} - ${t('brand.name')}`;
  }, [t]);

  useEffect(() => {
    let active = true;
    fetchAdminStats()
      .then((data) => {
        if (active && data) setLiveStats(data);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const totalJobs = liveStats?.total_jobs ?? getJobs().length;
  const totalStates = statesAndDistricts.length;
  const totalAccounts = liveStats?.total_accounts ?? getAllMockUsers().length;
  const dbBackend = liveStats?.db_backend || 'offline-mock';

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const stats = [
    {
      key: 'jobs',
      icon: 'bi-briefcase-fill',
      label: t('dashboard.totalJobsStat'),
      value: formatNumber(totalJobs, language),
    },
    {
      key: 'states',
      icon: 'bi-map-fill',
      label: t('dashboard.statesCoveredStat'),
      value: formatNumber(totalStates, language),
    },
    {
      key: 'accounts',
      icon: 'bi-people-fill',
      label: t('dashboard.registeredAccountsStat'),
      value: formatNumber(totalAccounts, language),
    },
  ];

  return (
    <div className="container">
      <section className="gj-section-box p-4 p-md-5 mb-4">
        <div className="d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-3">
          <div>
            <div className="d-flex align-items-center gap-2 mb-2">
              <RoleBadge role="admin" />
              <span className="badge bg-light text-dark border text-uppercase">
                DB: {dbBackend}
              </span>
            </div>
            <h1 className="h2 fw-bold mb-1">
              {t('dashboard.welcomeUser', { name: user?.fullName || '' })}
            </h1>
            <p className="gj-text-muted mb-0">
              {t('dashboard.adminSubtitle')}
              {user?.operatorId
                ? ` (${t('dashboard.operatorIdLabel')}: ${user.operatorId})`
                : ''}
            </p>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            className="btn btn-outline-secondary gj-btn flex-shrink-0"
          >
            <i className="bi bi-box-arrow-right" aria-hidden="true" />
            <span>{t('auth.logout')}</span>
          </button>
        </div>
      </section>

      <div className="row g-4 mb-4">
        {stats.map((stat) => (
          <div key={stat.key} className="col-12 col-md-4">
            <div className="card gj-card p-4 h-100">
              <div className="d-flex align-items-center gap-3">
                <span className="d-inline-flex align-items-center justify-content-center bg-light border rounded text-primary p-3">
                  <i className={`bi ${stat.icon} fs-3`} aria-hidden="true" />
                </span>
                <div>
                  <div className="gj-text-muted small">{stat.label}</div>
                  <div className="h2 fw-bold mb-0">{stat.value}</div>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="gj-notice-box p-3 p-md-4">
        <i className="bi bi-info-circle-fill text-primary me-2" aria-hidden="true" />
        <span>
          {t('dashboard.adminNote')}
          {liveStats?.matcher_mode ? ` (AI Ranker: ${liveStats.matcher_mode})` : ''}
        </span>
      </div>
    </div>
  );
}

export default AdminDashboardPage;
