// Displays a distinct badge and icon for each user role (Job Seeker, Employer, Admin).

import { useTranslation } from 'react-i18next';

export const ROLE_META = {
  jobseeker: {
    icon: 'bi-person-badge-fill',
    badgeClass: 'gj-role-badge gj-role-jobseeker',
    labelKey: 'roles.jobseeker',
    loginTitleKey: 'auth.loginAsJobSeeker',
    descKey: 'roles.jobseekerDesc',
    loginPath: '/login/job-seeker',
  },
  employer: {
    icon: 'bi-shop',
    badgeClass: 'gj-role-badge gj-role-employer',
    labelKey: 'roles.employer',
    loginTitleKey: 'auth.loginAsEmployer',
    descKey: 'roles.employerDesc',
    loginPath: '/login/employer',
  },
  admin: {
    icon: 'bi-shield-lock-fill',
    badgeClass: 'gj-role-badge gj-role-admin',
    labelKey: 'roles.admin',
    loginTitleKey: 'auth.loginAsAdmin',
    descKey: 'roles.adminDesc',
    loginPath: '/login/admin',
  },
};

function RoleBadge({ role }) {
  const { t } = useTranslation();
  const meta = ROLE_META[role] || ROLE_META.jobseeker;

  return (
    <span className={meta.badgeClass}>
      <i className={`bi ${meta.icon}`} aria-hidden="true" />
      <span>{t(meta.labelKey)}</span>
    </span>
  );
}

export default RoleBadge;
