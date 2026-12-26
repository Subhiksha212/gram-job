// Job Seeker Login page.

import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import LoginForm from '../components/LoginForm.jsx';

function JobSeekerLoginPage() {
  const { t } = useTranslation();

  useEffect(() => {
    document.title = `${t('auth.loginAsJobSeeker')} - ${t('brand.name')}`;
  }, [t]);

  return <LoginForm role="jobseeker" />;
}

export default JobSeekerLoginPage;
