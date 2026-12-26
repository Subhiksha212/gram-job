// Admin / e-Sevai Login page.

import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import LoginForm from '../components/LoginForm.jsx';

function AdminLoginPage() {
  const { t } = useTranslation();

  useEffect(() => {
    document.title = `${t('auth.loginAsAdmin')} - ${t('brand.name')}`;
  }, [t]);

  return <LoginForm role="admin" />;
}

export default AdminLoginPage;
