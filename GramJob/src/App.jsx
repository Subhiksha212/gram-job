// Main app layout with auth provider, location provider, navigation bar, and routes.

import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { AuthProvider } from './context/AuthContext.jsx';
import { LocationProvider } from './context/LocationContext.jsx';
import Navbar from './components/Navbar.jsx';
import ProtectedRoute from './components/ProtectedRoute.jsx';
import HomePage from './pages/HomePage.jsx';
import JobsPage from './pages/JobsPage.jsx';
import AboutPage from './pages/AboutPage.jsx';
import LoginPage from './pages/LoginPage.jsx';
import JobSeekerLoginPage from './pages/JobSeekerLoginPage.jsx';
import EmployerLoginPage from './pages/EmployerLoginPage.jsx';
import AdminLoginPage from './pages/AdminLoginPage.jsx';
import RegisterPage from './pages/RegisterPage.jsx';
import JobSeekerRegisterPage from './pages/JobSeekerRegisterPage.jsx';
import EmployerRegisterPage from './pages/EmployerRegisterPage.jsx';
import RegisterSuccessPage from './pages/RegisterSuccessPage.jsx';
import JobSeekerDashboardPage from './pages/JobSeekerDashboardPage.jsx';
import AppliedJobsPage from './pages/AppliedJobsPage.jsx';
import EmployerDashboardPage from './pages/EmployerDashboardPage.jsx';
import AdminDashboardPage from './pages/AdminDashboardPage.jsx';
import ComingSoonPage from './pages/ComingSoonPage.jsx';

function AppLayout() {
  const { t } = useTranslation();
  const location = useLocation();
  const isRedesignedLogin = location.pathname === '/login';
  const isLockedSplitPage =
    isRedesignedLogin ||
    location.pathname === '/register/job-seeker' ||
    location.pathname === '/register/employer';

  return (
    <div
      className={
        isLockedSplitPage
          ? 'd-flex flex-column overflow-hidden'
          : 'd-flex flex-column min-vh-100'
      }
      style={isLockedSplitPage ? { height: '100vh' } : undefined}
    >
      {/* Helpful skip link for keyboard users */}
      <a
        href="#main-content"
        className="visually-hidden-focusable btn btn-primary m-2 align-self-start"
      >
        {t('nav.skipToMain')}
      </a>

      {!isRedesignedLogin && <Navbar />}

      <main
        id="main-content"
        className={
          isLockedSplitPage
            ? 'flex-grow-1 overflow-hidden'
            : 'flex-grow-1 py-4 py-md-5'
        }
        style={isLockedSplitPage ? { minHeight: 0 } : undefined}
      >
        <Routes>
          {/* Login required before entering the home screen and browsing jobs */}
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <HomePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/jobs"
            element={
              <ProtectedRoute>
                <JobsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/applied"
            element={
              <ProtectedRoute allowedRoles={['jobseeker']}>
                <AppliedJobsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/about"
            element={
              <ProtectedRoute>
                <AboutPage />
              </ProtectedRoute>
            }
          />

          {/* Public Login pages */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/login/job-seeker" element={<JobSeekerLoginPage />} />
          <Route path="/login/employer" element={<EmployerLoginPage />} />
          <Route path="/login/admin" element={<AdminLoginPage />} />

          {/* Registration pages */}
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/register/job-seeker" element={<JobSeekerRegisterPage />} />
          <Route path="/register/employer" element={<EmployerRegisterPage />} />
          <Route path="/register/success" element={<RegisterSuccessPage />} />

          {/* Protected role dashboards */}
          <Route
            path="/dashboard/job-seeker"
            element={
              <ProtectedRoute allowedRole="jobseeker">
                <JobSeekerDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/dashboard/employer"
            element={
              <ProtectedRoute allowedRole="employer">
                <EmployerDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/dashboard/admin"
            element={
              <ProtectedRoute allowedRole="admin">
                <AdminDashboardPage />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<ComingSoonPage />} />
        </Routes>
      </main>

      {!isLockedSplitPage && (
        <footer className="gj-footer py-4 mt-auto">
          <div className="container text-center">
            <p className="mb-0 gj-text-muted fw-medium">{t('footer.note')}</p>
          </div>
        </footer>
      )}
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <LocationProvider>
          <AppLayout />
        </LocationProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
