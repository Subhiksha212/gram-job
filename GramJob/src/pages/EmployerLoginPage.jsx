// Employer Login page.

import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import LoginForm from '../components/LoginForm.jsx';

function EmployerLoginPage() {
  const { t } = useTranslation();

  useEffect(() => {
    document.title = `${t('auth.loginAsEmployer')} - ${t('brand.name')}`;
  }, [t]);

  return <LoginForm role="employer" />;
}

export default EmployerLoginPage;
